"""Which pairs of products are friends, which are strangers, and why.

At first sight, without the shops:
friends          together more than twice as often as expected, and not by luck
strangers        together less than a fifth as often as expected, and not by luck
neither          the rest

With shops, "expected" is counted shop by shop, and the pair gets its kind:
friends          as above, with the shops known (friends at first sight or not)
rivals           as "strangers" above, with the shops known: one may be bought instead of the other
same shop        friends at first sight only, and the shops explain more than half of it
different shops  strangers at first sight only, and the shops explain more than half of it
partly shops     friends or strangers at first sight only, and no more than half is explained
neither          the rest

The table cannot say why two rivals avoid each other. Two brands of milk do, but so do products
for different customers or errands, such as fresh spinach and cola.
"""

import numpy as np

from .chance import expected, fit, luck

FRIEND = 2.0  # more than this times the expected number
STRANGER = 0.2  # less than this times the expected number
RISK = 0.01  # shared by all pairs: chance that even one is called wrongly by luck
MOSTLY = 0.5  # the shops are the reason when they explain more than this part


def together(B, products):
    """In how many baskets each pair of these products is (the diagonal: the sales)."""
    T = B[:, products]
    return (T.T @ T).toarray()


def least_expected(pairs):
    """Below this expected number not even a pair that never meets can be called strangers."""
    return float(-np.log(RISK / max(pairs, 1)))


def classify(together, E):
    """(friend, stranger) as yes/no arrays, one entry for each pair.

    A pair with E = 0 is no friend: in a very small catalogue the formula of chance.expected can
    go below 0 and is then cut off there, so one basket would look like a wonder.
    """
    limit = np.log(RISK / max(len(together), 1))
    friend = (together > FRIEND * E) & (E > 0)
    stranger = together < STRANGER * E
    some = np.flatnonzero(friend | stranger)  # luck is costly, so only where it matters
    by_luck = some[luck(together[some], E[some]) >= limit]
    friend[by_luck] = False
    stranger[by_luck] = False
    return friend, stranger


def explained(together, expected, with_shops):
    """The part of the difference from chance that the shops explain: 0 nothing, 1 all of it.

    Below 0 the shops make the pair even more remarkable. 0 where together is as expected.
    """
    difference = np.subtract(together, expected, dtype=np.float64)
    moved = np.subtract(with_shops, expected, dtype=np.float64)
    return np.divide(moved, difference, out=np.zeros_like(difference), where=difference != 0)


def name_kinds(together, E, with_shops=None):
    """(first_sight, kind) of every pair. Without with_shops the two are the same."""
    friend, stranger = classify(together, E)
    first_sight = np.full(len(together), "neither", dtype="<U15")
    first_sight[friend], first_sight[stranger] = "friends", "strangers"
    if with_shops is None:
        return first_sight, first_sight.copy()
    still_friend, rival = classify(together, with_shops)
    mostly = explained(together, E, with_shops) > MOSTLY
    kind = np.full(len(together), "neither", dtype="<U15")
    kind[friend | stranger] = "partly shops"
    kind[friend & mostly] = "same shop"
    kind[stranger & mostly] = "different shops"
    kind[still_friend], kind[rival] = "friends", "rivals"  # these go before the three above
    return first_sight, kind


def _expected_with_shops(B, products, share):
    """Sum over the shops of the expected number, each basket counted by its share of the shop."""
    total = 0
    for k in range(share.shape[1]):
        total = total + expected(fit(B, share[:, k]), products)
    return total


def judge(B, products, share=None):
    """A table of all pairs of these products, as a dict of arrays of one length.

    `share` (baskets x shops) says how much of every basket belongs to each shop, as shops.place
    does. Without it, with_shops is NaN and kind is first_sight. i and j are columns of B.
    """
    products = np.asarray(products)
    a, b = np.triu_indices(len(products), 1)
    count = together(B, products)[a, b].astype(np.int64)
    E = expected(fit(B), products)[a, b]
    with_shops = None if share is None else _expected_with_shops(B, products, share)[a, b]
    first_sight, kind = name_kinds(count, E, with_shops)
    return {
        "i": products[a],
        "j": products[b],
        "together": count,
        "expected": E,
        "with_shops": np.full(len(a), np.nan) if with_shops is None else with_shops,
        "first_sight": first_sight,
        "kind": kind,
    }
