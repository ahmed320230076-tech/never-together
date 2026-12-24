"""Is the expected number right? Real baskets, and baskets shuffled so that nothing goes together.

A shuffled data set keeps the size of every basket and the sales of every product: two random
baskets exchange products that they do not share, again and again. So the number of baskets with
a pair is what chance gives, and the expected number should be its mean.

`plain` is the expected number without its correction: as if the products of one basket did not
compete for its places. A basket of one product holds no pair and counts in neither.
"""

from functools import lru_cache

import numpy as np
from scipy import sparse

from common import TOP, real
from nevertogether.baskets import popular, sales
from nevertogether.chance import expected, fit
from nevertogether.pairs import classify, together

NAME = "chance"
FILES = {
    "chance.csv": "data seed way pairs above friends strangers".split(),
    "chance_sizes.csv": "data seed least pairs together fair plain usual".split(),
    "chance_pairs.csv": "data seed pair together fair".split(),
}
SHUFFLES, QUICK_SHUFFLES = 20, 2
QUICK_BASKETS = 20000  # every experiment on real baskets takes the first ones in a quick run
TRADES = 12  # for each basket; with 5, pairs that go together still do a little
LEASTS = (1, 5, 20, 100, 500)  # classes of the fair expected number
NEAR = (5, 50, 500)  # single pairs are shown near these expected numbers
EACH = 10


def the_baskets(quick):
    """(matrix of the real baskets, names of its columns)."""
    data = real()
    return (data.B[:QUICK_BASKETS] if quick else data.B), data.products


@lru_cache(maxsize=2)
def basket_lists(quick):
    """The baskets as lists of column numbers, made once in a process."""
    B = the_baskets(quick)[0]
    return [B.indices[a:b].tolist() for a, b in zip(B.indptr[:-1], B.indptr[1:])]


def shuffled(B, seed, trades=TRADES):
    """Baskets with the same sizes and the same sales, otherwise by chance."""
    rng = np.random.default_rng(seed)
    held = [set(B.indices[a:b].tolist()) for a, b in zip(B.indptr[:-1], B.indptr[1:])]
    for a, b in rng.integers(0, len(held), (trades * len(held) // 2, 2)).tolist():
        one, other = held[a], held[b]
        alone, theirs = list(one - other), list(other - one)
        if not alone or not theirs:  # also when a == b
            continue
        pool = alone + theirs
        take = {pool[k] for k in rng.permutation(len(pool))[: len(alone)]}
        both = one & other
        held[a], held[b] = both | take, both | (set(pool) - take)
    sizes = np.array([len(basket) for basket in held])
    indices = np.fromiter((p for basket in held for p in basket), np.int32, sizes.sum())
    indptr = np.concatenate([[0], np.cumsum(sizes)])
    S = sparse.csr_matrix((np.ones(len(indices), np.float32), indices, indptr), shape=B.shape)
    S.sort_indices()
    return S


def chosen_pairs(fair):
    """The pairs nearest to each of the expected numbers in NEAR, none twice."""
    chosen = []
    for target in NEAR:
        order = np.argsort(np.abs(fair - target), kind="stable")
        chosen += [n for n in order[: len(chosen) + EACH].tolist() if n not in chosen][:EACH]
    return chosen


def tables(data, seed, B):
    top = popular(B, TOP)
    i, j = np.triu_indices(len(top), 1)
    count = together(B, top)[i, j].astype(np.int64)
    model = fit(B)
    fair = expected(model, top)[i, j]
    P = model.table(top)
    plain = ((P * np.where(model.sizes > 1, model.counts, 0)) @ P.T)[i, j]
    n = sales(B)[top]
    usual = n[i] * n[j] / B.shape[0]
    ways = []
    for way, E in (("usual", usual), ("fair", fair)):
        friend, stranger = classify(count, E)
        above = int(np.sum(count > E))
        ways.append((data, seed, way, len(count), above, int(friend.sum()), int(stranger.sum())))
    sizes = []
    for least, below in zip(LEASTS, (*LEASTS[1:], np.inf)):
        here = (fair >= least) & (fair < below)
        sums = (float(E[here].sum()) for E in (fair, plain, usual))
        sizes.append((data, seed, least, int(here.sum()), int(count[here].sum()), *sums))
    pairs = [
        (data, seed, number, int(count[n]), float(fair[n]))
        for number, n in enumerate(chosen_pairs(fair))
    ]
    return {"chance.csv": ways, "chance_sizes.csv": sizes, "chance_pairs.csv": pairs}


def jobs(quick):
    shuffles = QUICK_SHUFFLES if quick else SHUFFLES
    return [("real", 0), *(("shuffled", seed) for seed in range(1, shuffles + 1))]


def run(data, seed, quick):
    B = the_baskets(quick)[0]
    return tables(data, seed, shuffled(B, seed) if data == "shuffled" else B)
