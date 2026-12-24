"""What is left of friends and strangers when the shops are known?

The shops come from one half of the baskets and the pairs are counted in the other half, so that
a pair that helped to make a shop is not judged with that same shop. The aisles of products.csv
are read only here: the finder never sees them, so they can check the kinds.
"""

import numpy as np

import common
from chance import the_baskets
from common import TOP, aisles, halves, median
from nevertogether.baskets import popular, sales
from nevertogether.pairs import FRIEND, STRANGER, explained, judge
from nevertogether.shops import find_shops, place

NAME = "friends"
FILES = {
    "friends.csv": (
        "setting seed least kind pairs same_aisle near near_same_aisle "
        "ratio ratio_with_shops explained together expected with_shops over".split()
    ),
    "named_pairs.csv": (
        "list rank product_1 product_2 together expected with_shops kind same_aisle".split()
    ),
    "square.csv": "picture row column ratio ratio_with_shops kind".split(),
    "square_products.csv": "picture place shop share".split(),
}
# For each side of first sight: the kind of a pair that stays, and the kind the shops explain.
SIDES = {"friends": ("friends", "same shop"), "strangers": ("rivals", "different shops")}
# The rows of friends.csv that the friends table shows, in its order, with their names there.
TABLE = {
    "friends at first sight": "Friends at first sight",
    "friends: stay": "of these: still friends",
    "friends: same shop": "of these: mostly the same shop",
    "friends: partly shops": "of these: in between",
    "friends: only with shops": "Friends only seen with the shops known",
    "strangers at first sight": "Strangers at first sight",
    "strangers: stay": "of these: rivals",
    "strangers: different shops": "of these: mostly different shops",
    "strangers: partly shops": "of these: in between",
    "strangers: only with shops": "Rivals only seen with the shops known",
}
LEASTS = (0, 20)  # of the fair expected number
NEAR, WITHIN = 10, 0.1  # random pairs for each pair, with an expected number this close
LISTED = 12
SQUARE, OWN_IN_SQUARE = 60, 20
QUICK_DIRECTIONS = 2


def jobs(quick):
    directions = common.DIRECTIONS[: QUICK_DIRECTIONS if quick else None]
    return [*(("direction", direction) for direction in directions), ("all", 0)]


def near_pairs(E, rows, rng):
    """For each of the pairs `rows`, NEAR random other pairs with E within WITHIN of its own.

    Returns (the pair of `rows`, the random pair), both as places in E. A pair that has no other
    pair so close gets none.
    """
    order = np.argsort(E, kind="stable")
    ranked = E[order]
    place_of = np.empty(len(E), np.int64)
    place_of[order] = np.arange(len(E))
    low = np.searchsorted(ranked, E[rows] * (1 - WITHIN), "left")
    high = np.searchsorted(ranked, E[rows] * (1 + WITHIN), "right")
    some = high - low > 1
    rows, low, high = rows[some], low[some], high[some]
    drawn = rng.integers(low[:, None], high[:, None] - 1, (len(rows), NEAR))
    drawn += drawn >= place_of[rows][:, None]  # step over the pair itself
    return np.repeat(rows, NEAR), order[drawn.ravel()]


def groups(table):
    """{row of friends.csv: yes or no for every pair of the table}."""
    kind = table["kind"]
    found = {name: kind == name for name in ("friends", "rivals")}
    for side, (stays, mostly) in SIDES.items():
        seen = table["first_sight"] == side
        found[f"{side} at first sight"] = seen
        found[f"{side}: stay"] = seen & (kind == stays)
        found[f"{side}: {mostly}"] = seen & (kind == mostly)
        found[f"{side}: partly shops"] = seen & (kind == "partly shops")
        found[f"{side}: only with shops"] = ~seen & (kind == stays)
    return found


def kind_rows(setting, seed, table, same, rng):
    """friends.csv: how many pairs of each group, how many share an aisle, and typical values.

    Then the sums of together, expected and with_shops, which count in baskets, and `over`: the
    share of the pairs that are still over their limit with the shops known, luck or not.
    """
    count, E, with_shops = table["together"], table["expected"], table["with_shops"]
    part, rows = explained(count, E, with_shops), []
    for least in LEASTS:
        for name, chosen in groups(table).items():
            here = np.flatnonzero((E >= least) & chosen)
            _, near = near_pairs(E, here, rng)
            counts = (len(here), int(same[here].sum()), len(near), int(same[near].sum()))
            met = here[with_shops[here] > 0]
            ratios = (median(count[here] / E[here]), median(count[met] / with_shops[met]))
            sums = [int(count[here].sum()), float(E[here].sum()), float(with_shops[here].sum())]
            if name.startswith("friends"):
                over = count[here] > FRIEND * with_shops[here]
            else:  # strangers and rivals
                over = count[here] < STRANGER * with_shops[here]
            share = float(over.mean()) if len(here) else None
            typical = (*ratios, median(part[here]), *sums, share)
            rows.append((setting, seed, least, name, *counts, *typical))
    return rows


def named_rows(table, same, names):
    """named_pairs.csv: the largest pairs of seven lists."""
    kind, count = table["kind"], table["together"]
    E, with_shops = table["expected"], table["with_shops"]
    never = table["first_sight"] == "strangers"
    rivals = kind == "rivals"
    lists = (
        ("never", never, E),
        ("rivals", rivals, with_shops),
        ("rivals apart", rivals & ~same, with_shops),
        ("new rivals", rivals & ~never, with_shops),
        ("different shops", kind == "different shops", E),
        ("friends", kind == "friends", count),
        ("same shop", kind == "same shop", count),
    )
    rows = []
    for title, chosen, value in lists:
        here = np.flatnonzero(chosen)
        largest = here[np.argsort(-value[here], kind="stable")][:LISTED]
        for rank, n in enumerate(largest, 1):
            pair = (names[table["i"][n]], names[table["j"][n]], int(count[n]))
            numbers = (float(E[n]), float(with_shops[n]), str(kind[n]), int(same[n]))
            rows.append((title, rank, *pair, *numbers))
    return rows


def pictures(B, owner):
    """The products of the two pictures: the most sold, and by shop."""
    order = popular(B, B.shape[1])
    shops = range(owner.max(initial=-1) + 1)
    own = [j for shop in shops for j in order[owner[order] == shop][:OWN_IN_SQUARE]][:SQUARE]
    free = order[owner[order] < 0][: SQUARE - len(own)]
    return {"most sold": order[:SQUARE], "by shop": np.array([*own, *free], np.int64)}


def _ratio(together, expected):
    return f"{together / expected:.3f}" if expected > 0 else None


def square_rows(picture, products, table, judged):
    """square.csv: one half of the square. `judged`: the products of the table, in its order."""
    column = {j: n for n, j in enumerate(judged)}
    rows = []
    for row, first in enumerate(products):
        for other in range(row + 1, len(products)):
            a, b = sorted((column[first], column[products[other]]))
            n = a * len(judged) - a * (a + 1) // 2 + b - a - 1  # the place of (a, b) in the table
            count = table["together"][n]
            ratios = (_ratio(count, table["expected"][n]), _ratio(count, table["with_shops"][n]))
            rows.append((picture, row, other, *ratios, str(table["kind"][n])))
    return rows


def square_files(B, owner, share, top, table):
    """The two files of the pictures of SQUARE x SQUARE products."""
    chosen = pictures(B, owner)
    wanted = np.concatenate(list(chosen.values()))
    extra = np.setdiff1d(wanted, top)
    if len(extra):  # own products that are not among the most sold have to be judged, too
        top = np.concatenate([top, extra])
        table = judge(B, top, share)
    squares, products = [], []
    for picture, columns in chosen.items():
        squares += square_rows(picture, columns, table, top)
        part = (B[:, columns].T @ share) / np.maximum(sales(B)[columns], 1)[:, None]
        products += [
            (picture, at, int(shop), float(part[at, shop]))
            for at, shop in enumerate(part.argmax(axis=1))
        ]
    return squares, products


def run(setting, seed, quick):
    B, names = the_baskets(quick)
    learn, counted = halves(B, seed) if setting == "direction" else (B, B)
    found = find_shops(learn)
    top = popular(counted, TOP)
    share = place(found, counted)
    table = judge(counted, top, share)
    aisle = aisles(names)
    same = aisle[table["i"]] == aisle[table["j"]]
    files = {file: [] for file in FILES}
    files["friends.csv"] = kind_rows(setting, seed, table, same, np.random.default_rng(seed))
    if setting == "all":
        files["named_pairs.csv"] = named_rows(table, same, names)
        squares, products = square_files(B, found.owner, share, top, table)
        files["square.csv"], files["square_products.csv"] = squares, products
    return files
