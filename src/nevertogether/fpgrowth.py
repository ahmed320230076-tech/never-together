"""Frequent sets and rules with FP-Growth (Han, Pei, Yin 2000), from my course notebook.

The idea, with the baskets {1,2}, {1,2,3} and {1,3}: count the products (1: 3, 2: 2, 3: 2), sort
every basket by these counts and put it into a tree, in which baskets with the same beginning
share a path:

    root - 1 (3) - 2 (2) - 3 (1)
                 - 3 (1)

To find all frequent sets that end in product 3, only the paths above its nodes are needed (here
{1,2} once and {1} once). They make a new, smaller tree, which is mined in the same way. No
candidate sets are generated and counted, as Apriori does.
"""

from collections import Counter
from itertools import combinations


class _Node:
    __slots__ = ("product", "count", "parent", "children")

    def __init__(self, product, parent):
        self.product, self.parent = product, parent
        self.count, self.children = 0, {}


def _tree(paths, least):
    """The tree of the (products, count) pairs, without products in fewer than `least` of them.

    Returns {product: its nodes}. Products within a path are in the order: most frequent first,
    then smaller number.
    """
    counts = Counter()
    for products, count in paths:
        for product in products:
            counts[product] += count
    order = sorted((p for p in counts if counts[p] >= least), key=lambda p: (-counts[p], p))
    rank = {product: place for place, product in enumerate(order)}
    root = _Node(None, None)
    nodes = {product: [] for product in order}
    for products, count in paths:
        node = root
        for product in sorted((p for p in products if p in rank), key=rank.get):
            child = node.children.get(product)
            if child is None:
                child = node.children[product] = _Node(product, node)
                nodes[product].append(child)
            child.count += count
            node = child
    return nodes


def _above(node):
    """The products on the way from a node up to the root."""
    products = []
    node = node.parent
    while node.product is not None:
        products.append(node.product)
        node = node.parent
    return products


def _mine(nodes, suffix, least, found):
    # one level of recursion for each product of a set, so never deeper than the longest basket
    for product, places in nodes.items():
        itemset = (*suffix, product)
        found[tuple(sorted(itemset))] = sum(node.count for node in places)
        paths = [(_above(node), node.count) for node in places]
        _mine(_tree(paths, least), itemset, least, found)


def frequent_sets(baskets, least):
    """{sorted tuple of products: number of baskets} for all sets in at least `least` baskets.

    `baskets` is a list of baskets, each a collection of whole numbers. A product twice in one
    basket counts once.
    """
    if least < 1:
        raise ValueError("least must be at least 1")
    found = {}
    _mine(_tree([(set(basket), 1) for basket in baskets], least), (), least, found)
    return found


def rules(sets, n, confidence):
    """The rules "left -> right" with at least this confidence, from the result of frequent_sets.

    `n` is the number of baskets. Returns tuples (left, right, count, confidence, lift), the
    most confident first. lift = confidence / (share of the baskets with the right side).
    """
    result = []
    for itemset, count in sets.items():
        for length in range(1, len(itemset)):
            for left in combinations(itemset, length):
                sure = count / sets[left]  # every part of a frequent set is frequent, too
                if sure >= confidence:
                    right = tuple(p for p in itemset if p not in left)
                    result.append((left, right, count, sure, sure * n / sets[right]))
    return sorted(result, key=lambda rule: (-rule[3], -rule[2], rule[0], rule[1]))
