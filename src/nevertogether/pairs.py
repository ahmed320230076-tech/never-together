"""Which pairs of products are friends, which are strangers, and why.

friends       together more than twice as often as expected, and not by luck
strangers     together less than a fifth as often as expected, and not by luck
neither       the rest

With shops, "expected" is also counted shop by shop, and a pair gets one of these:

friends       friends with and without the shops
neighbours    friends only until the shops are known: they are sold in the same shop
rivals        strangers with and without the shops: one may be bought instead of the other
cannot meet   strangers without shops, expected less than 3 times with them: different shops
strangers     the other strangers without shops: the shops explain a part of it

The table cannot say why two rivals avoid each other. Two brands of milk do, but so do products
for different customers or errands, such as fresh spinach and cola.
"""

import numpy as np

from .chance import expected, fit, luck

FRIEND = 2.0  # more than this times the expected number
STRANGER = 0.2  # less than this times the expected number
RISK = 0.01  # shared by all pairs: chance that even one is called wrongly by luck
CANNOT_MEET = 3.0  # expected baskets below this: the two can hardly meet


def together(B, products):
    """In how many baskets each pair of these products is (the diagonal: the sales)."""
    T = B[:, products]
    return (T.T @ T).toarray()


def least_expected(pairs):
    """Below this expected number not even a pair that never meets can be called strangers."""
    return float(-np.log(RISK / max(pairs, 1)))


def classify(together, E):
    """(friend, stranger) as yes/no arrays, one entry for each pair."""
    limit = np.log(RISK / max(len(together), 1))
    friend = together > FRIEND * E
    stranger = together < STRANGER * E
    some = np.flatnonzero(friend | stranger)  # luck is costly, so only where it matters
    by_luck = some[luck(together[some], E[some]) >= limit]
    friend[by_luck] = False
    stranger[by_luck] = False
    return friend, stranger


def _expected_with_shops(B, products, share):
    """Sum over the shops of the expected number, each basket counted by its share of the shop."""
    total = 0
    for k in range(share.shape[1]):
        total = total + expected(fit(B, share[:, k]), products)
    return total


def judge(B, products, share=None):
    """A table of all pairs of these products, as a dict of arrays of one length.

    `share` (baskets x shops) says how much of every basket belongs to each shop, as shops.place
    does. Without it, with_shops is NaN and kind knows only friends, strangers and neither.
    i and j are columns of B.
    """
    products = np.asarray(products)
    a, b = np.triu_indices(len(products), 1)
    count = together(B, products)[a, b].astype(np.int64)
    E = expected(fit(B), products)[a, b]
    friend, stranger = classify(count, E)
    kind = np.full(len(a), "neither", dtype="<U11")
    kind[friend], kind[stranger] = "friends", "strangers"
    with_shops = np.full(len(a), np.nan)
    if share is not None:
        with_shops = _expected_with_shops(B, products, share)[a, b]
        still_friend, still_stranger = classify(count, with_shops)
        kind[friend & ~still_friend] = "neighbours"
        kind[stranger & still_stranger] = "rivals"
        kind[stranger & (with_shops < CANNOT_MEET)] = "cannot meet"
    return {
        "i": products[a],
        "j": products[b],
        "together": count,
        "expected": E,
        "with_shops": with_shops,
        "kind": kind,
    }
