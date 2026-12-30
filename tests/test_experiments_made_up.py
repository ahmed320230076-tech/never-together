"""The experiments on made-up markets: sizes, seeds, the quick run and numbers found by hand."""

import csv

import numpy as np
import pytest

import null
import opponents
import planted
import run
from nevertogether.baskets import matrix
from nevertogether.market import Truth, market, right_share
from nevertogether.pairs import judge
from nevertogether.shops import find_shops

NAMES = "planted,opponents,null"
MODULES = (planted, opponents, null)


def read_rows(folder, name):
    with open(folder / f"{name}.csv", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


@pytest.fixture(scope="module")
def quick(tmp_path_factory):
    out = tmp_path_factory.mktemp("quick")
    assert run.main(["--quick", "--only", NAMES, "--processes", "1", "--out", str(out)]) == 0
    return out


def test_the_sizes_and_seeds_of_the_full_and_of_the_quick_run():
    assert [len(m.jobs(False)) for m in MODULES] == [11 * 50, 9 * 20, 4 * 100]
    assert [len(m.jobs(True)) for m in MODULES] == [2 * 2, 1 * 2, 2 * 2]
    for module, many in zip(MODULES, (50, 20, 100)):
        for is_quick in (True, False):
            seeds = {seed for _, seed in module.jobs(is_quick)}
            assert seeds == set(range(1000, 1000 + (2 if is_quick else many)))


def test_every_setting_changes_one_thing_of_the_middle():
    middle = planted.parameters("middle", False)
    assert middle == {
        "baskets": 20000,
        "products": 600,
        "shops": (0.5, 0.3, 0.2),
        "own": 0.5,
        "tastes": 4,
        "strength": 1.0,
        "rivals": 10,
        "friends": 10,
    }
    wanted = {
        "middle": None,
        "1 shop": ("shops", (1.0,)),
        "2 shops": ("shops", (0.6, 0.4)),
        "5 shops": ("shops", (0.2, 0.2, 0.2, 0.2, 0.2)),
        "small third shop": ("shops", (0.6, 0.3, 0.1)),
        "10% own": ("own", 0.1),
        "20% own": ("own", 0.2),
        "30% own": ("own", 0.3),
        "no tastes": ("strength", 0.0),
        "strong tastes": ("strength", 2.0),
        "5,000 baskets": ("baskets", 5000),
    }
    assert list(planted.SETTINGS) == list(wanted)
    for setting, change in wanted.items():
        values = planted.parameters(setting, False)
        changed = [(key, value) for key, value in values.items() if value != middle[key]]
        assert changed == ([change] if change else [])
    assert opponents.SETTINGS == tuple(n for n in wanted if n not in ("1 shop", "5,000 baskets"))
    assert list(null.SETTINGS) == [
        "one shop, no tastes",
        "one shop",
        "one shop, strong tastes",
        "three shops, no tastes",
    ]
    for setting in null.SETTINGS:
        values = null.parameters(setting, False)
        assert (values["rivals"], values["friends"], values["baskets"]) == (0, 0, 20000)
        assert len(values["shops"]) == (3 if setting.startswith("three") else 1)
        strength = 0.0 if "no tastes" in setting else 2.0 if "strong" in setting else 1.0
        assert values["strength"] == strength


def test_one_and_two_processes_give_the_same_files(quick, tmp_path):
    argv = ["--quick", "--only", NAMES, "--processes", "2", "--out", str(tmp_path)]
    assert run.main(argv) == 0
    for module in MODULES:
        for file, columns in module.FILES.items():
            text = (quick / file).read_bytes()
            assert text == (tmp_path / file).read_bytes()
            assert text.decode().splitlines()[0] == ",".join(columns)


def test_the_rows_of_the_quick_run(quick):
    rows = read_rows(quick, "planted")
    assert [r["finder"] for r in rows] == ["both", "pairs only", "random only"] * 4
    for row in rows:
        assert float(row["largest"]) <= float(row["right"]) + 1e-9 or int(row["shops"]) > 1
        assert (row["rivals"] == "") == (row["finder"] != "both")
        assert (row["other_friends_true"] == "") == (row["finder"] != "both")
        if row["finder"] == "both":
            assert row["planted_rivals"] == row["planted_friends"] == "10"
            assert 0 <= int(row["rivals"]) <= 10 and 0 <= int(row["friends"]) <= 10
    (one, *_) = [r for r in rows if r["setting"] == "1 shop"]
    assert (one["true_shops"], one["shops"], one["right"]) == ("1", "1", "1.000000")
    assert one["other_rivals"] == one["other_rivals_true"]

    rows = read_rows(quick, "opponents")
    assert len(rows) == 2 * 9 and {r["true_shops"] for r in rows} == {"3"}
    assert [r["method"] for r in rows[:9]] == [r["method"] for r in rows[9:]]
    finders = ("mixture, number by BIC", "never-together")
    assert tuple(r["method"] for r in rows[7:9]) == finders
    assert all(0 < float(r["right"]) <= 1 and 0 < float(r["right_own"]) <= 1 for r in rows)
    for row in rows:  # these two are not told the number of shops
        assert (row["right_number"] in ("0", "1")) == (row["method"] in finders)
        assert (row["right_number"] == "") == (row["method"] not in finders)

    for row in read_rows(quick, "null"):
        if row["setting"] == "three shops, no tastes":  # all that is found there is invented
            assert row["friends_true"] == row["rivals_true"] == "0"
            assert int(row["strangers_without"]) > 0
        else:  # one shop: knowing it changes nothing
            assert row["friends"] == row["friends_without"] == row["friends_true"]
            assert row["rivals"] == row["rivals_true"]


def test_right_shares_by_hand():
    # Product 0 is sold in shop 0 only, product 1 in shop 1 only, product 2 in both.
    sold = np.array([[True, False, True], [False, True, True]])
    B = matrix([0, 1, 2, 3, 4, 5], [0, 0, 2, 1, 1, 1], (6, 3))
    truth = Truth(np.array([0, 0, 1, 1, 1, 1]), None, sold, [], [])
    found = np.array([1, 1, 1, 0, 0, 2])  # found shop 1 stands for 0, found shop 0 for 1
    right, right_own = planted.right_shares(B, found, truth)
    assert right == pytest.approx(4 / 6) == right_share(found, truth.shop)
    assert right_own == pytest.approx(4 / 5)  # basket 2 holds only the shared product

    nothing = Truth(truth.shop, None, np.ones((2, 3), bool), [], [])
    assert planted.right_shares(B, found, nothing)[1] is None


def test_planted_and_other_pairs_by_hand():
    table = {
        "i": np.array([0, 0, 1, 2]),
        "j": np.array([1, 2, 3, 3]),
        "kind": np.array(["rivals", "rivals", "friends", "rivals"]),
    }
    # (1, 0) is the pair (0, 1); (1, 3) is planted but not called a rival.
    assert planted.called(table, [(1, 0), (3, 1)], "rivals") == (1, 2)
    assert planted.called(table, [(3, 1)], "friends") == (1, 0)


def test_the_true_shops_are_given_as_shares_of_0_and_1(monkeypatch):
    seen, real = [], planted.judged

    def spy(B, share):
        seen.append((share, real(B, share)))
        return seen[-1][1]

    monkeypatch.setattr(planted, "judged", spy)
    rows = planted.run("middle", 1000, True)["planted.csv"]
    values = planted.parameters("middle", True)
    data, truth = market(1000, **values)
    share_true, table_true = seen[0]
    np.testing.assert_array_equal(share_true, np.eye(3)[truth.shop])
    share_found, table = seen[1]
    assert len(seen) == 2 and not np.array_equal(share_found, share_true)
    row = dict(zip(planted.FILES["planted.csv"], rows[0]))
    right, right_own = planted.right_shares(data.B, share_found.argmax(axis=1), truth)
    assert (row["right"], row["right_own"]) == (right, right_own) and right != right_own
    for name, pairs in (("rivals", truth.rivals), ("friends", truth.friends)):
        keys = {frozenset(pair) for pair in pairs}
        for which, column in ((table, f"other_{name}"), (table_true, f"other_{name}_true")):
            named = np.flatnonzero(which["kind"] == name)
            other = [k for k in named if frozenset((which["i"][k], which["j"][k])) not in keys]
            assert row[column] == len(other)
        hits = sum(frozenset((i, j)) in keys for i, j, k in zip(*ijk(table)) if k == name)
        assert row[name] == hits
    every = judge(data.B, np.arange(200), share_true)
    np.testing.assert_array_equal(every["kind"], table_true["kind"])


def ijk(table):
    return table["i"], table["j"], table["kind"]


def test_each_finder_starts_in_its_own_way(monkeypatch):
    asked, real = [], planted.find_shops

    def spy(B, **rule):
        asked.append(rule)
        return real(B, **rule)

    monkeypatch.setattr(planted, "find_shops", spy)
    planted.run("middle", 1000, True)
    # the package's own rule: nothing but the starts is changed
    assert asked == [{"kinds": ("pair", "random")}, {"kinds": ("pair",)}, {"kinds": ("random",)}]


def test_every_method_sorts_every_basket():
    data, truth = market(1000, 600, 100, shops=(0.5, 0.3, 0.2), own=0.5)
    B, kept = opponents.cleaned(data.B, truth)
    out = list(opponents.methods(B, 3, 2))
    sorted_ = {name: label for name, label, _ in out}
    assert [found for _, _, found in out][:-2] == [None] * 7
    assert out[-2][2] == len(np.unique(out[-2][1])) or out[-2][2] <= 8
    assert out[-1][2] == len(find_shops(B).shares)
    assert list(sorted_) == [
        "k-means",
        "k-means, rare products count more",
        "topic model",
        "topic model, one topic for a basket",
        "co-clustering",
        "co-clustering, rare products count more",
        "mixture",
        "mixture, number by BIC",
        "never-together",
    ]
    for label in sorted_.values():
        assert label.shape == kept.shop.shape and label.min() >= 0 and label.max() < 3


def test_the_other_methods_get_a_fair_start():
    data, truth = market(1000, 1500, 200, shops=(0.5, 0.5), own=0.5, strength=0.0)
    B, truth = opponents.cleaned(data.B, truth)
    # on an easy market k-means is right, which it is only with the baskets scaled a second time
    assert planted.right_shares(B, opponents.kmeans(B, 2), truth)[0] > 0.9


def test_the_plain_mixture_finds_easy_shops_and_their_number():
    data, truth = market(1000, 3000, 200, shops=(0.5, 0.3, 0.2), own=0.5, strength=0.0)
    B, truth = opponents.cleaned(data.B, truth)
    likely, label = opponents.plain_mixture(B, 3)
    assert planted.right_shares(B, label, truth)[0] > 0.85
    # more starts can only be likelier, and more groups fit better
    assert likely >= opponents.plain_mixture(B, 3, 1)[0]
    assert likely > opponents.plain_mixture(B, 2)[0]
    label, groups = opponents.mixture_by_bic(B)
    assert groups == 3 and planted.right_shares(B, label, truth)[0] > 0.85


def test_the_likelihood_of_a_mixture_by_hand():
    B = matrix([0, 0, 1], [0, 1, 1], (2, 2))  # {0, 1} and {1}
    theta, shares = np.array([[0.5, 0.5], [0.1, 0.9]]), np.array([0.4, 0.6])
    first = 0.4 * 0.5 * 0.5 + 0.6 * 0.1 * 0.9
    second = 0.4 * 0.5 + 0.6 * 0.9
    likely = opponents.log_likelihood(B, theta, shares)
    assert likely == pytest.approx(np.log(first) + np.log(second))


def test_bic_charges_every_group_for_its_free_numbers(monkeypatch):
    B = matrix(range(100), [0] * 100, (100, 11))
    # one more group costs (10 + 1) ln 100 = 50.7, and 2 log-likelihood pays for it
    for gain, wanted in ((25, 1), (26, 8)):
        fit = lambda B, groups, starts, gain=gain: (gain * groups, groups)  # noqa: E731
        monkeypatch.setattr(opponents, "plain_mixture", fit)
        assert opponents.mixture_by_bic(B) == (wanted, wanted)


def test_the_topic_model_has_up_to_100_passes_and_stops_when_settled(monkeypatch):
    made = []

    class Model(opponents.LatentDirichletAllocation):
        def fit_transform(self, X, y=None):
            made.append(self)
            return super().fit_transform(X)

    monkeypatch.setattr(opponents, "LatentDirichletAllocation", Model)
    data, _ = market(1000, 600, 100, shops=(0.5, 0.5), own=0.5)
    opponents.topic_model(data.B, 2, opponents.PASSES)
    (model,) = made
    assert (model.max_iter, model.evaluate_every, model.perp_tol) == (100, 10, 0.01)
    assert model.n_iter_ < 100  # it has settled before


def test_the_number_of_shops_of_never_together_is_told(monkeypatch):
    def stand_in(B, shops, passes):
        for name, found in (("told", None), ("never-together", 3), ("never-together", 2)):
            yield name, np.zeros(B.shape[0], int), found

    monkeypatch.setattr(opponents, "methods", stand_in)
    rows = opponents.run("2 shops", 1000, True)["opponents.csv"]
    assert [row[-1] for row in rows] == [None, 0, 1]


def test_unsold_products_and_empty_baskets_are_dropped():
    B = matrix([0, 0, 2], [0, 2, 2], (3, 4))  # basket 1 is empty, products 1 and 3 never sold
    sold = np.array([[True, False, True, True], [False, True, False, True]])
    truth = Truth(np.array([0, 1, 1]), np.array([3, 4, 5]), sold, [], [])
    left, kept = opponents.cleaned(B, truth)
    assert left.toarray().tolist() == [[1, 1], [0, 1]]
    assert kept.shop.tolist() == [0, 1] and kept.taste.tolist() == [3, 5]
    assert kept.sold.tolist() == [[True, True], [False, False]]
    np.testing.assert_allclose(opponents.rare_count_more(left).toarray()[1], [0, np.log(2 / 2)])
    assert opponents.rare_count_more(left)[0, 0] == pytest.approx(np.log(2))


def test_opponents_are_told_the_number_of_shops_on_5000_baskets(monkeypatch):
    told = []

    def stand_in(B, shops, passes):
        told.append((B.shape[0], shops, passes))
        yield "x", np.zeros(B.shape[0], int), None

    monkeypatch.setattr(opponents, "methods", stand_in)
    ((row,),) = opponents.run("5 shops", 1000, False).values()
    assert told == [(5000, 5, 100)]
    assert row[3:5] == (5, 1) and row[6] == pytest.approx(row[5])
    opponents.run("2 shops", 1000, True)
    assert told[1] == (3000, 2, 5)


def test_the_counts_without_shops_of_null(monkeypatch):
    # The finder is made blind (one shop), so the found shops and the true ones give two answers.
    real = null.find_shops
    monkeypatch.setattr(null, "find_shops", lambda B: real(B, fewest=10**9))
    ((row,),) = null.run("three shops, no tastes", 1000, True).values()
    row = dict(zip(null.FILES["null.csv"], row))
    data, _ = market(1000, **null.parameters("three shops, no tastes", True))
    plain = judge(data.B, np.arange(200))
    assert row["friends_without"] == np.sum(plain["kind"] == "friends")
    assert row["strangers_without"] == np.sum(plain["kind"] == "strangers") > 0
    assert row["true_shops"] == 3 and row["shops"] == 1
    assert row["friends"] == row["friends_without"] > row["friends_true"] == 0
    assert row["rivals"] == row["strangers_without"] > row["rivals_true"] == 0
    # One shop explains nothing.
    assert row["explained_friends"] == pytest.approx(0, abs=1e-6)
    assert row["explained_strangers"] == pytest.approx(0, abs=1e-6)


def test_what_the_shops_explain_where_only_shops_are_at_work(monkeypatch):
    # The finder is given the truth, so the typical pair can be worked out without it.
    data, truth = market(1000, **null.parameters("three shops, no tastes", True))
    share = np.eye(3, dtype=np.float32)[truth.shop]
    monkeypatch.setattr(null, "place", lambda shops, B: share)
    ((row,),) = null.run("three shops, no tastes", 1000, True).values()
    row = dict(zip(null.FILES["null.csv"], row))
    table = judge(data.B, np.arange(200), share)
    for side in ("friends", "strangers"):
        here = table["first_sight"] == side
        k, E, W = (table[name][here] for name in ("together", "expected", "with_shops"))
        assert row[f"explained_{side}"] == pytest.approx(np.median((W - E) / (k - E)))
    assert row["explained_friends"] > 0.5 and 0.9 < row["explained_strangers"] < 1.1
    monkeypatch.setattr(null, "market", lambda seed, **_: market(seed, 100, 50, (1.0,), rivals=0))
    monkeypatch.setattr(null, "place", lambda shops, B: np.ones((100, 1), np.float32))
    ((row,),) = null.run("one shop", 1000, True).values()  # far too few baskets for any pair
    assert row[-2:] == (None, None)
