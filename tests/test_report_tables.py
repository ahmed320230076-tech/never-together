"""The tables, from small hand-made CSV files whose results are worked out by hand."""

import csv
import importlib

import pytest

import report

# Hand-made files. A value that is not given is left empty.


def save(folder, name, rows):
    file = f"{name}.csv"
    columns = list(importlib.import_module(report.OWNER.get(name, name)).FILES[file])
    with open(folder / file, "w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def make(folder, name, columns, lines):
    save(folder, name, [dict(zip(columns.split(), line, strict=True)) for line in lines])


def chance_files(folder):
    make(folder, "chance", "data seed way pairs above friends strangers", [
        ("real", 0, "usual", 1000, 100, 1500, 5),
        ("real", 0, "fair", 1000, 200, 20, 7),
        ("shuffled", 1, "usual", 1000, 300, 0, 0),
        ("shuffled", 2, "usual", 1000, 310, 1, 0),
        ("shuffled", 3, "usual", 1000, 350, 5, 0),
        ("shuffled", 1, "fair", 1000, 400, 0, 0),
        ("shuffled", 2, "fair", 1000, 400, 0, 0),
        ("shuffled", 3, "fair", 1000, 430, 0, 0),
    ])  # fmt: skip
    make(folder, "chance_sizes", "data seed least pairs together fair plain usual", [
        ("real", 0, 1, 10, 200, 100.0, 125.0, 80.0),
        ("shuffled", 1, 1, 10, 90, 100.0, 125.0, 80.0),
        ("shuffled", 2, 1, 10, 100, 100.0, 125.0, 80.0),
        ("shuffled", 3, 1, 10, 110, 100.0, 125.0, 80.0),
        ("shuffled", 1, 5, 7, 45, 50.0, 60.0, 30.0),
        ("shuffled", 2, 5, 7, 45, 50.0, 60.0, 30.0),
        ("shuffled", 3, 5, 7, 45, 50.0, 60.0, 30.0),
        ("shuffled", 1, 500, 0, 0, 0.0, 0.0, 0.0),
    ])  # fmt: skip
    make(folder, "chance_pairs", "data seed pair together fair", [
        ("real", 0, 0, 900, 5.0),
        ("shuffled", 1, 0, 4, 5.0),
        ("shuffled", 2, 0, 6, 5.0),
        ("shuffled", 1, 10, 40, 50.0),
        ("shuffled", 2, 10, 60, 50.0),
    ])  # fmt: skip


def shop_files(folder):
    make(folder, "shop_sizes", "setting seed direction shop share own", [
        ("all", 0, None, 0, 0.3, 5),
        ("all", 0, None, 1, 0.7, 1200),
        ("halves", 0, 0, 0, 0.99, 77),
    ])  # fmt: skip
    make(folder, "own_products", "shop rank product sales", [
        (0, 1, "Cola, small", 50),
        *((1, rank, f"Pear {rank}", 100 - rank) for rank in range(1, 6)),
    ])  # fmt: skip
    columns = "setting seed direction baskets shops own new_baskets mixed mixed_by_chance"
    make(folder, "shops", columns, [
        ("all", 0, None, 5000, 4, 999, None, None, None),
        ("halves", 0, 0, 2500, 2, 40, 1000, 10, 500.0),
        ("halves", 0, 1, 2500, 2, 50, 2000, 40, 1200.0),
        ("halves", 1, 2, 2500, 3, 90, 1000, 90, 800.0),
        ("halves", 1, 3, 2500, 1, 0, 0, 0, 0.0),
        ("pairs only", 0, 0, 2500, 2, 41, 100, 50, 60.0),
        ("random only", 0, 0, 2500, 1, 0, 0, 0, 0.0),
        ("sensitive", 0, 0, 2500, 5, 300, 100, 30, 40.0),
        ("25%", 0, None, 1250, 2, 7, 10, 1, 2.0),
    ])  # fmt: skip
    make(folder, "agreement", "setting seed own_first own_second both same_shop", [
        ("halves", 0, 20, 20, 10, 9),
        ("halves", 1, 20, 20, 12, 12),
        ("halves", 2, 30, 30, 20, 15),
        ("random only", 0, 30, 30, 1000, 1000),
    ])  # fmt: skip
    columns = (
        "setting seed direction path baskets start own_0 own_1 chosen judged accepted "
        "new_baskets mixed mixed_by_chance"
    )

    def cut(setting, path, own_0, own_1, accepted, mixed, chance, chosen=1):
        rest = (chosen, 100, accepted, 1000, mixed, chance) if chosen else (0, *[None] * 5)
        return (setting, 0, 0, path, 500, 0, own_0, own_1, *rest)

    make(folder, "cuts", columns, [
        cut("all", "", 99, 0, 1, 999, 1000.0),
        cut("halves", "", 10, 30, 1, 5, 500.0),
        cut("halves", "", 20, 30, 1, 15, 500.0),
        cut("halves", "", 99, 0, None, None, None, chosen=0),
        cut("halves", "0", 10, 10, 1, 4, 100.0),
        cut("halves", "1", 5, 0, 0, 0, 0.0),
        cut("halves", "01", 10, 10, 0, 30, 100.0),
        cut("shuffled", "", 65, 1, 0, 33, 37.0),
        cut("shuffled", "", 3, 2, None, None, None, chosen=0),
    ])  # fmt: skip
    make(folder, "shop_facts", "shop baskets median_products one_product own no_own", [
        (0, 100, 4.0, 0.26, 5, 80),
        (1, 9000, 9.5, 0.03, 1200, 10),
    ])  # fmt: skip
    # Both shops have own products in aisle 1 only; aisle 3 has nothing to judge.
    make(folder, "aisles", "aisle judged shop own", [
        (aisle, judged, shop, own)
        for aisle, judged, owns in ((1, 5, (2, 3)), (2, 4, (1, 0)), (3, 0, (0, 0)), (4, 3, (0, 2)))
        for shop, own in enumerate(owns)
    ])  # fmt: skip
    # Banana and Eggs are in under 0.1 % of one shop; Pear 4 to 11 in exactly 0.1 %.
    hidden = [
        ("Banana", 2, ((1000, 150), (500, 0))),
        ("Milk, 1|2", 2, ((1000, 10), (500, 6))),
        ("Eggs", 3, ((900, 9), (500, 0), (100, 0))),
        *((f"Pear {n}", 2, ((1000, 1), (1000, 500))) for n in range(4, 12)),
    ]
    columns = "shop own own_organic sold sold_organic hidden shops baskets same own_again"
    make(folder, "organic", columns, [
        (0, 5, 0, 100, 5, 1500, 2, 80, 60, None),
        (1, 1200, 300, 900, 395, 1500, 2, 5000, 4900, 0.985),
    ])  # fmt: skip
    make(folder, "hidden", "product shops shop baskets held", [
        (product, shops, shop, baskets, held)
        for product, shops, counts in hidden
        for shop, (baskets, held) in enumerate(counts)
    ])  # fmt: skip


# For each row of the friends table: pairs, of these expected 20 or more, the share in one aisle,
# the same of similar pairs, times expected, times expected with the shops, explained.
FRIEND_VALUES = {
    "friends at first sight": (40, 5, 0.3, 0.1, 1.6, 1.0, 0.1),
    "friends: stay": (20, 4, 0.5, 0.2, 2.1, 1.55, -0.2),
    "friends: same shop": (4, 1, 0.25, 0.1, 1.8, 0.5, 0.45),
    "friends: partly shops": (6, 1, 0.5, 0.1, 1.75, 1.2, 0.15),
    "friends: only with shops": (5, 2, 0.8, 0.1, 0.75, 1.4, -0.6),
    "strangers at first sight": (100, 20, 0.1, 0.1, 0.033, 0.35, 0.48),
    "strangers: stay": (4, 2, 1.0, 0.2, 0.02, 0.05, 0.05),
    "strangers: different shops": (90, 15, 0.0, 0.1, 0.035, 0.45, 0.5),
    "strangers: partly shops": (5, 1, 0.2, 0.3, 0.07, 0.2, 0.2),
    "strangers: only with shops": (7, 3, 1.0, 0.4, 0.5, 0.05, -1.5),
    "friends": (999, 999, 0.1, 0.1, 9, 9, 9),  # not in the table
    "rivals": (999, 999, 0.1, 0.1, 9, 9, 9),
}
FRIEND_COLUMNS = (
    "setting seed least kind pairs same_aisle near near_same_aisle ratio ratio_with_shops "
    "explained together expected with_shops over"
)
# Sums of together, expected and with_shops in the three directions. The shops explain 20, 30 and
# 90 % of the 1,000, 800 and 100 baskets that are missing; the median is 30 %.
SUMS = [(0, 1000.0, 800.0), (200, 1000.0, 760.0), (0, 100.0, 10.0)]


def friend_row(setting, seed, least, kind, pairs, same, near_same, *typical, sums=(5, 1.0, 2.0)):
    return (setting, seed, least, kind, pairs, same, 10 * pairs, near_same, *typical, *sums, 0.5)


def friend_files(folder):
    rows = [friend_row("all", 0, 0, "friends: stay", 9999, 0, 0, 99, 99, 99)]
    # The three directions have 1, 2 and 6 times the value: the median is twice, the mean thrice.
    for seed, times in ((0, 1), (1, 2), (2, 6)):
        for kind, (pairs, often, same, near, *typical) in FRIEND_VALUES.items():
            for least, many in ((0, pairs * times), (20, often * times)):
                counts = (many, round(same * many), round(10 * near * many))
                values = [value * times for value in typical]
                if (least, kind) == (0, "strangers at first sight"):
                    sums = SUMS[seed]
                else:
                    sums = (5, 1.0, 2.0)
                rows.append(friend_row("direction", seed, least, kind, *counts, *values, sums=sums))
    make(folder, "friends", FRIEND_COLUMNS, rows)

    def named(title, rank, first, kind="rivals", same=1):
        return (title, rank, first, "Milk", 2, 40.0 - rank, 7.25, kind, same)

    rows = [named("never", n, f"Never {n}") for n in range(1, 12)]
    rows[1] = named("never", 2, "Never 2", "different shops", 0)
    rows[2] = named("never", 3, "Never 3", "partly shops", 0)
    rows[3] = named("never", 4, "Never 4", "friends", 0)
    rows += [named("rivals", n, f"Rival {n}") for n in range(1, 10)]
    rows += [named("rivals apart", 1, "Rival 1")]
    rows += [named("rivals apart", n, f"Apart {n}", same=0) for n in range(2, 7)]
    rows += [named("friends", 1, "Friend", "friends"), named("same shop", 1, "Near", "same shop")]
    rows += [named("new rivals", 1, "New"), named("different shops", 1, "Far", "different shops")]
    columns = "list rank product_1 product_2 together expected with_shops kind same_aisle"
    make(folder, "named_pairs", columns, rows)


def made_up_files(folder):
    columns = (
        "setting seed finder true_shops shops largest right right_own planted_rivals rivals "
        "other_rivals other_rivals_true planted_friends friends other_friends other_friends_true"
    )
    rows = []
    for setting, true, found in (("1 shop", 1, (1, 1, 1)), ("5 shops", 5, (4, 5, 6)),
                                 ("middle", 3, (3, 3, 4))):  # fmt: skip
        numbers = ((0.90, 10, 1, 0, 8, 3, 1), (0.92, 9, 2, 0, 7, 4, 1), (0.60, 2, 9, 3, 1, 5, 7))
        for seed, (shops, n) in enumerate(zip(found, numbers)):
            right, rivals, other, true_other, friends, other_f, true_f = n
            head = (setting, seed, "both", true, shops, 0.5, right, 0.99)
            rows.append((*head, 10, rivals, other, true_other, 10, friends, other_f, true_f))
            for finder, wrong in (("pairs only", true), ("random only", 2)):
                head = (setting, seed, finder, true, wrong, 0.5, 0.4, 0.45)
                rows.append((*head, *[None] * 8))
    make(folder, "planted", columns, rows)

    methods = [
        "k-means", "k-means, rare products count more", "topic model",
        "topic model, one topic for a basket", "co-clustering",
        "co-clustering, rare products count more", "mixture", "mixture, number by BIC",
        "never-together",
    ]  # fmt: skip
    values = {
        "10% own": (0.60, (0.601, 0.605, 0.60, 0.61, 0.612, 0.60, 0.61, 0.60, 0.606)),
        "2 shops": (0.60, (0.61, 0.70, 0.62, 0.63, 0.64, 0.65, 0.69, 0.60, 0.90)),
        "middle": (0.50, (0.50, 0.80, 0.60, 0.70, 0.99, 0.60, 0.97, 0.965, 0.95)),
        # within two points of the best: 0.93 (exactly two) and 0.934, not 0.929
        "no tastes": (0.50, (0.80, 0.93, 0.934, 0.70, 0.929, 0.50, 0.40, 0.45, 0.95)),
    }
    rows = []
    for setting, (largest, rights) in values.items():
        for seed in range(3):
            for method, right in zip(methods, rights):
                if (setting, method, seed) == ("middle", "never-together", 2):
                    right = 0.35  # the median stays 95%, the mean would not
                exact = None
                if method == "never-together":  # 2 of 3 in middle, never at 10 % own
                    exact = int(setting != "10% own" and (setting, seed) != ("middle", 2))
                elif method == "mixture, number by BIC":
                    exact = int(seed == 0)
                rows.append((setting, seed, method, 3, 3, largest, right, right, exact))
    columns = "setting seed method true_shops shops largest right right_own right_number"
    make(folder, "opponents", columns, rows)

    columns = (
        "setting seed true_shops shops friends rivals friends_without strangers_without "
        "friends_true rivals_true explained_friends explained_strangers"
    )
    rows = [
        ("one shop", seed, 1, shops, friends, 0, 9, 9, 8, 8, 0.1, 0.1)
        for seed, shops, friends in ((0, 1, 0), (1, 1, 5), (2, 3, 6))
    ]
    rows += [("one shop, no tastes", 0, 1, 1, 0, 0, 0, 0, 0, 0, None, None)]
    rows += [
        ("three shops, no tastes", seed, 3, 3 - (seed == 0), 0, rivals, 9, 9, 0, 0, *parts)
        for seed, rivals, parts in ((0, 2, (0.2, 0.9)), (1, 0, (0.78, 1.0)), (2, 0, (0.8, None)))
    ]
    make(folder, "null", columns, rows)


def other_files(folder):
    make(folder, "rules", "support sets rules still gone", [
        ("1%", 120, 1100, 1090, 10), ("0.5%", 380, 63, 63, 0),
    ])  # fmt: skip
    make(folder, "rules_named", "support list rank left right together lift shop lift_in_shop", [
        ("1%", "gone", 1, "A + B", "C", 40, 1.5, 0, 0.9),
    ])  # fmt: skip
    make(folder, "speed", "support repeat method seconds found", [
        (0.02, repeat, method, seconds * scale, found)
        for repeat, seconds in enumerate((1.0, 2.0, 9.0))
        for method, scale, found in (("FP-Growth", 1, 1234), ("matrix", 0.001, 44))
    ])  # fmt: skip
    make(folder, "command", "repeat seconds", [(0, 61.0), (1, 55.4), (2, 90.0)])
    make(folder, "notebook", "support what notebook mine", [
        (0.01, "frequent sets", 124, 124), (0.05, "frequent sets", 8, 9),
    ])  # fmt: skip


def everything(folder):
    for files in (chance_files, shop_files, friend_files, made_up_files, other_files):
        files(folder)
    return folder


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    return everything(tmp_path_factory.mktemp("hand"))


def rows_of(text):
    """The lines of the first table as lists of cells, without header and rule."""
    lines = [line for line in text.split("\n\n")[0].splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[2:]]


# The blocks.


def test_never_shows_ten_pairs_and_says_why(folder):
    rows = rows_of(report.never_block(folder))
    assert len(rows) == 10
    assert rows[0] == ["Never 1 + Milk", "2", "39", "7.2", "rivals"]
    assert [row[4] for row in rows[1:4]] == [
        "different shops",
        "partly different shops",
        "friends with the shops known",
    ]


def test_chance_keeps_shuffled_and_real_apart(folder):
    text = report.chance_block(folder)
    assert rows_of(text) == [
        ["Usual lift", "31.0%", "1", "0", "10.0%", "1,500", "5"],
        ["This program", "40.0%", "0", "0", "20.0%", "20", "7"],
    ]
    assert "Median of 3 shuffled data sets" in text
    assert "1,000 pairs of the 1,000 most sold products." in text
    assert "These are all orders" in text and "so it has fewer of both." in text
    assert "0.900 to 1.000 times" in text and "2 size classes" in text


def test_shops_are_lettered_by_size_and_halves_give_the_line_below(folder):
    text = report.shops_block(folder)
    assert rows_of(text) == [
        ["Shop A", "70.0%", "1,200", "Pear 1; Pear 2; Pear 3"],
        ["Shop B", "30.0%", "5", "Cola, small"],
    ]
    assert "3 shops in 1 run, 2 shops in 2 runs, 1 shop in 1 run." in text
    assert "20 mix two shops; by chance it would be 600." in text
    assert "1 run without such a basket left out." in text
    assert (
        "Each half names about 20 own products; about 12 are named by both halves, and 12 of "
        "these in the same shop (median of 3 halvings)." in text
    )
    assert "Own products of both Shop A and Shop B stand in 1 of 3 aisles." in text


def test_the_note_of_the_shops_when_every_shared_product_keeps_its_shop(tmp_path):
    shop_files(tmp_path)
    columns = "setting seed own_first own_second both same_shop"
    make(tmp_path, "agreement", columns, [("halves", 0, 791, 789, 496, 496)])
    text = report.shops_block(tmp_path)
    assert "about 790 own products; about 500 are named by both halves, and all of these" in text
    assert [report.about(x) for x in (802, 496.5, 8, 1234)] == ["800", "500", "8", "1,200"]


def test_cuts_are_grouped_by_outcome(folder):
    text = report.cuts_block(folder)
    assert rows_of(text) == [
        ["first cut", "2", "45.0% (40.0% to 50.0%)", "2.0% (1.0% to 3.0%)"],
        ["second cut", "1", "20.0%", "4.0%"],
        ["refused cuts", "2", "12.5% (5.0% to 20.0%)", "30.0%"],
        ["shuffled baskets, cut by force", "1", "66.0%", "89.2%"],
    ]
    assert "1 cut where nothing can be mixed" in text
    assert "as a share of how many would by chance" in text and "a control" in text


def test_friends_are_medians_of_the_directions(folder):
    text = report.friends_block(folder)
    assert rows_of(text) == [
        ["Friends at first sight", "80", "3.2", "2.0", "20%", "30.0%", "10.0%"],
        ["of these: still friends", "40", "4.2", "3.1", "-40%", "50.0%", "20.0%"],
        ["of these: mostly the same shop", "8", "3.6", "1.0", "90%", "25.0%", "10.0%"],
        ["of these: in between", "12", "3.5", "2.4", "30%", "50.0%", "10.0%"],
        ["Friends only seen with the shops known", "10", "1.5", "2.8", "-120%", "80.0%", "10.0%"],
        ["Strangers at first sight", "200", "0.066", "0.70", "96%", "10.0%", "10.0%"],
        ["of these: rivals", "8", "0.040", "0.10", "10%", "100.0%", "20.0%"],
        ["of these: mostly different shops", "180", "0.070", "0.90", "100%", "0.0%", "10.0%"],
        ["of these: in between", "10", "0.14", "0.40", "40%", "20.0%", "30.0%"],
        ["Rivals only seen with the shops known", "14", "1.0", "0.10", "-300%", "100.0%", "40.0%"],
    ]
    header = "| Kind of pair | Pairs | Times expected | With the shops | Explained | One aisle |"
    assert text.startswith(header + " One aisle, similar pairs |\n")
    assert "median of 3 runs" in text and "never reads the aisles" in text
    # 20 %, 30 % and 90 % in the three directions
    assert "Counted in missing baskets the shops explain 30% of what the strangers miss." in text
    assert "Pairs of the 1,000 most sold products." in text


def test_the_summary_of_friends_has_the_ends_and_the_often_expected(folder):
    text = report.friends_block(folder, full=True)
    assert text.startswith("| Kind of pair | Pairs | Expected 20 or more | Times expected |")
    assert rows_of(text)[0] == [
        "Friends at first sight",
        "80 (40 to 240)",
        "10 (5 to 30)",
        "3.2 (1.6 to 9.6)",
        "2.0 (1.0 to 6.0)",
        "20% (10% to 60%)",
        "30.0%",
        "10.0%",
    ]


def test_a_row_without_pairs_has_no_typical_values(tmp_path):
    rows = [friend_row("direction", 0, 0, "friends: same shop", 0, 0, 0, None, None, None)]
    make(tmp_path, "friends", FRIEND_COLUMNS, rows)
    row = rows_of(report.friends_block(tmp_path))[2]
    assert row == ["of these: mostly the same shop", "0", "-", "-", "-", "-", "-"]


def test_two_digits():
    numbers = (4.2, 0.066, 13.4, 9.96, 123.4, 1.0, 0.0)
    shown = ["4.2", "0.066", "13", "10", "123", "1.0", "0"]
    assert [report.two_digits(x) for x in numbers] == shown
    assert report.whole_percent(-0.004) == "0%"


def test_rivals_then_rivals_apart_without_repeats(folder):
    text = report.rivals_block(folder)
    names = [row[0] for row in rows_of(text)]
    assert names[:8] == [f"Rival {n} + Milk" for n in range(1, 9)]
    assert names[8:] == [f"Apart {n} + Milk" for n in range(2, 6)]
    assert "The last 4 rows" in text


def test_the_notes_take_their_settings_from_the_experiments(folder, monkeypatch):
    for module, name, value in (("common", "TOP", 77), ("rules", "CONFIDENCE", 0.35)):
        monkeypatch.setattr(importlib.import_module(module), name, value)
    assert "(confidence 0.35, usual lift above 1)" in report.rules_block(folder)
    assert "pairs of the 77 most sold products" in report.chance_block(folder)
    assert "Pairs of the 77 most sold products." in report.friends_block(folder)
    monkeypatch.setattr(importlib.import_module("shops"), "RARE", 0.005)
    assert "3 are in under 0.5% of the baskets" not in report.hidden_block(folder)
    assert "10 are in under 0.5% of the baskets" in report.hidden_block(folder)


def test_hidden_shows_the_eight_best_sellers_and_counts_all(folder):
    text = report.hidden_block(folder)
    rows = rows_of(text)
    assert text.startswith("| Hidden product | Shops found | Shop A | Shop B |\n")
    assert rows[:3] == [
        ["Banana", "2", "15.00%", "0.00%"],
        ["Milk, 1/2", "2", "1.00%", "1.20%"],
        ["Eggs", "3", "-", "-"],  # another number of shops: the letters would mean nothing
    ]
    assert len(rows) == 8 and len(rows_of(report.hidden_block(folder, full=True))) == 11
    assert "Of the 11 best-selling products, 2 are in under 0.1% of the baskets" in text
    assert "For 1 of them another number of shops was found" in text


def test_the_kind_of_baskets_of_each_shop(folder):
    assert rows_of(report.kinds_table(folder)) == [
        ["Shop A", "9,000", "9.5", "3.0%", "1,200", "10"],
        ["Shop B", "100", "4", "26.0%", "5", "80"],
    ]


def test_rules(folder):
    assert rows_of(report.rules_block(folder)) == [
        ["1%", "1,100", "1,090", "10"],
        ["0.5%", "63", "63", "0"],
    ]


def test_planted_has_the_middle_first_and_counts_the_right_finder(folder):
    rows = rows_of(report.planted_block(folder))
    assert [row[0] for row in rows] == ["middle", "1 shop", "5 shops"]
    assert rows[0][1:] == ["2 of 3", "1 of 3", "90.0%", "9 of 10", "7 of 10", "2, 4", "0, 1"]
    assert rows[2][1:3] == ["1 of 3", "1 of 3"]
    full = report.planted_block(folder, full=True)
    assert rows_of(full)[0][3:6] == ["90.0% (60.0% to 92.0%)", "99.0%", "9 (2 to 10) of 10"]


def test_opponents_show_the_better_variant_and_bold_only_what_finds_shops(folder):
    text = report.opponents_block(folder)
    header = text.splitlines()[0]
    assert header.startswith("| Setting | never-together (told nothing) | Right number of shops |")
    assert header.count("told nothing") == header.count("Right number of shops") == 2
    assert rows_of(text) == [
        ["middle", "95.0%", "2 of 3", "96.5%", "1 of 3", "**97.0%**",
         "80.0%", "70.0%", "**99.0%**", "50.0%"],
        ["2 shops", "**90.0%**", "3 of 3", "60.0%", "1 of 3", "69.0%",
         "70.0%", "63.0%", "65.0%", "60.0%"],
        ["10% own", "60.6%", "0 of 3", "60.0%", "1 of 3", "61.0%",
         "60.5%", "61.0%", "61.2%", "60.0%"],
        ["no tastes", "**95.0%**", "3 of 3", "45.0%", "1 of 3", "40.0%",
         "**93.0%**", "**93.4%**", "92.9%", "50.0%"],
    ]  # fmt: skip
    assert "likeliest of 10 random starts" in text and "for 1 to 8 groups" in text
    assert "In 10% own no method finds the shops." in text
    assert "in made-up markets of 5,000 baskets" in text and "within 2 points of the best" in text


def test_null_counts_the_markets_that_invented_something(folder):
    text = report.null_block(folder)
    assert rows_of(text) == [
        ["one shop, no tastes", *["0 of 1 (at most 0)"] * 3, "-", "-"],
        ["one shop", "1 of 3 (at most 2)", "2 of 3 (at most 6)", "0 of 3 (at most 0)", "-", "-"],
        ["three shops, no tastes", "0 of 3 (at most 0)", "0 of 3 (at most 0)",
         "1 of 3 (at most 2)", "78%", "95%"],
    ]  # fmt: skip
    assert "three shops, no tastes: 1 of 3." in text
    assert rows_of(report.null_block(folder, full=True))[2][-2:] == [
        "78% (20% to 80%)", "95% (90% to 100%)"
    ]  # fmt: skip


# Only in the summary.


def test_finders_and_rules_of_the_finder(folder):
    rows = rows_of(report.finders_table(folder))
    assert rows[0] == ["middle", "2 of 3", "90.0%", "3 of 3", "40.0%", "0 of 3", "40.0%"]
    real = rows_of(report.REAL_FINDERS(folder, True))
    assert [row[0] for row in real] == ["halves", "pairs only", "random only"]
    assert real[1][6:] == ["500", "600"]
    assert [row[0] for row in rows_of(report.LESS_DATA(folder, True))] == ["halves", "25%"]
    sensitive = report.sensitive_table(folder)
    assert rows_of(sensitive)[1][3] == "5 shops in 1 run"
    assert (
        "needs 5 own products on both sides and 5% of the judged ones, not 10 and 15%" in sensitive
    )


def test_the_shops_without_the_organic_products(folder):
    text = report.organic_table(folder)
    assert rows_of(text) == [
        ["Shop A", "1,200", "300", "43.9%", "5,000", "98.0%", "98.5%"],
        ["Shop B", "5", "0", "5.0%", "80", "75.0%", "-"],
    ]
    assert "1,500 products, 40.0% of everything sold" in text and "found 2 shops." in text


def test_the_expected_numbers_class_by_class(folder):
    assert rows_of(report.sizes_table(folder)) == [
        ["1 to 5", "10", "1.000", "0.800", "1.250", "2.000", "2.500"],
        ["5 to 500", "7", "0.900", "0.750", "1.500", "-", "-"],
        ["500 or more", "0", "-", "-", "-", "-", "-"],
    ]


def test_spread_speed_notebook_and_names(folder):
    assert rows_of(report.spread_table(folder)) == [
        ["5.0", "1", "1.00", "0.40"],
        ["50", "1", "1.00", "4.00"],
    ]
    assert rows_of(report.speed_table(folder)) == [
        ["2%", "2 (1 to 9)", "1,234", "0.002 (0.001 to 0.009)", "44", "3"]
    ]
    assert "reading included: 61 (55 to 90) seconds (3 runs)." in report.speed_table(folder)
    assert "The same in 1 of 2 rows." in report.notebook_table(folder)
    assert rows_of(report.named_rules_table(folder)) == [
        ["1%", "only the same shop", "A + B -> C", "40", "1.50", "B", "0.90"]
    ]
    names = report.names_table(folder).split("\n\n")
    assert names[::2] == ["New rivals:", "Different shops:", "Friends:", "Same shop:"]
    firsts = [part.splitlines()[2].split(" + ")[0] for part in names[1::2]]
    assert firsts == ["| New", "| Far", "| Friend", "| Near"]


# The frame.


def readme(tmp_path, names=report.BLOCKS):
    path = tmp_path / "read.md"
    text = "".join(f"Before {n}\n<!-- results:{n} -->\nold\n<!-- /results -->\n" for n in names)
    path.write_text(text, encoding="utf-8")
    return path


def test_readme_and_summary_are_written_and_checked(tmp_path, capsys):
    everything(tmp_path)
    path = readme(tmp_path)
    args = ["--results", str(tmp_path), "--readme", str(path)]
    assert report.main([*args, "--check"]) == 1
    assert not (tmp_path / "summary.md").exists() and "old" in path.read_text(encoding="utf-8")
    assert report.main(args) == 0
    text = path.read_text(encoding="utf-8")
    assert "\nold\n" not in text and text.startswith(
        "Before never\n<!-- results:never -->\n| Products"
    )
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "## Pairs by name" in summary and "Never 11 + Milk" in summary
    assert report.main([*args, "--check"]) == 0
    path.write_text(text.replace("1,090", "1,091"), encoding="utf-8")
    capsys.readouterr()
    assert report.main([*args, "--check"]) == 1
    assert "the README block rules" in capsys.readouterr().err


def test_a_missing_file_leaves_its_block_and_makes_the_rest(tmp_path, capsys):
    everything(tmp_path)
    (tmp_path / "rules.csv").unlink()
    path = readme(tmp_path, ["rules", "never"])
    assert report.main(["--results", str(tmp_path), "--readme", str(path)]) == 1
    text = path.read_text(encoding="utf-8")
    assert "old" in text and "Never 1 + Milk" in text
    assert "rules.csv is missing" in capsys.readouterr().err
    assert "Not made" in (tmp_path / "summary.md").read_text(encoding="utf-8")


def test_wrong_columns_are_told(tmp_path):
    (tmp_path / "rules.csv").write_text("support,sets\n1%,2\n", encoding="utf-8")
    with pytest.raises(report.ReportError, match="the columns must be support,sets,rules"):
        report.rules_block(tmp_path)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("<!-- results:nothing -->\n<!-- /results -->\n", "unknown block"),
        ("<!-- results:rules -->\nno end\n", "not closed"),
    ],
)
def test_bad_marks_end_with_1(tmp_path, capsys, text, message):
    other_files(tmp_path)
    path = tmp_path / "read.md"
    path.write_text(text, encoding="utf-8")
    assert report.main(["--results", str(tmp_path), "--readme", str(path)]) == 1
    assert message in capsys.readouterr().err
    assert path.read_text(encoding="utf-8") == text


def test_a_folder_that_is_not_there(tmp_path, capsys):
    assert report.main(["--results", str(tmp_path / "no")]) == 1
    assert "there is no folder no" in capsys.readouterr().err
