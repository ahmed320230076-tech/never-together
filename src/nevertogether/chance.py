"""How often would two products be in one basket by chance?

"By chance" means: every product keeps its sales and every basket keeps its size. The model is

    P(product i is in basket b) = x_i y_b / (1 + x_i y_b)

with one number x_i for each product and one y_b for each basket, chosen so that the expected
sales of every product and the expected size of every basket are the real ones. It is the model
with the largest entropy among those with these margins (also called the Rasch model); see
De Bie, "Explicit probabilistic models for databases and networks", arXiv 0906.5148.

Baskets of one size have the same y, and products with the same sales the same x. So the table of
P is small: distinct sales x distinct sizes.

A basket has a fixed number of places, and its products compete for them. So two products meet a
little less often than P_ib P_jb says. The expected number of baskets with both is

    E = sum over the baskets of  P_ib P_jb - Q_ib Q_jb / (sum of Q_kb over all products k)

with Q = P (1 - P). It is the first-order formula for samples of a fixed size (Hajek 1964). The
tests compare it with baskets that are really shuffled. A basket with one product holds no pair, so
it is left out of the sum (it counts in the margins, as every basket does).

The formula is an approximation for a large catalogue. For a small one it is too high: with n
equally popular products in baskets of two, the true number per basket is 2 / (n (n - 1)), and the
formula gives 1 + 1/n - 2/n^2 times as much. That is 11 % too high for 6 products and 1 % for 100.
"""

from dataclasses import dataclass

import numpy as np
from scipy.special import gammaln

CLOSE = 1e-6  # how right the two margins must be
MOST_ROUNDS = 5000  # only a table with a product in every basket, or the like, comes near this


@dataclass
class Model:
    x: np.ndarray  # one for each product
    y: np.ndarray  # one for each basket size that occurs
    sizes: np.ndarray  # those sizes
    counts: np.ndarray  # how many baskets have each size (weighted, if weights were given)
    room: np.ndarray  # the sum of P (1 - P) over all products, for each size

    def table(self, products):
        """P for these products (rows) and every basket size (columns)."""
        odds = np.outer(self.x[products], self.y)
        return odds / (1 + odds)


def _off(got, wanted):
    """The largest error of a margin, relative where the margin is above 1."""
    return np.max(np.abs(got - wanted) / np.maximum(wanted, 1), initial=0)


def fit(B, weight=None):
    """Find x and y for the baskets B. `weight`: for every basket the share of it that counts."""
    size = np.diff(B.indptr)
    weight = np.ones(B.shape[0]) if weight is None else np.asarray(weight, dtype=np.float64)
    counts = np.bincount(size, weight)
    sizes = np.flatnonzero(counts)
    sizes = sizes[sizes > 0]  # an empty basket holds nothing, so it needs no y
    counts = counts[sizes]
    sold = np.asarray(B.T @ weight).ravel()
    # Products with the same sales get the same x, so every number of sales is fitted once.
    distinct, group, members = np.unique(sold, return_inverse=True, return_counts=True)
    start = np.sqrt(max(sold.sum(), 1))
    x, y = distinct / start, sizes / start
    for _ in range(MOST_ROUNDS):
        P = np.outer(x, y)
        P /= 1 + P
        of_product, of_size = P @ counts, members @ P
        if max(_off(of_product, distinct), _off(of_size, sizes)) < CLOSE:
            break
        y = y * sizes / of_size
        P = np.outer(x, y)
        P /= 1 + P
        of_product = P @ counts
        x = np.divide(x * distinct, of_product, out=np.zeros_like(x), where=of_product > 0)
    P = np.outer(x, y)
    P /= 1 + P
    return Model(x[group], y, sizes, counts, members @ (P * (1 - P)))


def expected(model, products):
    """In how many baskets each pair of these products is expected. The diagonal has no meaning."""
    P = model.table(products)
    Q = P * (1 - P)
    counts = np.where(model.sizes == 1, 0, model.counts)  # one product makes no pair
    share = np.divide(counts, model.room, out=np.zeros_like(model.y), where=model.room > 0)
    E = (P * counts) @ P.T - (Q * share) @ Q.T
    return np.maximum(E, 0)  # where the sizes leave little to chance, it can go below 0


def luck(together, E):
    """ln of the probability of so few (together <= E) or so many (together > E) by luck.

    The number of baskets with both is taken as a Poisson number with mean E. In shuffled baskets
    it spreads about as much where E is small, and less where E is large, so there the test is on
    the careful side. The result is a logarithm, so a tiny probability does not become 0.
    """
    k, E = np.broadcast_arrays(np.asarray(together, np.float64), np.asarray(E, np.float64))
    E = np.maximum(E, 1e-300)
    low = k <= E
    # The largest term of the tail is the one at k: E^k e^-E / k!. Divided by it, the tail is
    #   k and fewer:  1 + k/E + k/E (k-1)/E + ...
    #   k and more:   1 + E/(k+1) + E/(k+1) E/(k+2) + ...
    total, term, step = np.ones(k.shape), np.ones(k.shape), 0
    while np.any(term > 1e-12 * total):
        term = term * np.where(low, np.maximum(k - step, 0) / E, E / (k + step + 1))
        total = total + term
        step += 1
    return k * np.log(E) - E - gammaln(k + 1) + np.log(total)
