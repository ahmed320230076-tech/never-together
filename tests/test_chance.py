from itertools import combinations

import numpy as np
import pytest
from conftest import from_lists
from scipy.stats import poisson

from nevertogether.baskets import matrix, sales
from nevertogether.chance import Model, _off, expected, fit, luck


def random_table(seed, baskets, products):
    """Baskets of different sizes with products of different popularity."""
    rng = np.random.default_rng(seed)
    p = np.outer(rng.uniform(0.3, 1.8, baskets), rng.uniform(0.05, 0.45, products))
    held = rng.random(p.shape) < np.minimum(p, 0.95)
    return matrix(*np.nonzero(held), held.shape)


def margins(model, B):
    """(expected sales of every product, expected size of a basket of every size)."""
    P = model.table(np.arange(B.shape[1]))
    return P @ model.counts, P.sum(axis=0)


@pytest.mark.parametrize("seed", range(5))
def test_both_margins_are_right(seed):
    B = random_table(seed, 300, 40)
    model = fit(B)
    of_products, of_sizes = margins(model, B)
    np.testing.assert_allclose(of_products, sales(B), rtol=2e-6, atol=2e-6)
    np.testing.assert_allclose(of_sizes, model.sizes, rtol=2e-6, atol=2e-6)


def test_a_product_without_sales_has_probability_zero():
    B = matrix([0, 1, 1], [0, 0, 1], (3, 3))  # product 2 is never sold, basket 2 is empty
    model = fit(B)
    assert np.all(model.table([2]) == 0)
    assert list(model.sizes) == [1, 2]


def shuffled_counts(B, shuffles, between, seed):
    """Pair counts of tables with the same margins (curveball trades).

    Two baskets put the products they do not share together and deal them out again, each getting
    as many as it had. After `between` trades the table is counted.
    """
    rng = np.random.default_rng(seed)
    baskets = [set(B.indices[B.indptr[b] : B.indptr[b + 1]]) for b in range(B.shape[0])]
    held = B.toarray()
    counts = []
    for step in range((shuffles + 20) * between):
        a, b = rng.choice(len(baskets), 2, replace=False)
        shared = baskets[a] & baskets[b]
        rest = np.array(sorted(baskets[a] ^ baskets[b]), dtype=int)
        rng.shuffle(rest)
        keep = len(baskets[a]) - len(shared)
        baskets[a] = shared | set(rest[:keep].tolist())
        baskets[b] = shared | set(rest[keep:].tolist())
        held[[a, b]] = 0
        held[a, list(baskets[a])] = 1
        held[b, list(baskets[b])] = 1
        if step % between == between - 1 and step >= 20 * between:  # the first ones: burn in
            counts.append(held.T @ held)
    np.testing.assert_array_equal(held.sum(0), sales(B))
    np.testing.assert_array_equal(held.sum(1), np.diff(B.indptr))
    return np.array(counts)


def test_expected_number_and_spread_against_shuffles():
    B = random_table(2, 200, 40)
    products = np.arange(B.shape[1])
    E = expected(fit(B), products)
    counts = shuffled_counts(B, 2000, 60, seed=2)
    pairs = np.triu_indices(len(products), 1)
    mean, spread = counts.mean(axis=0)[pairs], counts.var(axis=0)[pairs]
    assert np.abs(mean - E[pairs]).max() < 1.0
    assert np.abs(mean - E[pairs]).mean() < 0.2
    assert abs(np.median(mean / E[pairs]) - 1) < 0.01
    # A Poisson number would have the spread E, so the test for luck is on the careful side.
    assert np.median(spread / E[pairs]) < 1.0


def test_expected_is_the_sum_over_the_baskets():
    B = random_table(5, 30, 6)
    model = fit(B)
    E = expected(model, range(6))
    assert 1 in np.diff(B.indptr)  # a basket with one product, which counts nothing
    by_hand = 0
    for size in np.diff(B.indptr):
        if size > 1:
            P = model.table(np.arange(6))[:, list(model.sizes).index(size)]
            Q = P * (1 - P)
            by_hand += P[0] * P[1] - Q[0] * Q[1] / Q.sum()
    assert E[0, 1] == pytest.approx(by_hand)
    # Asking for two products only is the same: all products still compete for the places.
    np.testing.assert_allclose(expected(model, [0, 1]), E[:2, :2])


def test_baskets_with_one_product_hold_no_pair():
    B = from_lists([[i % 7] for i in range(2000)], 7)
    E = expected(fit(B), range(7))
    assert np.all(E[np.triu_indices(7, 1)] == 0)


@pytest.mark.parametrize("n, times", [(6, 10 / 9), (100, 1.0098)])
def test_how_far_the_formula_is_off_for_a_small_catalogue(n, times):
    # every pair of n products once: all sell alike, and by chance a basket holds a given pair
    # with the probability 2 / (n (n - 1)). The formula says 1 + 1/n - 2/n^2 times that.
    B = from_lists([list(pair) for pair in combinations(range(n), 2)], n)
    truth = B.shape[0] * 2 / (n * (n - 1))
    E = expected(fit(B), range(n))[np.triu_indices(n, 1)]
    np.testing.assert_allclose(E, truth * times, rtol=1e-5)


def test_weights_of_one_change_nothing():
    B = random_table(3, 200, 20)
    np.testing.assert_array_equal(
        expected(fit(B), range(20)), expected(fit(B, np.ones(200)), range(20))
    )


def test_weights_of_zero_and_one_are_two_separate_fits():
    B = random_table(4, 300, 20)
    first = np.arange(300) < 120
    for part in (first, ~first):
        weighted = expected(fit(B, part.astype(float)), range(20))
        alone = expected(fit(B[part]), range(20))
        np.testing.assert_allclose(weighted, alone, rtol=1e-4)


def test_luck_is_the_poisson_tail():
    together = np.array([0, 3, 10, 30, 80])
    E = np.array([7.5, 9.0, 10.0, 12.0, 40.0])
    low = together <= E
    wanted = np.where(low, poisson.logcdf(together, E), poisson.logsf(together - 1, E))
    np.testing.assert_allclose(luck(together, E), wanted, rtol=1e-9)


def test_luck_never_becomes_zero():
    value = luck(np.array([0, 5000, 28]), np.array([4000.0, 10.0, 3090.0]))
    assert np.all(np.isfinite(value))
    assert np.all(value < -2000)


def test_the_expected_number_is_never_below_zero():
    # Product 0 is in every basket, so one place is left: 2 and 3 cannot meet, and the formula
    # alone would give a number below 0.
    B = from_lists([[0, 1]] * 90 + [[0, 2]] * 5 + [[0, 3]] * 5, 4)
    E = expected(fit(B), np.arange(4))
    assert E[2, 3] == 0 and E.min() >= 0


def test_a_size_where_every_basket_holds_everything_leaves_nothing_to_chance():
    # Four baskets where both products are as likely as not, three that hold both for certain.
    model = Model(np.ones(2), np.array([1, 1e300]), np.array([2, 3]), np.array([4.0, 3.0]), None)
    model.room = np.array([0.5, 0.0])
    # 4 baskets where each is as likely as not: 4 / 4, less for the competition 4 / 16 / (1 / 2)
    assert expected(model, [0, 1])[0, 1] == pytest.approx(4 / 4 - 4 / 16 / (1 / 2) + 3)


def test_how_far_a_margin_is_off():
    # relative above 1 (20 for 10), and not below (0.5 for 0.25)
    assert _off(np.array([0.5, 20.0]), np.array([0.25, 10.0])) == 1
    assert _off(np.array([0.5, 11.0]), np.array([0.25, 10.0])) == 0.25
    assert _off(np.array([]), np.array([])) == 0
