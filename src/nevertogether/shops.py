"""Find the shops that the baskets come from, although no basket says so.

A shop here is a group of baskets; in real data it may as well be a region or a warehouse.
The sign of two shops is that each side sells products the other one (almost) never sells.

1. Cut the baskets in two: a mixture of two groups (EM; a latent class model). It is started
   from a pair of products that should be together often and never are, and twice at random.
2. Count the "own" products of each side: 99 % of the sales on that side.
3. Keep the best start: one with at least 10 own products on each side goes before one without,
   whatever their sum; among equals, the one with the most own products. Accept it if both sides
   have at least 10 of them and together they are at least 15 % of the products that sell enough
   to be judged.
4. Cut each part again. The number of shops is never chosen.

Three or more groups are never fitted at once. Where the shops are easy to find, such a fit does as
well, if somebody says how many there are. But where customers have strong tastes it finds the
tastes, not the shops (experiments/opponents.py: "mixture").
A cut of baskets without any structure can still invent own products (the side of a basket is
partly decided by the products it then "owns"). With baskets of 3 products or more the two rules
of step 3 held it off in made-up baskets without shops; with smaller baskets they did not (with
one product in every basket, up to 11 shops came out of nothing). So a part whose baskets hold
fewer than 3 products on average is not cut.
"""

from dataclasses import dataclass

import numpy as np

from .baskets import popular, sales

MOST_PRODUCTS = 3000  # shops are found from the most sold; rare products say little and cost time
SMOOTH = 20  # pseudo-sales, spread like all sales, so that no probability is 0
RANDOM_STARTS = 2
FINAL_ROUNDS = 10
SMALLEST_PART = 200  # baskets; smaller parts are not cut
FEWEST_PRODUCTS = 3  # a part whose baskets hold fewer on average is not cut
FEWEST_OWN = 10  # own products needed on both sides of a cut
OWN_SHARE = 0.15  # of the judged products, both sides together


@dataclass
class Cut:
    """What was seen when one group of baskets was tried to be cut."""

    path: str  # "" all baskets, "0" and "1" the two parts of that cut, "10", ...
    baskets: int
    candidates: list  # (own of side 0, own of side 1) for every start
    judged: int  # products that sell enough to be judged, for the best start
    own: tuple  # its own products (side 0, side 1)
    accepted: bool


@dataclass
class Shops:
    theta: np.ndarray  # shops x columns: how the sales of a shop spread over those products
    columns: np.ndarray  # the products of theta: the MOST_PRODUCTS most sold
    shares: np.ndarray  # the share of the baskets of each shop, largest first
    tree: list  # a Cut for every group that was tried
    owner: np.ndarray  # for every product (all of them) the shop that owns it, or -1


def start_pairs(B, many=300, take=6):
    """Pairs of popular products that should be together often and (almost) never are.

    Among the `many` most sold: expected at least 5 times, together at most 2 % as often. The
    largest expectation comes first and every product is used once. The simple formula
    n_i n_j sum(s (s - 1)) / (sum s)^2, with the basket sizes s, is enough to find a start.
    """
    top = popular(B, many)
    q = sales(B)[top]
    size = np.diff(B.indptr).astype(np.float64)
    T = B[:, top]
    together = (T.T @ T).toarray()
    E = np.outer(q, q) * (size * (size - 1)).sum() / max(size.sum(), 1) ** 2
    i, j = np.triu_indices(len(top), 1)
    never = np.flatnonzero((E[i, j] >= 5) & (together[i, j] <= 0.02 * E[i, j]))
    used, pairs = set(), []
    for k in never[np.argsort(-E[i, j][never], kind="stable")]:
        if i[k] not in used and j[k] not in used and len(pairs) < take:
            used |= {i[k], j[k]}
            pairs.append((int(top[i[k]]), int(top[j[k]])))
    return pairs


def _responsibilities(X, theta, shares):
    """The share of every basket in every group, given the groups."""
    L = X @ np.log(theta).T.astype(np.float32) + np.log(shares).astype(np.float32)
    # Below e^-50 a share is nothing, and exp is very slow on numbers that underflow.
    R = np.exp(np.maximum(L - L.max(axis=1, keepdims=True), -50))
    return R / R.sum(axis=1, keepdims=True)


def mixture(X, R, rounds):
    """EM for a mixture of groups of baskets. R (baskets x groups) is the start.

    A row of zeros is a basket that is not decided yet: it has no say in the first round.
    Returns (R, theta, shares of the groups).
    """
    overall = sales(X) + 1e-3
    overall /= overall.sum()
    for _ in range(rounds):
        theta = (X.T @ R).T + SMOOTH * overall
        theta /= theta.sum(axis=1, keepdims=True)
        shares = R.sum(axis=0) / R.sum() + 1e-9
        R = _responsibilities(X, theta, shares)
    return R, theta, shares


def two_groups(B, start, rounds):
    """The share of every basket in the first of two groups, from the start `start` (n x 2)."""
    return mixture(B, start, rounds)[0][:, 0]


def own_products(B, side, limit=0.99):
    """(judged, own of side 0, own of side 1) as yes/no arrays over the products.

    `side` says for every basket whether it is on side 1 (True) or side 0. Judged: sold at least
    30 times, and expected at least 10 times on the side with fewer sales, so that "never there"
    means something. Own: at least 99 % of the sales on one side.
    """
    side = np.asarray(side, bool)
    n = sales(B)
    there = np.asarray(B.T @ side.astype(np.float64)).ravel()
    w = there.sum() / max(n.sum(), 1)  # the share of all sales (not baskets) on side 1
    judged = (n >= 30) & (n * min(w, 1 - w) >= 10)
    share = np.divide(there, n, out=np.zeros_like(n), where=n > 0)
    return judged, judged & (share <= 1 - limit), judged & (share >= limit)


def _starts(X, kinds):
    """Every start of a cut as (start matrix, rounds of the mixture)."""
    n = X.shape[0]
    if "random" in kinds:
        for seed in range(RANDOM_STARTS):
            start = np.random.default_rng(seed).dirichlet([0.3, 0.3], n)
            yield start.astype(np.float32), 40
    if "pair" in kinds:
        for i, j in start_pairs(X):
            has_i, has_j = X[:, [i]].toarray().ravel(), X[:, [j]].toarray().ravel()
            yield np.stack([has_i * (1 - has_j), has_j * (1 - has_i)], axis=1), 30


def best_cut(X, fewest=FEWEST_OWN, share=OWN_SHARE, kinds=("pair", "random")):
    """Try every start on the baskets X. Returns (side of every basket, Cut without a path).

    The best start is the one with the most own products among those with at least `fewest` on
    both sides. If there is none, the one with the most own products is reported, not accepted.
    """
    best_key, best, candidates = None, None, []
    for start, rounds in _starts(X, kinds):
        side = two_groups(X, start, rounds) < 0.5
        judged, a, b = own_products(X, side)
        count = (int(a.sum()), int(b.sum()))
        candidates.append(count)
        key = (min(count) >= fewest, sum(count))  # True is larger than False
        if best_key is None or key > best_key:
            best_key, best = key, (side, int(judged.sum()), count)
    if best is None:  # pair starts only, and there is no such pair
        side, judged, own = np.zeros(X.shape[0], bool), 0, (0, 0)
    else:
        side, judged, own = best
    accepted = min(own) >= fewest and sum(own) >= share * judged
    return side, Cut("", X.shape[0], candidates, judged, own, bool(accepted))


def small_baskets(X):
    """Do these baskets hold too few products to be cut? See FEWEST_PRODUCTS."""
    return X.nnz < FEWEST_PRODUCTS * X.shape[0]


def _divide(B, index, path, parts, tree, **rule):
    """Cut the baskets `index` as long as cuts are accepted; collect the parts that are left."""
    if len(index) >= SMALLEST_PART and not small_baskets(X := B[index]):
        side, cut = best_cut(X, **rule)
        cut.path = path
        tree.append(cut)
        if cut.accepted:
            _divide(B, index[~side], path + "0", parts, tree, **rule)
            _divide(B, index[side], path + "1", parts, tree, **rule)
            return
    parts.append(index)


def find_shops(B, fewest=FEWEST_OWN, share=OWN_SHARE, kinds=("pair", "random")):
    """Cut the baskets again and again. The arguments are the rule; see best_cut."""
    B = B.tocsr()
    columns = np.sort(popular(B, MOST_PRODUCTS))
    X = B[:, columns]
    parts, tree = [], []
    _divide(X, np.arange(B.shape[0]), "", parts, tree, fewest=fewest, share=share, kinds=kinds)
    R = np.zeros((B.shape[0], len(parts)), np.float32)
    for k, index in enumerate(parts):
        R[index, k] = 1
    R, theta, shares = mixture(X, R, FINAL_ROUNDS)  # all shops together, once
    order = np.argsort(-shares, kind="stable")
    theta, shares, shop = theta[order], shares[order], R[:, order].argmax(axis=1)
    owner = np.full(B.shape[1], -1)
    for k in range(len(order)):
        owner[own_products(B, shop == k)[2]] = k
    return Shops(theta, columns, shares / shares.sum(), tree, owner)


def place(shops, B):
    """For every basket the share that belongs to each shop (rows add up to 1).

    B needs the same columns as the baskets the shops were found in. A basket with none of the
    products of theta gets the shares of the shops.
    """
    return _responsibilities(B[:, shops.columns], shops.theta, shops.shares)


def mixing(B, owner):
    """(baskets with at least two own products, how many of them hold products of two shops)."""
    owned = np.flatnonzero(owner >= 0)
    of_shop = np.zeros((len(owner), owner.max(initial=0) + 1), np.float32)
    of_shop[owned, owner[owned]] = 1
    counts = B @ of_shop  # baskets x shops: own products of each shop in the basket
    two = counts.sum(axis=1) >= 2
    return int(two.sum()), int(np.sum(two & ((counts > 0).sum(axis=1) >= 2)))
