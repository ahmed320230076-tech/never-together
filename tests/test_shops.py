import numpy as np
import pytest
from conftest import from_lists, small_market

from nevertogether import shops as shops_module
from nevertogether.baskets import matrix, sales
from nevertogether.shops import (
    Cut,
    _starts,
    best_cut,
    find_shops,
    mixing,
    mixture,
    own_products,
    place,
    start_pairs,
)

KINDS = (("pair",), ("random",), ("pair", "random"))


def agreement(found, truth_shop, many):
    """For every basket: is the shop it was found in mostly the shop it comes from?"""
    cross = np.zeros((found.max() + 1, many))
    np.add.at(cross, (found, truth_shop), 1)
    return cross.argmax(axis=1)[found] == truth_shop


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("shops", [1, 2, 3])
def test_the_number_of_shops_and_the_shop_of_the_baskets(seed, shops):
    data, truth = small_market(seed, shops, rivals=4, friends=4)
    found = find_shops(data.B)
    assert len(found.shares) == shops
    assert list(found.shares) == sorted(found.shares, reverse=True)
    if shops > 1:
        single = (truth.sold.sum(axis=0) == 1).astype(np.float32)
        with_own = data.B @ single > 0
        right = agreement(place(found, data.B).argmax(axis=1), truth.shop, shops)
        assert right[with_own].mean() > 0.99


def test_no_shop_is_invented_in_one_shop_with_tastes():
    for seed in range(20):
        data, _ = small_market(seed, 1, rivals=0, friends=0)
        assert len(find_shops(data.B).shares) == 1, seed


def test_order_of_baskets_and_products_does_not_matter(two_shops):
    data, _, shops = two_shops
    rng = np.random.default_rng(0)
    baskets, products = rng.permutation(data.B.shape[0]), rng.permutation(data.B.shape[1])
    other = find_shops(data.B[baskets][:, products])
    assert len(other.shares) == len(shops.shares)
    before = place(shops, data.B).argmax(axis=1)[baskets]
    after = place(other, data.B[baskets][:, products]).argmax(axis=1)
    assert np.mean(before == after) > 0.999
    np.testing.assert_array_equal(other.owner, shops.owner[products])


def test_same_result_twice(two_shops):
    data, _, shops = two_shops
    again = find_shops(data.B)
    np.testing.assert_array_equal(again.theta, shops.theta)
    np.testing.assert_array_equal(again.owner, shops.owner)
    assert again.tree == shops.tree


def test_the_last_rounds_with_all_shops_have_settled(two_shops):
    # Ten more rounds change nothing that can be seen.
    data, _, shops = two_shops
    share = place(shops, data.B)
    later = mixture(data.B[:, shops.columns], share, 10)[0]
    assert np.abs(later - share).max() < 0.02


def test_the_tree_tells_what_was_seen(two_shops):
    data, truth, shops = two_shops
    root = shops.tree[0]
    assert isinstance(root, Cut) and root.path == "" and root.accepted
    assert root.baskets == data.B.shape[0]
    assert len(root.candidates) >= 3
    assert root.own in root.candidates
    assert [cut.path for cut in shops.tree[1:]] == ["0", "1"]
    assert not any(cut.accepted for cut in shops.tree[1:])
    # own products are really sold in one shop only
    owned = np.flatnonzero(shops.owner >= 0)
    assert len(owned) > 20
    assert np.mean(truth.sold[:, owned].sum(axis=0) == 1) > 0.95


def test_placed_baskets(two_shops):
    data, _, shops = two_shops
    share = place(shops, data.B)
    np.testing.assert_allclose(share.sum(axis=1), 1, rtol=1e-6)
    empty = matrix([], [], (1, data.B.shape[1]))
    np.testing.assert_allclose(place(shops, empty)[0], shops.shares, rtol=1e-6)


def test_start_pairs_are_popular_and_never_meet():
    # 0 and 1 never meet, 2 is in every basket. 3 and 4 never meet either, but by chance they
    # would only do so once or twice.
    lists = [[0, 2]] * 50 + [[1, 2]] * 40 + [[3, 2]] * 20 + [[4, 2]] * 20
    assert start_pairs(from_lists(lists, 5)) == [(0, 1)]
    assert start_pairs(from_lists([[0, 1]] * 20, 2)) == []


def test_a_start_from_a_pair_leaves_baskets_with_both_undecided():
    # 0 and 1 are together once, which is still almost never
    B = from_lists([[0, 2]] * 250 + [[1, 2]] * 250 + [[0, 1, 2]] + [[2]] * 9, 3)
    assert start_pairs(B) == [(0, 1)]
    ((start, _),) = _starts(B, ("pair",))
    np.testing.assert_array_equal(start[[0, 250, 500, 501]], [[1, 0], [0, 1], [0, 0], [0, 0]])


def test_every_start_is_tried(two_shops):
    B = two_shops[0].B
    pairs = len(start_pairs(B))
    assert pairs >= 3
    tried = {kinds: len(best_cut(B, kinds=kinds)[1].candidates) for kinds in KINDS}
    assert tried == {("pair",): pairs, ("random",): 2, ("pair", "random"): pairs + 2}


def cut_from(monkeypatch, found, **rule):
    """The cut, if the starts find these numbers of own products, of 100 that are judged."""
    counts = iter(found)

    def own(B, side):
        return np.ones(100, bool), *(np.arange(100) < many for many in next(counts))

    monkeypatch.setattr(shops_module, "_starts", lambda X, kinds: [(None, 1)] * len(found))
    monkeypatch.setattr(shops_module, "two_groups", lambda X, start, rounds: np.zeros(1))
    monkeypatch.setattr(shops_module, "own_products", own)
    return best_cut(from_lists([[0]], 1), **rule)[1]


def test_the_best_start_has_own_products_on_both_sides(monkeypatch):
    # Three starts: the first finds the most own products, but all of them on one side.
    found = [(0, 90), (20, 30), (12, 11)]
    cut = cut_from(monkeypatch, found)
    assert cut.accepted and cut.own == (20, 30) and cut.candidates == found
    # exactly enough on both sides, and of two starts that are equally good the first
    assert cut_from(monkeypatch, [(30, 4), (5, 6), (6, 5)], fewest=5, share=0).own == (5, 6)


@pytest.mark.parametrize("fewest, share, accepted", [(20, 0.5, 1), (21, 0.5, 0), (20, 0.51, 0)])
def test_a_cut_is_accepted_from_the_limits_on(monkeypatch, fewest, share, accepted):
    assert cut_from(monkeypatch, [(20, 30)], fewest=fewest, share=share).accepted == accepted


def test_the_owner_is_the_shop_that_sells_it(two_shops):
    data, _, shops = two_shops
    shop = place(shops, data.B).argmax(axis=1)
    for k in range(2):
        mine = np.flatnonzero(shops.owner == k)
        assert len(mine) >= 10
        there = sales(data.B[shop == k])[mine]
        assert np.all(there >= 0.99 * sales(data.B)[mine])


def test_one_round_of_the_mixture_by_hand():
    # Two groups with baskets 0 and 1. Every group also gets 20 sales, spread like all sales.
    B = from_lists([[0, 1], [0]], 3)
    _, theta, shares = mixture(B, np.eye(2, dtype=np.float32), 1)
    overall = np.array([2.001, 1.001, 0.001]) / 3.003
    np.testing.assert_allclose(theta[0], (np.array([1, 1, 0]) + 20 * overall) / 22, rtol=1e-6)
    np.testing.assert_allclose(theta[1], (np.array([1, 0, 0]) + 20 * overall) / 21, rtol=1e-6)
    np.testing.assert_allclose(shares, [0.5, 0.5], rtol=1e-6)


def test_start_pairs_must_meet_very_rarely_and_use_a_product_once():
    sometimes = [[0, 2]] * 50 + [[1, 2]] * 40 + [[0, 1, 2]] * 5  # a third as often as expected
    assert start_pairs(from_lists(sometimes, 3)) == []
    # 0 meets neither 1 nor 2, but only one of the two pairs may be used
    assert len(start_pairs(from_lists([[0, 3]] * 50 + [[1, 2, 3]] * 50, 4))) == 1


def test_own_products_by_hand():
    # product 0: all 40 sales on side 0; 1: 99 of 100 on side 1; 2: split; 3: sold 29 times
    side_0 = [[0]] * 40 + [[1]] * 1 + [[2]] * 30 + [[3]] * 29
    side_1 = [[1]] * 99 + [[2]] * 30
    B = from_lists(side_0 + side_1, 4)
    side = np.arange(B.shape[0]) >= len(side_0)
    judged, own_0, own_1 = own_products(B, side)
    assert list(judged) == [True, True, True, False]
    assert list(own_0) == [True, False, False, False]
    assert list(own_1) == [False, True, False, False]
    # 98 of 100 on one side are not enough
    B = from_lists([[1]] * 100 + [[0]] * 2 + [[0]] * 98, 2)
    judged, own_0, own_1 = own_products(B, np.arange(200) >= 102)
    assert list(judged) == [True, True]
    assert list(own_0) == [False, True] and list(own_1) == [False, False]


def test_a_cut_needs_enough_own_products(two_shops):
    data = two_shops[0]
    side, cut = best_cut(data.B)
    assert cut.accepted and side.sum() > 0
    assert not best_cut(data.B, fewest=1000)[1].accepted
    assert not best_cut(data.B, share=0.9)[1].accepted


def test_mixing_counts_baskets_with_own_products_of_two_shops():
    owner = np.array([0, 0, 1, -1])
    B = from_lists([[0, 1], [0, 2], [0, 3], [2], [3]], 4)
    assert mixing(B, owner) == (2, 1)
    assert mixing(B, np.full(4, -1)) == (0, 0)


def test_very_few_baskets_are_one_shop():
    shops = find_shops(from_lists([[0, 1], [1], [0]], 2))
    assert len(shops.shares) == 1 and shops.tree == []


def two_hand_made_shops(seed=0):
    """400 baskets in each of two shops of 12 products, 3 products in every basket."""
    rng = np.random.default_rng(seed)
    return [
        (12 * shop + rng.choice(12, 3, replace=False)).tolist()
        for shop in (0, 1)
        for _ in range(400)
    ]


def test_a_part_is_cut_from_3_products_in_a_basket_on_average():
    lists = two_hand_made_shops()
    assert len(find_shops(from_lists(lists, 24)).shares) == 2
    lists[0] = lists[0][:2]  # one product less: just under 3 on average
    shops = find_shops(from_lists(lists, 24))
    assert len(shops.shares) == 1 and shops.tree == []


@pytest.mark.parametrize("products", [30, 100, 200])
def test_baskets_with_one_product_do_not_make_shops(products):
    rng = np.random.default_rng(0)
    often = 1 / (rng.permutation(products) + 5)
    items = rng.choice(products, 4000, p=often / often.sum())
    shops = find_shops(from_lists([[int(i)] for i in items], products))
    assert len(shops.shares) == 1 and shops.tree == []


def test_start_pairs_begin_with_the_largest_expected_number():
    # Eight pairs of products that never meet, each pair sold less than the one before.
    rng = np.random.default_rng(0)
    draws = rng.random((2000, 8))
    first = draws < 0.25 - 0.025 * np.arange(8)
    second = draws > 0.75 + 0.025 * np.arange(8)
    held = np.stack([first, second], axis=2).reshape(2000, 16)
    B = matrix(*np.nonzero(held), held.shape)
    pairs = [{2 * k, 2 * k + 1} for k in range(8)]
    assert [set(pair) for pair in start_pairs(B, take=8)] == pairs
    assert [set(pair) for pair in start_pairs(B)] == pairs[:6]


def test_a_product_is_judged_if_its_absence_means_something():
    # Side 1 has a tenth of all sales. Product 0 is sold 40 times, so about 4 sales are expected
    # there, and none says little. For product 1, with 105 sales, it says enough.
    B = from_lists([[0]] * 40 + [[1]] * 105 + [[2]] * 755 + [[2]] * 100, 3)
    small = np.arange(1000) >= 900
    for side, own_here in ((small, 1), (~small, 2)):  # the sides may be named the other way round
        found = own_products(B, side)
        assert list(found[0]) == [False, True, True]
        assert list(found[own_here]) == [False, True, False] and not found[3 - own_here].any()
    # thirty sales are enough, 29 are not
    B = from_lists([[0]] * 30 + [[1]] * 29 + [[2]] * 141, 3)
    assert list(own_products(B, np.arange(200) >= 100)[0]) == [True, False, True]
