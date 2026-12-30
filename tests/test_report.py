import csv
import os
from types import SimpleNamespace

import numpy as np
import pytest
from conftest import from_lists, shops_from_labels

from nevertogether import report
from nevertogether.baskets import Baskets, popular
from nevertogether.pairs import judge
from nevertogether.report import (
    _share,
    letter,
    pair_lines,
    save_csv,
    shop_lines,
    size_lines,
    truth_lines,
)
from nevertogether.shops import find_shops


def data_of(B):
    return Baskets(B, [f"p{i}" for i in range(B.shape[1])], list(range(B.shape[0])))


# The first sight of a kind, where only one is possible or usual.
FIRST_SIGHT = {
    "friends": "friends",
    "same shop": "friends",
    "rivals": "strangers",
    "different shops": "strangers",
    "neither": "neither",
}


def table_of(kinds, together=28, expected=3090.0, with_shops=2.0):
    """A table with one row for each kind, all of the pair (0, 1).

    A kind may be given as (first sight, kind), if its first sight is not the usual one.
    """
    n = len(kinds)
    both = [k if isinstance(k, tuple) else (FIRST_SIGHT[k], k) for k in kinds]
    return {
        "i": np.zeros(n, int),
        "j": np.ones(n, int),
        "together": np.full(n, together),
        "expected": np.full(n, expected),
        "with_shops": np.full(n, with_shops),
        "first_sight": np.array([first for first, _ in both], dtype="<U15"),
        "kind": np.array([kind for _, kind in both], dtype="<U15"),
    }


def table_with(*rows):
    """A table from rows (kind, i, j, together, expected, with_shops), as in table_of."""
    both = table_of([row[0] for row in rows])
    names = ("i", "j", "together", "expected", "with_shops")
    columns = zip(*(row[1:] for row in rows), strict=True)
    return both | {name: np.array(column) for name, column in zip(names, columns, strict=True)}


class TwoShops:
    shares = np.array([0.7, 0.3])


class OneShop:
    shares = np.array([1.0])


DATA = data_of(from_lists([[0, 1]] * 5, 2))


def text(kinds, shops=TwoShops, **numbers):
    return "\n".join(pair_lines(DATA, shops, table_of(kinds, **numbers), 1000, 3))


def blocks(out):
    """The two texts about first sight: (friends, strangers)."""
    parts = [part for part in out.split("\n\n") if part.startswith("At first sight")]
    return tuple(part.splitlines() for part in parts)


BETWEEN = [("friends", "partly shops"), ("strangers", "partly shops")]


def test_numbers_and_one_of_each():
    kinds = ["rivals", "friends", "same shop", "different shops", *BETWEEN]
    out = text(kinds, with_shops=2800.0)
    assert "p0 | p1: 28 together, 2,800 expected" in out
    assert "Rivals: 1 pair is together less than a fifth as often as expected, inside a sh" in out
    assert "Friends: 1 pair is together" in out and "the shops taken into account." in out
    pair = "  p0 | p1: 28 together, 3,090 expected at first sight, 2,800 with the shops"
    friends, strangers = blocks(out)
    assert friends == [
        "At first sight, without the shops, 3 pairs looked like friends.",
        "  1 pair still does: it is among the friends above.",
        "  1 pair is together mostly because the same shop sells them.",
        "  1 pair is in between: the shops explain less than half of it.",
        "That pair:",
        pair,
    ]
    assert strangers == [
        "At first sight, 3 pairs seemed to avoid each other.",
        "  1 pair still does: it is among the rivals above.",
        "  1 pair is apart mostly because different shops sell them.",
        "  1 pair is in between: the shops explain less than half of it.",
        "That pair:",
        pair,
    ]
    assert "Pairs of the 2 most sold products." in out
    assert "neighbour" not in out.lower()


def test_many_pairs():
    kinds = ["rivals", "friends", "same shop", "different shops", *BETWEEN]
    friends, strangers = blocks(text(kinds * 1200))
    assert friends[:5] == [
        "At first sight, without the shops, 3,600 pairs looked like friends.",
        "  1,200 pairs still do: they are among the friends above.",
        "  1,200 pairs are together mostly because the same shop sells them.",
        "  1,200 pairs are in between: the shops explain less than half of it.",
        "The largest of the 1,200:",
    ]
    assert strangers[:5] == [
        "At first sight, 3,600 pairs seemed to avoid each other.",
        "  1,200 pairs still do: they are among the rivals above.",
        "  1,200 pairs are apart mostly because different shops sell them.",
        "  1,200 pairs are in between: the shops explain less than half of it.",
        "The largest of the 1,200:",
    ]
    assert len(friends) == len(strangers) == 5 + 3  # --show is 3


def test_lines_without_pairs_are_left_out():
    out = text(["neither"])
    assert "Rivals: none found." in out and "Friends: none found." in out
    assert blocks(out) == (
        ["At first sight, without the shops, no pair looked like friends."],
        ["At first sight, no pair seemed to avoid each other."],
    )
    friends, strangers = blocks(text(["friends", "rivals"]))
    assert friends[1:] == ["  1 pair still does: it is among the friends above."]
    assert strangers[1:] == ["  1 pair still does: it is among the rivals above."]


def test_new_friends_and_rivals_are_listed_but_not_seen_at_first_sight():
    out = text([("neither", "friends"), ("neither", "rivals")])
    assert "Friends: 1 pair is" in out and "Rivals: 1 pair is" in out
    assert "no pair looked like friends" in out and "no pair seemed to avoid" in out


def test_pairs_that_turn_the_other_way_round():
    one = [("friends", "rivals"), ("strangers", "friends")]
    friends, strangers = blocks(text(one))
    assert friends[1:] == ["  1 pair is the other way round: it is among the rivals above."]
    assert strangers[1:] == ["  1 pair is the other way round: it is among the friends above."]
    friends, _ = blocks(text(one * 2))
    assert friends[1:] == ["  2 pairs are the other way round: they are among the rivals above."]


def test_show_0_has_no_list_and_no_heading():
    kinds = ["rivals", "friends", "same shop", "different shops"] * 2
    out = "\n".join(pair_lines(DATA, TwoShops, table_of(kinds), 1000, 0))
    assert " | " not in out and "largest" not in out and "That pair" not in out
    assert "2 pairs are together mostly" in out and "2 pairs are apart mostly" in out


def test_every_list_starts_with_the_clearest_pairs():
    data = data_of(from_lists([[0, 1, 2, 3]] * 5, 4))
    table = table_with(
        ("rivals", 0, 1, 1, 99, 40),  # the largest number expected with the shops comes first
        ("rivals", 2, 3, 1, 50, 90),
        ("friends", 0, 2, 100, 5, 10),  # the largest surplus, although less is expected
        ("friends", 1, 3, 130, 5, 60),
        # The largest difference from the number expected at first sight comes first.
        ("same shop", 0, 3, 80, 30, 50),  # 50
        ("same shop", 1, 2, 90, 20, 60),  # 70
        ("same shop", 0, 1, 200, 160, 190),  # 40, although the most often together
        ("different shops", 2, 3, 1, 99, 2),  # 98
        ("different shops", 0, 2, 60, 150, 70),  # 90, although the most were expected
        ("different shops", 1, 3, 1, 120, 2),  # 119
        (("friends", "partly shops"), 0, 2, 900, 5, 6),  # in no list
    )
    lines = pair_lines(data, TwoShops, table, 4, 5)
    pairs = [line.split(":")[0].strip() for line in lines if " | " in line]
    assert pairs == [
        *("p2 | p3", "p0 | p1", "p0 | p2", "p1 | p3"),
        *("p1 | p2", "p0 | p3", "p0 | p1"),
        *("p1 | p3", "p2 | p3", "p0 | p2"),
    ]
    lines = pair_lines(data, TwoShops, table, 4, 1)
    assert [line for line in lines if " | " in line] == [
        "  p2 | p3: 1 together, 90 expected",
        "  p0 | p2: 100 together, 10 expected",
        "  p1 | p2: 90 together, 20 expected at first sight, 60 with the shops",
        "  p1 | p3: 1 together, 120 expected at first sight, 2.0 with the shops",
    ]
    assert "The largest of the 3:" in lines


def test_one_shop_has_no_words_about_shops():
    out = text(["rivals", "friends"], shops=OneShop, expected=4.25, with_shops=99.0)
    assert "4.2 expected" in out
    assert "first sight" not in out and "shop" not in out.lower()


def test_warning_when_nothing_can_be_judged():
    out = text(["neither"] * 3, expected=2.0)
    assert out.count("Warning: no pair can be judged") == 1
    assert "Rivals" not in out
    assert "Warning" in "".join(pair_lines(DATA, OneShop, table_of([]), 1000, 3))
    assert "Warning" not in text(["friends"], expected=2.0)


def test_sizes_and_shop_letters():
    assert size_lines(data_of(from_lists([[0]], 1))) == ["1 basket, 1 product."]
    assert size_lines(data_of(from_lists([], 0))) == ["0 baskets, 0 products."]
    assert [letter(0), letter(25), letter(26)] == ["A", "Z", "27"]


def test_shop_lines(two_shops):
    data, _, shops = two_shops
    lines = shop_lines(data, shops)
    assert lines[0].startswith("2 shops")
    assert lines[2].startswith("  Shop A: ") and "products of its own" in lines[2]
    alone = from_lists([[0]] * 10, 1)
    assert shop_lines(data_of(alone), find_shops(alone)) == ["The baskets do not fall into shops."]
    B = from_lists([[0]] * 99 + [[1]], 2)
    shops = shops_from_labels(B, np.repeat([0, 1], [99, 1]))
    out = shop_lines(data_of(B), shops)
    assert "99% of the baskets, no products of its own." in out[2]
    assert "Shop B: 1% of the baskets" in out[3]


def test_baskets_too_small_to_look_for_shops():
    B = from_lists([[0, 1]] * 150 + [[2]] * 150, 3)
    assert shop_lines(data_of(B), find_shops(B)) == [
        "No shops were looked for: the baskets hold fewer than 3 products on average."
    ]


def test_no_basket_holds_two_products():
    B = from_lists([[i % 2] for i in range(2000)], 2)
    lines = pair_lines(data_of(B), OneShop, judge(B, np.arange(2)), 1000, 3)
    assert lines[1:] == ["Warning: no pair can be judged: no basket holds two products."]


def test_the_notes_of_the_files_follow_the_size():
    data = Baskets(from_lists([[0]], 1), ["p"], [1], ("one line", "another"))
    assert size_lines(data) == ["1 basket, 1 product.", "one line", "another"]


def names_of(folder):
    return sorted(path.name for path in folder.iterdir())


def test_out_takes_the_place_of_the_old_file_only_when_complete(tmp_path, monkeypatch):
    path = tmp_path / "pairs.csv"
    table = table_with(("rivals", 0, 1, 1, 2, 3), ("rivals", 1, 0, 4, 5, 6))
    path.write_text("old\n", encoding="utf-8")
    seen = []

    def stop(data, table_, n):
        seen.append((path.read_text(encoding="utf-8"), names_of(tmp_path)))
        raise KeyboardInterrupt

    monkeypatch.setattr(report, "_row", stop)
    with pytest.raises(KeyboardInterrupt):
        save_csv(path, DATA, table)
    # While it is written: the old file, and the new one beside it. Its name does not grow with
    # that of the file, so a long name that can be written is written.
    assert seen == [("old\n", [f"nevertogether-{os.getpid()}.part", "pairs.csv"])]
    assert names_of(tmp_path) == ["pairs.csv"] and path.read_text(encoding="utf-8") == "old\n"
    with pytest.raises(KeyboardInterrupt):
        save_csv(tmp_path / "new.csv", DATA, table)
    assert names_of(tmp_path) == ["pairs.csv"]
    monkeypatch.undo()
    assert save_csv(path, DATA, table) == 2
    assert names_of(tmp_path) == ["pairs.csv"] and path.read_text(encoding="utf-8") != "old\n"


def test_a_file_of_someone_else_beside_out_is_left_alone(tmp_path):
    path = tmp_path / "pairs.csv"
    other = tmp_path / f"nevertogether-{os.getpid()}.part"
    other.write_text("not mine\n", encoding="utf-8")
    with pytest.raises(FileExistsError):
        save_csv(path, DATA, table_of(["rivals"]))
    assert other.read_text(encoding="utf-8") == "not mine\n" and not path.exists()


def test_out_may_be_a_device():
    assert save_csv(os.devnull, DATA, table_of(["rivals"])) == 1


def test_csv_has_the_judged_pairs_only(tmp_path):
    lists = [[0, 1]] * 40 + [[2, 3]] * 60
    data = data_of(from_lists(lists, 4))
    table = judge(data.B, popular(data.B, 4))
    path = tmp_path / "pairs.csv"
    written = save_csv(path, data, table)
    with open(path, newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    assert written == len(rows) == int(np.sum(table["kind"] != "neither")) > 0
    assert {"p0", "p1", "friends"} <= {value for row in rows for value in row.values()}
    assert [row["first_sight"] for row in rows] == list(
        table["first_sight"][table["kind"] != "neither"]
    )
    assert b"\r" not in path.read_bytes()


def test_the_numbers_in_the_csv(tmp_path):
    path = tmp_path / "pairs.csv"
    new = (("neither", "friends"), 0, 1, 9, 2, 3)
    table = table_with(("neither", 0, 1, 1, 2, 3), ("rivals", 1, 0, 4, 55.5, 6.25), new)
    assert save_csv(path, DATA, table) == 2
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    assert lines == [
        "product_a,product_b,together,expected,with_shops,first_sight,kind",
        "p1,p0,4,55.5,6.25,strangers,rivals",
        "p0,p1,9,2,3,neither,friends",
    ]


def test_what_was_found_of_the_truth():
    # One true shop. The baskets are cut in two "shops", so only the larger one is right.
    B = from_lists([[0, 1]] * 70 + [[2, 3]] * 30, 5)
    shops = shops_from_labels(B, np.repeat([0, 1], [70, 30]))
    table = table_with(
        ("rivals", 0, 2, 0, 20, 20),
        ("rivals", 0, 3, 0, 20, 20),
        ("rivals", 1, 2, 0, 20, 20),
        ("friends", 0, 1, 70, 20, 20),
    )
    truth = SimpleNamespace(
        shop=np.zeros(100, int),
        sold=np.ones((1, 5), bool),
        rivals=[(2, 0), (1, 3), (1, 4)],  # product 4 was never sold
        friends=[(0, 1)],
    )
    out = truth_lines(data_of(B), truth, shops, table)
    assert "The truth: 1 shop (100% of the baskets). Found: 2 shops; 70% of the baskets" in out[0]
    assert out[1] == "Planted rivals found: 1 of 2. Other pairs called rivals: 2."
    assert out[2] == "Planted friends found: 1 of 1. Other pairs called friends: 0."


def test_a_small_share_is_not_called_nothing_and_a_large_one_not_all():
    said = {0: "0%", 0.004: "less than 1%", 0.01: "1%", 0.5: "50%", 0.99: "99%", 1: "100%"}
    said[0.996] = "more than 99%"
    assert {part: _share(part) for part in said} == said


def test_no_warning_if_something_could_be_judged():
    # one pair among others is enough
    out = text(["neither", "friends", "neither"], expected=2.0)
    assert "Warning" not in out and "the shops were found from the same baskets" in out
    # no pair stands out, but the best-selling one had the chance to
    rows = [("neither", 0, 1, 2, 2.0, 2.0), ("neither", 0, 1, 90, 90.0, 90.0)]
    out = "\n".join(pair_lines(DATA, TwoShops, table_with(*rows), 1000, 3))
    assert "Warning" not in out
