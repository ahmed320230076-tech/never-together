"""Made-up supermarkets: are the shops found, the baskets placed and the planted pairs told apart?

Every setting changes one thing of the middle one. Only seeds from 1000 on: the rules of the
finder were made on seeds 0 to 99.
"""

import numpy as np
from scipy.optimize import linear_sum_assignment

import common
from nevertogether.market import market
from nevertogether.pairs import judge
from nevertogether.shops import find_shops, place

NAME = "planted"
FILES = {
    "planted.csv": (
        "setting",
        "seed",
        "finder",
        "true_shops",
        "shops",
        "largest",
        "right",
        "right_own",
        "planted_rivals",
        "rivals",
        "other_rivals",
        "other_rivals_true",
        "planted_friends",
        "friends",
        "other_friends",
        "other_friends_true",
    )
}
MIDDLE = {
    "baskets": 20000,
    "products": 600,
    "shops": (0.5, 0.3, 0.2),
    "own": 0.5,
    "tastes": 4,
    "strength": 1.0,
    "rivals": 10,
    "friends": 10,
}
SETTINGS = {
    "middle": {},
    "1 shop": {"shops": (1.0,)},
    "2 shops": {"shops": (0.6, 0.4)},
    "5 shops": {"shops": (0.2,) * 5},
    "small third shop": {"shops": (0.6, 0.3, 0.1)},
    "10% own": {"own": 0.1},
    "20% own": {"own": 0.2},
    "30% own": {"own": 0.3},
    "no tastes": {"strength": 0.0},
    "strong tastes": {"strength": 2.0},
    "5,000 baskets": {"baskets": 5000},
}
FINDERS = {"both": ("pair", "random"), "pairs only": ("pair",), "random only": ("random",)}
SEEDS = 50
QUICK = {"baskets": 3000, "products": 200}
QUICK_SETTINGS = ("middle", "1 shop")


def jobs(quick):
    settings = QUICK_SETTINGS if quick else SETTINGS
    return [(setting, seed) for setting in settings for seed in common.market_seeds(SEEDS, quick)]


def parameters(setting, quick):
    return MIDDLE | SETTINGS[setting] | (QUICK if quick else {})


def right_shares(B, found, truth):
    """(share of all baskets in the right shop, the same among those that could be placed).

    Each found shop stands for one true shop, as in market.right_share. The second number counts
    only baskets with a product that is sold in one shop only: the others give no sign of theirs.
    """
    table = np.zeros((found.max() + 1, truth.shop.max() + 1))
    np.add.at(table, (found, truth.shop), 1)
    rows, columns = linear_sum_assignment(table, maximize=True)
    stands_for = np.full(len(table), -1)
    stands_for[rows] = columns
    correct = stands_for[found] == truth.shop
    single = truth.sold.sum(axis=0) == 1
    telling = B @ single.astype(np.float32) > 0
    return correct.mean(), correct[telling].mean() if telling.any() else None


def called(table, planted, name):
    """(planted pairs that have this name, other pairs that have it)."""
    pairs = {tuple(sorted(pair)) for pair in planted}
    named = table["kind"] == name
    found = sum((int(i), int(j)) in pairs for i, j in zip(table["i"][named], table["j"][named]))
    return found, int(named.sum()) - found


def judged(B, share):
    return judge(B, np.arange(B.shape[1]), share)


def run(setting, seed, quick):
    values = parameters(setting, quick)
    data, truth = market(seed, **values)
    true_shops = len(values["shops"])
    largest = np.bincount(truth.shop).max() / len(truth.shop)
    table = judged(data.B, np.eye(true_shops, dtype=np.float32)[truth.shop])
    with_truth = (
        called(table, truth.rivals, "rivals")[1],
        called(table, truth.friends, "friends")[1],
    )
    rows = []
    for finder, kinds in FINDERS.items():
        shops = find_shops(data.B, kinds=kinds)
        share = place(shops, data.B)
        right, right_own = right_shares(data.B, share.argmax(axis=1), truth)
        pairs = (None,) * 8
        if finder == "both":
            table = judged(data.B, share)
            rivals, other_rivals = called(table, truth.rivals, "rivals")
            friends, other_friends = called(table, truth.friends, "friends")
            pairs = (len(truth.rivals), rivals, other_rivals, with_truth[0])
            pairs += (len(truth.friends), friends, other_friends, with_truth[1])
        row = (setting, seed, finder, true_shops, len(shops.shares), largest, right, right_own)
        rows.append(row + pairs)
    return {"planted.csv": rows}
