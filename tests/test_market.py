import numpy as np
import pytest

from nevertogether.baskets import sales
from nevertogether.market import market, right_share


@pytest.fixture(scope="module")
def made():
    return market(5, 6000, 300, rivals=6, friends=6)


def test_nothing_is_sold_outside_its_shops(made):
    data, truth = made
    assert data.B.shape == (6000, 300)
    assert len(data.products) == len(set(data.products)) == 300
    for shop in range(3):
        sold_there = sales(data.B[truth.shop == shop]) > 0
        assert not np.any(sold_there & ~truth.sold[shop])
    assert np.any(truth.sold.sum(axis=0) == 1)
    assert np.allclose(np.bincount(truth.shop) / 6000, [0.6, 0.3, 0.1], atol=0.03)


def test_planted_pairs_behave_and_are_popular(made):
    data, truth = made
    held = data.B.toarray().astype(bool)
    n = held.sum(axis=0)
    assert len(truth.rivals) == len(truth.friends) == 6
    assert len({p for pair in truth.rivals + truth.friends for p in pair}) == 24
    for one, other in truth.rivals:
        assert min(n[one], n[other]) > 100
        assert (held[:, one] & held[:, other]).sum() < 0.1 * n[one] * n[other] / 6000 + 5
    for first, second in truth.friends:
        assert min(n[first], n[second]) > 30
        sold_both = (truth.sold[:, first] & truth.sold[:, second])[truth.shop]
        assert held[held[:, first] & sold_both, second].mean() > 0.3


def test_a_basket_larger_than_its_shop_stays_in_it():
    data, truth = market(0, 500, 30, own=0.9, rivals=0, friends=0)
    held = data.B.toarray().astype(bool)
    assert not np.any(held & ~truth.sold[truth.shop])
    assert held.sum(axis=1).min() >= 1


def test_same_seed_same_market():
    a, truth_a = market(3, 500, 50, rivals=2, friends=2)
    b, truth_b = market(3, 500, 50, rivals=2, friends=2)
    assert (a.B != b.B).nnz == 0 and truth_a.rivals == truth_b.rivals
    assert (a.B != market(4, 500, 50, rivals=2, friends=2)[0].B).nnz > 0


def test_one_shop_sells_everything():
    _, truth = market(0, 100, 50, shops=(1.0,), rivals=1, friends=1)
    assert truth.sold.all()


def test_too_many_planted_pairs():
    with pytest.raises(ValueError):
        market(0, 100, 30, rivals=20, friends=0)


def test_the_right_share_matches_shops_one_to_one():
    true = np.array([0, 0, 0, 0, 1, 1])
    assert right_share(np.array([1, 1, 1, 1, 0, 0]), true) == 1  # only the names are swapped
    assert right_share(np.array([0, 0, 0, 0, 0, 0]), true) == pytest.approx(4 / 6)
    # Shop 0 was cut in two: only its larger part is right.
    assert right_share(np.array([0, 0, 0, 2, 1, 1]), true) == pytest.approx(5 / 6)
