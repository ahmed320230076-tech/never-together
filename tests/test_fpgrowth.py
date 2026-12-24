from itertools import combinations

import numpy as np
import pytest

from nevertogether.fpgrowth import frequent_sets, rules


def brute_force(baskets, least):
    """Count every set of every basket."""
    counts = {}
    for basket in baskets:
        products = sorted(set(basket))
        for length in range(1, len(products) + 1):
            for chosen in combinations(products, length):
                counts[chosen] = counts.get(chosen, 0) + 1
    return {chosen: count for chosen, count in counts.items() if count >= least}


@pytest.mark.parametrize("seed", range(30))
def test_against_brute_force(seed):
    rng = np.random.default_rng(seed)
    baskets = [list(rng.integers(0, 8, rng.integers(0, 7))) for _ in range(rng.integers(1, 40))]
    least = int(rng.integers(1, 5))
    assert frequent_sets(baskets, least) == brute_force(baskets, least)


def test_ties_one_basket_and_a_product_twice():
    assert frequent_sets([[3, 1, 2, 1]], 1) == brute_force([[1, 2, 3]], 1)
    ties = [[1, 2], [2, 3], [3, 1]]  # every product twice, every pair once
    assert frequent_sets(ties, 2) == {(1,): 2, (2,): 2, (3,): 2}
    assert frequent_sets([], 1) == {}
    assert frequent_sets([[], []], 1) == {}


def test_long_basket():
    assert len(frequent_sets([list(range(12))] * 2, 2)) == 2**12 - 1


def test_least_must_be_positive():
    with pytest.raises(ValueError):
        frequent_sets([[1]], 0)


def test_rules_by_hand():
    baskets = [[1, 2], [1, 2], [1], [2], [3], [1, 2]]
    sets = frequent_sets(baskets, 2)
    found = rules(sets, len(baskets), 0.7)
    assert [(left, right, count) for left, right, count, _, _ in found] == [
        ((1,), (2,), 3),
        ((2,), (1,), 3),
    ]
    _, _, _, confidence, lift = found[0]
    assert confidence == pytest.approx(3 / 4)
    assert lift == pytest.approx((3 / 4) / (4 / 6))
    assert len(rules(sets, len(baskets), 0.75)) == 2  # exactly the limit is enough
    assert rules(sets, len(baskets), 0.8) == []


def test_rules_come_by_confidence_then_count_then_products():
    sets = {(0,): 10, (1,): 5, (2,): 4, (0, 1): 5, (0, 2): 4, (1, 2): 2, (0, 1, 2): 2}
    assert [rule[:4] for rule in rules(sets, 20, 0.4)] == [
        ((1,), (0,), 5, 1.0),
        ((2,), (0,), 4, 1.0),
        ((1, 2), (0,), 2, 1.0),
        ((0,), (1,), 5, 0.5),
        ((0, 2), (1,), 2, 0.5),
        ((2,), (0, 1), 2, 0.5),
        ((2,), (1,), 2, 0.5),
        ((0,), (2,), 4, 0.4),
        ((0, 1), (2,), 2, 0.4),
        ((1,), (0, 2), 2, 0.4),
        ((1,), (2,), 2, 0.4),
    ]
