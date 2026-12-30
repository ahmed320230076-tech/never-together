"""The figures, from hand-made CSV files: what they show, and the PNG files."""

import numpy as np
import pytest
from matplotlib import style
from matplotlib.colors import to_hex
from matplotlib.text import Text
from PIL import Image
from test_report_tables import FRIEND_COLUMNS, everything, friend_row, make

import figures
import friends

# Places 2 and 4 belong to shop 1 (the larger one: A), places 0 and 3 to shop 0 (B). Place 1 is
# sold in both, place 5 has 98% of its sales in one shop, which is not enough.
PRODUCTS = [(0, 1.0), (0, 0.5), (1, 0.995), (0, 0.99), (1, 1.0), (1, 0.98)]


def ratio(a, b):
    return (10 * a + b) / 100  # a value for each pair that says which pair it is


def square_files(folder):
    pairs = [(a, b) for a in range(6) for b in range(a + 1, 6)]
    rows, products = [], []
    for picture, scale in (("by shop", 1), ("most sold", 0)):
        rows += [(picture, a, b, scale * ratio(a, b), 2.0, "neither") for a, b in pairs]
        products += [(picture, place, *PRODUCTS[place]) for place in range(6)]
    make(folder, "square", "picture row column ratio ratio_with_shops kind", rows)
    make(folder, "square_products", "picture place shop share", products)


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    path = everything(tmp_path_factory.mktemp("figures"))
    square_files(path)
    return path


def draw(name, folder, **options):
    with style.context(["default", figures.STYLE]):
        return figures.FIGURES[name](folder, **options)


def texts(figure):
    return [text.get_text() for text in figure.findobj(Text) if text.get_text()]


def title(figure):
    """The lines of the title, put together again."""
    return " ".join(t.get_text() for t in figure.texts if t.get_weight() == "bold"
                    and t.get_fontsize() == 10.5)  # fmt: skip


def mesh(figure, name):
    found = figure.findobj(lambda a: a.get_gid() == name)
    return np.ma.filled(found[0].get_array().astype(float), np.nan).reshape(6, 6)


def test_story_sorts_by_shop_and_counts_the_pairs_of_two_shops(folder):
    figure = draw("story", folder)
    # Own pairs of two shops: (0,2) .02, (0,4) .04, (2,3) .23, (3,4) .34.
    assert title(figure).startswith("Sorted by shop: 2 of 4 pairs from two shops")
    names = [t for t in texts(figure) if t.startswith(("Shop ", "in several"))]
    assert names == ["Shop A", "Shop B", "in several shops"]
    shown = mesh(figure, "sorted")
    order = [2, 4, 0, 3, 1, 5]
    for row, column in ((0, 1), (0, 2), (2, 3), (4, 5), (1, 4)):
        a, b = sorted((order[row], order[column]))
        assert shown[row, column] == pytest.approx(max(np.log2(ratio(a, b)), -3))
    assert np.isnan(np.diag(shown)).all()
    assert not np.allclose(mesh(figure, "first"), shown, equal_nan=True)  # mixed, not sorted
    assert len(figure.axes) == 2 and "most sold own products" in " ".join(texts(figure))


def test_story_can_show_the_other_picture_and_the_third_square(folder):
    figure = draw("story", folder, picture="most sold", known=True)
    assert len(figure.axes) == 3
    assert np.nanmax(mesh(figure, "first")) == -3  # never together is the darkest blue
    assert np.nanmin(mesh(figure, "known")) == 1  # 2.0 times with the shops known


def patch(figure, kind):
    return figure.findobj(lambda a: a.get_gid() == kind)[0]


def test_friends_shows_medians_of_the_parts(folder):
    figure = draw("friends", folder)
    # Friends: 40 stay, 12 in between, 8 same shop. Strangers: 8, 10 and 180 (see FRIEND_VALUES).
    assert title(figure) == (
        "The shops are the main reason for 91% of the pairs that avoid each other, "
        "but for only 13% of the friends"
    )
    # two lines, broken at the comma
    assert [t.get_text().endswith(",") for t in figure.texts if t.get_fontsize() == 10.5] == [
        True,
        False,
    ]
    words = texts(figure)
    assert [t for t in words if " pairs (" in t and ": " in t and "sight" not in t] == [
        "still friends: 40 pairs (67%)",
        "in between: 12 pairs (20%)",
        "mostly the same shop: 8 pairs (13%)",
        "rivals: 8 pairs (4%)",
        "in between: 10 pairs (5%)",
        "mostly different shops: 180 pairs (91%)",
    ]
    # The whole of a bar is what the table shows for first sight, not the sum of its parts.
    heads = [t for t in words if "at first sight:" in t]
    assert [head.split("(")[1] for head in heads] == ["80 pairs)", "200 pairs)"]
    assert "over twice as often as expected" in heads[0] and "under a fifth" in heads[1]
    for kind, part in (
        ("friends: stay", 40 / 60),
        ("friends: partly shops", 12 / 60),
        ("friends: same shop", 8 / 60),
        ("strangers: stay", 8 / 198),
        ("strangers: partly shops", 10 / 198),
        ("strangers: different shops", 180 / 198),
    ):
        assert patch(figure, kind).get_width() == pytest.approx(776 * part / 800), kind
    assert any(t.startswith("In between: ") for t in words)


def test_friends_colours_and_numbers_in_the_bars(folder):
    figure = draw("friends", folder)

    def colour(kind):
        return to_hex(patch(figure, kind).get_facecolor())

    assert colour("friends: stay") == figures.ORANGE and colour("strangers: stay") == figures.BLUE
    assert colour("friends: same shop") == colour("strangers: different shops") == "#d4d4d4"
    assert colour("friends: partly shops") == "#f8d3bd"
    assert colour("strangers: partly shops") == "#d3e2f6"
    # Numbers inside the bars: white on the full colour, dark on the tints and the grey, and none
    # in the two parts of 4% and 5%.
    big = [t for t in figure.texts if t.get_weight() == "bold" and t.get_text().endswith("%")]
    assert [(t.get_text(), t.get_color()) for t in big] == [
        ("67%", "white"),
        ("20%", figures.TEXT),
        ("13%", figures.TEXT),
        ("91%", figures.TEXT),
    ]


def test_friends_title_when_the_friends_are_explained_more(tmp_path):
    kinds = ("friends: stay", "friends: same shop", "friends: partly shops", "strangers: stay")
    pairs = dict(zip(kinds, (1, 3, 0, 3)), **{"strangers: different shops": 1})
    rows = [
        friend_row("direction", 0, 0, kind, pairs.get(kind, 0), 0, 0, None, None, None)
        for kind in friends.TABLE
    ]
    make(tmp_path, "friends", FRIEND_COLUMNS, rows)
    figure = draw("friends", tmp_path)
    assert title(figure) == (
        "The shops are the main reason for 25% of the pairs that avoid each other, "
        "and for 75% of the friends"
    )
    assert "still friends: 1 pair (25%)" in texts(figure)


def test_markets_takes_the_best_other_method_at_5000_baskets(folder):
    figure = draw("markets", folder)
    marks = {line.get_gid(): list(line.get_xdata()) for line in figure.axes[0].lines}
    assert marks == {
        "ours": [0.95, 0.90, 0.606, 0.95],
        "best": [0.99, 0.70, 0.612, 0.934],
        "one": [0.50, 0.60, 0.60, 0.50],
    }
    assert title(figure) == (
        "Told nothing, never-together is over 2 points ahead of the best other method in 1 of 4 "
        "made-up markets, about equal in 1, behind in middle; in 1 no method finds the shops"
    )
    words = texts(figure)
    assert [t for t in words if t in ("middle", "2 shops", "10% own", "no tastes")] == [
        "middle", "2 shops", "10% own", "no tastes"
    ]  # fmt: skip
    assert {"never-together", "best other method", "all in one shop"} <= set(words)
    bold = [t.get_text() for t in figure.texts if t.get_weight() == "bold"]
    # as in the table: in "10% own" nobody finds the shops
    assert [t for t in bold if t.endswith("%")] == ["99.0%", "90.0%", "95.0%", "93.4%"]


def test_a_lead_of_two_points_is_not_clearly_ahead():
    rows = [("a", 0.92, 0.90, 0.5), ("b", 0.921, 0.90, 0.5), ("c", 0.88, 0.90, 0.5),
            ("d", 0.879, 0.90, 0.5), ("e", 0.51, 0.505, 0.5)]  # fmt: skip
    assert figures.market_counts(rows) == (["b"], ["a", "c"], ["d"], 1)


@pytest.mark.parametrize("name", figures.FIGURES)
def test_every_line_of_text_fits_into_the_picture(folder, name):
    figure = draw(name, folder)
    figure.canvas.draw()
    for text in figure.texts:
        box = text.get_window_extent()
        assert box.x0 >= 0 and box.x1 <= figure.bbox.width, text.get_text()


@pytest.mark.parametrize("name", figures.FIGURES)
def test_no_font_is_below_11_pixels_at_800(folder, name):
    sizes = [t.get_fontsize() for t in draw(name, folder).findobj(Text) if t.get_text()]
    assert min(sizes) >= 11 * figures.POINT


def test_every_picture_is_written_small_and_the_same_twice(folder):
    assert figures.main(["--results", str(folder)]) == 0
    first = {p.name: p.read_bytes() for p in (folder / "figures").iterdir()}
    assert sorted(first) == ["friends.png", "markets.png", "story.png"]
    assert figures.main(["--results", str(folder)]) == 0
    for name, data in first.items():
        assert data == (folder / "figures" / name).read_bytes(), name
        assert len(data) <= 150_000, name
        with Image.open(folder / "figures" / name) as picture:
            assert picture.width == 1600 and not picture.info.keys() - {"dpi", "transparency"}


def test_a_missing_file_stops_only_its_figure(tmp_path, capsys):
    everything(tmp_path)
    assert figures.main(["--results", str(tmp_path)]) == 1
    assert "square_products.csv is missing" in capsys.readouterr().err
    assert sorted(p.name for p in (tmp_path / "figures").iterdir()) == [
        "friends.png",
        "markets.png",
    ]
    assert figures.main(["--results", str(tmp_path / "no")]) == 1
    assert "there is no folder no" in capsys.readouterr().err
