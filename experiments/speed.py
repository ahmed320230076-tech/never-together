"""FP-Growth from scratch against counting pairs with a matrix, for smaller and smaller support.

The matrix way multiplies the basket matrix of the frequent products with itself. It is fast, but
it finds sets of one and two products only; FP-Growth finds sets of every size.

Also: how long the whole command takes on all real baskets, from the files to the last line.
"""

import contextlib
import io
import time

import numpy as np

from chance import basket_lists, the_baskets
from common import real_files
from nevertogether import cli
from nevertogether.baskets import sales
from nevertogether.fpgrowth import frequent_sets
from rules import least_count

NAME = "speed"
FILES = {
    "speed.csv": "support repeat method seconds found".split(),
    "command.csv": "repeat seconds".split(),
}
SUPPORTS, QUICK_SUPPORTS = (0.02, 0.01, 0.005, 0.002), (0.02, 0.01)
REPEATS = 3


def pairs_by_matrix(B, least):
    """How many sets of one and two products are in at least `least` baskets."""
    frequent = np.flatnonzero(sales(B) >= least)
    T = B[:, frequent]
    both = (T.T @ T).toarray()
    return len(frequent) + int(np.sum(np.triu(both, 1) >= least))


def seconds_of_the_command():
    baskets, products = real_files()
    columns = ["--basket", "order_id", "--product", "product_id", "--names", str(products)]
    start = time.perf_counter()
    with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
        code = cli.main([str(baskets), *columns])
    if code:
        raise RuntimeError(f"the command ended with {code}")
    return time.perf_counter() - start


def jobs(quick):
    supports = QUICK_SUPPORTS if quick else SUPPORTS
    repeats = range(1 if quick else REPEATS)
    return [(what, repeat) for what in (*supports, "command") for repeat in repeats]


def run(support, repeat, quick):
    if support == "command":
        return {"speed.csv": [], "command.csv": [(repeat, seconds_of_the_command())]}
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
    return {"speed.csv": rows, "command.csv": []}
