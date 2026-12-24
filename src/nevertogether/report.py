"""The results as plain text, and the table of pairs as a CSV file."""

import csv

import numpy as np

from .baskets import popular, sales
from .market import right_share
from .pairs import CANNOT_MEET, least_expected
from .shops import place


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
    return [f"{baskets}, {_count(data.B.shape[1], 'product')}."]


def shop_lines(data, shops, examples=5):
    if len(shops.shares) == 1:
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


def _neighbour_lines(data, table, show):
    rows = np.flatnonzero(table["kind"] == "neighbours")
    before = len(rows) + int(np.sum(table["kind"] == "friends"))
    if not before:
        return ["Only neighbours: there is no friendship that the shops could explain."]
    seen = _count(before, "friendship")
    verb = "disappears" if len(rows) == 1 else "disappear"
    number = f"{len(rows):,d}" if len(rows) else "none"
    head = (
        f"Only neighbours: of {seen} seen without the shops, {number} {verb} "
        "when the shops are known."
    )
    lines = [head]
    for n in _largest(rows, table["together"] - table["expected"], show):
        names = f"{data.products[table['i'][n]]} | {data.products[table['j'][n]]}"
        lines.append(
            f"  {names}: {table['together'][n]:,d} together, "
            f"{_number(table['expected'][n])} expected without shops, "
            f"{_number(table['with_shops'][n])} with them"
        )
    return lines


def _stranger_lines(table):
    """What became of the pairs that seemed to avoid each other before the shops were known."""
    rivals, apart, between = (
        int(np.sum(table["kind"] == kind)) for kind in ("rivals", "cannot meet", "strangers")
    )
    seen = rivals + apart + between
    if not seen:
        return ["Different shops: without the shops, no pair seemed to avoid each other."]
    lines = [
        f"Different shops: without the shops, {_count(seen, 'pair')} seemed to avoid each other."
    ]
    if rivals:
        lines.append(f"  {rivals:,d} still {'does' if rivals == 1 else 'do'}: the rivals above.")
    if apart:
        few = f"expected less than {CANNOT_MEET:.0f} times with the shops known"
        lines.append(f"  {apart:,d} can hardly meet: {few}.")
    if between:
        lines.append(f"  {between:,d} in between: the shops explain a part of it.")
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
        lines += ["", *_neighbour_lines(data, table, show)]
        lines += ["", *_stranger_lines(table)]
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


def save_csv(path, data, table):
    """One line for every pair that is not "neither"."""
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["product_a", "product_b", "together", "expected", "with_shops", "kind"])
        rows = np.flatnonzero(table["kind"] != "neither")
        for n in rows:
            writer.writerow(
                [
                    data.products[table["i"][n]],
                    data.products[table["j"][n]],
                    table["together"][n],
                    f"{table['expected'][n]:.6g}",
                    f"{table['with_shops'][n]:.6g}",
                    table["kind"][n],
                ]
            )
    return len(rows)
