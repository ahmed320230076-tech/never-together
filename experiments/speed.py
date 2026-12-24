"""FP-Growth from scratch against counting pairs with a matrix, for smaller and smaller support.

The matrix way multiplies the basket matrix of the frequent products with itself. It is fast, but
it finds sets of one and two products only; FP-Growth finds sets of every size.
"""

import time

import numpy as np

from chance import basket_lists, the_baskets
from nevertogether.baskets import sales
from nevertogether.fpgrowth import frequent_sets
from rules import least_count

NAME = "speed"
FILES = {"speed.csv": "support repeat method seconds found".split()}
SUPPORTS, QUICK_SUPPORTS = (0.02, 0.01, 0.005, 0.002), (0.02, 0.01)
REPEATS = 3


def pairs_by_matrix(B, least):
    """How many sets of one and two products are in at least `least` baskets."""
    frequent = np.flatnonzero(sales(B) >= least)
    T = B[:, frequent]
    both = (T.T @ T).toarray()
    return len(frequent) + int(np.sum(np.triu(both, 1) >= least))


def jobs(quick):
    supports = QUICK_SUPPORTS if quick else SUPPORTS
    return [(support, repeat) for support in supports for repeat in range(1 if quick else REPEATS)]


def run(support, repeat, quick):
    B = the_baskets(quick)[0]
    lists = basket_lists(quick)  # made once, and not part of the time
    least = least_count(support, B.shape[0])
    rows = []
    for method, count in (
        ("FP-Growth", lambda: len(frequent_sets(lists, least))),
        ("matrix", lambda: pairs_by_matrix(B, least)),
    ):
        start = time.perf_counter()
        found = count()
        rows.append((support, repeat, method, time.perf_counter() - start, found))
    return {"speed.csv": rows}
