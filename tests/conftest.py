import numpy as np
import pytest

from nevertogether.baskets import matrix
from nevertogether.market import market
from nevertogether.shops import Shops, find_shops, mixture

SHARES = {1: (1.0,), 2: (0.6, 0.4), 3: (0.5, 0.3, 0.2)}


def small_market(seed, shops, **more):
    """A market small enough for many tests: half of the products belong to one shop only."""
    return market(seed, 4000, 200, shops=SHARES[shops], own=0.5, **more)


@pytest.fixture(scope="session")
def two_shops():
    data, truth = small_market(0, 2, rivals=4, friends=4)
    return data, truth, find_shops(data.B)


def from_lists(lists, products):
    """A 0/1 matrix from a list of baskets, each a list of product numbers."""
    rows = [b for b, basket in enumerate(lists) for _ in basket]
    columns = [product for basket in lists for product in basket]
    return matrix(rows, columns, (len(lists), products))


def shops_from_labels(B, label):
    """A Shops object for shops that are known, to test what is done with them."""
    R = np.eye(label.max() + 1, dtype=np.float32)[label]
    _, theta, shares = mixture(B, R, 1)
    return Shops(theta, np.arange(B.shape[1]), shares / shares.sum(), [], np.full(B.shape[1], -1))
