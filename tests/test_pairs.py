import numpy as np
from conftest import from_lists, shops_from_labels, small_market

from nevertogether.baskets import popular
from nevertogether.market import market
from nevertogether.pairs import classify, judge, together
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
    apart = np.flatnonzero(table["kind"] == "cannot meet")
    assert len(apart) > 100
    # products that cannot meet are (almost always) sold in different shops
    shared = (sold[:, table["i"][apart]] * sold[:, table["j"][apart]]).sum(axis=0)
    assert np.mean(shared == 0) > 0.99


def hand_made_shops():
    """Shops of 600 and 1,400 baskets; every basket has some products only its shop sells.

    Products 0, 1: independent in shop A.      2, 3: never together in shop A.
    Products 4, 5: always together in shop A.  6: shop A, 7: shop B.
    Products 8, 9: nearly all sales of 8 in A, of 9 in B, sometimes in the other.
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
            else:
                basket += [7] * (b % 3 == 0)
            basket += [8] * (b % 2 == 0 if shop == 0 else b % 100 == 0)
            basket += [9] * (b % 2 == 0 if shop == 1 else b % 100 == 0)
            lists.append(basket)
    B = from_lists(lists, 30)
    return B, shops_from_labels(B, np.repeat([0, 1], [600, 1400]))


def test_every_kind_by_hand():
    B, shops = hand_made_shops()
    table = judge(B, np.arange(30), place(shops, B))
    found = kinds(table)
    assert found[0, 1] == "neighbours"
    assert found[2, 3] == "rivals"
    assert found[4, 5] == "friends"
    assert found[6, 7] == "cannot meet"
    assert found[8, 9] == "strangers"
    assert found[0, 4] == "neighbours"  # both only in shop A
    row = list(found).index((0, 1))
    assert table["together"][row] == 150
    assert table["expected"][row] < 75 < table["with_shops"][row] * 0.6


def test_without_shops_there_are_three_kinds():
    B, _ = hand_made_shops()
    table = judge(B, np.arange(30))
    assert set(table["kind"]) == {"friends", "strangers", "neither"}
    assert np.all(np.isnan(table["with_shops"]))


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
    # 97 baskets hold one product and cannot hold a pair. The other three all hold 0 and 1,
    # although product 2 is by far the most sold.
    B = from_lists([[0, 1]] * 3 + [[0]] * 7 + [[1]] * 7 + [[2]] * 83, 3)
    assert kinds(judge(B, np.arange(3)))[0, 1] == "friends"
