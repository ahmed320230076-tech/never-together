"""The experiments on real baskets, run on a made-up file of the same format.

One quick run of all six writes its files once; the tests look at them, and at small cases whose
numbers can be worked out by hand.
"""

import csv
import importlib
import importlib.util
import time
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from conftest import from_lists
from scipy import sparse

import chance
import common
import friends
import notebook
import rules
import run
import shops
import speed
from nevertogether.baskets import popular, sales
from nevertogether.chance import expected, fit
from nevertogether.market import market
from nevertogether.pairs import classify, judge, together
from nevertogether.shops import find_shops

MODULES = (chance, shops, friends, rules, notebook, speed)
PROJECT = Path(run.__file__).resolve().parents[1]
PRODUCTS = 600
NAMES_ALLOWED = 300
MOST_ROWS = {
    "chance_pairs.csv": 630,
    "named_pairs.csv": 84,
    "square.csv": 3540,
    "square_products.csv": 120,
    "own_products.csv": 50,
    "rules_named.csv": 32,
    "shop_facts.csv": 8,
    "aisles.csv": 1100,  # 134 aisles for up to 8 shops
    "hidden.csv": 320,  # 40 products for up to 8 shops
    "organic.csv": 8,
}


def aisle_of(product):
    return product % 20


def forget_baskets():
    for cached in (common.real, common.real_files, chance.basket_lists):
        cached.cache_clear()


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    """(the made-up baskets, the folder with their files, the folder with the results)."""
    folder, out = tmp_path_factory.mktemp("data"), tmp_path_factory.mktemp("results")
    data, _ = market(1000, 6000, PRODUCTS, shops=(0.6, 0.4), own=0.5)
    with open(folder / "order_products.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["order_id", "product_id"])
        writer.writerows((b + 1, j + 100) for b, j in zip(*data.B.nonzero()))
    with open(folder / "products.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["product_id", "product_name", "aisle_id"])
        writer.writerows((j + 100, name, aisle_of(j)) for j, name in enumerate(data.products))
    names = ",".join(module.NAME for module in MODULES)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("BASKETS_DATA", str(folder))
        forget_baskets()
        code = run.main(
            ["--data", str(folder), "--only", names, "--quick"]
            + ["--processes", "1", "--out", str(out)]
        )
        assert code == 0
        # the baskets as the experiments read them: columns in the order of the file
        yield common.real(), folder, out
    forget_baskets()


def read(folder, file):
    with open(folder / file, encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def all_pairs(data):
    many = data.B.shape[1]  # fewer than PRODUCTS: not every made-up product is bought
    return many * (many - 1) // 2


def unit_rows(many):
    """Baskets that can be told apart: basket b holds product b only."""
    return sparse.identity(many, np.float32, format="csr")


def held(part):
    return set(part.indices.tolist())


# The files.


def test_every_experiment_writes_its_files_with_its_columns(made):
    _, _, out = made
    for module in MODULES:
        for file, columns in module.FILES.items():
            rows = read(out, file)
            assert rows, file
            assert list(rows[0]) == columns


def test_jobs_of_the_full_run():
    assert chance.jobs(False) == [("real", 0), *(("shuffled", s) for s in range(1, 21))]
    jobs = shops.jobs(False)
    assert len(jobs) == 1 + 8 * 5 + 40 and jobs[0] == ("all", 0)
    assert {setting for setting, _ in jobs[1:]} == {
        *shops.RULES,
        *shops.PARTS,
        "shuffled",
        "hidden",
    }
    assert jobs[-40:] == [("hidden", rank) for rank in range(40)]
    assert [seed for setting, seed in jobs if setting == "shuffled"] == [0, 1, 2, 3, 4]
    assert shops.RARE == 0.001 and common.TOP == 1000 and list(common.DIRECTIONS) == [*range(10)]
    assert [seed for _, seed in friends.jobs(False)[:10]] == [*range(10)]
    assert friends.jobs(False)[-1] == ("all", 0) and len(friends.jobs(False)) == 11
    assert rules.jobs(False) == [("1%", 0), ("0.5%", 0)]
    assert speed.jobs(False)[-3:] == [("command", 0), ("command", 1), ("command", 2)]
    assert len(speed.jobs(False)) == 5 * 3 and len(notebook.jobs(False)) == 1
    assert (chance.TRADES, chance.QUICK_BASKETS, notebook.ORDERS) == (12, 20000, 10000)


# chance


def test_the_shuffle_keeps_sizes_and_sales():
    B = market(3, 500, 60)[0].B
    S = chance.shuffled(B, 1)
    assert np.array_equal(np.diff(S.indptr), np.diff(B.indptr))
    assert np.array_equal(S.sum(axis=0), B.sum(axis=0))
    assert S.has_canonical_format and set(S.data) == {1.0}  # nothing twice in one basket
    assert (S != B).nnz > B.nnz / 2
    changed = np.asarray(abs(S - B).sum(axis=1)).ravel() > 0
    assert changed[:250].mean() > 0.9 and changed[250:].mean() > 0.9  # in both halves
    assert (chance.shuffled(B, 1) != S).nnz == 0 and (chance.shuffled(B, 2) != S).nnz > 0


def test_the_shuffle_trades_12_times_for_each_basket(monkeypatch):
    drawn = []
    real_rng = np.random.default_rng

    class Watch:
        def __init__(self, seed):
            self.rng = real_rng(seed)

        def integers(self, low, high, size):
            drawn.append((low, high, size))
            return self.rng.integers(low, high, size)

        def permutation(self, many):
            return self.rng.permutation(many)

    monkeypatch.setattr(chance.np.random, "default_rng", Watch)
    chance.shuffled(unit_rows(10), 0)
    # 60 trades of two of all ten baskets: each basket is in 12
    assert drawn == [(0, 10, (60, 2))]


def test_shown_pairs_are_the_nearest_and_none_twice():
    fair = np.concatenate([np.linspace(0, 12, 40), np.linspace(40, 60, 40), [400, 800]])
    chosen = chance.chosen_pairs(fair)
    assert len(chosen) == len(set(chosen)) == 30
    assert np.abs(fair[chosen[:10]] - 5).max() <= 1.7
    assert np.abs(fair[chosen[10:20]] - 50).max() <= 2.6
    assert {80, 81} <= set(chosen[20:])


def test_shuffled_baskets_meet_as_often_as_expected(made):
    data, _, out = made
    ways = read(out, "chance.csv")
    assert [(r["data"], r["seed"], r["way"]) for r in ways] == [
        (data, seed, way)
        for data, seed in (("real", "0"), ("shuffled", "1"), ("shuffled", "2"))
        for way in ("usual", "fair")
    ]
    pairs = all_pairs(data)
    assert all(int(r["pairs"]) == pairs for r in ways)
    fair = {(r["data"], r["seed"]): r for r in ways if r["way"] == "fair"}
    assert int(fair["real", "0"]["friends"]) > 10 > int(fair["shuffled", "1"]["friends"])
    sizes = read(out, "chance_sizes.csv")
    for data, seed in (("real", "0"), ("shuffled", "1")):
        here = [r for r in sizes if (r["data"], r["seed"]) == (data, seed)]
        assert [int(r["least"]) for r in here] == list(chance.LEASTS)
        assert sum(int(r["pairs"]) for r in here) <= pairs
    shuffled = [r for r in sizes if r["data"] == "shuffled"]
    together = sum(int(r["together"]) for r in shuffled)
    assert together == pytest.approx(sum(float(r["fair"]) for r in shuffled), rel=0.02)
    assert len(read(out, "chance_pairs.csv")) == 3 * 30


def test_the_usual_way_and_the_classes_against_a_second_count(made):
    data, _, out = made
    B = data.B
    top = popular(B, 1000)
    i, j = np.triu_indices(len(top), 1)
    count = together(B, top)[i, j]
    sold = sales(B)[top]
    usual = sold[i] * sold[j] / B.shape[0]
    model = fit(B)
    fair = expected(model, top)[i, j]
    size = np.diff(B.indptr)
    P = model.table(top)[:, np.searchsorted(model.sizes, size[size > 1])]  # basket by basket
    plain = (P @ P.T)[i, j]
    ways = {r["way"]: r for r in read(out, "chance.csv") if r["data"] == "real"}
    for way, E in (("usual", usual), ("fair", fair)):
        friend, stranger = classify(count, E)
        numbers = [int(ways[way][key]) for key in ("above", "friends", "strangers")]
        assert numbers == [np.sum(count > E), friend.sum(), stranger.sum()]
    assert np.sum(count > fair) != np.sum(count > plain)  # the correction shows in these numbers
    for r in read(out, "chance_sizes.csv")[: len(chance.LEASTS)]:
        least = int(r["least"])
        below = min([n for n in chance.LEASTS if n > least], default=np.inf)
        here = (fair >= least) & (fair < below)
        assert int(r["pairs"]) == here.sum()
        assert float(r["usual"]) == pytest.approx(usual[here].sum(), abs=1e-3)
        assert float(r["plain"]) == pytest.approx(plain[here].sum(), abs=1e-3)
        assert r["pairs"] == "0" or float(r["plain"]) > 1.01 * float(r["fair"])


# shops


def test_the_halves_do_not_overlap_and_two_directions_are_one_halving():
    B = unit_rows(1000)
    learn, new = common.halves(B, 0)
    assert not held(learn) & held(new) and len(held(learn) | held(new)) == 1000
    back_learn, back_new = common.halves(B, 1)
    assert held(back_learn) == held(new) and held(back_new) == held(learn)
    assert held(common.halves(B, 2)[0]) not in (held(learn), held(new))


def test_a_job_of_a_halving_uses_both_directions_and_a_part_keeps_new_baskets_apart():
    B = unit_rows(1000)
    both = list(shops.samples(B, "halves", 2))
    assert [d for d, _, _ in both] == [4, 5]
    assert held(both[0][1]) == held(both[1][2])
    ((direction, learn, new),) = shops.samples(B, "25%", 0)
    assert direction is None and learn.shape[0] == 250 and new.shape[0] == 375
    assert not held(learn) & held(new)


def test_mixing_by_chance_against_a_count_by_hand():
    owner = np.array([0, 0, 1, 1, -1])
    new = from_lists([[0, 1], [0, 2], [2, 3, 4], [0, 1, 2], [0, 4]], 5)
    # own products in the new baskets: 6 of shop 0, 4 of shop 1; four baskets hold two or more
    two, mixed, by_chance = shops.mixed_new(new, owner)
    assert (two, mixed) == (4, 2)
    assert by_chance == pytest.approx(3 * (1 - 0.6**2 - 0.4**2) + (1 - 0.6**3 - 0.4**3))
    assert shops.mixed_new(None, owner) == (None, None, None)
    assert shops.mixed_new(new, np.full(5, -1)) == (0, 0, 0.0)


def test_agreement_by_hand():
    first = np.array([0, 0, 0, 1, 1, -1, 1])
    second = np.array([1, 1, 0, 0, 0, 0, -1])
    # shop 0 of the first half is shop 1 of the second: products 0, 1, 3 and 4 keep their shop
    assert shops.agreement(first, second) == (6, 6, 5, 4)


def test_the_walk_gives_the_tree_of_the_package(made):
    B = made[0].B
    columns = np.sort(popular(B, 3000))
    walked = [cut for cut, *_ in shops.walk(B[:, columns], None)]
    tree = find_shops(B).tree
    assert len(tree) >= 3

    def seen(cut):
        return cut.path, cut.baskets, cut.candidates, cut.judged, cut.own, cut.accepted

    assert [seen(cut) for cut in walked] == [seen(cut) for cut in tree]


def test_new_baskets_follow_the_sides_of_a_cut():
    X = from_lists([[0, 1], [0, 1], [2, 3], [2, 3], [2, 3]] * 20, 4)
    side = np.array([False, False, True, True, True] * 20)
    new = from_lists([[0], [3], [1, 0], [2]], 4)
    assert shops.sides_of_new(X, side, new).tolist() == [False, True, False, True]


def test_mixing_is_counted_in_new_baskets_and_the_two_halves_are_compared(monkeypatch):
    rng = np.random.default_rng(0)
    B = from_lists([rng.choice(6, 3, replace=False).tolist() for _ in range(400)], 6)
    owners = [np.array([0, 0, 1, 1, -1, -1]), np.array([1, 1, 0, 0, 0, -1])]  # one for each half
    found = iter(SimpleNamespace(shares=np.array([0.5, 0.5]), owner=owner) for owner in owners)
    monkeypatch.setattr(shops, "find_shops", lambda learn, **_: next(found))
    monkeypatch.setattr(shops, "the_baskets", lambda quick: (B, list("abcdef")))
    files = shops.run("halves", 1, False)
    for row, direction, owner in zip(files["shops.csv"], (2, 3), owners, strict=True):
        learn, new = common.halves(B, direction)
        assert row[-3:] == shops.mixed_new(new, owner) != shops.mixed_new(learn, owner)
    # four own products in the first half, five in the second; products 0 to 3 keep their shop
    assert files["agreement.csv"] == [("halves", 1, 4, 5, 4, 4)]


def test_below_a_cut_the_new_baskets_go_to_their_own_side(made):
    learn, new = common.halves(made[0].B, 0)
    columns = np.sort(popular(learn, 3000))
    X, new = learn[:, columns], new[:, columns]
    walked = {cut.path: (side, part) for cut, _, side, part in shops.walk(X, new)}
    new_side = shops.sides_of_new(X, walked[""][0], new)
    for half in (0, 1):
        own, got = new[new_side == half], walked[str(half)][1]
        assert got.shape == own.shape and (got != own).nnz == 0


def test_one_chosen_start_for_every_group_and_its_numbers(made):
    _, _, out = made
    groups = defaultdict(list)
    for row in read(out, "cuts.csv"):
        groups[row["setting"], row["seed"], row["direction"], row["path"]].append(row)
    assert {setting for setting, *_ in groups} == set(shops.WITH_CUTS)
    for (setting, _, direction, path), rows in groups.items():
        assert [int(r["start"]) for r in rows] == list(range(len(rows)))
        (chosen,) = [r for r in rows if r["chosen"] == "1"]
        own = [(int(r["own_0"]), int(r["own_1"])) for r in rows]
        keys = [(min(pair) >= 10, sum(pair)) for pair in own]
        assert int(chosen["start"]) == keys.index(max(keys))
        assert all(r["judged"] == r["accepted"] == "" for r in rows if r["chosen"] == "0")
        assert (chosen["new_baskets"] == "") == (setting == "all")
        if setting == "shuffled":  # only the first cut, refused, and counted all the same
            assert path == "" and chosen["accepted"] == "0" and int(chosen["new_baskets"]) > 0
        if setting == "halves" and path == "":  # two shops: new baskets hardly mix them
            assert chosen["accepted"] == "1" and direction in ("0", "1")
            assert float(chosen["mixed"]) < 0.2 * float(chosen["mixed_by_chance"])


def test_shops_and_their_sizes_agree(made):
    data, _, out = made
    sizes = read(out, "shop_sizes.csv")
    for row in read(out, "shops.csv"):
        here = [
            r for r in sizes if all(r[key] == row[key] for key in ("setting", "seed", "direction"))
        ]
        assert len(here) == int(row["shops"])
        assert sum(float(r["share"]) for r in here) == pytest.approx(1, abs=1e-5)
        assert sum(int(r["own"]) for r in here) == int(row["own"])
        if row["setting"] == "all":
            assert int(row["shops"]) == 2 and int(row["baskets"]) == data.B.shape[0]
        if row["setting"] == "halves":
            assert int(row["mixed"]) < 0.2 * float(row["mixed_by_chance"])
    own = {(r["setting"], int(r["direction"])): int(r["own"]) for r in read(out, "shops.csv")
           if r["direction"]}  # fmt: skip
    for row in read(out, "agreement.csv"):
        first, second, both, same = (int(row[k]) for k in list(row)[2:])
        assert 0 < same <= both <= min(first, second)
        setting, seed = row["setting"], int(row["seed"])
        assert (first, second) == (own[setting, 2 * seed], own[setting, 2 * seed + 1])
    named = read(out, "own_products.csv")
    assert [(r["shop"], r["rank"]) for r in named] == [
        (s, str(k)) for s in "01" for k in range(1, 6)
    ]
    sold = Counter(data.B.indices.tolist())
    assert int(named[0]["sales"]) == sold[data.products.index(named[0]["product"])]


def test_the_forced_cut_learns_from_shuffled_baskets_and_tries_them_on_others(made, monkeypatch):
    B = made[0].B
    seen = []
    real = shops.cut_rows
    monkeypatch.setattr(shops, "cut_rows", lambda *two: seen.append(two) or real(*two))
    rows = shops.forced_cut(B, 1)
    ((learn, new),) = seen
    for part, half in zip((learn, new), common.halves(B, 2)):
        assert np.array_equal(np.diff(part.indptr), np.diff(half.indptr))
        assert np.array_equal(part.sum(axis=0), half.sum(axis=0)) and (part != half).nnz > 0
    assert {row[:4] for row in rows} == {("shuffled", 1, 2, "")}


def test_the_kind_of_baskets_of_each_shop_by_hand():
    B = from_lists([[0], [0, 2], [2], [1], [1, 2, 3]], 4)
    shop = np.array([0, 0, 0, 1, 1])
    owner = np.array([0, 1, -1, -1])
    # shop, baskets, median size, share with one product, own products, baskets without own ones
    assert shops.shop_facts(B, shop, owner, 3) == [
        (0, 3, 1.0, pytest.approx(2 / 3), 1, 1),
        (1, 2, 2.0, 0.5, 1, 0),
        (2, 0, None, None, 0, 0),
    ]


def test_the_aisles_of_own_products_by_hand():
    # 100 baskets in each shop. Product 0 is shop 0's own, 1 is shop 1's, 2 and 4 are sold in
    # both, 3 sells too little to be judged. Product 4 has an aisle that is no number.
    baskets = [[0] * (b < 50) + [2] * (b < 40) + [3] * (b < 5) + [4] for b in range(100)]
    baskets += [[1] * (b < 50) + [2] * (b < 40) + [4] for b in range(100)]
    B = from_lists(baskets, 5)
    shop = np.arange(200) >= 100
    owner = np.array([0, 1, -1, -1, -1])
    aisle = np.array(["7", "7", "12", "12", "unknown: x"])
    assert shops.aisle_rows(B, aisle, shop.astype(int), owner, 2) == [
        (7, 2, 0, 1),
        (7, 2, 1, 1),
        (12, 1, 0, 0),
        (12, 1, 1, 0),
    ]


def organic_case(monkeypatch, found):
    """Ten baskets, two shops, two organic products; the finder is replaced by `found`."""
    # 0 and 2 are organic; shop 0 owns 0 and 1, shop 1 owns 2 and 3; 4 is sold in both
    lists = [[0, 1], [0, 1, 4], [0, 4], [0], [1]] + [[2, 3], [2, 3], [2, 4], [0, 3, 4], [2]]
    B = from_lists(lists, 5)
    names = ["Organic Milk", "Milk", "Lemon, ORGANIC", "Tea", "Salt"]
    asked = []
    monkeypatch.setattr(shops, "find_shops", lambda rest: asked.append(rest.toarray()) or found)
    owner, shop = np.array([0, 0, 1, 1, -1]), np.repeat([0, 1], 5)
    return B, names, shop, owner, asked


def test_the_shops_without_the_organic_products_by_hand(monkeypatch):
    found = SimpleNamespace(shares=np.array([0.5, 0.5]))
    B, names, shop, owner, asked = organic_case(monkeypatch, found)

    def placed(found, rest):  # new shop 1: a basket with Milk; the third one goes wrong
        milk = rest[:, [0]].toarray().ravel()
        return np.stack([1 - milk, milk], axis=1)

    monkeypatch.setattr(shops, "place", placed)
    # Left are baskets 0, 1, 2 and 4 of shop 0 and all of shop 1 but the last. New shop 1 has
    # 0, 1 and 4: it is the old shop 0. Its own organic product 0 is in the baskets 0, 1, 2 and 8
    # that are left, twice in the new shop. Product 2 is in 5, 6 and 7, all in the new shop 0.
    assert shops.without_organic(B, names, shop, owner, 2) == [
        (0, 2, 1, 9, 4, 2, 2, 4, 3, 0.5),
        (1, 2, 1, 10, 5, 2, 2, 4, 4, 1.0),
    ]
    np.testing.assert_array_equal(asked[0], B.toarray()[:, [1, 3, 4]])


def test_a_shop_that_does_not_come_back_without_the_organic_products(monkeypatch):
    found = SimpleNamespace(shares=np.array([1.0]))
    B, names, shop, owner, _ = organic_case(monkeypatch, found)
    monkeypatch.setattr(shops, "place", lambda found, rest: np.ones((rest.shape[0], 1)))
    rows = shops.without_organic(B, names, shop, owner, 2)
    assert sorted(row[6:9] for row in rows) == [(1, 4, 0), (1, 4, 4)]
    names = list("abcde")  # nothing is organic, so nothing is hidden and no share can be told
    rows = shops.without_organic(B, names, shop, owner, 2)
    assert [(row[2], *row[4:6], row[-1]) for row in rows] == [(0, 0, 0, None)] * 2


def test_the_facts_and_aisles_of_all_baskets(made):
    data, _, out = made
    B = data.B
    own = find_shops(B).owner >= 0
    facts = read(out, "shop_facts.csv")
    sizes = {r["shop"]: r["own"] for r in read(out, "shop_sizes.csv") if r["setting"] == "all"}
    assert {r["shop"]: r["own"] for r in facts} == sizes
    assert sum(int(r["baskets"]) for r in facts) == B.shape[0]
    without = np.asarray(B[:, np.flatnonzero(own)].sum(axis=1)).ravel() == 0
    assert sum(int(r["no_own"]) for r in facts) == without.sum()
    ones = sum(float(r["one_product"]) * int(r["baskets"]) for r in facts)
    assert ones == pytest.approx(np.sum(np.diff(B.indptr) == 1), abs=0.01)
    rows = read(out, "aisles.csv")
    assert sorted({int(r["aisle"]) for r in rows}) == [*range(20)]
    for shop, number in sizes.items():  # every product has an aisle
        assert sum(int(r["own"]) for r in rows if r["shop"] == shop) == int(number)


def test_a_hidden_product_is_taken_from_the_finder_and_counted_in_the_new_baskets(monkeypatch):
    B = from_lists([[0, 1], [0, 2], [0], [0, 3], [1, 2]], 4)  # product 0 sells best
    new = from_lists([[0, 1], [0, 2], [0], [1, 2], [1], [2, 3]], 4)
    asked = []

    def finder(learn):
        asked.append(learn.toarray())
        return SimpleNamespace(shares=np.array([0.6, 0.4]))

    def placed(found, others):  # shop 0: the baskets with product 1, now in the first column
        with_1 = others[:, [0]].toarray().ravel()
        return np.stack([with_1, 1 - with_1], axis=1)

    monkeypatch.setattr(shops, "halves", lambda B, direction: (B[:4], new))
    monkeypatch.setattr(shops, "find_shops", finder)
    monkeypatch.setattr(shops, "place", placed)
    # shop 0 gets [1], [1, 2] and [1]; shop 1 gets [2] and [2, 3]; [0] holds nothing else
    assert shops.hidden(B, list("abcd"), 0) == [("a", 2, 0, 3, 1), ("a", 2, 1, 2, 1)]
    np.testing.assert_array_equal(asked[0], B[:4].toarray()[:, 1:])
    assert shops.hidden(B, list("abcd"), 4) == []  # there is no fifth product


def test_the_hidden_products_are_the_best_sellers(made):
    data, _, out = made
    rows = read(out, "hidden.csv")
    best = [data.products[j] for j in popular(data.B, shops.QUICK_HIDDEN)]
    assert list(dict.fromkeys(r["product"] for r in rows)) == best
    new = common.halves(data.B, 0)[1]
    others = np.diff(new.indptr) - np.asarray(new[:, popular(data.B, 1)].todense()).ravel()
    first = [r for r in rows if r["product"] == best[0]]
    assert [int(r["shop"]) for r in first] == list(range(int(first[0]["shops"])))
    assert sum(int(r["baskets"]) for r in first) == np.sum(others > 0)
    held = new[others > 0][:, popular(data.B, 1)].sum()
    assert sum(int(r["held"]) for r in first) == held > 0


# friends


def test_the_shops_never_see_the_baskets_the_pairs_are_counted_in(made, monkeypatch):
    B = made[0].B
    seen = {}

    def finder(learn):
        seen["learn"] = learn
        return find_shops(learn)

    def judged(counted, *more):
        seen["counted"] = counted
        return judge(counted, *more)

    monkeypatch.setattr(friends, "find_shops", finder)
    monkeypatch.setattr(friends, "judge", judged)
    friends.run("direction", 3, True)
    learn, counted = common.halves(B, 3)
    assert (seen["learn"] != learn).nnz == 0 and (seen["counted"] != counted).nnz == 0


def test_near_pairs_are_within_ten_percent_and_never_the_pair_itself():
    rng = np.random.default_rng(0)
    E = np.concatenate([rng.gamma(2, 20, 2000), [10_000.0]])  # the last one has nothing near
    rows = np.array([*range(0, 2000, 7), 2000])
    pair, near = friends.near_pairs(E, rows, rng)
    assert set(pair) <= set(rows[:-1]) and len(pair) > 9 * len(rows)
    assert all(count == friends.NEAR for count in Counter(pair.tolist()).values())
    assert np.all(np.abs(E[near] / E[pair] - 1) <= 0.1 + 1e-12)
    assert np.all(near != pair)


def test_kinds_add_up_and_agree_with_the_package(made):
    data, _, out = made
    rows = read(out, "friends.csv")
    number = {(r["setting"], r["seed"], r["least"], r["kind"]): int(r["pairs"]) for r in rows}
    names = ["friends", "rivals", *friends.TABLE]
    assert [r["kind"] for r in rows[: len(names)]] == names
    for run_of in (("direction", "0"), ("direction", "1"), ("all", "0")):
        count = {name: number[(*run_of, "0", name)] for name in names}
        assert all(number[(*run_of, "20", name)] <= count[name] for name in names)
        for side, (stays, mostly) in friends.SIDES.items():
            parts = (f"{side}: stay", f"{side}: {mostly}", f"{side}: partly shops")
            # no pair of these baskets turns into the opposite
            assert count[f"{side} at first sight"] == sum(count[part] for part in parts)
            assert count[stays] == count[f"{side}: stay"] + count[f"{side}: only with shops"]
    B = data.B
    table = judge(B, popular(B, 1000))  # without shops
    for side in friends.SIDES:
        assert number["all", "0", "0", f"{side} at first sight"] == np.sum(table["kind"] == side)
    for r in rows:
        assert int(r["same_aisle"]) <= int(r["pairs"])
        assert int(r["near_same_aisle"]) <= int(r["near"]) <= 10 * int(r["pairs"])
        assert (r["ratio"] == "") == (r["explained"] == "") == (r["pairs"] == "0")
        if r["ratio"] and r["kind"].startswith("friends at"):
            assert float(r["ratio"]) > 2
        if r["ratio_with_shops"] and r["kind"] == "rivals":
            assert float(r["ratio_with_shops"]) < 0.2


def hand_table(*rows):
    """A table of pairs from rows (first_sight, kind, together, expected, with_shops)."""
    names = ("first_sight", "kind", "together", "expected", "with_shops")
    table = {name: np.array(column) for name, column in zip(names, zip(*rows), strict=True)}
    return table | {"i": np.arange(len(rows)), "j": np.arange(len(rows)) + 1}


def test_the_pairs_judged_are_the_most_sold_of_the_counted_baskets(made, monkeypatch):
    learn, counted = common.halves(made[0].B, 3)
    monkeypatch.setattr(friends, "TOP", 100)
    assert not np.array_equal(popular(learn, 100), popular(counted, 100))  # the test can tell
    seen = []
    monkeypatch.setattr(
        friends, "judge", lambda B, top, share: seen.append(top) or judge(B, top, share)
    )
    friends.run("direction", 3, True)
    np.testing.assert_array_equal(seen[0], popular(counted, 100))


def test_similar_pairs_have_the_same_expected_number_without_the_shops():
    # The first pair is the only friend: expected 10, and 100 with the shops. Twelve pairs are
    # expected about as often, all in one aisle; thirteen are expected 100 times, in two aisles.
    table = hand_table(
        ("friends", "friends", 100, 10.0, 100.0),
        *[("neither", "neither", 10, 10.0, 1000.0)] * 12,
        *[("neither", "neither", 100, 100.0, 100.0)] * 13,
    )
    same = np.arange(26) <= 12
    same[0] = False
    rows = friends.kind_rows("all", 0, table, same, np.random.default_rng(0))
    (row,) = [r for r in rows if r[2:4] == (0, "friends: stay")]
    assert row[6:8] == (10, 10)


def test_the_rows_of_friends_csv_by_hand():
    table = hand_table(
        ("friends", "friends", 40, 10.0, 15.0),  # 4 times, 2.67 with the shops, 1/6 explained
        ("friends", "friends", 90, 30.0, 30.0),  # 3, 3, 0
        ("friends", "same shop", 50, 10.0, 40.0),  # 5, 1.25, 0.75
        ("friends", "friends", 100, 25.0, 40.0),  # 4, 2.5, 0.2
        ("strangers", "different shops", 0, 30.0, 0.0),  # 0, no ratio, 1
        ("strangers", "different shops", 2, 40.0, 2.0),  # 0.05, 1, 1
        ("neither", "friends", 24, 18.0, 6.0),  # new: 1.33, 4, -2
        ("friends", "partly shops", 33, 11.0, 20.0),
        ("strangers", "rivals", 0, 50.0, 40.0),
        ("neither", "rivals", 3, 10.0, 90.0),
        ("strangers", "partly shops", 7, 44.0, 25.0),
    )
    same = np.arange(11) % 2 == 0
    rows = friends.kind_rows("all", 0, table, same, np.random.default_rng(0))
    found = {(least, kind): rest for _, _, least, kind, *rest in rows}
    pairs = {kind: rest[0] for (least, kind), rest in found.items() if least == 0}
    assert pairs == {
        "friends": 4,
        "rivals": 2,
        "friends at first sight": 5,
        "friends: stay": 3,
        "friends: same shop": 1,
        "friends: partly shops": 1,
        "friends: only with shops": 1,
        "strangers at first sight": 4,
        "strangers: stay": 1,
        "strangers: different shops": 2,
        "strangers: partly shops": 1,
        "strangers: only with shops": 1,
    }
    # pairs, in one aisle, then the three medians (the means would be others)
    assert found[0, "friends: stay"][:2] == [3, 1]
    typical = {key: rest[4:7] for key, rest in found.items()}
    assert typical[0, "friends: stay"] == pytest.approx([4, 40 / 15, 1 / 6])
    assert found[20, "friends: stay"][:2] == [2, 0]  # expected 20 or more without the shops
    assert typical[20, "friends: stay"] == pytest.approx([3.5, 2.75, 0.1])
    # with_shops 0 has no ratio with the shops, but counts for the others
    assert typical[0, "strangers: different shops"] == pytest.approx([0.025, 1, 1])
    assert typical[0, "friends: only with shops"] == pytest.approx([24 / 18, 4, -2])
    assert found[20, "strangers: only with shops"] == [0, 0, 0, 0, None, None, None, 0, 0, 0, None]
    # sums of together, expected and with_shops; the share still over the limit with the shops
    sums = {kind: rest[7:] for (least, kind), rest in found.items() if least == 0}
    assert sums["friends: stay"] == [230, 65, 85, 1]  # 40 > 30, 90 > 60, 100 > 80
    assert sums["friends at first sight"] == [313, 86, 145, 0.6]  # not 50 > 80, not 33 > 40
    assert sums["friends: partly shops"] == [33, 11, 20, 0]
    assert sums["rivals"] == [3, 60, 130, 1]  # under a fifth: 0 of 40, 3 of 90
    assert sums["strangers at first sight"] == [9, 164, 67, 0.25]  # only 0 of 40


def test_the_seven_lists_by_hand():
    table = hand_table(
        ("strangers", "rivals", 1, 50.0, 40.0),
        ("neither", "rivals", 3, 10.0, 90.0),
        ("neither", "rivals", 4, 10.0, 100.0),
        ("strangers", "different shops", 0, 70.0, 2.0),
        ("strangers", "partly shops", 5, 90.0, 60.0),
        ("strangers", "different shops", 1, 60.0, 1.0),
        ("friends", "same shop", 80, 9.0, 60.0),
        ("friends", "same shop", 95, 8.0, 70.0),
        ("friends", "friends", 70, 7.0, 8.0),
        ("neither", "friends", 75, 60.0, 20.0),
        ("friends", "partly shops", 500, 200.0, 280.0),
    )
    same = np.arange(11) == 2
    names = [f"p{n}" for n in range(12)]
    lists = defaultdict(list)
    for title, _, first, *_ in friends.named_rows(table, same, names):
        lists[title].append(int(first[1:]))
    assert lists == {
        "never": [4, 3, 5, 0],
        "rivals": [2, 1, 0],
        "rivals apart": [1, 0],
        "new rivals": [2, 1],
        "different shops": [3, 5],
        "friends": [9, 8],
        "same shop": [7, 6],
    }


def test_named_pairs_come_in_order_with_their_aisles(made):
    data, _, out = made
    rows = read(out, "named_pairs.csv")
    column = {name: j for j, name in enumerate(data.products)}
    aisle = friends.aisles(data.products)
    lists = defaultdict(list)
    for r in rows:
        lists[r["list"]].append(r)
        one, other = column[r["product_1"]], column[r["product_2"]]
        assert int(r["same_aisle"]) == int(aisle[one] == aisle[other])
        assert int(r["together"]) == int(data.B[:, [one]].multiply(data.B[:, [other]]).sum())
    assert {"never", "different shops", "friends"} <= set(lists)
    value = {"never": "expected", "different shops": "expected", "friends": "together"}
    value |= {"rivals": "with_shops", "new rivals": "with_shops", "same shop": "together"}
    for title, here in lists.items():
        assert [int(r["rank"]) for r in here] == list(range(1, len(here) + 1))
        assert len(here) <= friends.LISTED
        if title in value:
            found = [float(r[value[title]]) for r in here]
            assert found == sorted(found, reverse=True)
    assert all(r["same_aisle"] == "0" for r in lists["rivals apart"])
    strange = {"rivals", "different shops", "partly shops", "friends"}
    assert all(r["kind"] in strange for r in lists["never"])


def test_the_squares(made):
    data, _, out = made
    rows = read(out, "square.csv")
    for picture in ("most sold", "by shop"):
        assert sum(r["picture"] == picture for r in rows) == 60 * 59 // 2
    assert all(int(r["row"]) < int(r["column"]) for r in rows)
    top = popular(data.B, 60)
    count = data.B[:, [top[0]]].multiply(data.B[:, [top[1]]]).sum()
    table = judge(data.B, top[:2])
    assert float(rows[0]["ratio"]) == pytest.approx(count / table["expected"][0], abs=0.01)
    products = read(out, "square_products.csv")
    assert len(products) == 120 and all(0.49 <= float(r["share"]) <= 1 for r in products)
    by_shop = [r["shop"] for r in products if r["picture"] == "by shop"]
    assert by_shop[:40] == ["0"] * 20 + ["1"] * 20


def test_a_cell_of_the_square_is_the_right_pair_of_the_table():
    judged = [7, 3, 9]  # the table lists (7, 3), (7, 9), (3, 9)
    table = {
        "together": np.array([2, 4, 6]),
        "expected": np.array([1.0, 1.0, 1.0]),
        "with_shops": np.array([2.0, 0.0, 3.0]),
        "kind": np.array(["friends", "rivals", "neither"]),
    }
    rows = friends.square_rows("p", [9, 7, 3], table, judged)
    assert rows == [
        ("p", 0, 1, "4.000", None, "rivals"),
        ("p", 0, 2, "6.000", "2.000", "neither"),
        ("p", 1, 2, "2.000", "1.000", "friends"),
    ]


def test_own_products_outside_the_most_sold_are_judged_too(made):
    B = made[0].B
    found = find_shops(B)
    share = friends.place(found, B)
    top = popular(B, 30)  # fewer than the pictures need
    table = judge(B, top, share)
    squares, products = friends.square_files(B, found.owner, share, top, table)
    assert len(squares) == 2 * 1770 and len(products) == 120


# rules, notebook, speed


def two_shops_with_known_rules():
    """(baskets, names): two shops; in shop 0, A -> B is a rule by the shop alone, C -> D is not.

    In every 20 baskets of shop 0, A and B are in 10 each and both in 4 (lift 0.8 there, 1.6
    over all), C and D in 10 each and both in 7 (lift 1.4 there).
    """
    rng = np.random.default_rng(0)
    a, b = [n < 10 for n in range(20)], [n < 4 or 10 <= n < 16 for n in range(20)]
    c = [n % 2 == 0 for n in range(20)]
    d = [n % 2 == 0 and n < 14 or n in (1, 3, 5) for n in range(20)]
    baskets = []
    for n in range(2000):
        shop = n % 2
        first = 4 + 15 * shop  # 15 products of each shop, taken by chance
        basket = [first + j for j in np.flatnonzero(rng.random(15) < 0.3).tolist()]
        if shop == 0:
            k = (n // 2) % 20
            basket += [j for j, has in enumerate((a[k], b[k], c[k], d[k])) if has]
        baskets.append(basket)
    return from_lists(baskets, 34), [*"ABCD", *(f"p{n}" for n in range(30))]


def test_a_rule_by_the_shop_alone_is_told_apart(monkeypatch):
    B, names = two_shops_with_known_rules()
    lists = [B.indices[a:b].tolist() for a, b in zip(B.indptr[:-1], B.indptr[1:])]
    asked = []
    real = rules.rules_of
    monkeypatch.setattr(rules, "rules_of", lambda *three: asked.append(three[2]) or real(*three))
    monkeypatch.setattr(rules, "the_baskets", lambda quick: (B, names))
    monkeypatch.setattr(rules, "basket_lists", lambda quick: lists)
    files = rules.run("1%", 0, False)
    assert asked == [rules.CONFIDENCE] == [0.2]
    ((_, _, total, still, gone),) = files["rules.csv"]
    assert total == still + gone and gone > 0 and still > 0
    listed = {(row[1], row[3], row[4]): row for row in files["rules_named.csv"]}
    by_shop, real_rule = listed["gone", "A", "B"], listed["still", "C", "D"]
    assert by_shop[6] == pytest.approx(1.6, abs=0.01) and by_shop[8] == pytest.approx(0.8, abs=0.01)
    assert real_rule[6] == pytest.approx(2.8, abs=0.01)
    assert real_rule[8] == pytest.approx(1.4, abs=0.01)


def test_a_pair_of_the_notebook_is_counted_by_both_of_its_products():
    names = sorted({name for pair in notebook.PAIRS for name in pair} | {"Banana", notebook.BAG})
    baskets = []
    for n, pair in enumerate([*notebook.PAIRS, ("Banana", notebook.BAG)]):
        columns = [names.index(name) for name in pair]
        baskets += [columns] * (n + 2) + [columns[:1]] * 7 + [columns[1:]] * 3
    B = from_lists(baskets, len(names))
    lists = [B.indices[a:b].tolist() for a, b in zip(B.indptr[:-1], B.indptr[1:])]
    mine = {what: number for _, what, _, number in notebook.text_rows(B, names, lists)}
    for pair in [*notebook.PAIRS, ("Banana", notebook.BAG)]:
        here = sum({names.index(name) for name in pair} <= set(basket) for basket in lists)
        assert mine["baskets with " + " + ".join(pair)] == here > 0


def test_a_rule_that_is_only_the_shop_is_not_still_there():
    shop = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    left = np.array([1, 1, 0, 0, 0, 0, 0, 0], bool)
    right = np.array([1, 0, 1, 0, 0, 0, 0, 0], bool)
    # over all baskets the lift is 2, inside shop 0 it is 1
    assert rules.in_main_shop(left, right, np.eye(2)[shop]) == (0, 1.0)
    assert rules.in_main_shop(left, right, np.eye(2)[1 - shop]) == (1, 1.0)
    B = from_lists([[0, 1], [0], [1, 2]], 3)
    assert rules.holding(B, (0, 1)).tolist() == [True, False, False]
    assert rules.least_count(0.01, 10000) == 100 and rules.least_count(0.005, 131209) == 657
    assert rules.least_count(0.01, 60) == rules.least_count(0.002, 1) == 2  # never a set of one


def test_a_basket_counts_in_every_shop_by_its_share():
    share = np.array([[1, 0], [1, 0], [0.5, 0.5], [0.5, 0.5], [0, 1], [0, 1]])
    left = np.array([1, 0, 1, 0, 1, 0], bool)
    right = np.array([1, 1, 1, 0, 0, 0], bool)
    # in shop 0: 3 baskets, 1.5 with the left side, 2.5 with the right side, 1.5 with both
    main, lift = rules.in_main_shop(left, right, share)
    assert main == 0 and lift == pytest.approx(1.5 * 3 / (1.5 * 2.5))


def test_the_rules_add_up(made):
    data, _, out = made
    totals = {r["support"]: r for r in read(out, "rules.csv")}
    named = read(out, "rules_named.csv")
    column = {name: j for j, name in enumerate(data.products)}
    for support, r in totals.items():
        assert int(r["still"]) + int(r["gone"]) == int(r["rules"]) > 0
        here = [n for n in named if n["support"] == support]
        assert sum(n["list"] == "still" for n in here) == min(int(r["still"]), 8)
        for n in here:
            assert (float(n["lift_in_shop"]) > 1) == (n["list"] == "still")
            assert float(n["lift"]) > 1
            products = [column[x] for side in ("left", "right") for x in n[side].split(" + ")]
            assert int(n["together"]) == rules.holding(data.B, products).sum()
    assert int(totals["1%"]["sets"]) <= int(totals["0.5%"]["sets"])


def test_only_rules_with_a_lift_above_one_are_checked(made, monkeypatch):
    held_back = ((0,), (1,), 5, 0.5, 0.9)  # left, right, count, confidence, lift
    checked = ((2,), (3,), 4, 0.5, 1.1)
    monkeypatch.setattr(rules, "rules_of", lambda *_: [held_back, checked])
    monkeypatch.setattr(rules, "in_main_shop", lambda *_: (0, 1.5))
    files = rules.run("1%", 0, True)
    assert files["rules.csv"][0][2:] == (1, 1, 0)
    assert [row[5] for row in files["rules_named.csv"]] == [4]


def test_the_notebook_takes_the_first_orders(made, monkeypatch):
    B, names = made[0].B, made[0].products
    first = int(B[0].indices[0])
    monkeypatch.setattr(notebook, "ORDERS", 2000)  # few orders would make any set frequent
    monkeypatch.setattr(notebook, "SINGLES", {names[first]: 0})
    rows = notebook.run("first orders", 0, True)["notebook.csv"]
    mine = {what: number for _, what, _, number in rows}
    assert mine[f"baskets with {names[first]}"] == B[:2000, [first]].sum()


def test_the_notebook_and_the_speed_count_the_same_sets(made):
    _, _, out = made
    mine = {(r["support"], r["what"]): r["mine"] for r in read(out, "notebook.csv")}
    assert mine["0.020000", "smallest count"] == "120"
    found = {(r["support"], r["method"]): int(r["found"]) for r in read(out, "speed.csv")}
    assert found["0.020000", "FP-Growth"] == int(mine["0.020000", "frequent sets"])
    for support in ("0.020000", "0.010000"):
        assert 0 < found[support, "matrix"] <= found[support, "FP-Growth"]


def test_a_quick_run_on_a_very_small_file_ends_soon(tmp_path, monkeypatch):
    data, _ = market(1000, 60, 600, shops=(0.6, 0.4), own=0.5)
    with open(tmp_path / "order_products.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["order_id", "product_id"])
        writer.writerows(zip(*data.B.nonzero()))
    with open(tmp_path / "products.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["product_id", "product_name", "aisle_id"])
        writer.writerows((j, name, aisle_of(j)) for j, name in enumerate(data.products))
    monkeypatch.setenv("BASKETS_DATA", str(tmp_path))
    forget_baskets()
    names = ",".join(module.NAME for module in MODULES)
    argv = ["--data", str(tmp_path), "--only", names, "--quick", "--processes", "1"]
    start = time.perf_counter()
    try:
        assert run.main([*argv, "--out", str(tmp_path / "out")]) == 0
    finally:
        forget_baskets()
    assert time.perf_counter() - start < 60


def test_the_command_is_timed_as_a_user_runs_it(made, monkeypatch, capsys):
    data, folder, out = made
    (row,) = read(out, "command.csv")
    assert float(row["seconds"]) > 0
    calls = []
    monkeypatch.setattr(common, "real_files", lambda: (folder / "a.csv", folder / "p.csv"))
    monkeypatch.setattr(speed, "real_files", common.real_files)
    monkeypatch.setattr(speed.cli, "main", lambda argv: calls.append(argv) or print("said"))
    assert speed.run("command", 7, False)["command.csv"][0][0] == 7
    assert calls == [[str(folder / "a.csv"), "--basket", "order_id", "--product", "product_id",
                      "--names", str(folder / "p.csv")]]  # fmt: skip
    assert capsys.readouterr().out == ""  # what the command says is not shown
    monkeypatch.setattr(speed.cli, "main", lambda argv: 2)
    with pytest.raises(RuntimeError, match="ended with 2"):
        speed.run("command", 0, False)


def test_the_matrix_counts_sets_of_one_and_two():
    B = from_lists([[0, 1, 2]] * 3 + [[0, 3]] * 2 + [[1]], 4)
    # in three baskets or more: 0, 1, 2 and the three pairs among them
    assert speed.pairs_by_matrix(B, 3) == 6
    assert speed.pairs_by_matrix(B, 4) == 2


# What may stand in results/


def is_number(text):
    try:
        return float(text) is not None
    except ValueError:
        return False


def not_allowed(folder):
    """What in a folder of results goes beyond counts, sums, times and a few names."""
    known = {}
    for name in run.REAL + run.MADE_UP:
        if importlib.util.find_spec(name):
            known |= importlib.import_module(name).FILES
    wrong, names = [], set()
    for path in sorted(folder.glob("*")):
        if path.name in ("figures", "summary.md"):  # made from the files checked here
            continue
        if path.name == "setup.json":
            text = path.read_text(encoding="utf-8")
            wrong += [f"a path in {path.name}" for mark in (":\\", "/", "Users") if mark in text]
            continue
        if path.name not in known:
            wrong.append(f"unknown file {path.name}")
            continue
        rows = read(folder, path.name)
        if rows and list(rows[0]) != list(known[path.name]):
            wrong.append(f"other columns in {path.name}")
        if len(rows) > MOST_ROWS.get(path.name, 20000):
            wrong.append(f"too many rows in {path.name}")
        if path.name == "aisles.csv" and not all(map(is_number, (r["aisle"] for r in rows))):
            wrong.append("aisles.csv holds more than numbers of aisles")
        texts = {part for r in rows for cell in r.values() for part in cell.split(" + ")}
        names |= {
            text for text in texts if text and not is_number(text)
        }  # words like "rivals", too
    if len(names) > NAMES_ALLOWED:
        wrong.append(f"{len(names)} names of products")
    return wrong


def test_results_hold_only_what_is_allowed(made):
    assert not_allowed(made[2]) == []
    assert not_allowed(PROJECT / "results") == []  # empty before the full run


def test_the_check_of_the_results_sees_what_is_not_allowed(tmp_path):
    (tmp_path / "aisles.csv").write_text("aisle,judged,shop,own\nbakery,1,0,0\n", encoding="utf-8")
    (tmp_path / "baskets.csv").write_text("order_id,product_id\n1,2\n", encoding="utf-8")
    header = ",".join(shops.FILES["own_products.csv"])
    rows = "".join(f"0,1,product {n},1\n" for n in range(301))
    (tmp_path / "own_products.csv").write_text(f"{header}\n{rows}", encoding="utf-8")
    assert not_allowed(tmp_path) == [
        "aisles.csv holds more than numbers of aisles",
        "unknown file baskets.csv",
        "too many rows in own_products.csv",
        "302 names of products",
    ]
