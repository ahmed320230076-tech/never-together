"""The numbers of my course notebook, counted again with the package.

It mines the first 10,000 orders of the file for sets in at least 1%, 2% and 5% of them. The
numbers it states stand here; `mine` is what the package counts from the same orders.
"""

from common import real
from nevertogether.baskets import sales
from nevertogether.fpgrowth import frequent_sets, rules
from rules import holding, least_count

NAME = "notebook"
FILES = {"notebook.csv": "support what notebook mine".split()}
ORDERS = 10000
# support: (smallest count, frequent sets, rules with confidence 0.3, 0.5, 0.7)
TABLE = {0.01: (100, 124, 5, 0, 0), 0.02: (200, 42, 1, 0, 0), 0.05: (500, 8, 0, 0, 0)}
CONFIDENCES = (0.3, 0.5, 0.7)
SINGLES = {
    "Banana": 1403,
    "Bag of Organic Bananas": 1194,
    "Organic Strawberries": 815,
    "Organic Baby Spinach": 738,
}
BAG = "Bag of Organic Bananas"
PAIRS = {
    (BAG, "Organic Strawberries"): 250,
    ("Banana", "Organic Avocado"): 183,
    (BAG, "Organic Hass Avocado"): 183,
    (BAG, "Organic Baby Spinach"): 159,
}
# at 1%: sets of one, two and three products
SIZES = {1: 106, 2: 18, 3: 0}
STRONGEST = ("Organic Raspberries", BAG, 0.37)


def table_rows(lists):
    for support, stated in TABLE.items():
        least = least_count(support, len(lists))
        sets = frequent_sets(lists, least)
        yield support, "smallest count", stated[0], least
        yield support, "frequent sets", stated[1], len(sets)
        for confidence, number in zip(CONFIDENCES, stated[2:]):
            found = rules(sets, len(lists), confidence)
            yield support, f"rules with confidence {confidence}", number, len(found)


def text_rows(B, names, lists):
    """What the analysis of the notebook says in words, at 1%."""
    column = {name: j for j, name in enumerate(names)}
    n = sales(B)
    for name, stated in SINGLES.items():
        yield 0.01, f"baskets with {name}", stated, int(n[column[name]]) if name in column else 0

    def count(*products):
        if not all(name in column for name in products):
            return 0
        return int(holding(B, [column[name] for name in products]).sum())

    for pair, stated in PAIRS.items():
        yield 0.01, "baskets with " + " + ".join(pair), stated, count(*pair)
    # "almost never": the text says the tree above the bag holds Banana only once
    yield 0.01, f"baskets with Banana + {BAG}", 1, count("Banana", BAG)
    sets = frequent_sets(lists, least_count(0.01, len(lists)))
    for size, stated in SIZES.items():
        yield 0.01, f"frequent sets of size {size}", stated, sum(len(s) == size for s in sets)
    pairs = frequent_sets(lists, least_count(0.05, len(lists)))
    yield 0.05, "frequent sets of size 2", 0, sum(len(s) == 2 for s in pairs)
    left, right, stated = STRONGEST
    best = rules(sets, len(lists), 0.0)
    sure = round(best[0][3], 2) if best else 0.0
    yield 0.01, "largest confidence of a rule", stated, sure
    named = [(names[a[0]], names[b[0]]) for a, b, *_ in best[:1] if len(a) == len(b) == 1]
    yield 0.01, f"the strongest rule is {left} -> {right}", 1, int(named == [(left, right)])


def jobs(quick):
    return [("first orders", 0)]


def run(setting, seed, quick):
    data = real()
    B = data.B[:ORDERS]
    lists = [B.indices[a:b].tolist() for a, b in zip(B.indptr[:-1], B.indptr[1:])]
    rows = [*table_rows(lists), *text_rows(B, data.products, lists)]
    return {"notebook.csv": rows}
