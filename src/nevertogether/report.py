"""The results as plain text, and the table of pairs as a CSV file."""

import csv
import os
from contextlib import contextmanager, suppress

import numpy as np

from .baskets import popular, sales
from .market import right_share
from .pairs import least_expected
from .shops import FEWEST_PRODUCTS, SMALLEST_PART, place, small_baskets

# For each side of first sight: the first sentence, the kind of a pair that stays, the kind of the
# other side, the kind that the shops explain and the words for it.
SIDES = {
    "friends": (
        "At first sight, without the shops, {} looked like friends.",
        "friends",
        "rivals",
        "same shop",
        "together mostly because the same shop sells them",
    ),
    "strangers": (
        "At first sight, {} seemed to avoid each other.",
        "rivals",
        "friends",
        "different shops",
        "apart mostly because different shops sell them",
    ),
}


def _count(number, one, many=None):
    """'1 pair', '2 pairs', '0 pairs'."""
    return f"{number:,d} {one if number == 1 else many or one + 's'}"


def _number(value):
    """An expected number: one decimal only where it matters."""
    return f"{value:,.0f}" if value >= 10 else f"{value:.1f}"


def _share(part):
    percent = 100 * part
    if 0 < percent < 1:
        return "less than 1%"
    if 99 < percent < 100:
        return "more than 99%"
    return f"{percent:.0f}%"


def letter(shop):
    return chr(ord("A") + shop) if shop < 26 else str(shop + 1)


def size_lines(data):
    baskets = _count(data.B.shape[0], "basket")
    return [f"{baskets}, {_count(data.B.shape[1], 'product')}.", *data.notes]


def shop_lines(data, shops, examples=5):
    if len(shops.shares) == 1:
        if data.B.shape[0] >= SMALLEST_PART and small_baskets(data.B[:, shops.columns]):
            return [
                "No shops were looked for: the baskets hold fewer than "
                f"{FEWEST_PRODUCTS} products on average."
            ]
        return ["The baskets do not fall into shops."]
    lines = [f"{len(shops.shares)} shops, found from the baskets alone."]
    lines.append("(A shop here may also be a region or a warehouse.)")
    order = popular(data.B, data.B.shape[1])
    for k, part in enumerate(shops.shares):
        own = order[shops.owner[order] == k]
        text = f"  Shop {letter(k)}: {_share(part)} of the baskets, "
        if len(own):
            names = ", ".join(data.products[j] for j in own[:examples])
            text += f"{_count(len(own), 'product')} of its own. Most sold of them: {names}"
        else:
            text += "no products of its own."
        lines.append(text)
    return lines


def _pair_lines(data, table, rows, expected):
    lines = []
    for n in rows:
        names = f"{data.products[table['i'][n]]} | {data.products[table['j'][n]]}"
        counts = f"{table['together'][n]:,d} together, {_number(expected[n])} expected"
        lines.append(f"  {names}: {counts}")
    return lines


def _largest(rows, value, show):
    return rows[np.argsort(-value[rows], kind="stable")][:show]


def _rival_lines(data, table, expected, show, several):
    rows = np.flatnonzero(table["kind"] == "rivals")
    if not len(rows):
        return ["Rivals: none found."]
    return [
        f"Rivals: {_count(len(rows), 'pair is', 'pairs are')} together less than a fifth as "
        f"often as expected{', inside a shop' if several else ''}.",
        "(One may replace the other, or different customers buy them.)",
        *_pair_lines(data, table, _largest(rows, expected, show), expected),
    ]


def _friend_lines(data, table, expected, show, several):
    rows = np.flatnonzero(table["kind"] == "friends")
    if not len(rows):
        return ["Friends: none found."]
    surplus = table["together"] - expected
    return [
        f"Friends: {_count(len(rows), 'pair is', 'pairs are')} together more than twice as "
        f"often as expected{', the shops taken into account' if several else ''}.",
        *_pair_lines(data, table, _largest(rows, surplus, show), expected),
    ]


def _first_sight_lines(data, table, side, show):
    """What became of the pairs that looked like friends, or strangers, without the shops."""
    start, stays, other, reason, words = SIDES[side]
    seen = table["first_sight"] == side
    total = int(seen.sum())
    if not total:
        return [start.format("no pair")]
    lines = [start.format(_count(total, "pair"))]
    for kind, one, many in (
        (stays, "pair still does", "pairs still do"),
        (other, "pair is the other way round", "pairs are the other way round"),
    ):
        number = int(np.sum(seen & (table["kind"] == kind)))
        if number:
            who = "it is" if number == 1 else "they are"
            lines.append(f"  {_count(number, one, many)}: {who} among the {kind} above.")
    rows = np.flatnonzero(seen & (table["kind"] == reason))
    if len(rows):
        lines.append(f"  {_count(len(rows), 'pair is', 'pairs are')} {words}.")
    between = int(np.sum(seen & (table["kind"] == "partly shops")))
    if between:
        counted = _count(between, "pair is", "pairs are")
        lines.append(f"  {counted} in between: the shops explain less than half of it.")
    if len(rows) and show:
        lines.append("That pair:" if len(rows) == 1 else f"The largest of the {len(rows):,d}:")
        for n in _largest(rows, np.abs(table["together"] - table["expected"]), show):
            names = f"{data.products[table['i'][n]]} | {data.products[table['j'][n]]}"
            lines.append(
                f"  {names}: {table['together'][n]:,d} together, "
                f"{_number(table['expected'][n])} expected at first sight, "
                f"{_number(table['with_shops'][n])} with the shops"
            )
    return lines


def pair_lines(data, shops, table, top, show):
    """The text about the pairs. `top`: how many products were looked at."""
    pairs = len(table["i"])
    if not pairs:
        return ["Warning: no pair can be judged: the file has fewer than two products."]
    lines = [f"Pairs of the {min(top, data.B.shape[1]):,d} most sold products."]
    several = len(shops.shares) > 1
    expected = table["with_shops"] if several else table["expected"]
    judged = np.any(table["kind"] != "neither")
    most = table["expected"].max()
    if np.diff(data.B.indptr).max() < 2:
        lines.append("Warning: no pair can be judged: no basket holds two products.")
        return lines
    if not judged and most < least_expected(pairs):
        lines.append(
            "Warning: no pair can be judged: even the most popular pair is expected only "
            f"{_number(most)} times by chance. More baskets are needed."
        )
        return lines
    if several:
        lines.append("Note: the shops were found from the same baskets that are counted here.")
    lines += ["", *_rival_lines(data, table, expected, show, several)]
    lines += ["", *_friend_lines(data, table, expected, show, several)]
    if several:
        for side in SIDES:
            lines += ["", *_first_sight_lines(data, table, side, show)]
    return lines


def _planted_line(data, table, kind, planted):
    """How many planted pairs were found, and how many other pairs got the same name."""
    sold = sales(data.B)
    wanted = {frozenset(pair) for pair in planted}
    rows = np.flatnonzero(table["kind"] == kind)
    called = {frozenset((table["i"][n], table["j"][n])) for n in rows}
    there = sum(1 for pair in wanted if all(sold[list(pair)]))
    return (
        f"Planted {kind} found: {len(wanted & called)} of {there}. "
        f"Other pairs called {kind}: {len(called - wanted):,d}."
    )


def truth_lines(data, truth, shops, table):
    """For the demo: how much of the planted truth was found."""
    found = place(shops, data.B).argmax(axis=1)
    real = ", ".join(_share(part) for part in np.bincount(truth.shop) / len(truth.shop))
    return [
        f"The truth: {_count(len(truth.sold), 'shop')} ({real} of the baskets). "
        f"Found: {_count(len(shops.shares), 'shop')}; "
        f"{_share(right_share(found, truth.shop))} of the baskets are in the right one.",
        _planted_line(data, table, "rivals", truth.rivals),
        _planted_line(data, table, "friends", truth.friends),
        "(Tastes also make pairs meet often or rarely, so the other pairs are not all wrong.)",
    ]


@contextmanager
def _replacing(path):
    """A file to write that takes the place of `path` only when it has been written completely.

    It is written beside it and then renamed; after an error or Ctrl+C it is removed, and what was
    at `path` before is still there.
    """
    # "-sig" puts a mark in front; without it Excel shows names such as "Jalapeño" wrong.
    options = {"newline": "", "encoding": "utf-8-sig"}
    if os.path.exists(path) and not os.path.isfile(path):  # a device such as NUL: nothing to rename
        with open(path, "w", **options) as file:
            yield file
        return
    target = os.path.realpath(path)  # through a link, not over it
    part = os.path.join(os.path.dirname(target), f"nevertogether-{os.getpid()}.part")
    file = open(part, "x", **options)  # "x": never over another file
    try:
        with file:
            yield file
        os.replace(part, target)
    except BaseException:  # KeyboardInterrupt, too
        with suppress(OSError):
            os.remove(part)
        raise


def _row(data, table, n):
    return [
        data.products[table["i"][n]],
        data.products[table["j"][n]],
        table["together"][n],
        f"{table['expected'][n]:.6g}",
        f"{table['with_shops'][n]:.6g}",
        table["first_sight"][n],
        table["kind"][n],
    ]


def save_csv(path, data, table):
    """One line for every pair that is not "neither"."""
    with _replacing(path) as file:
        writer = csv.writer(file, lineterminator="\n")
        header = ["product_a", "product_b", "together", "expected", "with_shops"]
        writer.writerow([*header, "first_sight", "kind"])
        rows = np.flatnonzero(table["kind"] != "neither")
        for n in rows:
            writer.writerow(_row(data, table, n))
    return len(rows)
