"""Tables from the CSV files: results/summary.md and the blocks in the README.

python experiments/report.py [--results results] [--readme README.md] [--check]

A block in the README is a pair of marks, <!-- results:NAME --> and <!-- /results -->, each on its
own line. Everything between them is written again. The project's README is only filled from the
project's own results: for another folder name a file with --readme, or only its summary is written.
--check writes nothing and ends with 1 when the README or the summary is not what the CSV files
give. A table whose file is missing is left out (in the README: left as it is), the rest is made,
and the command ends with 1.

Every table function takes `full`: the summary has more rows and the smallest and largest value of
the runs, the README only the medians.
"""

import argparse
import csv
import importlib
import re
import sys
from functools import partial
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT / "src"))  # the experiment modules import the package

MARK = re.compile(r"(<!-- results:(\S+?) -->\n)(.*?)(<!-- /results -->)", re.DOTALL)
# The files that are not named like the experiment that writes them.
OWNER = dict.fromkeys(("chance_sizes", "chance_pairs"), "chance")
OWNER |= dict.fromkeys(("shop_sizes", "cuts", "agreement", "own_products"), "shops")
OWNER |= dict.fromkeys(("shop_facts", "aisles", "hidden", "organic"), "shops")
OWNER |= dict.fromkeys(("named_pairs", "square", "square_products"), "friends")
OWNER |= {"rules_named": "rules", "command": "speed"}
WHY = {"rivals": "rivals", "different shops": "different shops"}
WHY |= {"partly shops": "partly different shops", "friends": "friends with the shops known"}
# Column of the opponents table: the methods of opponents.csv that count for it.
METHODS = {
    "never-together": ("never-together",),
    "Mixture, number by BIC": ("mixture, number by BIC",),
    "Mixture": ("mixture",),
    "k-means": ("k-means", "k-means, rare products count more"),
    "Topic model": ("topic model", "topic model, one topic for a basket"),
    "Co-clustering": ("co-clustering", "co-clustering, rare products count more"),
}
# These two have to find the number of shops, the others are told.
TOLD_NOTHING = ("never-together", "Mixture, number by BIC")
# A method has found something when it is this far above "all in one shop", and one method is
# clearly ahead of another when it is this far above it.
CLEAR = 0.02
HIDDEN_SHOWN = 8  # best-sellers in the table of hidden products


class ReportError(Exception):
    """The message is meant for the user."""


# Reading.


def value(text):
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text or None


def read(folder, name):
    """The rows of name.csv, as dicts. The columns must be the ones the experiment writes."""
    experiment, file = OWNER.get(name, name), f"{name}.csv"
    made_up = experiment in ("planted", "opponents", "null")
    command = f"python experiments/run.py --only {experiment}" + ("" if made_up else " --data DIR")
    if not (folder / file).exists():
        raise ReportError(f"{file} is missing in {folder.name}. Make it with: {command}")
    columns = list(importlib.import_module(experiment).FILES[file])
    with open(folder / file, newline="", encoding="utf-8") as stream:
        rows = list(csv.reader(stream))
    if not rows or rows[0] != columns:
        expected = ",".join(columns)
        raise ReportError(f"{file}: the columns must be {expected}. Make it again with: {command}")
    if len(rows) == 1:
        raise ReportError(f"{file} has no rows. Make it again with: {command}")
    # A path of a cut, such as '01', is not a number.
    return [
        {
            key: text if key == "path" else value(text)
            for key, text in zip(columns, row, strict=True)
        }
        for row in rows[1:]
    ]


def where(rows, **wanted):
    return [row for row in rows if all(row[key] == value for key, value in wanted.items())]


def grouped(rows, key):
    """{value of `key`: the rows that have it}, in the order in which they come."""
    groups = {}
    for row in rows:
        groups.setdefault(row[key], []).append(row)
    return groups


def by_setting(rows, experiment="planted"):
    """The rows of each setting, in the order of the experiment, never in that of the names."""
    groups = grouped(rows, "setting")
    order = importlib.import_module(experiment).SETTINGS
    return {key: groups[key] for key in order if key in groups}


def shop_letters(folder):
    """{shop number: its letter}: A is the largest shop found on all baskets."""
    rows = where(read(folder, "shop_sizes"), setting="all")
    rows = sorted(rows, key=lambda row: -row["share"])
    return {row["shop"]: chr(ord("A") + place) for place, row in enumerate(rows)}


# Writing.


def number(x):
    """A count, or the median of counts: thousands with commas, a half below 10 stays."""
    return f"{x:,.0f}" if x >= 10 or x == int(x) else f"{x:.1f}"


def expected(x):
    return f"{x:,.0f}" if x >= 10 else f"{x:.1f}"


def percent(x):
    return f"{100 * x:.1f}%"


def whole_percent(x):
    return f"{round(100 * x):,}%"  # round gives an int, so there is no "-0%"


def about(x):
    """Two digits that count, for 'about': 791 -> 790."""
    return f"{float(f'{x:.2g}'):,.0f}"


def constant(module, name):
    """A setting of an experiment, so that no note has a number of its own."""
    return getattr(importlib.import_module(module), name)


def two_digits(x):
    """4.2, 0.066, 13: two digits that count."""
    places = max(1 - int(f"{x:.1e}".split("e")[1]), 0) if x else 0
    return f"{x:,.{places}f}"


def middle(values, write=number, full=False):
    """'median', with full=True 'median (smallest to largest)'. None values do not count."""
    values = [v for v in values if v is not None]
    if not values:
        return "-"
    text = write(float(np.median(values)))
    low, high = write(float(min(values))), write(float(max(values)))
    return f"{text} ({low} to {high})" if full and low != high else text


def column(rows, key):
    return [row[key] for row in rows]


def shares(rows, part, whole):
    """part / whole of every row that has something to divide by."""
    return [row[part] / row[whole] for row in rows if row[whole]]


def runs(count, one, many=None):
    return f"{count:,} {one if count == 1 else many or one + 's'}"


def table(header, rows, left=(0,)):
    """A Markdown table. `header`: names with '|' between; the columns in `left` hold words."""
    header = header.split("|")
    align = ["---" if i in left else "--:" for i in range(len(header))]
    lines = [header, align, *rows]
    return "".join("| " + " | ".join(map(str, line)) + " |\n" for line in lines)


def under(*sentences):
    """The short text below a table."""
    return "\n" + " ".join(s for s in sentences if s) + "\n"


def name_of(row):
    return f"{row['product_1']} + {row['product_2']}".replace("|", "/")


PAIR_CELLS = {
    "Products": name_of,
    "Together": lambda r: number(r["together"]),
    "Expected by chance": lambda r: expected(r["expected"]),
    "Expected with the shops known": lambda r: expected(r["with_shops"]),
    "Why": lambda r: WHY[r["kind"]],
    "One aisle": lambda r: "yes" if r["same_aisle"] else "no",
}


def pair_table(rows, header, left=(0,)):
    """Pairs by name; `header` picks the columns out of PAIR_CELLS."""
    cells = [PAIR_CELLS[name] for name in header.split("|")]
    return table(header, [[cell(row) for cell in cells] for row in rows], left)


# The blocks of the README.


def never_block(folder, full=False):
    rows = where(read(folder, "named_pairs"), list="never")[: None if full else 10]
    header = "Products|Together|Expected by chance|Expected with the shops known|Why"
    return pair_table(rows, header, left=(0, 4)) + under(
        "From all baskets: the pairs that are far rarer than chance says, those with the largest "
        "expected number first."
    )


def chance_block(folder, full=False):
    rows = read(folder, "chance")
    shuffled, real = where(rows, data="shuffled"), where(rows, data="real")
    if not shuffled or not real:
        raise ReportError("chance.csv needs rows for real and for shuffled baskets")
    lines = []
    for way, label in (("usual", "Usual lift"), ("fair", "This program")):
        cells = [label]
        for here in (where(shuffled, way=way), where(real, way=way)):
            cells.append(middle(shares(here, "above", "pairs"), percent, full))
            cells += [middle(column(here, key), full=full) for key in ("friends", "strangers")]
        lines.append(cells)
    header = "Expected number|Shuffled: pairs above it|Shuffled: friends|Shuffled: strangers"
    header += "|Real: pairs above it|Real: friends|Real: strangers"
    classes = grouped(where(read(folder, "chance_sizes"), data="shuffled"), "least").values()
    sums = [(sum(column(here, "together")), sum(column(here, "fair"))) for here in classes]
    close = [together / fair for together, fair in sums if fair > 0]
    sizes = runs(len(close), "size class", "size classes")
    count = runs(len(set(column(shuffled, "seed"))), "shuffled data set")
    return table(header, lines) + under(
        f"{number(real[0]['pairs'])} pairs of the {constant('common', 'TOP'):,} most sold "
        "products. Shuffled baskets keep the size of every "
        "basket and the sales of every product; nothing goes together in them, so every friend "
        f"there is false. Median of {count}.",
        f"In the shuffled baskets the pairs are together {min(close):.3f} to {max(close):.3f} "
        f"times as often as this program expects ({sizes} of the expected number).",
        "These are all orders. The table of friends and strangers counts one half of them, and "
        "with fewer orders fewer pairs can be told from luck, so it has fewer of both.",
    )


def found_shops(rows):
    """'3 shops in 8 runs, 2 shops in 2 runs'."""
    counts = grouped(rows, "shops")
    found = sorted(counts, reverse=True)
    return ", ".join(f"{runs(k, 'shop')} in {runs(len(counts[k]), 'run')}" for k in found)


def per_thousand(rows, key, full=False):
    values = [1000 * share for share in shares(rows, key, "new_baskets")]
    return middle(values, number if full else lambda x: f"{x:,.0f}", full)


def shops_block(folder, full=False):
    letters = shop_letters(folder)
    named = read(folder, "own_products")
    lines = []
    sizes = where(read(folder, "shop_sizes"), setting="all")
    for row in sorted(sizes, key=lambda r: letters[r["shop"]]):
        most = where(named, shop=row["shop"])[: None if full else 3]
        example = "; ".join(str(r["product"]).replace("|", "/") for r in most) or "-"
        shop = f"Shop {letters[row['shop']]}"
        lines.append([shop, percent(row["share"]), number(row["own"]), example])
    halves = where(read(folder, "shops"), setting="halves")
    agreement = where(read(folder, "agreement"), setting="halves")
    if not halves or not agreement:
        raise ReportError("shops.csv and agreement.csv need the rows of the halves")
    with_new = [r for r in halves if r["new_baskets"]]
    left_out = len(halves) - len(with_new)
    mixing = ""
    if with_new:
        found = per_thousand(with_new, "mixed", full)
        chance = per_thousand(with_new, "mixed_by_chance", full)
        mixing = (
            f"Of 1,000 new baskets with two or more own products, {found} mix two shops; by "
            f"chance it would be {chance}."
        )
    half = [row[key] for row in agreement for key in ("own_first", "own_second")]
    every = all(row["both"] == row["same_shop"] for row in agreement)
    kept = middle(column(agreement, "same_shop"), full=full)
    same = "all of these" if every else f"{kept} of these"
    header = "Shop|Share of the baskets|Own products|For example"
    return table(header, lines, left=(0, 3)) + under(
        "A shop is a group of baskets that the program finds; it may be a region or a warehouse "
        "as well. An own product has 99% of its sales in one shop. Found on all baskets.",
        f"Found again from one half of the baskets ({runs(len(halves), 'run')}): "
        f"{found_shops(halves)}.",
        mixing,
        f"{runs(left_out, 'run')} without such a basket left out." if left_out else "",
        f"Each half names about {middle(half, about, full)} own products; about "
        f"{middle(column(agreement, 'both'), about, full)} are named by both halves, and {same} "
        f"in the same shop (median of {runs(len(agreement), 'halving')}).",
        in_both_aisles(folder, letters),
    )


def in_both_aisles(folder, letters):
    """In how many aisles the two largest shops both have own products."""
    rows = read(folder, "aisles")
    judged = [here for here in grouped(rows, "aisle").values() if here[0]["judged"]]
    two = sorted(letters, key=letters.get)[:2]
    if len(two) < 2 or not judged:
        return ""
    both = sum(all(sum(r["own"] for r in where(here, shop=k)) for k in two) for here in judged)
    return f"Own products of both Shop A and Shop B stand in {both} of {len(judged)} aisles."


def kinds_table(folder, full=True):
    """shop_facts.csv: what kind of baskets each shop has."""
    letters = shop_letters(folder)
    lines = []
    for row in sorted(read(folder, "shop_facts"), key=lambda r: letters[r["shop"]]):
        one = "-" if row["one_product"] is None else percent(row["one_product"])
        size = "-" if row["median_products"] is None else number(row["median_products"])
        cells = [f"Shop {letters[row['shop']]}", number(row["baskets"]), size, one]
        lines.append([*cells, number(row["own"]), number(row["no_own"])])
    header = "Shop|Baskets|Products in a basket (median)|With one product|Own products"
    return table(header + "|Baskets without any own product", lines) + under(
        "All baskets, each in its likeliest shop. A basket without any own product holds none "
        "of any shop."
    )


def hidden_block(folder, full=False):
    """hidden.csv: in which shops a best-seller turns up that the finder has not seen."""
    letters = shop_letters(folder)
    products = grouped(read(folder, "hidden"), "product")  # in the order of their sales
    lines, rare, other = [], 0, 0
    for place, (product, here) in enumerate(products.items()):
        held = {r["shop"]: r["held"] / r["baskets"] for r in here if r["baskets"]}
        same = here[0]["shops"] == len(letters)  # else the letters mean nothing
        rare += here[0]["shops"] > 1 and min(held.values(), default=1) < constant("shops", "RARE")
        other += not same
        if full or place < HIDDEN_SHOWN:
            cells = [  # the shops of a run come largest first, as A, B, C do
                f"{100 * held[k]:.2f}%" if same and k in held else "-" for k in range(len(letters))
            ]
            lines.append([str(product).replace("|", "/"), here[0]["shops"], *cells])
    header = "|".join(["Hidden product", "Shops found"])
    header += "".join(f"|Shop {letter}" for letter in sorted(letters.values()))
    note = (
        "Each product was taken out of the baskets, the shops were found from one half of them "
        "and the other half was placed without it. The cells: in how many of the baskets of each "
        "shop it is then. Shops are lettered by size; a basket that holds nothing else cannot be "
        f"placed and is left out. Of the {len(products)} best-selling products, {rare} are in "
        f"under {100 * constant('shops', 'RARE'):g}% of the baskets of one shop."
    )
    differs = f"For {other} of them another number of shops was found (-)." if other else ""
    return table(header, lines) + under(note, differs)


def organic_table(folder, full=True):
    """organic.csv: the shops found again without any organic product."""
    letters = shop_letters(folder)
    rows = sorted(read(folder, "organic"), key=lambda r: letters[r["shop"]])
    lines = []
    for r in rows:
        cells = [f"Shop {letters[r['shop']]}", number(r["own"]), number(r["own_organic"])]
        cells.append(middle(shares([r], "sold_organic", "sold"), percent))
        cells += [number(r["baskets"]), middle(shares([r], "same", "baskets"), percent)]
        lines.append([*cells, middle([r["own_again"]], percent)])
    hidden, sold = (sum(column(rows, key)) for key in ("sold_organic", "sold"))
    header = "Shop|Own products|Of these organic|Organic share of what it sells|Baskets left"
    header += "|In the same shop again|Its hidden own products in the same shop again"
    return table(header, lines) + under(
        'Every product with "organic" in its name was taken out of the baskets: '
        f"{number(rows[0]['hidden'])} products, {percent(hidden / sold)} of everything sold. Then "
        f"the program found {runs(rows[0]['shops'], 'shop')}. Baskets left: those that still hold "
        "something. The last column: what share of its sales a typical hidden own product has in "
        "the new shop that matches."
    )


def cuts_block(folder, full=False):
    rows = where(read(folder, "cuts"), setting="halves", chosen=1)
    if not rows:
        raise ReportError("cuts.csv needs the rows of the halves")
    names = ("first cut", "second cut", "third cut", "later cut")
    groups = {}
    for row in sorted(rows, key=lambda r: (not r["accepted"], len(r["path"]))):
        label = names[min(len(row["path"]), 3)] if row["accepted"] else "refused cuts"
        groups.setdefault(label, []).append(row)
    forced = where(read(folder, "cuts"), setting="shuffled", chosen=1, path="")
    if not forced:
        raise ReportError("cuts.csv needs the rows of the shuffled baskets")
    groups["shuffled baskets, cut by force"] = forced
    lines, left_out = [], 0
    for label, here in groups.items():
        own = [(r["own_0"] + r["own_1"]) / r["judged"] for r in here if r["judged"]]
        mixing = [r for r in here if r["mixed_by_chance"]]
        left_out += len(here) - len(mixing)
        against = middle(shares(mixing, "mixed", "mixed_by_chance"), percent, full=True)
        lines.append([label, len(here), middle(own, percent, full=True), against])
    header = "Cut|Runs|Own products of the judged ones"
    header += "|New baskets that mix both sides, as share of chance"
    note = f"Left out of the last column: {runs(left_out, 'cut')} where nothing can be mixed, as "
    note += "for a cut with own products on one side only."
    return table(header, lines) + under(
        "Shops found on one half of the baskets, the new baskets from the other half. Median "
        "(smallest to largest).",
        "The last column: of the new baskets with two or more own products, how many hold "
        "products of both sides, as a share of how many would by chance. 0% means that no new "
        "basket crosses the cut, 100% that the cut means nothing to them.",
        "The last row is a control: both halves shuffled, so that nothing goes together, and the "
        "best first cut taken although it is refused.",
        note if left_out else "",
    )


TYPICAL = (("ratio", two_digits), ("ratio_with_shops", two_digits), ("explained", whole_percent))


def friends_parts(folder):
    """{row of friends.csv that the table shows: its lines of the directions}."""
    rows = where(read(folder, "friends"), setting="direction")
    if not rows:
        raise ReportError("friends.csv needs the rows of the directions")
    return {kind: where(rows, kind=kind) for kind in importlib.import_module("friends").TABLE}


def missing_explained(rows):
    """Of the baskets that these pairs miss, the share that the shops explain, run by run."""
    return [
        (r["with_shops"] - r["expected"]) / (r["together"] - r["expected"])
        for r in rows
        if r["pairs"] and r["together"] != r["expected"]
    ]


def friends_block(folder, full=False):
    lines, directions, names = [], set(), importlib.import_module("friends").TABLE
    for kind, rows in friends_parts(folder).items():
        every, often = where(rows, least=0), where(rows, least=20)
        directions |= set(column(rows, "seed"))
        counted = (every, often) if full else (every,)
        cells = [names[kind], *(middle(column(here, "pairs"), full=full) for here in counted)]
        cells += [middle(column(every, key), write, full) for key, write in TYPICAL]
        cells.append(middle(shares(every, "same_aisle", "pairs"), percent, full))
        cells.append(middle(shares(every, "near_same_aisle", "near"), percent, full))
        lines.append(cells)
    strangers = where(friends_parts(folder)["strangers at first sight"], least=0)
    gap = middle(missing_explained(strangers), whole_percent, full)
    counted = (
        ""
        if gap == "-"
        else f"Counted in missing baskets the shops explain {gap} of what the strangers miss."
    )
    header = "Kind of pair|Pairs|" + "Expected 20 or more|" * full + "Times expected|With the shops"
    return table(header + "|Explained|One aisle|One aisle, similar pairs", lines) + under(
        f"Shops from one half of the baskets, pairs counted in the other half: median of "
        f"{runs(len(directions), 'run')}, so the parts need not add up.",
        "Times expected: together divided by the expected number, typical (median) pair; With the "
        "shops: the same with the shops known. Explained: how much of the difference from chance "
        "is gone when the shops are known, typical pair; below 0 the shops make the pair even "
        "more remarkable. In between: the shops explain less than half, and what is left is no "
        "longer over twice (under a fifth of) the expected number, or could be luck. Similar "
        "pairs are random pairs with nearly the same expected number. The program never reads the "
        "aisles.",
        f"Pairs of the {constant('common', 'TOP'):,} most sold products.",
        counted,
    )


def rivals_block(folder, full=False):
    rows = read(folder, "named_pairs")
    first = where(rows, list="rivals")[: None if full else 8]
    shown = {name_of(r) for r in first}
    apart = [r for r in where(rows, list="rivals apart") if name_of(r) not in shown]
    apart = apart[: None if full else 4]
    note = f"The last {runs(len(apart), 'row')}: the largest rivals from different aisles that "
    note += "are not listed above."
    header = "Products|Together|Expected with the shops known|One aisle"
    return pair_table(first + apart, header) + under(
        "Rivals: under a fifth of the expected number inside a shop. From all baskets, the "
        "largest expected number first.",
        note if apart else "",
    )


def rules_block(folder, full=False):
    rows = read(folder, "rules")
    lines = [[r["support"], *(number(r[k]) for k in ("rules", "still", "gone"))] for r in rows]
    header = "Support|Rules|Still a rule inside their shop|Only the same shop"
    return table(header, lines) + under(
        f"The rules of my notebook (confidence {constant('rules', 'CONFIDENCE'):g}, usual lift "
        "above 1) on all baskets, then the usual lift again inside the shop with most of the "
        "baskets that hold the rule."
    )


def of_runs(rows_by_label, test):
    """{label: how many runs pass the test}: '87 of 100', or a share if the totals differ."""
    same = len({len(rows) for rows in rows_by_label.values()}) == 1
    found = {}
    for label, rows in rows_by_label.items():
        count = sum(map(test, rows))
        found[label] = f"{count:,} of {len(rows):,}" if same else percent(count / len(rows))
    return found


def planted_groups(folder, finder):
    return by_setting(where(read(folder, "planted"), finder=finder))


def planted_block(folder, full=False):
    groups = planted_groups(folder, "both")
    right = of_runs(groups, lambda r: r["shops"] == r["true_shops"])
    over = of_runs(groups, lambda r: r["shops"] > r["true_shops"])
    lines = []
    for setting, here in groups.items():
        line = [setting, right[setting], over[setting]]
        for key in ("right", "right_own")[: 2 if full else 1]:
            line.append(middle(column(here, key), percent, full))
        for kind in ("rivals", "friends"):
            planted = middle(column(here, f"planted_{kind}"))
            line.append(f"{middle(column(here, kind), full=full)} of {planted}")
        for end in ("", "_true"):
            keys = (f"other_rivals{end}", f"other_friends{end}")
            line.append(", ".join(middle(column(here, key), full=full) for key in keys))
        lines.append(line)
    header = "Setting|Right number of shops|Too many|Baskets in the right shop"
    header += "|Of baskets with a product of one shop only" if full else ""
    header += "|Planted rivals found|Planted friends found|Other pairs called so (rivals, friends)"
    header += "|The same with the true shops"
    counts = " or ".join(map(str, sorted({len(here) for here in groups.values()})))
    note = "The column for products of one shop only counts other baskets than the largest shop "
    note += "holds and is not to be compared with it."
    return table(header, lines) + under(
        "Made-up supermarkets with known shops; middle: three shops, half of the products own, "
        "20,000 baskets. Each other setting changes one thing. 10% own: only a tenth of the "
        "products are sold in one shop only. Tastes: kinds of customers who buy some products more "
        "often than others do.",
        "The last column: the same counts when the program is told the true shops.",
        f"Markets for each setting: {counts}. Shares and pairs: medians.",
        note if full else "",
    )


def opponent_medians(folder):
    """{setting: ({column: (median share, the values)}, median share of the largest shop)}."""
    found = {}
    for setting, here in by_setting(read(folder, "opponents")).items():
        columns = {}
        for name, methods in METHODS.items():
            variants = [column(where(here, method=m), "right") for m in methods]
            variants = [v for v in variants if v]
            if not variants:
                raise ReportError(f"opponents.csv has no rows of {name} for {setting}")
            best = max(variants, key=np.median)  # the better variant: a favour to them
            columns[name] = (float(np.median(best)), best)
        one = column(where(here, method="never-together"), "largest")
        found[setting] = columns, float(np.median(one))
    return found


def as_good_as_the_best(median, best, one):
    """Within CLEAR of the best, as the values are shown; and the best finds shops."""
    near = round(best, 3) - round(median, 3) <= CLEAR + 1e-9
    return best - one >= CLEAR - 1e-9 and near


def opponents_block(folder, full=False):
    lines, none = [], []
    rows = read(folder, "opponents")
    for setting, (columns, one) in opponent_medians(folder).items():
        best = max(m for m, _ in columns.values())
        cells, bold = [], 0
        for name, (median, values) in columns.items():
            good = as_good_as_the_best(median, best, one)
            bold += good
            text = middle(values, percent, full)
            cells.append(f"**{text}**" if good else text)
            if name in TOLD_NOTHING:
                here = where(rows, setting=setting, method=METHODS[name][0])
                cells.append(f"{sum(column(here, 'right_number'))} of {len(here)}")
        if not bold:
            none.append(setting)
        lines.append([setting, *cells, percent(one)])
    ours = grouped(where(rows, method="never-together"), "setting").values()
    seeds = " or ".join(map(str, sorted({len(v) for v in ours})))
    header = "Setting"
    for name in METHODS:
        header += f"|{name}"
        header += " (told nothing)|Right number of shops" if name in TOLD_NOTHING else ""
    starts, most = constant("opponents", "STARTS"), constant("opponents", "MOST_GROUPS")
    return table(header + "|All in one shop", lines) + under(
        f"Median share of baskets in the right shop, in made-up markets of "
        f"{constant('opponents', 'BASKETS'):,} baskets. Markets for each setting: {seeds}. "
        "Only the first two methods have to find the number of shops, the others are told.",
        f"Mixture: all groups fitted at once, the likeliest of {starts} random starts. Number by "
        f"BIC: the same for 1 to {most} groups, and the usual criterion chooses (Schwarz 1978).",
        "Each of the last three was tried in two variants; shown is the better one in this "
        "setting, which is a favour to them.",
        f"Bold: every method within {100 * CLEAR:g} points of the best of its row, if the best is "
        f"at least {100 * CLEAR:g} points above all in one shop.",
        f"In {', '.join(none)} no method finds the shops." if none else "",
    )


def null_block(folder, full=False):
    lines, fewer = [], []
    for setting, here in by_setting(read(folder, "null"), "null").items():
        invented = [max(r["shops"] - r["true_shops"], 0) for r in here]
        cells = [setting]
        for counts in (invented, column(here, "friends"), column(here, "rivals")):
            some = sum(c > 0 for c in counts)
            cells.append(f"{some} of {len(here)} (at most {number(max(counts))})")
        shops = [r for r in here if r["true_shops"] > 1]  # with one shop nothing can be explained
        for side in ("friends", "strangers"):
            cells.append(middle(column(shops, f"explained_{side}"), whole_percent, full))
        lines.append(cells)
        short = sum(r["shops"] < r["true_shops"] for r in here)
        if short:
            fewer.append(f"{setting}: {short} of {len(here)}")
    note = f"Markets with fewer shops found than there are: {'; '.join(fewer)}."
    header = "Market|Shops invented|Friends|Rivals"
    header += "|Friends at first sight: explained|Strangers at first sight: explained"
    return table(header, lines) + under(
        "Made-up supermarkets without any planted pair: in how many markets there were any, and "
        "the largest number in one market.",
        "Without tastes every friend or rival is invented; tastes make real ones.",
        "Explained: how much of the difference from chance the found shops explain, typical pair, "
        "median of the markets.",
        note if fewer else "",
    )


# Only in the summary.


def finders_table(folder, full=True):
    finders = importlib.import_module("planted").FINDERS
    by_finder = [planted_groups(folder, finder) for finder in finders]
    lines = []
    for setting in by_finder[0]:
        cells = [setting]
        for here in (groups.get(setting, []) for groups in by_finder):
            right = sum(r["shops"] == r["true_shops"] for r in here)
            cells += [f"{right} of {len(here)}", middle(column(here, "right"), percent)]
        lines.append(cells)
    header = "|".join(["Setting", *(f"{f}: right number|{f}: baskets right" for f in finders)])
    return table(header, lines) + under(
        "Made-up supermarkets. Starts from pairs that never meet (pairs only), random starts "
        "(random only), or both, as the program does."
    )


def parts_table(folder, full, settings, note):
    """shops.csv: one row for each way of running the finder on the real baskets."""
    rows = read(folder, "shops")
    lines = []
    for setting in settings:
        here = where(rows, setting=setting)
        if not here:
            continue
        with_new = [r for r in here if r["new_baskets"]]
        cells = [setting, len(here), middle(column(here, "baskets")), found_shops(here)]
        cells += [middle(column(here, key), full=True) for key in ("own", "new_baskets")]
        cells += [per_thousand(with_new, key, True) for key in ("mixed", "mixed_by_chance")]
        lines.append(cells)
    header = "Run|Runs|Baskets learnt from|Shops found|Own products"
    header += "|New baskets with two or more own products|Of 1,000 of them mix two shops|By chance"
    return table(header, lines) + under(note)


def sizes_table(folder, full=True):
    """chance_sizes.csv: is a whole class of pairs together as often as expected?"""
    classes = grouped(read(folder, "chance_sizes"), "least")
    lines = []
    for least, above in zip(classes, [*list(classes)[1:], None]):
        name = f"{least} or more" if above is None else f"{least} to {above}"
        cells = [name, number(classes[least][0]["pairs"])]
        for data, keys in (("shuffled", ("fair", "plain", "usual")), ("real", ("fair", "usual"))):
            rows = where(classes[least], data=data)
            for E in (sum(column(rows, key)) for key in keys):
                cells.append(f"{sum(column(rows, 'together')) / E:.3f}" if E else "-")
        lines.append(cells)
    header = "Expected number|Pairs|Shuffled: this program|Shuffled: without the correction"
    header += "|Shuffled: usual lift|Real: this program|Real: usual lift"
    return table(header, lines) + under(
        "Together divided by the expected number, all pairs of a class and all shuffled data sets "
        "added up; for shuffled baskets it should be 1. Without the correction: as if the "
        "products of one basket did not compete for its places."
    )


def spread_table(folder, full=True):
    rows = where(read(folder, "chance_pairs"), data="shuffled")
    groups = {}
    for pair, here in grouped(rows, "pair").items():
        counts = column(here, "together")
        fair = float(np.mean(column(here, "fair")))
        spread = float(np.var(counts, ddof=1)) / fair if len(counts) > 1 else None
        # The experiment numbers ten pairs near each of three expected numbers.
        groups.setdefault(pair // 10, []).append((fair, float(np.mean(counts)) / fair, spread))
    lines = []
    for here in groups.values():
        fairs, means, spreads = zip(*here)
        ratios = [middle(values, lambda x: f"{x:.2f}", True) for values in (means, spreads)]
        lines.append([middle(fairs, expected), len(here), *ratios])
    header = "Expected number|Pairs|Mean count / expected|Variance / expected"
    count = runs(len(set(column(rows, "seed"))), "shuffled data set")
    return table(header, lines, left=()) + under(
        f"Single pairs in {count}. A Poisson number would have a variance equal to the expected "
        "number. Near 1 the test for luck is right, below 1 it is on the careful side."
    )


def speed_table(folder, full=True):
    lines = []
    for support, here in grouped(read(folder, "speed"), "support").items():
        cells = [f"{100 * support:g}%"]
        for method in ("FP-Growth", "matrix"):
            of_method = where(here, method=method)
            cells.append(middle(column(of_method, "seconds"), lambda x: f"{x:.3g}", full=True))
            cells.append(middle(column(of_method, "found")))
        lines.append([*cells, len(where(here, method="matrix"))])
    header = "Support|FP-Growth, seconds|Sets found|Matrix, seconds|Sets of one and two found"
    whole = column(read(folder, "command"), "seconds")
    return table(header + "|Repeats", lines) + under(
        "The matrix way finds sets of one and two products only.",
        f"The whole command on all real baskets, reading included: {middle(whole, full=True)} "
        f"seconds ({runs(len(whole), 'run')}).",
    )


def notebook_table(folder, full=True):
    rows = read(folder, "notebook")
    lines = [
        [f"{100 * r['support']:g}%", r["what"], f"{r['notebook']:,}", f"{r['mine']:,}"]
        for r in rows
    ]
    same = sum(r["notebook"] == r["mine"] for r in rows)
    header = "Support|What|Notebook|Counted here"
    return table(header, lines, left=(0, 1)) + under(f"The same in {same} of {len(rows)} rows.")


def named_rules_table(folder, full=True):
    letters = shop_letters(folder)
    lines = []
    for r in read(folder, "rules_named"):
        inside = "still a rule" if r["list"] == "still" else "only the same shop"
        rule = f"{r['left']} -> {r['right']}".replace("|", "/")
        cells = [r["support"], inside, rule, number(r["together"]), f"{r['lift']:.2f}"]
        lines.append([*cells, letters.get(r["shop"], "?"), f"{r['lift_in_shop']:.2f}"])
    header = "Support|Inside the shop|Rule|Together|Usual lift|Shop|In it"
    return table(header, lines, left=(0, 1, 2)) + under("The rules with most baskets of each list.")


def names_table(folder, full=True):
    rows = read(folder, "named_pairs")
    header = "Products|Together|Expected by chance|Expected with the shops known|One aisle"
    text = []
    for title in ("new rivals", "different shops", "friends", "same shop"):
        here = where(rows, list=title)
        body = pair_table(here, header) if here else "None.\n"
        text.append(f"{title.capitalize()}:\n\n{body}")
    return "\n".join(text)


BLOCKS = {
    "never": ("What never meets", never_block),
    "chance": ("Is the expected number right?", chance_block),
    "shops": ("The hidden shops", shops_block),
    "cuts": ("Accepted and refused cuts", cuts_block),
    "hidden": ("A product hidden from the finder", hidden_block),
    "friends": ("Friends and strangers", friends_block),
    "rivals": ("Rivals", rivals_block),
    "rules": ("The rules of the notebook", rules_block),
    "planted": ("Made-up supermarkets", planted_block),
    "opponents": ("Other methods", opponents_block),
    "null": ("Where nothing is", null_block),
}
REAL_FINDERS = partial(
    parts_table,
    settings=("halves", "pairs only", "random only"),
    note="Real baskets, halves. The same three finders as above.",
)
LESS_DATA = partial(
    parts_table,
    settings=("halves", "25%", "10%", "5%"),
    note="A part of all real baskets to learn from, tried on a random half of the rest.",
)


def sensitive_table(folder, full=True):
    """The note takes both rules from the code."""
    rule = constant("shops", "RULES")["sensitive"]
    own = constant("nevertogether.shops", "FEWEST_OWN")
    share = constant("nevertogether.shops", "OWN_SHARE")
    note = f"Sensitive: a cut needs {rule['fewest']} own products on both sides and "
    note += f"{100 * rule['share']:g}% of the judged ones, not {own} and {100 * share:g}%."
    return parts_table(folder, full, ("halves", "sensitive"), note)


EXTRA = {
    "Three finders, made-up supermarkets": finders_table,
    "Three finders, real baskets": REAL_FINDERS,
    "Less data": LESS_DATA,
    "A more sensitive rule": sensitive_table,
    "Without the organic products": organic_table,
    "What kind of baskets": kinds_table,
    "Expected numbers, class by class": sizes_table,
    "Spread of the shuffled counts": spread_table,
    "Speed": speed_table,
    "My notebook's numbers": notebook_table,
    "Rules by name": named_rules_table,
    "Pairs by name": names_table,
}


# The summary, the README and the command.


def made(make, folder, full, missing):
    """The table, or None with the reason added to `missing`."""
    try:
        return make(folder, full)
    except ReportError as error:
        missing.append(str(error))
        return None


def summary_text(folder, missing):
    parts = ["# Results\n\nWritten by `python experiments/report.py` from the CSV files here.\n"]
    for title, make in [*BLOCKS.values(), *EXTRA.items()]:
        body = made(make, folder, True, missing) or "Not made: a file is missing or not right.\n"
        parts.append(f"## {title}\n\n{body}")
    return "\n".join(parts)


def fill(text, folder, missing):
    """The README with every block written again, and the names of the blocks that changed."""
    changed = []

    def block(match):
        name = match[2]
        if name not in BLOCKS:
            raise ReportError(f"unknown block in the README: {name}")
        if "<!-- results:" in match[3]:
            raise ReportError(f"the block {name} in the README has no end mark")
        body = made(BLOCKS[name][1], folder, False, missing)
        if body is None:
            return match[0]
        if body != match[3]:
            changed.append(name)
        return match[1] + body + match[4]

    filled, count = MARK.subn(block, text)
    if count != text.count("<!-- results:"):
        raise ReportError("a results block in the README is not closed, or not on its own line")
    return filled, changed


def parse(argv):
    parser = argparse.ArgumentParser(description="Tables from the CSV files of the experiments.")
    parser.add_argument("--results", type=Path, default=PROJECT / "results")
    parser.add_argument("--readme", type=Path, help="README.md for the project's own results")
    parser.add_argument("--check", action="store_true", help="write nothing; 1 if out of date")
    args = parser.parse_args(argv)
    if args.readme is None and args.results.resolve() == PROJECT / "results":
        args.readme = PROJECT / "README.md"
    return args


def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def main(argv=None):
    """Exit code 0; 1 if something is missing, wrong or (with --check) out of date."""
    args = parse(argv)
    missing = []
    try:
        if not args.results.is_dir():
            raise ReportError(f"there is no folder {args.results.name}")
        readme, changed = None, []
        if args.readme is not None and args.readme.exists():
            readme, changed = fill(args.readme.read_text(encoding="utf-8"), args.results, missing)
    except ReportError as error:
        print(error, file=sys.stderr)
        return 1
    summary = summary_text(args.results, missing)
    for message in dict.fromkeys(missing):
        print(message, file=sys.stderr)
    path = args.results / "summary.md"
    if args.check:
        old = path.read_text(encoding="utf-8") if path.exists() else None
        stale = [f"the README block {name}" for name in changed]
        stale += ["summary.md"] if old != summary else []
        if stale:
            print(f"Not what the CSV files give: {', '.join(stale)}.", file=sys.stderr)
        return 1 if stale or missing else 0
    write(path, summary)
    if changed:
        write(args.readme, readme)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
