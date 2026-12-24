"""What several experiments need: the real baskets, their halves, and seeds."""

import csv
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from nevertogether.baskets import Problem, read

TOP = 1000  # pairs of the 1,000 most sold products are judged
DIRECTIONS = range(10)  # five ways to halve the baskets, each used in both directions
FIRST_SEED = 1000  # of the made-up markets; the rules were made on seeds 0 to 99


def files_in(folder):
    """(baskets, products) in a folder. The second name is the one of a renamed copy."""
    for name in ("order_products__train.csv", "order_products.csv"):
        if (folder / name).exists():
            return folder / name, folder / "products.csv"
    raise Problem("the folder --data holds no file order_products__train.csv")


def check_columns(folder):
    """Say it in one sentence at the start, not as a traceback from a worker later."""
    needed = (("order_id", "product_id"), ("product_id", "product_name", "aisle_id"))
    for path, wanted in zip(files_in(Path(folder)), needed):
        try:
            with open(path, encoding="utf-8-sig", newline="") as file:
                header = next((row for row in csv.reader(file) if row), [])
        except FileNotFoundError:
            raise Problem(f"the folder --data holds no file {path.name}") from None
        except (OSError, UnicodeDecodeError, csv.Error) as error:
            raise Problem(f"cannot read {path.name}: {type(error).__name__}") from None
        found = [name.strip() for name in header]
        missing = [name for name in wanted if name not in found]
        if missing:
            raise Problem(f"{path.name} has no column {', '.join(missing)}")


@lru_cache(maxsize=1)
def real_files():
    """(baskets, products) in the folder --data."""
    return files_in(Path(os.environ["BASKETS_DATA"]))


@lru_cache(maxsize=1)
def real():
    """The real baskets, read once in every worker."""
    baskets, products = real_files()
    return read(baskets, "order_id", "product_id", products)


def aisles(names):
    """The aisle of every column. The baskets know their products by name only."""
    known = {}
    with open(real_files()[1], encoding="utf-8-sig", newline="") as file:
        lines = csv.reader(file)
        header = [name.strip() for name in next(row for row in lines if row)]
        for row in lines:
            if not row:
                continue
            line = dict(zip(header, row))
            name = " ".join(line["product_name"].split())  # as the package shows it
            known[name] = known[f"{name} ({line['product_id']})"] = line["aisle_id"].strip()
    # A product that products.csv does not know has its own aisle, shared with no other.
    return np.array([known.get(name, f"unknown: {name}") for name in names])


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
