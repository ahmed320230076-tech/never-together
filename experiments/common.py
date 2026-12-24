"""What several experiments need: the real baskets, their halves, and seeds."""

import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from nevertogether.baskets import Problem, read

TOP = 1000  # pairs of the 1,000 most sold products are judged
DIRECTIONS = range(10)  # five ways to halve the baskets, each used in both directions
FIRST_SEED = 1000  # of the made-up markets; the rules were made on seeds 0 to 99


@lru_cache(maxsize=1)
def real_files():
    """(baskets, products) in the folder --data. The second name is the one of a renamed copy."""
    folder = Path(os.environ["BASKETS_DATA"])
    for name in ("order_products__train.csv", "order_products.csv"):
        if (folder / name).exists():
            return folder / name, folder / "products.csv"
    raise Problem("the folder --data holds no file order_products__train.csv")


@lru_cache(maxsize=1)
def real():
    """The real baskets, read once in every worker."""
    baskets, products = real_files()
    return read(baskets, "order_id", "product_id", products)


def halves(B, direction):
    """(baskets to learn from, new baskets). Directions 0 and 1 are one halving, both ways."""
    first = np.random.default_rng(direction // 2).random(B.shape[0]) < 0.5
    if direction % 2:
        first = ~first
    return B[first], B[~first]


def median(values):
    """None where there is nothing."""
    return float(np.median(values)) if len(values) else None


def market_seeds(count, quick):
    return range(FIRST_SEED, FIRST_SEED + (2 if quick else count))
