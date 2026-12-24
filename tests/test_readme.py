"""The README against results/ and the code: a changed result, setting or typing mistake fails.

A claim is a sentence of the README with {} where its numbers belong, followed by those numbers,
worked out here. What the words say is asserted beside it.
"""

import importlib
import json
import platform
import re
import shlex
from functools import cache
from pathlib import Path

import numpy as np
import pytest

import figures
import notebook
import planted
import report
import run
import shops as shops_experiment
from nevertogether import cli, pairs, shops
from report import CLEAR

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
README = (ROOT / "README.md").read_text(encoding="utf-8")
FOLDED = " ".join(README.split())
SETUP = json.loads((RESULTS / "setup.json").read_text(encoding="utf-8"))
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def source(file):
    return (ROOT / file).read_text(encoding="utf-8")


@cache
def table(name):
    return report.read(RESULTS, name)


def rows(name, **wanted):
    return report.where(table(name), **wanted)


def median(found, key):
    return float(np.median(report.column(found, key)))


def percent(share):
    return f"{100 * share:.0f}"


def pair(first, second):
    """The numbers of a pair with a name, from whichever list it is in."""
    return next(
        r for r in table("named_pairs") if (r["product_1"], r["product_2"]) == (first, second)
    )


def per_thousand(found, key):
    return f"{1000 * np.median(report.shares(found, key, 'new_baskets')):.0f}"


def group(kind):
    return rows("friends", setting="direction", least=0, kind=kind)


def in_one_aisle(kind):
    """(share of the pairs in one aisle, the same for similar pairs), as the table shows them."""
    found = group(kind)
    return (percent(np.median(report.shares(found, part, whole)))
            for part, whole in (("same_aisle", "pairs"), ("near_same_aisle", "near")))  # fmt: skip


@cache
def of_figure(which):
    """{row of friends.csv: its share of the bar in friends.png}."""
    parts, _ = figures.friend_shares(RESULTS, which)
    return {kind: share for kind, _, _, _, share in parts}


def markets(setting, finder="both"):
    return rows("planted", setting=setting, finder=finder)


@cache
def product_names():
    """All names of products in results/: the terms of the data allow results, not the list."""
    names = {r[key] for file, *keys in (("named_pairs", "product_1", "product_2"),
                                        ("own_products", "product"))
             for r in table(file) for key in keys}  # fmt: skip
    return names | {name for r in table("rules_named") for side in ("left", "right")
                    for name in r[side].split(" + ")}  # fmt: skip


def right_number(setting):
    return sum(r["shops"] == r["true_shops"] for r in markets(setting))


# fmt: off
def opening():
    (every,) = rows("shops", setting="all")
    fruit = pair("Banana", "Bag of Organic Bananas")
    yield ("In {} grocery orders, bananas and the bag of organic bananas were bought together {} "
           "times. By chance it would have been {} times.",
           f"{every['baskets']:,}", fruit["together"], f"{fruit['expected']:,.0f}")
    apart = pair("Banana", "Packaged Grape Tomatoes")
    assert apart in rows("named_pairs", list="different shops")
    assert apart["together"] == 1 and apart["with_shops"] < 1
    yield ("Bananas and packaged grape tomatoes were bought together once, and by chance it would "
           "have been {} times.", f"{apart['expected']:.0f}")
    shares = sorted(report.column(rows("shop_sizes", setting="all"), "share"), reverse=True)
    halves = rows("shops", setting="halves")
    assert {r["shops"] for r in halves} == {len(shares)}
    yield ("**There are {} hidden shops.** They have {}%, {}% and {}% of the orders.",
           WORDS[len(shares)], *map(percent, shares))
    yield ("Of every {} orders of the other half that could mix products of two shops, {} do. By "
           "chance it would be {}.", f"{1000:,}", per_thousand(halves, "mixed"),
           per_thousand(halves, "mixed_by_chance"))
    assert (pairs.FRIEND, pairs.STRANGER, pairs.MOSTLY) == (2, 1 / 5, 1 / 2)
    apart = of_figure(figures.STRANGERS)
    yield ("{} pairs of products are together less than a fifth as often as by chance. For {}% of "
           "them the shops explain more than half of the gap.",
           f"{median(group('strangers at first sight'), 'pairs'):,.0f}",
           percent(apart["strangers: different shops"]))
    close = of_figure(figures.FRIENDS)
    yield ("{} pairs look like friends: together more than twice as often as by chance. For {}% of "
           "them the shops explain more than half of it.",
           f"{median(group('friends at first sight'), 'pairs'):,.0f}",
           percent(close["friends: same shop"]))
    assert pair("Organic Strawberries", "Strawberries")["same_aisle"] == 1
    aisle, similar = in_one_aisle("rivals")
    yield ("{} pairs avoid each other inside their shop, too, and {}% of them stand in one aisle, "
           "for example organic and other strawberries. For random pairs with the same expected "
           "number it is {}%.",
           f"{median(group('rivals'), 'pairs'):.0f}", aisle, similar)
    usual = rows("chance", data="shuffled", way="usual")
    yield ("The usual measure, the lift, still said \"more often than by chance\" for {}% of all "
           "pairs.", percent(np.median(report.shares(usual, "above", "pairs"))))
    assert planted.MIDDLE["own"] == 1 / 2
    yield ("In {} of {} made-up supermarkets with one, two, three or five shops the program found "
           "the right number. These were clear cases: half of the products were sold in one shop "
           "only.", sum(map(right_number, CLEAR_MARKETS)), len(CLEAR_MARKETS) * planted.SEEDS)
    assert planted.SETTINGS["10% own"] == {"own": 1 / 10}
    assert {r["shops"] for r in markets("10% own")} == {1}
    yield ("With a tenth it did not find the shops.",)


def how_it_works():
    take = shops.start_pairs.__defaults__[1]
    yield ("It tries up to {} such pairs and {} random splits.", WORDS[take],
           WORDS[shops.RANDOM_STARTS])
    yield ("A cut counts only if both sides have at least {} *own products*, which means that {}% "
           "of their sales are on this side, and if these are at least {}% of all products that "
           "sell enough to be judged.", shops.FEWEST_OWN,
           percent(shops.own_products.__defaults__[0]), percent(shops.OWN_SHARE))
    yield ("the chance to see even one false pair among all of them is kept at about {}%.",
           percent(pairs.RISK))


FRUIT = ("banana", "strawberr", "avocado", "lemon", "raspberr", "clementine")
CLEAR_MARKETS = ("middle", "1 shop", "2 shops", "5 shops")


def same_fruit(row):
    names = row["product_1"].lower(), row["product_2"].lower()
    return any(all(fruit in name for name in names) for fruit in FRUIT)


def what_never_meets():
    ten = rows("named_pairs", list="never")[:10]
    same = [r for r in ten if same_fruit(r)]
    (other,) = [r for r in ten if not same_fruit(r)]
    assert (other["product_1"], other["product_2"]) == ("Banana", "Clementines")
    yield ("{} of these {} pairs are the same fruit twice. The other one is bananas and "
           "clementines, and there the shops explain everything: {} times together, and {} times "
           "is what chance gives with the shops known.",
           WORDS[len(same)].capitalize(), WORDS[len(ten)], other["together"],
           f"{other['with_shops']:.0f}")
    classes = report.grouped(rows("chance_sizes", data="shuffled"), "least").values()
    ratios = [sum(report.column(here, "together")) / sum(report.column(here, "fair"))
              for here in classes]  # fmt: skip
    yield ("In the shuffled baskets this program's expected numbers are right to {}%.",
           f"{100 * max(abs(r - 1) for r in ratios):.1f}")
    fair = rows("chance", data="shuffled", way="fair")
    yield "(Why {}% and not {}%?", percent(np.median(report.shares(fair, "above", "pairs"))), 50
    assert {r["shops"] for r in rows("shops", setting="10%")} == {2}
    assert {r["shops"] for r in rows("shops", setting="5%")} == {1}
    assert (shops_experiment.PARTS["10%"], shops_experiment.PARTS["5%"]) == (1 / 10, 1 / 20)
    yield ("With fewer orders it finds fewer shops: two from a tenth of the orders, one from a "
           "twentieth.",)
    cuts = rows("cuts", setting="halves", chosen=1)
    own = {yes: [(r["own_0"] + r["own_1"]) / r["judged"] for r in cuts if r["accepted"] == yes
                 and min(r["own_0"], r["own_1"]) >= shops.FEWEST_OWN] for yes in (0, 1)}
    assert len(own[1]) == sum(r["accepted"] for r in cuts)
    sensitive, changed = rows("shops", setting="sensitive"), shops_experiment.RULES["sensitive"]
    assert {r["shops"] for r in sensitive} == {3, 4}
    yield ("The {} real cuts are clear: at least {}% of the judged products belong to one side "
           "only. In the refused cuts one side has fewer than {} of them, or both sides together "
           "have at most {}%.", WORDS[len(rows("cuts", setting="all", chosen=1, accepted=1))],
           f"{100 * min(own[1]):.1f}", shops.FEWEST_OWN, f"{100 * max(own[0]):.1f}")
    yield ("a more sensitive rule, with {} instead of {} own products and {}% instead of {}%, "
           "finds one in {} of {} runs.", changed["fewest"], shops.FEWEST_OWN,
           percent(changed["share"]), percent(shops.OWN_SHARE),
           sum(r["shops"] == 4 for r in sensitive), len(sensitive))
    yield ("A fourth, smaller shop is still possible:",)
    assert all(r["gone"] == 0 and r["still"] == r["rules"] > 0 for r in table("rules"))
    yield ("All rules stay rules inside their shop.",)


def why_pairs_stand_out():
    parts = [of_figure(which) for which in (figures.FRIENDS, figures.STRANGERS)]
    yield ("![Two bars. Friends at first sight: {}% are still friends, {}% in between, {}% mostly "
           "the same shop. Strangers at first sight: {}% are rivals, {}% in between, {}% mostly "
           "different shops]", *(percent(share) for part in parts for share in part.values()))
    apart, close = (median(group(f"{side} at first sight"), "explained")
                    for side in ("strangers", "friends"))
    yield ("the shops explain {}% of the gap of a typical one. For a typical friend it is {}%.",
           percent(apart), percent(close))
    between = group("friends: partly shops")
    assert of_figure(figures.FRIENDS)["friends: partly shops"] > 1 / 2
    yield ("A typical one of them is together {} times as often as chance says, and still {} times "
           "with the shops known.", f"{median(between, 'ratio'):.1f}",
           f"{median(between, 'ratio_with_shops'):.1f}")
    yield "but the shops explain only {}% of it.", percent(median(between, "explained"))
    without = rows("null", setting="three shops, no tastes")
    assert {r["true_shops"] for r in without} == {3}
    yield ("In made-up markets with three shops, where nothing else brings products together, the "
           "shops explain {}% of a typical friendship.",
           percent(median(without, "explained_friends")))


def the_rivals():
    first = rows("named_pairs", list="rivals")[:8]
    shown = [(r["product_1"], r["product_2"]) for r in first]
    apart = [r for r in rows("named_pairs", list="rivals apart")
             if (r["product_1"], r["product_2"]) not in shown][:4]
    assert all(map(same_fruit, first + apart)) and len(apart) == 4
    yield ("All pairs in this table are the same fruit twice, also those that stand in two "
           "aisles.",)
    milk = pair("Organic Whole Milk (27845)", "Organic Reduced Fat 2% Milk")
    assert milk["together"] > pairs.STRANGER * milk["expected"]
    assert milk["kind"] == "rivals" and milk in rows("named_pairs", list="new rivals")
    yield ("Organic whole milk and organic 2% milk were bought together {} times. By chance it "
           "would have been {} times: that is rare, but not under a fifth.".replace("2%", "{}%"),
           2, milk["together"], f"{milk['expected']:.0f}")
    yield "with the shops known it would have been {} times.", f"{milk['with_shops']:.0f}"


def made_up_markets():
    assert all(right_number(name) == planted.SEEDS for name in CLEAR_MARKETS)
    clear, found = [r for name in CLEAR_MARKETS for r in markets(name)], []
    for kind in ("rivals", "friends"):
        found += [f"{sum(report.column(clear, key)):,}" for key in (kind, f"planted_{kind}")]
        assert not any(r[f"other_{kind}"] for r in markets("no tastes"))
        for name in CLEAR_MARKETS:
            ours, known = (median(markets(name), f"other_{kind}{end}") for end in ("", "_true"))
            assert abs(ours - known) < 0.05 * known + 1
    yield ("With half of the products sold in one shop only, the program always finds one, two, "
           "three or five shops. It also finds all {} planted rivals and {} of the {} planted "
           "friends.", *found[1:])
    assert found[0] == found[1]
    fewer = {name: sum(r["shops"] < r["true_shops"] for r in markets(name))
             for name in planted.SETTINGS}
    assert set(planted.MIDDLE["shops"]) == {0.5, 0.3, 0.2}
    yield ("with {}% the program misses a shop in {} of {} markets, with {}% it always sees one "
           "shop only.", 30, fewer["30% own"], planted.SEEDS, 10)
    assert planted.SETTINGS["small third shop"]["shops"] == (0.6, 0.3, 0.1)
    yield ("A third shop with a tenth of the baskets is missed in {} of {}.",
           fewer["small third shop"], planted.SEEDS)
    strong = markets("strong tastes")
    yield ("there it found too few shops in {} of {} markets, and too many in {}.",
           fewer["strong tastes"], len(strong), sum(r["shops"] > r["true_shops"] for r in strong))
    others = [r for name in planted.SETTINGS if name != "strong tastes" for r in markets(name)]
    assert not any(r["shops"] > r["true_shops"] for r in others)


def other_methods():
    found = figures.market_rows(RESULTS)
    clear = {s: (ours, best) for s, ours, best, one in found if max(ours, best) - one >= CLEAR}
    assert all(ours > best for ours, best in clear.values())
    assert set(planted.SETTINGS) - {"1 shop", "5,000 baskets"} == {row[0] for row in found}
    yield ("![Baskets placed in the right shop in {} kinds of made-up markets: never-together is "
           "ahead of the best other method in {}, and in {} no method finds the shops]",
           *(WORDS[n] for n in (len(found), len(clear), len(found) - len(clear))))
    assert all(ours - best < 0.02 and best > 0.9
               for ours, best in (clear["2 shops"], clear["no tastes"]))
    many, strong = ([percent(share) for share in clear[s]] for s in ("5 shops", "strong tastes"))
    yield ("With five shops or strong tastes the gap is large: {}% against {}%, and {}% against "
           "{}%.", *many, *strong)


def nothing_to_find():
    alone, three = (rows("null", setting=f"{many}, no tastes")
                    for many in ("one shop", "three shops"))
    assert not any(r["friends"] or r["rivals"] for r in alone + three)
    assert all(r["shops"] == r["true_shops"] for r in alone + three)
    yield ("In the {} markets without tastes there is nothing to find, and the program finds "
           "nothing. With three shops a typical one of them shows {} friends and {} strangers at "
           "first sight.", len(alone + three),
           *(f"{median(three, f'{side}_without'):.0f}" for side in ("friends", "strangers")))
    single = [r for r in table("null") if r["true_shops"] == 1]
    assert {r["shops"] for r in single} == {1} and len(single) == 3 * len(three)
    assert rows("null", setting="one shop, strong tastes")[0] in single
    yield ("And with one shop the program never sees a second one, even when tastes are strong.",)


def use_and_data():
    python = re.search(r'requires-python = ">=([\d.]+)"', source("pyproject.toml"))[1]
    yield "Python {} or newer.", python
    (every,) = rows("shops", setting="all")
    yield ("The {} orders take about {} seconds on a laptop with {} GB of memory.",
           f"{every['baskets']:,}", f"{median(table('command'), 'seconds'):.0f}", 8)
    yield "and the names of {} products.", len(product_names())
    yield "runs it on the first {} orders.", f"{notebook.ORDERS:,}"
    counted = table("notebook")
    assert all(r["notebook"] == r["mine"] for r in counted)
    yield "all {} numbers of the notebook that I counted again are right.", len(counted)


def learned_and_limits():
    yield ("Measured, the shops explain {}% of a typical friendship.",
           percent(median(group("friends at first sight"), "explained")))
    classes = report.grouped(rows("chance_sizes", data="shuffled"), "least").values()
    (high,) = {percent(sum(report.column(here, "plain")) / sum(report.column(here, "together")) - 1)
               for here in classes}
    yield "My first formula was about {}% too high.", high
    strong = markets("strong tastes")
    yield ("In {} of {} made-up markets with strong tastes the program found too many shops",
           sum(r["shops"] > r["true_shops"] for r in strong), len(strong))
    mix = pair("Organic Baby Spinach", "Trail Mix")
    assert mix["kind"] == "rivals"
    yield ("Organic baby spinach and a trail mix are rivals for the program ({} times together, {} "
           "expected)", mix["together"], f"{mix['with_shops']:.0f}")


CLAIMS = (
    opening,
    how_it_works,
    what_never_meets,
    why_pairs_stand_out,
    the_rivals,
    made_up_markets,
    other_methods,
    nothing_to_find,
    use_and_data,
    learned_and_limits,
)

# Sentences with a number in them that no result could prove wrong: {sentence: reason}.
UNCHECKED = {
    "The Instacart Online Grocery Shopping Dataset 2017": "the name of the data",
    "/ (1 + x<sub>i</sub> y<sub>b</sub>)": "the formula; test_chance.py checks it",
    "Three things make the shops hard to find.": "a word; the three follow, each with its numbers",
}


# fmt: on


@cache
def claimed(part):
    """(sentence as written in the code, sentence with its numbers) for every claim of a part."""
    return [(sentence, sentence.format(*values)) for sentence, *values in part()]


@pytest.mark.parametrize("part", CLAIMS, ids=lambda part: part.__name__)
def test_claims(part):
    for template, sentence in claimed(part):
        assert not re.search(r"\d", template.replace("{}", "")), (
            f"a number not computed: {template}"
        )
        assert sentence in FOLDED


def prose():
    """The README's own words: no result or code blocks, code, links, years or references."""
    text = re.sub(r"<!-- results:.*?<!-- /results -->", " ", README, flags=re.DOTALL)
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"^## References$.*?(?=^## License)", " ", text, flags=re.DOTALL | re.M)
    text = re.sub(r"`[^`]*`", lambda code: re.sub(r"\d", " ", code[0]), text)
    text = re.sub(r"!?\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\((?:[A-Z][^()]*\s)?\d{4}\)", " ", text)
    text = re.sub(r"^\d\. ", "", text, flags=re.MULTILINE)  # the numbers of a list
    return " ".join(text.split())


def test_every_number_in_the_text_is_claimed():
    """ "One" and "two" are mostly plain words in this README, so they do not count here."""
    text = prose()
    sentences = [sentence for part in CLAIMS for _, sentence in claimed(part)] + list(UNCHECKED)
    sentences = [" ".join(re.sub(r"`[^`]*`", "", s).split()) for s in sentences]
    spans = [m.span() for s in sentences for m in re.finditer(re.escape(s), text)]
    words = "|".join([*WORDS[3:], "tenth", "twentieth"])
    loose = [
        text[max(m.start() - 60, 0) : m.end() + 30]
        for m in re.finditer(rf"\d(?:[\d,.]*\d)?|\b(?:{words})\b", text, re.IGNORECASE)
        if not any(a <= m.start() and m.end() <= b for a, b in spans)
    ]
    assert not loose


def test_tables_and_summary_are_what_the_csv_files_give():
    assert report.main(["--check"]) == 0


def test_only_results_are_in_the_folder_of_results():
    """The terms of the data do not allow to pass the baskets on."""
    modules = [importlib.import_module(name) for name in (*run.REAL, *run.MADE_UP)]
    files = {file: columns for module in modules for file, columns in module.FILES.items()}
    here = {path.relative_to(RESULTS).as_posix() for path in RESULTS.rglob("*") if path.is_file()}
    figure_files = {f"figures/{name}.png" for name in figures.FIGURES}
    assert here == {*files, *figure_files, "setup.json", "summary.md"}
    assert set(SETUP) == {*run.REAL, *run.MADE_UP}
    assert not any(entry["quick"] for entry in SETUP.values())
    assert len(product_names()) <= 300


def masked(text):
    """The sample output without what another machine may round differently."""
    return re.sub(r"\d+(?:[.,]\d+)*", "N", text)


def test_the_sample_output(capsys):
    shown = re.search(r"where the truth is known:\n\n```text\n(.*?)```", README, re.DOTALL)[1]
    assert cli.main(["demo", "--seed", "1"]) == 0
    printed = capsys.readouterr().out
    printed = printed[printed.index("The truth: ") :]
    here = (platform.system(), np.__version__, platform.processor())
    if here == tuple(SETUP["friends"][key] for key in ("system", "numpy", "processor")):
        assert printed == shown
    else:
        assert masked(printed) == masked(shown)


def test_the_commands_exist():
    blocks = re.findall(r"```bash\n(.*?)```", README, re.DOTALL)
    lines = [line for block in blocks for line in block.splitlines() if line.strip()]
    assert len(lines) == 7
    extras = re.findall(r"^(\w+) = \[", source("pyproject.toml").split("optional-dep")[1], re.M)
    assert set(re.findall(r"\.\[(\w+)\]", README)) == {"dev", "experiments"} <= set(extras)
    for line in lines:
        command, _, comment = line.partition("#")
        words = shlex.split(command)
        if words[0] == "nevertogether":
            demo = words[1] == "demo"
            parser = cli._demo_parser() if demo else cli._file_parser()
            parser.parse_args(words[2:] if demo else words[1:])
        elif words[0] == "python":
            code = source(words[1])
            for option in re.findall(r"--[\w-]+", command + comment):
                assert f'"{option}"' in code, option
        else:
            assert words in (["pip", "install", "-e", name] for name in (".", ".[experiments]"))


def test_the_table_of_files_names_every_module():
    part = README.split("## Files")[1].split("\n## ")[0]
    named = re.findall(r"`src/nevertogether/(\w+)\.py`", part)
    modules = {path.stem for path in (ROOT / "src" / "nevertogether").glob("*.py")}
    assert sorted(named) == sorted(modules - {"__init__", "__main__"})
    scripts = re.search(r"^\| `web/` \| (.*) \|$", part, re.MULTILINE)[1]
    assert set(re.findall(r"`(\w+\.js)`", scripts)) == {p.name for p in ROOT.glob("web/*.js")}


def test_links_and_images():
    links = re.findall(r"(!?)\[([^\]]*)\]\(([^)]*)\)", README)
    assert len(links) > 8
    for image, alt, target in links:
        if not target.startswith("https://"):
            assert (ROOT / target).exists(), target
        assert alt.strip() or not image, target


def test_the_page_loads_nothing_from_the_internet():
    for path in [*ROOT.glob("web/*.js"), ROOT / "web" / "index.html", ROOT / "web" / "style.css"]:
        code = re.sub(r"<a\s[^>]*>", "", path.read_text(encoding="utf-8"))
        found = re.search(r"""https?:|["'(]//\w|@import|\bfetch\(|XMLHttpRequest""", code)
        assert not found, path.name
