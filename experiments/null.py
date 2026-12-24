"""What is invented where nothing is? Made-up supermarkets without any planted pair.

Without tastes every friend or rival is invented. Tastes are no fault of the method: they make
products avoid each other or come together, also when the shops are known to be the true ones.

In "three shops, no tastes" nothing but the shops is at work, so whatever stands out at first sight
is their doing or luck. How much of it does `explained` say is theirs? That is the most it can say
of the real baskets, too.
"""

import numpy as np

import common
import planted
from nevertogether.market import market
from nevertogether.pairs import explained
from nevertogether.shops import find_shops, place

NAME = "null"
FILES = {
    "null.csv": (
        "setting",
        "seed",
        "true_shops",
        "shops",
        "friends",
        "rivals",
        "friends_without",
        "strangers_without",
        "friends_true",
        "rivals_true",
        "explained_friends",
        "explained_strangers",
    )
}
THREE = planted.MIDDLE["shops"]
SETTINGS = {
    "one shop, no tastes": {"shops": (1.0,), "strength": 0.0},
    "one shop": {"shops": (1.0,)},
    "one shop, strong tastes": {"shops": (1.0,), "strength": 2.0},
    "three shops, no tastes": {"shops": THREE, "strength": 0.0},
}
SEEDS = 100
QUICK_SETTINGS = ("one shop", "three shops, no tastes")


def jobs(quick):
    settings = QUICK_SETTINGS if quick else SETTINGS
    return [(setting, seed) for setting in settings for seed in common.market_seeds(SEEDS, quick)]


def parameters(setting, quick):
    changes = SETTINGS[setting] | {"rivals": 0, "friends": 0}
    return planted.MIDDLE | changes | (planted.QUICK if quick else {})


def count(table, name):
    return int(np.sum(table["kind"] == name))


def run(setting, seed, quick):
    values = parameters(setting, quick)
    data, truth = market(seed, **values)
    true_shops = len(values["shops"])
    shops = find_shops(data.B)
    found = planted.judged(data.B, place(shops, data.B))
    first = {side: found["first_sight"] == side for side in ("friends", "strangers")}
    part = explained(found["together"], found["expected"], found["with_shops"])
    known = planted.judged(data.B, np.eye(true_shops, dtype=np.float32)[truth.shop])
    row = (
        setting,
        seed,
        true_shops,
        len(shops.shares),
        count(found, "friends"),
        count(found, "rivals"),
        *(int(chosen.sum()) for chosen in first.values()),
        count(known, "friends"),
        count(known, "rivals"),
        *(common.median(part[chosen]) for chosen in first.values()),
    )
    return {"null.csv": [row]}
