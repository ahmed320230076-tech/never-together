"""The rules of my course notebook on all baskets: are they still rules inside one shop?

A rule "left -> right" has a lift above 1 when baskets with the left side hold the right side more
often than all baskets do. If both sides are sold in one shop only, that can be the shop alone.
So the lift is counted again inside the shop where the rule lives. There a basket counts by the
chance that it comes from that shop: if it counted only in its likeliest one, all baskets that
give no sign of their shop would go to the largest, and the lift would be wrong by some percent.
"""

from math import ceil

import numpy as np

from chance import basket_lists, the_baskets
from nevertogether.fpgrowth import frequent_sets
from nevertogether.fpgrowth import rules as rules_of
from nevertogether.shops import find_shops, place

NAME = "rules"
FILES = {
    "rules.csv": "support sets rules still gone".split(),
    "rules_named.csv": "support list rank left right together lift shop lift_in_shop".split(),
}
SUPPORTS = {"1%": 0.01, "0.5%": 0.005}
CONFIDENCE = 0.2
LISTED = 8


def jobs(quick):
    return [(support, 0) for support in SUPPORTS]


def least_count(support, baskets):
    """The smallest number of baskets that is this share of all, as the notebook counts it.

    At least 2: a set of one basket is no pattern, and in a small file there are far too many.
    """
    return max(2, ceil(round(support * baskets, 9)))


def in_main_shop(has_left, has_right, share):
    """(the shop with most baskets that hold the whole rule, the lift inside it).

    `share`: for every basket the chance of each shop, as `place` gives it.
    """
    both = has_left & has_right
    main = int(share[both].sum(axis=0).argmax())
    weight = share[:, main].astype(float)
    alone = weight[has_left].sum() * weight[has_right].sum()
    return main, float(weight[both].sum() * weight.sum() / alone)


def holding(B, products):
    """Yes/no for every basket: does it hold all of these products?"""
    return np.asarray(B[:, list(products)].sum(axis=1)).ravel() == len(products)


def run(support, seed, quick):
    B, names = the_baskets(quick)
    sets = frequent_sets(basket_lists(quick), least_count(SUPPORTS[support], B.shape[0]))
    found = [rule for rule in rules_of(sets, B.shape[0], CONFIDENCE) if rule[4] > 1]
    share = place(find_shops(B), B)
    columns = B.tocsc()  # a few columns are taken many times
    checked = []
    for left, right, count, _, lift in found:
        main, inside = in_main_shop(holding(columns, left), holding(columns, right), share)
        checked.append((left, right, count, lift, main, inside))
    still = [rule for rule in checked if rule[5] > 1]
    gone = [rule for rule in checked if rule[5] <= 1]
    named = []
    for title, group in (("gone", gone), ("still", still)):
        largest = sorted(group, key=lambda rule: (-rule[2], rule[0], rule[1]))[:LISTED]
        for rank, (left, right, count, lift, main, inside) in enumerate(largest, 1):
            sides = [" + ".join(names[j] for j in side) for side in (left, right)]
            named.append((support, title, rank, *sides, count, lift, main, inside))
    totals = (support, len(sets), len(checked), len(still), len(gone))
    return {"rules.csv": [totals], "rules_named.csv": named}
