import numpy as np
import pytest
from conftest import from_lists, shops_from_labels, small_market

from nevertogether.baskets import popular
from nevertogether.market import market
from nevertogether.pairs import classify, explained, judge, least_expected, name_kinds, together
from nevertogether.shops import find_shops, place


def kinds(table):
    rows = zip(table["i"], table["j"], table["kind"])
    return {tuple(sorted((int(i), int(j)))): str(kind) for i, j, kind in rows}


def test_together_counts():
    B = from_lists([[0, 1, 2], [0, 1], [2]], 3)
    np.testing.assert_array_equal(together(B, [0, 1, 2]), [[2, 2, 1], [2, 2, 1], [1, 1, 2]])


def test_planted_rivals_and_friends_are_found():
    data, truth = market(0, 8000, 200, shops=(1.0,), strength=0, rivals=4, friends=4)
    found = kinds(judge(data.B, popular(data.B, 200)))
    for pair in truth.rivals:
        assert found[tuple(sorted(pair))] == "strangers"
    for pair in truth.friends:
        assert found[tuple(sorted(pair))] == "friends"


def test_planted_pairs_in_two_shops(two_shops):
    data, truth, shops = two_shops
    found = kinds(judge(data.B, np.arange(data.B.shape[1]), place(shops, data.B)))
    assert sum(found[tuple(sorted(pair))] == "rivals" for pair in truth.rivals) == 4
    assert sum(found[tuple(sorted(pair))] == "friends" for pair in truth.friends) >= 3


def test_nothing_is_found_where_nothing_is_planted():
    for seed in range(20):
        data, _ = small_market(seed, 1, rivals=0, friends=0, strength=0)
        table = judge(data.B, popular(data.B, 100))
        assert np.all(table["kind"] == "neither"), seed


def test_shops_and_their_pairs():
    data, truth = small_market(1, 2, rivals=0, friends=0, strength=0)
    shops = find_shops(data.B)
    table = judge(data.B, popular(data.B, 100), place(shops, data.B))
    sold = truth.sold.astype(int)
    apart = np.flatnonzero(table["kind"] == "different shops")
    assert len(apart) > 100
    # Almost always no shop sells both. Never are both sold everywhere: in the other pairs one of
    # the two is sold in one shop only, and the other mostly in the other shop.
    shared = (sold[:, table["i"][apart]] * sold[:, table["j"][apart]]).sum(axis=0)
    assert np.mean(shared == 0) > 0.9 and shared.max() == 1


def hand_made_shops():
    """Shops of 600 and 1,400 baskets; every basket has some products only its shop sells.

    Products 0, 1: independent in shop A.      2, 3: never together in shop A.
    Products 4, 5: always together in shop A.  6: shop A, 7: shop B.
    Products 8, 9: nearly all sales of 8 in A, of 9 in B, sometimes in the other.
    Products 30, 31: shop A, together 8 times.  34, 35: shop B, together 48 times.
    Products 32, 33: mostly A and mostly B, but 50 baskets of B hold both.
    Products 36, 37: 36 in B, 37 more in A than in B, together 7 times.
    """
    lists = []
    for shop in (0, 1):
        for b in range((600, 1400)[shop]):
            basket = [10 + 10 * shop + (b + k) % 10 for k in range(3 + b % 3)]
            if shop == 0:
                basket += [0] * (b % 2 == 0) + [1] * (b // 2 % 2 == 0)
                basket += [2] * (b % 3 == 0) + [3] * (b % 3 == 1)
                basket += [4, 5] * (b % 5 == 0)
                basket += [6] * (b % 3 == 0)
                basket += [30] * (b % 3 == 0) + [31] * (b % 3 == 1 or b % 75 == 0)
                basket += [32] * (b % 6 == 0) + [37] * (b % 5 < 2)
            else:
                basket += [7] * (b % 3 == 0)
                basket += [32] * (b % 28 == 1) + [33] * (b % 4 == 0 or b % 28 == 1)
                basket += [34] * (b % 7 == 0)
                basket += [35] * ((b % 7 == 0 and b < 336) or (b % 7 == 1 and b < 1064))
                basket += [36] * (b % 7 == 2)
                basket += [37] * ((b % 7 == 2 and b < 49) or (b % 7 == 3 and b < 1351))
            basket += [8] * (b % 2 == 0 if shop == 0 else b % 100 == 0)
            basket += [9] * (b % 2 == 0 if shop == 1 else b % 100 == 0)
            lists.append(basket)
    B = from_lists(lists, 38)
    return B, shops_from_labels(B, np.repeat([0, 1], [600, 1400]))


# (pair): first sight, kind, together, expected n_i n_j / 2000, the same summed over the shops
BY_HAND = {
    (0, 1): ("friends", "same shop", 150, 300 * 300 / 2000, 300 * 300 / 600),
    (0, 4): ("friends", "same shop", 60, 300 * 120 / 2000, 300 * 120 / 600),  # both shop A
    (4, 5): ("friends", "friends", 120, 120 * 120 / 2000, 120 * 120 / 600),
    (34, 35): ("friends", "partly shops", 48, 200 * 200 / 2000, 200 * 200 / 1400),
    (32, 33): ("neither", "friends", 50, 150 * 400 / 2000, 50 * 400 / 1400),
    (2, 3): ("strangers", "rivals", 0, 200 * 200 / 2000, 200 * 200 / 600),
    (6, 7): ("strangers", "different shops", 0, 200 * 467 / 2000, 0),
    (8, 9): ("strangers", "different shops", 20, 314 * 706 / 2000, 300 * 6 / 600 + 14 * 700 / 1400),
    (36, 37): ("strangers", "partly shops", 7, 200 * 440 / 2000, 200 * 200 / 1400),
    (30, 31): ("neither", "rivals", 8, 200 * 208 / 2000, 200 * 208 / 600),
}


def test_every_kind_by_hand():
    B, shops = hand_made_shops()
    table = judge(B, np.arange(38), place(shops, B))
    rows = {pair: n for n, pair in enumerate(kinds(table))}
    for pair, (first_sight, kind, count, E, with_shops) in BY_HAND.items():
        n = rows[pair]
        assert (table["first_sight"][n], table["kind"][n]) == (first_sight, kind), pair
        assert table["together"][n] == count, pair
        # A basket has only so many places, so the program expects a little less.
        assert 0.9 * E < table["expected"][n] < E, pair
        assert table["with_shops"][n] == pytest.approx(with_shops, rel=0.15, abs=0.01), pair
    found = explained(table["together"], table["expected"], table["with_shops"])
    assert found[rows[30, 31]] < -3  # (69 - 21) / (8 - 21): more remarkable than before
    assert -1 < found[rows[32, 33]] < -0.5  # (14 - 30) / (50 - 30)
    assert 0.1 < found[rows[34, 35]] < 0.35  # (29 - 20) / (48 - 20)
    assert 0.4 < found[rows[36, 37]] < 0.5  # (29 - 44) / (7 - 44)
    assert found[rows[8, 9]] > 1  # (10 - 111) / (20 - 111): the shops explain more than all


def test_explained_by_hand():
    together = np.array([300, 20, 0, 10, 50, 7])
    E = np.array([100.0, 110.0, 20.0, 110.0, 50.0, 7.0])
    with_shops = np.array([200.0, 10.0, 66.0, 110.0, 9.0, 7.0])
    # half, 100 / 90, 46 / -20, nothing moved, and twice together as expected
    assert list(explained(together, E, with_shops)) == [0.5, 100 / 90, -2.3, 0, 0, 0]


def named(together, E, with_shops):
    first_sight, kind = name_kinds(np.array([together]), np.array([E]), np.array([with_shops]))
    return str(first_sight[0]), str(kind[0])


def test_one_half_is_the_limit_on_both_sides():
    # together 300, expected 100: half of the difference is explained at 200 with the shops
    assert named(300, 100.0, 199.0) == ("friends", "partly shops")
    assert named(300, 100.0, 200.0) == ("friends", "partly shops")  # not more than half
    assert named(300, 100.0, 201.0) == ("friends", "same shop")
    # together 15, expected 100: half is explained at 57.5
    assert named(15, 100.0, 59.0) == ("strangers", "partly shops")  # 41 / 85
    assert named(15, 100.0, 57.5) == ("strangers", "partly shops")
    assert named(15, 100.0, 56.0) == ("strangers", "different shops")  # 44 / 85


def test_the_kind_with_the_shops_goes_before_first_sight():
    assert named(300, 100.0, 140.0) == ("friends", "friends")  # over twice 140
    assert named(15, 100.0, 100.0) == ("strangers", "rivals")
    assert named(30, 100.0, 40.0) == ("neither", "neither")
    assert named(60, 100.0, 20.0) == ("neither", "friends")
    assert named(30, 100.0, 200.0) == ("neither", "rivals")
    assert named(19, 100.0, 2.0) == ("strangers", "friends")  # the other way round
    assert named(30, 10.0, 200.0) == ("friends", "rivals")
    assert named(3, 1.0, 9.0) == ("neither", "neither")  # both differences can be luck


def test_without_shops_there_are_three_kinds():
    B, _ = hand_made_shops()
    table = judge(B, np.arange(38))
    assert set(table["kind"]) == {"friends", "strangers", "neither"}
    assert list(table["first_sight"]) == list(table["kind"])
    assert np.all(np.isnan(table["with_shops"]))


def test_with_one_shop_nothing_changes():
    B, _ = hand_made_shops()
    plain = judge(B, np.arange(38))
    table = judge(B, np.arange(38), np.ones((B.shape[0], 1), np.float32))
    np.testing.assert_allclose(table["with_shops"], plain["expected"])
    renamed = np.where(plain["kind"] == "strangers", "rivals", plain["kind"])
    np.testing.assert_array_equal(table["kind"], renamed)
    np.testing.assert_array_equal(table["first_sight"], plain["kind"])
    assert {"friends", "rivals"} <= set(table["kind"])


def test_the_limits():
    # more than twice, less than a fifth; each number large enough not to be luck
    count = np.array([201, 199, 150, 30, 21, 19])
    friend, stranger = classify(count, np.full(6, 100.0))
    assert list(friend) == [True, False, False, False, False, False]
    assert list(stranger) == [False, False, False, False, False, True]
    # three times the expected number, but only 3 against 1: that can be luck
    assert not classify(np.array([3]), np.array([1.0]))[0][0]


def test_a_small_difference_is_not_called():
    # Products 0 and 1 are in 10 of 100 baskets each: expected about 1, together 3. That is a
    # large factor, but it can easily be luck.
    lists = [[2 + (b + k) % 20 for k in range(4)] for b in range(100)]
    B = from_lists([x + [0] * (b < 10) + [1] * (6 < b < 17) for b, x in enumerate(lists)], 22)
    table = judge(B, np.arange(22))
    assert table["together"][0] == 3 and 0.5 < table["expected"][0] < 1
    assert kinds(table)[0, 1] == "neither"


def test_baskets_with_places_for_one_pair_only():
    # 97 baskets hold one product and cannot hold a pair. The other five all hold 0 and 1,
    # although product 2 is by far the most sold.
    B = from_lists([[0, 1]] * 5 + [[0]] * 7 + [[1]] * 7 + [[2]] * 83, 3)
    table = judge(B, np.arange(3))
    assert 0 < table["expected"][0] < 1 and kinds(table)[0, 1] == "friends"


def test_where_the_formula_is_cut_off_one_basket_makes_no_friends():
    # Product 0 is in all baskets but one: the formula gives less than 0 for 2 and 3, so 0.
    B = from_lists([[0, 1]] * 900 + [[0, 2]] * 50 + [[0, 3]] * 50 + [[2, 3]], 4)
    table = judge(B, np.arange(4))
    last = len(table["i"]) - 1  # the pair (2, 3)
    assert (table["together"][last], table["expected"][last]) == (1, 0)
    assert table["kind"][last] == "neither"


def test_baskets_with_one_product_make_no_strangers():
    B = from_lists([[i % 2] for i in range(2000)], 2)
    assert list(judge(B, np.arange(2))["kind"]) == ["neither"]


def test_exactly_twice_and_exactly_a_fifth_are_neither():
    friend, stranger = classify(np.array([2000, 2001, 200, 199]), np.full(4, 1000.0))
    assert list(friend) == [False, True, False, False]
    assert list(stranger) == [False, False, False, True]


@pytest.mark.parametrize("many", [1, 10, 499_500])
def test_from_the_least_expected_number_on_never_together_counts(many):
    # one pair that never meets, among others that meet as often as expected
    for part, called in ((1.001, True), (0.999, False)):
        count, E = np.full(many, 1000), np.full(many, 1000.0)
        count[0], E[0] = 0, part * least_expected(many)
        assert classify(count, E)[1][0] == called
