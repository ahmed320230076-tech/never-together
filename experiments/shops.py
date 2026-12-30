"""Which shops are found, and do they hold for new baskets?

The finder runs on all baskets, on halves of them and on small parts, and with other rules. What
it learned is tried on baskets it did not see: a basket should not hold own products of two shops.
Every cut that was tried, accepted or not, is tried on new baskets in the same way. As a control,
baskets in which nothing goes together are cut by force: what does a worthless cut score?

Then: what kind of baskets does each shop have, and in which aisles are its own products? A
best-seller is hidden from the finder, to see in which shops it turns up again. And all organic
products are taken out: are the shops only people who buy organic food, and people who do not?
"""

import numpy as np
from scipy.optimize import linear_sum_assignment

from chance import shuffled, the_baskets
from common import aisles, halves, median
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
    "shop_facts.csv": "shop baskets median_products one_product own no_own".split(),
    "aisles.csv": "aisle judged shop own".split(),
    "hidden.csv": "product shops shop baskets held".split(),
    "organic.csv": (
        "shop own own_organic sold sold_organic hidden shops baskets same own_again".split()
    ),
}
RULES = {
    "halves": {},
    "pairs only": {"kinds": ("pair",)},
    "random only": {"kinds": ("random",)},
    "sensitive": {"fewest": 5, "share": 0.05},
}
PARTS = {"25%": 0.25, "10%": 0.10, "5%": 0.05}
WITH_CUTS = ("all", "halves", "shuffled")
SEEDS = 5
NAMED = 5  # own products of each shop that are named
HIDDEN, QUICK_HIDDEN = 40, 4  # best-sellers that are hidden, one at a time
RARE = 0.001  # a shop that has a hidden product in a smaller share of its baskets hardly sells it


def jobs(quick):
    seeds = range(1 if quick else SEEDS)
    ranks = range(QUICK_HIDDEN if quick else HIDDEN)
    return [
        ("all", 0),
        *((setting, seed) for setting in (*RULES, *PARTS, "shuffled") for seed in seeds),
        *(("hidden", rank) for rank in ranks),  # the seed is the place among the best-sellers
    ]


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


def forced_cut(B, seed):
    """cuts.csv: shuffle both halves, take the best first cut although it is refused."""
    direction = 2 * seed
    learn, new = (shuffled(part, seed) for part in halves(B, direction))
    rows = [row for row in cut_rows(learn, new) if row[0] == ""]  # the first cut only
    return [("shuffled", seed, direction, *row) for row in rows]


def shop_facts(B, shop, owner, shops):
    """shop_facts.csv: what kind of baskets each shop has. `shop`: the shop of every basket."""
    size = np.diff(B.indptr)
    without = B @ (owner >= 0).astype(np.float32) == 0  # no own product of any shop
    rows = []
    for k in range(shops):
        here = shop == k
        one = float(np.mean(size[here] == 1)) if here.any() else None
        counts = (int(np.sum(owner == k)), int(np.sum(here & without)))
        rows.append((k, int(here.sum()), median(size[here]), one, *counts))
    return rows


def aisle_rows(B, aisle, shop, owner, shops):
    """aisles.csv: for every aisle the products that could have been own, and the own ones."""
    judged = np.zeros(B.shape[1], bool)
    for k in range(shops):
        judged |= own_products(B, shop == k)[0]  # sells enough to be judged for some shop
    rows = []
    for number in sorted({a for a in aisle if a.isdigit()}, key=int):  # only numbers get out
        here = aisle == number
        rows += [
            (int(number), int(np.sum(here & judged)), k, int(np.sum(here & (owner == k))))
            for k in range(shops)
        ]
    return rows


def hidden(B, names, rank):
    """hidden.csv: find the shops without one best-seller, then see which of them sells it.

    The shops are found in one half of the baskets and the other half is placed in them, both
    without the product. A basket that holds nothing else cannot be placed and is not counted.
    """
    best = popular(B, HIDDEN)
    if rank >= len(best):
        return []
    product = best[rank]
    rest = np.setdiff1d(np.arange(B.shape[1]), [product])
    learn, new = halves(B, 0)
    found = find_shops(learn[:, rest])
    others = new[:, rest]
    shop = place(found, others).argmax(axis=1)
    placed = np.diff(others.indptr) > 0
    holds = new[:, [product]].toarray().ravel() > 0
    rows = []
    for k in range(len(found.shares)):  # the largest shop first
        here = placed & (shop == k)
        counts = (int(here.sum()), int(np.sum(here & holds)))
        rows.append((names[product], len(found.shares), k, *counts))
    return rows


def without_organic(B, names, shop, owner, shops):
    """organic.csv: the shops with every organic product taken out, found again.

    `shop`: the shop of every basket when nothing is hidden. The last three numbers of a row: the
    baskets of this shop that still hold something, how many of them are in the matching new
    shop, and what share of the sales of its hidden own products is there (the typical product).
    """
    organic = np.array(["organic" in name.lower() for name in names])
    rest = B[:, np.flatnonzero(~organic)]
    again = find_shops(rest)
    left = np.diff(rest.indptr) > 0
    new = place(again, rest).argmax(axis=1)
    both = np.zeros((shops, len(again.shares)), np.int64)
    np.add.at(both, (shop[left], new[left]), 1)
    match = dict(zip(*linear_sum_assignment(both, maximize=True)))
    rows = []
    for k in range(shops):
        own, sold = owner == k, sales(B[shop == k])
        there = left & (new == match.get(k, -1))  # -1: fewer shops than before
        n, back = (sales(B[part])[own & organic] for part in (left, there))
        rows.append(
            (k, int(own.sum()), int(np.sum(own & organic)), int(sold.sum()))
            + (int(sold[organic].sum()), int(organic.sum()), len(again.shares))
            + (int(np.sum(left & (shop == k))), int(np.sum(there & (shop == k))))
            + (median(back[n > 0] / n[n > 0]),)
        )
    return rows


def finder_runs(B, names, setting, seed, files):
    """Add to `files` what the finder finds in the baskets of one job."""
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
            shop = place(found, learn).argmax(axis=1)
            what = (shop, owner, len(found.shares))
            files["shop_facts.csv"] = shop_facts(learn, *what)
            files["aisles.csv"] = aisle_rows(learn, aisles(names), *what)
            files["organic.csv"] = without_organic(learn, names, *what)
    if len(owners) == 2:
        files["agreement.csv"] = [(setting, seed, *agreement(*owners))]


def run(setting, seed, quick):
    B, names = the_baskets(quick)
    files = {file: [] for file in FILES}
    if setting == "hidden":
        files["hidden.csv"] = hidden(B, names, seed)
    elif setting == "shuffled":
        files["cuts.csv"] = forced_cut(B, seed)
    else:
        finder_runs(B, names, setting, seed, files)
    return files
