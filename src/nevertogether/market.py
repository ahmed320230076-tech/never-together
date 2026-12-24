"""Made-up supermarkets with a known truth, for the tests, one experiment and the demo.

Every product has a popularity, 1 / (rank + 5). A shop sells either all products that are shared
or its own ones; it sells the shared ones a little differently. A basket has one shop and one
taste, and a taste multiplies the popularity of every product. Some pairs are planted: rivals
(when both are in a basket, one is taken out) and friends (when one is in, the other is often
added).
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment

from .baskets import Baskets, matrix

MEAN_SIZE = 10
LARGEST = 80  # a planted friend can still be added to such a basket
TAKEN_OUT = 0.98  # of the baskets with both rivals, one rival leaves
ADDED = 0.30  # of the baskets with the first friend get the second
SKIPPED_FOR_FRIENDS = 40  # the most popular products of a shop are no planted friends

ADJECTIVES = (
    "red green sweet salted fresh frozen dried organic sliced whole small large mild spicy "
    "roasted smoked plain creamy crunchy ripe"
).split()
NOUNS = (
    "apples pears bread rolls milk cheese yogurt eggs rice pasta beans lentils soup juice tea "
    "coffee butter honey jam nuts crackers cookies olives onions carrots tomatoes peppers "
    "mushrooms fish sausages"
).split()


@dataclass
class Truth:
    shop: np.ndarray  # the shop of every basket (0 is the largest in `shops`)
    taste: np.ndarray  # the taste of every basket
    sold: np.ndarray  # shops x products: is it sold there?
    rivals: list  # planted pairs of product columns
    friends: list  # planted (first, second)


def right_share(found, true):
    """The share of the baskets in the right shop. `found` and `true`: a shop for every basket.

    Every found shop may stand for one true shop only, in the best way. So a shop that was cut in
    two counts as right for its larger part only.
    """
    table = np.zeros((found.max() + 1, true.max() + 1))
    np.add.at(table, (found, true), 1)
    return table[linear_sum_assignment(table, maximize=True)].sum() / len(true)


def _names(many):
    words = [f"{adjective} {noun}" for noun in NOUNS for adjective in ADJECTIVES]
    return [words[i] if i < len(words) else f"product {i + 1}" for i in range(many)]


def _assortment(rng, shops, products, own):
    """(shops x products: popularity there; 0 where the product is not sold)."""
    popularity = rng.permutation(1 / (np.arange(products) + 5.0))
    sold = np.ones((len(shops), products), bool)
    if len(shops) > 1:
        single = np.flatnonzero(rng.random(products) < own)
        sold[:, single] = False
        sold[rng.choice(len(shops), len(single), p=shops), single] = True
    return popularity * np.exp(rng.normal(0, 0.5, sold.shape)) * sold


def _draw(rng, here, like, shop, taste):
    """A yes/no table (baskets x products): every basket takes products by their popularity."""
    n, products = len(shop), here.shape[1]
    size = rng.lognormal(np.log(MEAN_SIZE) - 0.32, 0.8, n).round()
    size = np.clip(size, 1, LARGEST).astype(int)
    held = np.zeros((n, products), bool)
    for start in range(0, n, 2000):  # in pieces: the table of keys is large
        rows = np.arange(start, min(start + 2000, n))
        weight = here[shop[rows]] * like[taste[rows]]
        # Drawing one product after the other without putting back is the same as this: add
        # Gumbel noise to the logarithm of every weight and take the `size` largest sums.
        key = np.log(np.maximum(weight, 1e-300)) + rng.gumbel(size=weight.shape)
        key[weight == 0] = -np.inf
        best = np.argsort(-key, axis=1)[:, :LARGEST]
        take = np.arange(best.shape[1]) < size[rows, None]
        take &= np.take_along_axis(key, best, axis=1) > -np.inf
        which, place = np.nonzero(take)
        held[rows[which], best[which, place]] = True
    return held


def _plant_pairs(here, rivals, friends):
    """Popular products of one shop, two by two, each product in one pair only.

    Rivals are taken from the top. Friends start further down: with two products that are in
    every eighth basket anyway, 30% more would not reach twice the expected number.
    """
    order = np.argsort(-here, axis=1, kind="stable")
    used, pairs = set(), []
    for number in range(rivals + friends):
        shop = number % len(here)
        skip = min(SKIPPED_FOR_FRIENDS, int(np.sum(here[shop] > 0)) // 2)
        ranked = [int(p) for p in order[shop, 0 if number < rivals else skip :]]
        free = [p for p in ranked if here[shop, p] > 0 and p not in used]
        if len(free) < 2:
            raise ValueError("too few products for so many planted pairs")
        pairs.append((free[0], free[1]))
        used.update(free[:2])
    return pairs[:rivals], pairs[rivals:]


def _plant(rng, held, sold_to_basket, rivals, friends):
    """Change the baskets so that the planted pairs behave as they should."""
    for first, second in friends:
        add = held[:, first] & sold_to_basket[:, second] & (rng.random(len(held)) < ADDED)
        held[add, second] = True
    for one, other in rivals:
        both = np.flatnonzero(held[:, one] & held[:, other] & (rng.random(len(held)) < TAKEN_OUT))
        out = np.where(rng.random(len(both)) < 0.5, one, other)
        held[both, out] = False


def market(
    seed,
    baskets=20000,
    products=600,
    shops=(0.6, 0.3, 0.1),
    own=0.3,
    tastes=4,
    strength=1.0,
    rivals=10,
    friends=10,
):
    """Returns (Baskets, Truth). `own`: share of the products sold in one shop only."""
    rng = np.random.default_rng(seed)
    here = _assortment(rng, shops, products, own)
    like = np.exp(strength * rng.normal(0, 1, (tastes, products)))
    shop = rng.choice(len(shops), baskets, p=shops)
    taste = rng.integers(0, tastes, baskets)
    held = _draw(rng, here, like, shop, taste)
    pairs_apart, pairs_close = _plant_pairs(here, rivals, friends)
    _plant(rng, held, (here > 0)[shop], pairs_apart, pairs_close)
    rows, columns = np.nonzero(held)
    B = matrix(rows, columns, held.shape)
    truth = Truth(shop, taste, here > 0, pairs_apart, pairs_close)
    return Baskets(B, _names(products), list(range(baskets))), truth
