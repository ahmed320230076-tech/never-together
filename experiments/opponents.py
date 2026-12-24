"""Standard methods on the same made-up baskets. Each one is TOLD the true number of shops.

The finder of the package ("never-together") is told nothing. All methods get the same baskets,
without products that were never sold and without empty baskets (co-clustering fails on them).
"""

import numpy as np
from scipy import sparse
from sklearn.cluster import KMeans, SpectralCoclustering
from sklearn.decomposition import LatentDirichletAllocation, TruncatedSVD
from sklearn.preprocessing import normalize

import common
import planted
from nevertogether.baskets import sales
from nevertogether.market import Truth, market
from nevertogether.shops import find_shops, place

NAME = "opponents"
FILES = {
    "opponents.csv": (
        "setting",
        "seed",
        "method",
        "true_shops",
        "shops",
        "largest",
        "right",
        "right_own",
    )
}
# "5,000 baskets" is left out: here every market has that many.
SETTINGS = tuple(
    name
    for name in planted.SETTINGS
    if len(planted.parameters(name, False)["shops"]) > 1 and name != "5,000 baskets"
)
BASKETS = 5000
SEEDS = 20
QUICK_SETTINGS = ("middle",)
COMPONENTS = 20
# Passes of the topic model over the baskets. 100 add at most 3 points and take three times as long.
PASSES = 30
QUICK_PASSES = 5


def jobs(quick):
    settings = QUICK_SETTINGS if quick else SETTINGS
    return [(setting, seed) for setting in settings for seed in common.market_seeds(SEEDS, quick)]


def rare_count_more(B):
    return B @ sparse.diags(np.log(B.shape[0] / sales(B)))


def kmeans(B, shops):
    X = normalize(B)
    Z = TruncatedSVD(COMPONENTS, random_state=0).fit_transform(X)
    # Scaled again, so that a basket counts by its direction, not by its size.
    return KMeans(shops, n_init=10, random_state=0).fit_predict(normalize(Z))


def topic_model(B, shops, passes, prior=None):
    """LDA with one topic for each shop; `prior` below 1 says a basket has mostly one topic."""
    model = LatentDirichletAllocation(
        shops, doc_topic_prior=prior, max_iter=passes, learning_method="batch", random_state=0
    )
    return model.fit_transform(B).argmax(axis=1)


def co_clustering(B, shops):
    return SpectralCoclustering(shops, random_state=0).fit(B).row_labels_


def never_together(B):
    return place(find_shops(B), B).argmax(axis=1)


def methods(B, shops, passes):
    """{name: the shop of every basket, as that method sorts them}, one after the other."""
    yield "k-means", kmeans(B, shops)
    yield "k-means, rare products count more", kmeans(rare_count_more(B), shops)
    yield "topic model", topic_model(B, shops, passes)
    yield "topic model, one topic for a basket", topic_model(B, shops, passes, prior=0.05)
    yield "co-clustering", co_clustering(B, shops)
    yield "co-clustering, rare products count more", co_clustering(rare_count_more(B), shops)
    yield "never-together", never_together(B)


def cleaned(B, truth):
    """The baskets without unsold products and empty baskets, and the truth that goes with them."""
    sold = sales(B) > 0
    B = B[:, sold]
    full = np.diff(B.indptr) > 0
    return B[full], Truth(truth.shop[full], truth.taste[full], truth.sold[:, sold], [], [])


def run(setting, seed, quick):
    values = planted.parameters(setting, quick) | ({} if quick else {"baskets": BASKETS})
    data, truth = market(seed, **values)
    B, truth = cleaned(data.B, truth)
    true_shops = len(values["shops"])
    largest = np.bincount(truth.shop).max() / len(truth.shop)
    rows = []
    for method, label in methods(B, true_shops, QUICK_PASSES if quick else PASSES):
        right, right_own = planted.right_shares(B, label, truth)
        shops = len(np.unique(label))
        rows.append((setting, seed, method, true_shops, shops, largest, right, right_own))
    return {"opponents.csv": rows}
