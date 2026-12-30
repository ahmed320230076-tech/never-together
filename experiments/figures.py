"""The figures: results/figures/*.png, 1600 pixels wide, made to be shown at 800.

python experiments/figures.py [--results results]

Sizes below are pixels at 800 wide. Each figure function returns a matplotlib Figure.
"""

import argparse
import importlib
import io
import sys
import textwrap
from pathlib import Path

import numpy as np
from matplotlib import style
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from PIL import Image

from report import (
    CLEAR,
    PROJECT,
    ReportError,
    as_good_as_the_best,
    friends_parts,
    opponent_medians,
    read,
    shop_letters,
    where,
)

TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE = "#1757ac", "#c2410c"
# Together / expected: fewer is blue, as chance says is white, more is orange.
RATIO = LinearSegmentedColormap.from_list(
    "ratio", [BLUE, "#6f9bd6", "#c9daf2", "#ffffff", "#f8d3bd", "#e08a5c", ORANGE]
).with_extremes(bad="#999999")  # the diagonal: a product with itself
LIMIT = 3  # doublings: the colours end at 1/8 and at 8
STRANGER = 0.2  # the package's limit for strangers
OWN = 0.99  # a product with this share of its sales in one shop is that shop's own
# The picture of square.csv that story.png shows. Among the most sold products of all baskets few
# or none belong to one shop, so sorting them shows next to nothing.
PICTURE = "by shop"
CHOSEN = {
    "most sold": "The 60 most sold products of all baskets, chosen without looking at the shops.",
    "by shop": "60 products: the 20 most sold own products of each shop at most, filled up with "
    "the most sold products that no shop owns.",
}

WIDTH = 800
POINT = 0.72  # one pixel, in the points that matplotlib counts in (8 inches are 800 pixels)
STYLE = {"font.family": "DejaVu Sans", "font.size": 8, "text.color": TEXT}


# What all figures share.


def write(figure, x, y, text, **options):
    """Text at x pixels from the left and y pixels from the top."""
    height = 100 * figure.get_figheight()
    options = {"va": "center", "size": 8} | options
    figure.text(x / WIDTH, 1 - y / height, text, **options)


def new_figure(height, title, wrap=82):
    figure = Figure(figsize=(8, height / 100), dpi=200, facecolor="white")
    lines = textwrap.wrap(title, wrap)
    for n, line in enumerate(lines):
        write(figure, 12, 20 + 20 * n, line, size=10.5, weight="bold")
    return figure


def panel(figure, left, top, width, height):
    """Axes at a place given in pixels from the top left corner."""
    total = 100 * figure.get_figheight()
    return figure.add_axes(
        (left / WIDTH, 1 - (top + height) / total, width / WIDTH, height / total)
    )


def box(figure, left, top, width, height, colour, **options):
    total = 100 * figure.get_figheight()
    corner = (left / WIDTH, 1 - (top + height) / total)
    patch = Rectangle(corner, width / WIDTH, height / total, facecolor=colour, **options)
    patch.set_transform(figure.transFigure)
    figure.add_artist(patch)


# The story: the same products, first mixed, then sorted by shop.


def square(folder, picture):
    """(ratios, ratios with the shops known: two matrices; the group of every place).

    A group is the number of the shop that owns the product, or None for one sold in several.
    """
    products = where(read(folder, "square_products"), picture=picture)
    cells = where(read(folder, "square"), picture=picture)
    if not products or not cells:
        raise ReportError(f"story.png: square.csv has no picture '{picture}'")
    size = len(products)
    both = np.full((2, size, size), np.nan)
    for cell in cells:
        for m, key in enumerate(("ratio", "ratio_with_shops")):
            if cell[key] is not None:
                a, b = cell["row"], cell["column"]
                both[m, a, b] = both[m, b, a] = cell[key]
    products = sorted(products, key=lambda r: r["place"])
    groups = [r["shop"] if r["share"] >= OWN else None for r in products]
    return both[0], both[1], groups


def by_shop(groups, letters):
    """The places in the order Shop A, B, C, then those in several shops."""

    def rank(n):
        return ("~", n) if groups[n] is None else (letters[groups[n]], n)

    return sorted(range(len(groups)), key=rank)


def across(ratios, groups):
    """Together / expected of all pairs of own products of two different shops."""
    found = [
        ratios[a, b]
        for a in range(len(groups))
        for b in range(a + 1, len(groups))
        if None not in (groups[a], groups[b]) and groups[a] != groups[b]
    ]
    return [value for value in found if not np.isnan(value)]


def draw_square(axes, ratios, name):
    with np.errstate(divide="ignore"):
        doublings = np.clip(np.log2(ratios), -LIMIT, LIMIT)  # never together: the darkest blue
    mesh = axes.pcolormesh(
        np.ma.masked_invalid(doublings), cmap=RATIO, vmin=-LIMIT, vmax=LIMIT,
        edgecolors="#dddddd", linewidth=0.25,
    )  # fmt: skip
    mesh.set_gid(name)
    axes.set_aspect("equal")
    axes.invert_yaxis()
    axes.set_axis_off()


def apart(wanted, halves, left, right, gap=8):
    """Middles for names of these half widths: near the wanted ones, inside, not overlapping."""
    middles, end = [], left - gap
    for middle, half in zip(wanted, halves):
        middles.append(max(middle, end + gap + half))
        end = middles[-1] + half
    end = right + gap
    for n in reversed(range(len(middles))):
        middles[n] = min(middles[n], end - gap - halves[n])
        end = middles[n] - halves[n]
    return middles


def shop_marks(figure, axes, ordered, letters, left, top, side):
    """Lines between the shops, and their names above the square."""
    size, start, names, wanted = len(ordered), 0, [], []
    for n in range(1, size + 1):
        if n < size and ordered[n] == ordered[start]:
            continue
        group = ordered[start]
        names.append("in several shops" if group is None else f"Shop {letters[group]}")
        wanted.append(left + side * (start + n) / 2 / size)
        if n < size:
            for line in (axes.axhline, axes.axvline):
                line(n, color=TEXT, lw=1 * POINT, gid="border")
        start = n
    halves = [3.4 * len(name) for name in names]
    for name, middle in zip(names, apart(wanted, halves, left, left + side)):
        write(figure, middle, top - 10, name, ha="center")


def colour_key(figure, top):
    write(figure, 250, top + 6, "fewer than chance says", ha="right")
    write(figure, 550, top + 6, "more", ha="left")
    for n in range(120):
        box(figure, 260 + n * 280 / 120, top, 280 / 120 + 0.5, 12, RATIO(n / 119))
    box(figure, 260, top, 280, 12, "none", edgecolor=MUTED, linewidth=0.5 * POINT)
    names = ((-3, "1/8"), (-1, "1/2"), (0, "as much"), (1, "2"), (3, "8 times"))
    for doublings, name in names:
        write(figure, 400 + 140 * doublings / LIMIT, top + 24, name, ha="center", color=MUTED)


def story_figure(folder, picture=None, known=False):
    picture = picture or PICTURE
    ratios, with_shops, groups = square(folder, picture)
    letters = shop_letters(folder)
    order = by_shop(groups, letters)
    mixed = np.arange(len(groups))
    if picture == "by shop":  # its own order is sorted already
        mixed = np.random.default_rng(0).permutation(len(groups))
    between = across(ratios, groups)
    title = "The same baskets, the same products: sorted by shop, a pattern appears"
    if between:
        rare = sum(value < STRANGER for value in between)
        title = (
            f"Sorted by shop: {rare:,} of {len(between):,} pairs from two shops are together "
            "under a fifth as often as chance says"
        )
    panels = [
        ("first", "In the order of sales" if picture == "most sold" else "In a random order",
         ratios, mixed),
        ("sorted", "The same, sorted by shop", ratios, order),
    ]  # fmt: skip
    if known:
        panels.append(("known", "With the shops known", with_shops, order))
    gap = 16
    side = min((WIDTH - 24 - gap * (len(panels) - 1)) / len(panels), 370)
    left = (WIDTH - side * len(panels) - gap * (len(panels) - 1)) / 2
    top = 92
    figure = new_figure(int(top + side + 96), title)
    for n, (name, head, values, places) in enumerate(panels):
        x = left + n * (side + gap)
        write(figure, x, top - 32, head, weight="bold", size=9)
        axes = panel(figure, x, top, side, side)
        draw_square(axes, values[np.ix_(places, places)], name)
        if name != "first":
            shop_marks(figure, axes, [groups[i] for i in places], letters, x, top, side)
    colour_key(figure, top + side + 14)
    note = f"Each cell is a pair of products. {CHOSEN[picture]}"
    for n, line in enumerate(textwrap.wrap(note, 125)):
        write(figure, 12, top + side + 58 + 16 * n, line, color=MUTED)
    return figure


# What becomes of friends and strangers.

# The parts of a bar: (row of friends.csv, name, colour). Grey is what the shops explain.
EXPLAINED_GREY = "#d4d4d4"
FRIENDS = (
    ("friends: stay", "still friends", ORANGE),
    ("friends: partly shops", "in between", "#f8d3bd"),
    ("friends: same shop", "mostly the same shop", EXPLAINED_GREY),
)
STRANGERS = (
    ("strangers: stay", "rivals", BLUE),
    ("strangers: partly shops", "in between", "#d3e2f6"),
    ("strangers: different shops", "mostly different shops", EXPLAINED_GREY),
)


def median_pairs(rows):
    """The median number of pairs over the directions, as the table of report.py shows it."""
    every = [row["pairs"] for row in where(rows, least=0)]
    return float(np.median(every)) if every else 0.0


def friend_shares(folder, parts):
    """([(kind, name, colour, median count, share of the bar)], number of directions)."""
    found = friends_parts(folder)
    counts = [median_pairs(found[kind]) for kind, _, _ in parts]
    total = sum(counts)
    if not total:
        raise ReportError("friends.png: friends.csv has no such pairs")
    directions = max(len(where(found[kind], least=0)) for kind, _, _ in parts)
    return [(*part, count, count / total) for part, count in zip(parts, counts)], directions


def stacked_bar(figure, top, head, parts):
    write(figure, 12, top, head, weight="bold", size=9)
    x = 12
    for kind, _, colour, count, share in parts:
        width = 776 * share
        if count:
            box(figure, x, top + 16, width, 44, colour, edgecolor="white", linewidth=2 * POINT,
                gid=kind)  # fmt: skip
        if width >= 62:
            dark = colour in (ORANGE, BLUE)
            write(figure, x + width / 2, top + 38, f"{share:.0%}", ha="center", size=11,
                  weight="bold", color="white" if dark else TEXT)  # fmt: skip
        x += width
    x = 12
    for _, name, colour, count, share in parts:  # the names, in the order of the bar
        text = f"{name}: {count:,.0f} {'pair' if round(count) == 1 else 'pairs'} ({share:.0%})"
        box(figure, x, top + 70, 11, 11, colour, edgecolor=MUTED, linewidth=0.5 * POINT)
        write(figure, x + 16, top + 76, text)
        x += 16 + 6.3 * len(text) + 22


def friends_figure(folder):
    friends, directions = friend_shares(folder, FRIENDS)
    strangers, _ = friend_shares(folder, STRANGERS)
    apart, same = strangers[2][4], friends[2][4]
    title = (
        f"The shops are the main reason for {apart:.0%} of the pairs that avoid each other, "
        f"{'but for only' if same < apart else 'and for'} {same:.0%} of the friends"
    )
    figure = new_figure(330, title, wrap=75)  # two lines, broken at the comma
    for top, head, kind, parts in (
        (68, "Friends at first sight: together over twice as often as expected", "friends",
         friends),
        (178, "Strangers at first sight: together under a fifth as often", "strangers", strangers),
    ):  # fmt: skip
        total = median_pairs(friends_parts(folder)[f"{kind} at first sight"])
        stacked_bar(figure, top, f"{head} ({total:,.0f} pairs)", parts)
    note = (
        "In between: the shops explain less than half, and what is left no longer stands out. "
        "Shops found on one half of the baskets, pairs counted in the other half. Medians of "
        f"{directions} such runs, so the parts need not add up exactly."
    )
    for n, line in enumerate(textwrap.wrap(note, 125)):
        write(figure, 12, 290 + 16 * n, line, color=MUTED)
    return figure


# Made-up markets: our program against the best other method.


def market_rows(folder):
    """[(setting, ours, the best other method, all in one shop)]."""
    rows = []
    for setting, (columns, one) in opponent_medians(folder).items():
        ours, *others = [median for median, _ in columns.values()]
        rows.append((setting, ours, max(others), one))
    return rows


def market_counts(rows):
    """(settings where we are clearly ahead, about equal, behind; how many nobody solves).

    Counted on the values as they are shown. Clearly: by more than CLEAR.
    """
    found = [row for row in rows if max(row[1], row[2]) - row[3] >= CLEAR - 1e-9]
    lead = {s: round(ours, 3) - round(best, 3) for s, ours, best, _ in found}
    ahead = [s for s, value in lead.items() if value > CLEAR + 1e-9]
    behind = [s for s, value in lead.items() if value < -CLEAR - 1e-9]
    equal = [s for s in lead if s not in ahead and s not in behind]
    return ahead, equal, behind, len(rows) - len(found)


def market_title(rows):
    """Where we win, where it is a tie and where we lose."""
    ahead, equal, behind, none = market_counts(rows)
    text = f"Told nothing, never-together is over {100 * CLEAR:g} points ahead of the best other "
    text += f"method in {len(ahead)} of {len(rows)} made-up markets, about equal in {len(equal)}"
    if behind:
        names = ", ".join(behind) if len(behind) <= 2 else f"{len(behind)} others"
        text += f", behind in {names}"
    if none:
        text += f"; in {none} no method finds the shops"
    return text


def markets_figure(folder):
    rows = market_rows(folder)
    step, top = 34, 112
    height = top + step * len(rows) + 66
    figure = new_figure(height, market_title(rows))
    axes = panel(figure, 140, top, 510, step * len(rows))
    low = min(min(row[1:]) for row in rows)
    low = max(0.0, np.floor(10 * low - 0.2) / 10)
    axes.set(xlim=(low, 1.015), ylim=(len(rows) - 0.5, -0.5))
    ours, best, one = (np.array([row[n] for row in rows]) for n in (1, 2, 3))
    places = np.arange(len(rows))
    axes.hlines(places, low, 1.015, color=GRID, lw=POINT, zorder=0)
    axes.plot(one, places, "|", ms=18 * POINT, mew=2 * POINT, color="#8c8c8c", gid="one")
    axes.plot(best, places, "o", ms=11 * POINT, mew=2 * POINT, mec=TEXT, mfc="none", gid="best")
    axes.plot(ours, places, "o", ms=9 * POINT, mew=0, color=BLUE, gid="ours")
    ticks = np.arange(low, 1.001, 0.1)
    axes.set_xticks(ticks, [f"{100 * t:.0f}%" for t in ticks])
    axes.tick_params(length=0, colors=MUTED, labelsize=8)
    axes.set_yticks([])
    for side in axes.spines.values():
        side.set_visible(False)
    for n, (setting, mine, other, _) in enumerate(rows):
        y = top + step * (n + 0.5)
        write(figure, 128, y, setting, ha="right")
        for x, share in ((712, mine), (784, other)):  # bold as in the table
            good = as_good_as_the_best(share, max(mine, other), one[n])
            weight = "bold" if good else "normal"
            write(figure, x, y, f"{100 * share:.1f}%", ha="right", weight=weight)
    write(figure, 712, top - 10, "ours", ha="right", color=MUTED)
    write(figure, 784, top - 10, "best other", ha="right", color=MUTED)
    # The three marks are named above the first row, with a line to each.
    named = sorted([(one[0], "all in one shop"), (best[0], "best other method"),
                    (ours[0], "never-together")])  # fmt: skip
    for (value, name), x in zip(named, (0.12, 0.5, 0.86)):
        axes.annotate(
            name, (value, -0.12), (x, 1 + 26 / (step * len(rows))), textcoords="axes fraction",
            ha="center", va="center", size=8, annotation_clip=False,
            arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8 * POINT, "shrinkB": 3},
        )  # fmt: skip
    write(figure, 395, height - 34, "baskets placed in the right shop", ha="center")
    baskets = importlib.import_module("opponents").BASKETS
    note = (
        f"Medians, {baskets:,} baskets in each market. Bold: at most {100 * CLEAR:g} points behind "
        "the best. All other methods but one are told the number of shops."
    )
    write(figure, 12, height - 13, note, color=MUTED)
    return figure


FIGURES = {"story": story_figure, "friends": friends_figure, "markets": markets_figure}


def png(figure):
    """The bytes of the picture. 256 colours keep it small; no dates or versions are stored."""
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png")
    picture = Image.open(buffer).convert("RGB").quantize(256, dither=Image.Dither.NONE)
    small = io.BytesIO()
    picture.save(small, format="png", optimize=True)
    return small.getvalue()


def main(argv=None):
    """Exit code 0; 1 if a figure could not be made (the others are written)."""
    parser = argparse.ArgumentParser(description="Figures from the CSV files of the experiments.")
    parser.add_argument("--results", type=Path, default=PROJECT / "results")
    args = parser.parse_args(argv)
    if not args.results.is_dir():
        print(f"there is no folder {args.results.name}", file=sys.stderr)
        return 1
    (args.results / "figures").mkdir(exist_ok=True)
    failed = False
    for name, draw in FIGURES.items():
        try:
            with style.context(["default", STYLE]):
                picture = png(draw(args.results))
        except ReportError as error:
            print(error, file=sys.stderr)
            failed = True
            continue
        (args.results / "figures" / f"{name}.png").write_bytes(picture)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
