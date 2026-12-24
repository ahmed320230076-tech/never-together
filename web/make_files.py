"""Write fixtures.json: reference answers for baskets.js, calculated with numpy and scipy alone
(not with the package of this project), so that two versions are compared.

    python web/make_files.py          write the file
    python web/make_files.py --check  exit with 1 if the file is not up to date
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import root
from scipy.special import logsumexp
from scipy.stats import poisson

WEB = Path(__file__).resolve().parent
PRODUCTS = 20
# (seed, baskets, shops in the data): four small markets with made-up products 0 to 19.
MARKETS = ((1, 360, 2), (2, 320, 3), (3, 260, 1), (4, 400, 2))
# (seen, expected): few, many, far in both tails.
LUCK = ((0, 3.5), (2, 30), (5, 5), (30, 5), (200, 60), (28, 3090), (4000, 100), (0, 0.001))


def market(seed, n, shops):
    """Lists of products for each basket. Products 0 to 5 are sold by every shop, the others by one.
    The last product is never sold and the first basket of market 4 is empty (hard cases)."""
    rng = np.random.default_rng(seed)
    home = np.where(np.arange(PRODUCTS) < 6, -1, np.arange(PRODUCTS) % shops)
    popular = 1 / (rng.permutation(PRODUCTS) + 5)
    popular[-1] = 0
    lists = []
    for _ in range(n):
        shop = rng.integers(shops)
        wish = np.where((home < 0) | (home == shop), popular, 0)
        size = min(int(rng.integers(1, 9)), int((wish > 0).sum()))
        chosen = rng.choice(PRODUCTS, size, replace=False, p=wish / wish.sum())
        lists.append(sorted(chosen.tolist()))
    if seed == 4:
        lists[0] = []
    return lists


def table(lists):
    b = np.zeros((len(lists), PRODUCTS))
    for row, chosen in enumerate(lists):
        b[row, chosen] = 1
    return b


def chance(b, weight):
    """Solve the margins of P = x y / (1 + x y) by Newton's method (scipy), one y for each size."""
    size = b.sum(1).astype(int)
    sizes = np.unique(size[(size > 0) & (weight > 0)])
    count = np.array([weight[size == s].sum() for s in sizes])
    q = weight @ b
    sold = np.flatnonzero(q > 0)
    free = len(sold) - 1  # the first x is 1: x and y are only fixed up to a common factor

    def margins(logs):
        a = np.r_[0.0, logs[:free]]
        p = 1 / (1 + np.exp(-(a[:, None] + logs[free:][None])))
        # The last equation follows from the others, so it is left out.
        return np.r_[p @ count - q[sold], p.sum(0) - sizes][1:]

    start = np.r_[np.log(q[sold][1:] / q[sold][0]), np.log(sizes * q[sold][0] / q.sum())]
    answer = root(margins, start, method="hybr", options={"xtol": 1e-15})
    assert np.abs(margins(answer.x)).max() < 1e-9, "Newton did not arrive"
    x = np.zeros(PRODUCTS)
    x[sold] = np.exp(np.r_[0.0, answer.x[:free]])
    y = np.exp(answer.x[free:])
    p = x[:, None] * y[None] / (1 + x[:, None] * y[None])
    q = p * (1 - p)  # the products of a basket compete for its places
    both = p[:, None, :] * p[None, :, :] - q[:, None, :] * q[None, :, :] / q.sum(0)
    pairs = np.where(sizes > 1, count, 0)  # a basket with one product holds no pair
    return {
        "x": x,
        "y": y,
        "sizes": sizes,
        "count": count,
        "E": np.maximum(both @ pairs, 0),
    }


def step(b, shares):
    """One round of the mixture of groups, from the shares (baskets x groups) to new shares."""
    base = b.sum(0) + 0.001
    words = shares.T @ b + 20 * base / base.sum()
    theta = words / words.sum(1, keepdims=True)
    like = b @ np.log(theta).T + np.log(shares.sum(0) / len(b) + 1e-9)
    return np.exp(like - logsumexp(like, axis=1, keepdims=True))


def own(b, side):
    q, second = b.sum(0), b[side == 1].sum(0)
    w = second.sum() / q.sum()
    judged = (q >= 30) & (q * min(w, 1 - w) >= 10)
    return {
        "judged": int(judged.sum()),
        "first": np.flatnonzero(judged & (q - second >= 0.99 * q)).tolist(),
        "second": np.flatnonzero(judged & (second >= 0.99 * q)).tolist(),
    }


def luck(k, expected):
    """log P(K >= k) above the expected number, log P(K <= k) below it (Poisson)."""
    counts = np.arange(k, k + 3000) if k > expected else np.arange(k + 1)
    return min(0.0, float(logsumexp(poisson.logpmf(counts, expected))))


def case(seed, n, shops):
    lists = market(seed, n, shops)
    b = table(lists)
    rng = np.random.default_rng(100 + seed)
    weight = rng.random(n).round(3)
    weight[weight < 0.2] = 0
    groups = max(shops, 2)
    shares = rng.dirichlet(np.ones(groups), n).round(6)
    # The sides for "own products": a product of one shop only names the side, the rest is random.
    of_one = b[:, 6:-1] @ (np.arange(6, PRODUCTS - 1) % max(shops, 1) == 0)
    side = np.where(b[:, 6:-1].sum(1) > 0, (of_one == 0).astype(int), rng.integers(2, size=n))
    return {
        "lists": lists,
        "together": (b.T @ b).astype(int).ravel(),
        "plain": chance(b, np.ones(n)),
        "weight": weight,
        "weighted": chance(b, weight),
        "groups": groups,
        "shares": shares.ravel(),
        "step": step(b, shares).ravel(),
        "side": side,
        "own": own(b, side),
    }


def fixtures():
    return {
        "products": PRODUCTS,
        "cases": [case(*settings) for settings in MARKETS],
        "luck": [[k, e, luck(k, e)] for k, e in LUCK],
    }


def plain(value):
    """Arrays to lists; numbers with 12 digits, so that the file stays small."""
    if isinstance(value, dict):
        return {key: plain(v) for key, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [plain(v) for v in value]
    if isinstance(value, (float, np.floating)):
        return float(f"{value:.12g}")
    return int(value) if isinstance(value, np.integer) else value


def same(old, new):
    """Equal up to the last digits, which may differ from one computer to another."""
    if isinstance(new, dict):
        return (
            isinstance(old, dict)
            and old.keys() == new.keys()
            and all(same(old[k], new[k]) for k in new)
        )
    if isinstance(new, list):
        return isinstance(old, list) and len(old) == len(new) and all(map(same, old, new))
    if isinstance(new, float):
        return isinstance(old, (int, float)) and abs(old - new) <= 1e-8 * max(1, abs(new))
    return old == new


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only say whether the file is current")
    check = parser.parse_args(arguments).check

    path = WEB / "fixtures.json"
    data = plain(fixtures())
    if not check:
        text = json.dumps(data, separators=(",", ":")) + "\n"
        path.write_text(text, encoding="utf-8", newline="\n")
        print("wrote fixtures.json")
        return 0
    if path.is_file() and same(json.loads(path.read_text(encoding="utf-8")), data):
        print("fixtures.json is up to date")
        return 0
    print("fixtures.json is not up to date: run python web/make_files.py")
    return 1


if __name__ == "__main__":
    sys.exit(main())
