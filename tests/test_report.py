import csv
from types import SimpleNamespace

import numpy as np
from conftest import from_lists, shops_from_labels

from nevertogether.baskets import Baskets, popular
from nevertogether.pairs import judge
from nevertogether.report import (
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


def table_of(kinds, together=28, expected=3090.0, with_shops=2.0):
    """A table with one row for each kind, all of the pair (0, 1)."""
    n = len(kinds)
    return {
        "i": np.zeros(n, int),
        "j": np.ones(n, int),
        "together": np.full(n, together),
        "expected": np.full(n, expected),
        "with_shops": np.full(n, with_shops),
        "kind": np.array(kinds, dtype="<U11"),
    }


def table_with(*rows):
    """A table from rows (kind, i, j, together, expected, with_shops)."""
    names = ("kind", "i", "j", "together", "expected", "with_shops")
    return {name: np.array(column) for name, column in zip(names, zip(*rows), strict=True)}


class TwoShops:
    shares = np.array([0.7, 0.3])


class OneShop:
    shares = np.array([1.0])


DATA = data_of(from_lists([[0, 1]] * 5, 2))


def text(kinds, shops=TwoShops, **numbers):
    return "\n".join(pair_lines(DATA, shops, table_of(kinds, **numbers), 1000, 3))


def test_numbers_and_one_of_each():
    out = text(["rivals", "friends", "neighbours", "cannot meet"], with_shops=2800.0)
    assert "p0 | p1: 28 together, 2,800 expected" in out
    assert "Rivals: 1 pair is together less than a fifth as often as expected, inside a sh" in out
    assert "Friends: 1 pair is together" in out and "the shops taken into account." in out
    assert "of 2 friendships seen without the shops, 1 disappears" in out
    assert "3,090 expected without shops, 2,800 with them" in out
    assert "Different shops: without the shops, 2 pairs seemed to avoid each other." in out
    assert "  1 still does: the rivals above.\n  1 can hardly meet: expected less than 3" in out
    assert "in between" not in out
    assert "Pairs of the 2 most sold products." in out


def test_many_and_none():
    out = text(["rivals"] * 2 + ["friends"] * 2 + ["neighbours"] * 2 + ["strangers"] * 3)
    assert "Rivals: 2 pairs are together" in out
    assert "of 4 friendships seen without the shops, 2 disappear " in out
    assert "without the shops, 5 pairs seemed to avoid each other.\n  2 still do: the ri" in out
    assert "  3 in between: the shops explain a part of it." in out and "hardly" not in out
    out = text(["neither"])
    assert "Rivals: none found." in out and "Friends: none found." in out
    assert "there is no friendship that the shops could explain" in out
    assert "no pair seemed to avoid each other" in out
    assert "none disappear" in text(["friends"])


def test_every_list_starts_with_the_clearest_pairs():
    data = data_of(from_lists([[0, 1, 2, 3]] * 5, 4))
    table = table_with(
        ("rivals", 0, 1, 1, 99, 40),  # the largest number expected with the shops comes first
        ("rivals", 2, 3, 1, 50, 90),
        ("friends", 0, 2, 100, 5, 10),  # the largest surplus, although less is expected
        ("friends", 1, 3, 130, 5, 60),
        ("neighbours", 0, 3, 80, 30, 50),
        ("neighbours", 1, 2, 90, 20, 60),
    )
    lines = pair_lines(data, TwoShops, table, 4, 5)
    pairs = [line.split(":")[0].strip() for line in lines if " | " in line]
    assert pairs == ["p2 | p3", "p0 | p1", "p0 | p2", "p1 | p3", "p1 | p2", "p0 | p3"]
    lines = pair_lines(data, TwoShops, table, 4, 1)
    assert [line for line in lines if " | " in line] == [
        "  p2 | p3: 1 together, 90 expected",
        "  p0 | p2: 100 together, 10 expected",
        "  p1 | p2: 90 together, 20 expected without shops, 60 with them",
    ]


def test_one_shop_has_no_words_about_shops():
    out = text(["rivals", "friends"], shops=OneShop, expected=4.25, with_shops=99.0)
    assert "4.2 expected" in out
    assert "neighbours" not in out and "shop" not in out.lower()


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


def test_csv_has_the_judged_pairs_only(tmp_path):
    lists = [[0, 1]] * 40 + [[2, 3]] * 60
    data = data_of(from_lists(lists, 4))
    table = judge(data.B, popular(data.B, 4))
    path = tmp_path / "pairs.csv"
    written = save_csv(path, data, table)
    with open(path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert written == len(rows) == int(np.sum(table["kind"] != "neither")) > 0
    assert {"p0", "p1", "friends"} <= {value for row in rows for value in row.values()}
    assert b"\r" not in path.read_bytes()


def test_the_numbers_in_the_csv(tmp_path):
    path = tmp_path / "pairs.csv"
    save_csv(path, DATA, table_with(("neither", 0, 1, 1, 2, 3), ("rivals", 1, 0, 4, 55.5, 6.25)))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines == [
        "product_a,product_b,together,expected,with_shops,kind",
        "p1,p0,4,55.5,6.25,rivals",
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
