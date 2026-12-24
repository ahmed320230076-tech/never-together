"""Which shops are found, and do they hold for new baskets?

The finder runs on all baskets, on halves of them and on small parts, and with other rules. What
it learned is tried on baskets it did not see: a basket should not hold own products of two shops.
Every cut that was tried, accepted or not, is tried on new baskets in the same way.
"""

import numpy as np
from scipy.optimize import linear_sum_assignment

from chance import the_baskets
from common import halves
from nevertogether.baskets import popular, sales
from nevertogether.shops import (
    FEWEST_OWN,
    MOST_PRODUCTS,
    SMALLEST_PART,
    Shops,
    best_cut,
    find_shops,
    mixing,
    mixture,
    own_products,
    place,
)

NAME = "shops"
MIXING = "new_baskets mixed mixed_by_chance".split()
FILES = {
    "shops.csv": "setting seed direction baskets shops own".split() + MIXING,
    "shop_sizes.csv": "setting seed direction shop share own".split(),
    "cuts.csv": (
        "setting seed direction path baskets start own_0 own_1 chosen judged accepted".split()
        + MIXING
    ),
    "agreement.csv": "setting seed own_first own_second both same_shop".split(),
    "own_products.csv": "shop rank product sales".split(),
}
RULES = {
    "halves": {},
    "pairs only": {"kinds": ("pair",)},
    "random only": {"kinds": ("random",)},
    "sensitive": {"fewest": 5, "share": 0.05},
}
PARTS = {"25%": 0.25, "10%": 0.10, "5%": 0.05}
WITH_CUTS = ("all", "halves")
SEEDS = 5
NAMED = 5  # own products of each shop that are named


def jobs(quick):
    seeds = range(1 if quick else SEEDS)
    return [("all", 0), *((setting, seed) for setting in (*RULES, *PARTS) for seed in seeds)]


def samples(B, setting, seed):
    """(direction, baskets to learn from, new baskets) for each run of the finder of a job."""
    if setting == "all":
        yield None, B, None
    elif setting in RULES:
        for direction in (2 * seed, 2 * seed + 1):
            yield direction, *halves(B, direction)
    else:
        many = round(PARTS[setting] * B.shape[0])
        order = np.random.default_rng([seed, many]).permutation(B.shape[0])
        rest = order[many:]
        yield None, B[np.sort(order[:many])], B[np.sort(rest[: len(rest) // 2])]


def mixed_new(new, owner):
    """(new baskets with two or more own products, those with two shops, so many by chance).

    By chance: every own product of a basket comes from a shop by the share of that shop among
    all own products in the new baskets.
    """
    if new is None:
        return None, None, None
    two, mixed = mixing(new, owner)
    owned = np.flatnonzero(owner >= 0)
    of_shop = np.zeros((len(owner), owner.max(initial=0) + 1))
    of_shop[owned, owner[owned]] = 1
    counts = new @ of_shop
    k = counts.sum(axis=1)
    q = counts.sum(axis=0) / max(counts.sum(), 1)
    one_shop = (q[None, :] ** k[k >= 2, None]).sum(axis=1)
    return two, mixed, float(np.sum(1 - one_shop))


def sides_of_new(X, side, new):
    """Put new baskets on the two sides of a cut."""
    _, theta, shares = mixture(X, np.stack([~side, side], axis=1).astype(np.float32), 1)
    cut = Shops(theta, np.arange(X.shape[1]), shares, [], None)
    return place(cut, new)[:, 1] > 0.5


def walk(X, new, path="", **rule):
    """The tree of find_shops, cut by cut: (Cut, baskets of the group, their sides, its new ones).

    The package does not keep the sides, so the cuts are made again here.
    """
    if X.shape[0] < SMALLEST_PART:
        return
    side, cut = best_cut(X, **rule)
    cut.path = path
    yield cut, X, side, new
    if cut.accepted:
        new_side = None if new is None else sides_of_new(X, side, new)
        for half in (0, 1):
            part = None if new is None else new[new_side == half]
            yield from walk(X[side == half], part, path + str(half), **rule)


def cut_rows(learn, new):
    """One row for every start of every group that was tried; without setting, seed, direction."""
    columns = np.sort(popular(learn, MOST_PRODUCTS))  # as find_shops does
    new = None if new is None else new[:, columns]
    for cut, group, side, part in walk(learn[:, columns], new):
        keys = [(min(own) >= FEWEST_OWN, sum(own)) for own in cut.candidates]
        for start, own in enumerate(cut.candidates):
            chosen = start == keys.index(max(keys))  # the first of the best, as best_cut takes it
            row = (cut.path, cut.baskets, start, *own, int(chosen))
            if not chosen:
                yield (*row, None, None, None, None, None)
                continue
            _, first, second = own_products(group, side)
            owner = np.where(first, 0, np.where(second, 1, -1))
            yield (*row, cut.judged, int(cut.accepted), *mixed_new(part, owner))


def agreement(first, second):
    """(own in the first, own in the second, own in both, of those in the same shop).

    `first` and `second`: the owner of every product. The shops of the two are matched one to
    one, so that as many products as possible keep their shop.
    """
    both = (first >= 0) & (second >= 0)
    table = np.zeros((first.max(initial=0) + 1, second.max(initial=0) + 1), np.int64)
    np.add.at(table, (first[both], second[both]), 1)
    same = table[linear_sum_assignment(table, maximize=True)].sum()
    return int(np.sum(first >= 0)), int(np.sum(second >= 0)), int(both.sum()), int(same)


def named(B, names, owner):
    """The most sold own products of every shop."""
    order = popular(B, B.shape[1])
    n = sales(B)
    return [
        (shop, rank, names[j], int(n[j]))
        for shop in range(owner.max(initial=-1) + 1)
        for rank, j in enumerate(order[owner[order] == shop][:NAMED], 1)
    ]


def run(setting, seed, quick):
    B, names = the_baskets(quick)
    files = {file: [] for file in FILES}
    owners = []
    for direction, learn, new in samples(B, setting, seed):
        found = find_shops(learn, **RULES.get(setting, {}))
        same = (setting, seed, direction)
        owner = found.owner
        owners.append(owner)
        own = int(np.sum(owner >= 0))
        row = (*same, learn.shape[0], len(found.shares), own, *mixed_new(new, owner))
        files["shops.csv"].append(row)
        files["shop_sizes.csv"] += [
            (*same, shop, float(share), int(np.sum(owner == shop)))
            for shop, share in enumerate(found.shares)
        ]
        if setting in WITH_CUTS:
            files["cuts.csv"] += [(*same, *row) for row in cut_rows(learn, new)]
        if setting == "all":
            files["own_products.csv"] = named(learn, names, owner)
    if len(owners) == 2:
        files["agreement.csv"] = [(setting, seed, *agreement(*owners))]
    return files
