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

import common
import figures
import notebook
import opponents
import planted
import report
import run
import shops as shops_experiment
from nevertogether import chance, cli, pairs, shops
from nevertogether.baskets import matrix
from report import CLEAR

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
README = (ROOT / "README.md").read_text(encoding="utf-8")
FOLDED = " ".join(README.split())
SETUP = json.loads((RESULTS / "setup.json").read_text(encoding="utf-8"))
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def source(file):
    return (ROOT / file).read_text(encoding="utf-8")


def linked_file(target):
    """What a link of the README leads to. The badge leads to a page on GitHub, made from a file."""
    name = target.removeprefix("../../actions/workflows/").removesuffix("/badge.svg")
    return ROOT / (target if name == target else f".github/workflows/{name}")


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
                                        ("own_products", "product"), ("hidden", "product"))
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
    yield ("for all pairs of the {} best-selling products (of {}).", f"{common.TOP:,}", PRODUCTS)
    shares = sorted(report.column(rows("shop_sizes", setting="all"), "share"), reverse=True)
    assert {r["shops"] for r in rows("shops", setting="halves")} == {len(shares)}
    yield ("**The orders fall into {} groups that behave like shops.** They have {}%, {}% and {}% "
           "of the orders.",
           WORDS[len(shares)], *map(percent, shares))
    first, second, third = held("Banana")
    yield ("it is in {}% of the orders of the first shop, in {}% of the second, but only in {}% of "
           "the third.", percent(first), percent(second), f"{100 * third:.1f}")
    assert (pairs.FRIEND, pairs.STRANGER, pairs.MOSTLY) == (2, 1 / 5, 1 / 2)
    apart = of_figure(figures.STRANGERS)
    yield ("{} pairs are together less than a fifth as often as by chance. For {}% of them the "
           "shops explain more than half of the gap.",
           f"{median(group('strangers at first sight'), 'pairs'):,.0f}",
           percent(apart["strangers: different shops"]))
    assert {r["kind"] for r in rows("named_pairs", list="never")[:6]} == {"rivals"}
    yield "Of all the baskets that are missing, the shops explain {}%.", missing_explained()
    close = of_figure(figures.FRIENDS)
    yield ("{} pairs look like friends: together more than twice as often as by chance. For {}% of "
           "them the shops explain more than half of it.",
           f"{median(group('friends at first sight'), 'pairs'):,.0f}",
           percent(close["friends: same shop"]))
    assert pair("Organic Strawberries", "Strawberries")["same_aisle"] == 1
    aisle, similar = in_one_aisle("rivals")
    yield ("With the shops known, {} pairs avoid each other inside a shop. {}% of them stand in "
           "one aisle, for example organic and other strawberries. For random pairs with the same "
           "expected number it is {}%.",
           f"{median(group('rivals'), 'pairs'):.0f}", aisle, similar)
    usual, fair = (percent(np.median(report.shares(
        rows("chance", data="shuffled", way=way), "above", "pairs"))) for way in ("usual", "fair"))
    yield ("The usual measure, the lift, still said \"more often than by chance\" for {}% of all "
           "pairs. This program says it for {}%.", usual, fair)
    assert planted.MIDDLE["own"] == 1 / 2
    assert not any({"own", "baskets"} & set(planted.SETTINGS[name]) for name in CLEAR_MARKETS)
    yield ("In {} of {} made-up supermarkets with one, two, three or five shops the program found "
           "the right number. These were clear cases: {} baskets, and half of the products sold in "
           "one shop only.", sum(map(right_number, CLEAR_MARKETS)),
           len(CLEAR_MARKETS) * planted.SEEDS, f"{planted.MIDDLE['baskets']:,}")
    assert planted.SETTINGS["10% own"] == {"own": 1 / 10}
    assert {r["shops"] for r in markets("10% own")} == {1}
    yield ("When only a tenth of the products were, it did not find the shops.",)


def how_it_works():
    take = shops.start_pairs.__defaults__[1]
    yield ("It tries up to {} such pairs and {} random splits.", WORDS[take],
           WORDS[shops.RANDOM_STARTS])
    yield ("A cut counts only if each side has at least {} *own products*, which means that {}% "
           "of their sales are on this side of the cut, and if both sides together have at least "
           "{}% of all products that sell enough to be judged.", shops.FEWEST_OWN,
           percent(shops.own_products.__defaults__[0]), percent(shops.OWN_SHARE))
    yield "The {} best-selling products are used for this.", f"{shops.MOST_PRODUCTS:,}"
    cuts = rows("cuts", setting="all", chosen=1, accepted=1)
    (last,) = [r for r in cuts if len(r["path"]) == len(cuts) - 1]
    of_cut, left = min(last["own_0"], last["own_1"]), rows("shop_facts", shop=2)[0]["own"]
    assert left < shops.FEWEST_OWN and left < of_cut / 2  # "most of these"
    yield ("So a shop can have fewer than {}. The smallest shop below was cut off from the second "
           "one with {} own products, but most of these are sold in the first one, too, and {} are "
           "left.", shops.FEWEST_OWN, of_cut, left)
    yield ("the chance to see even one false one among all pairs is kept at about {}%.",
           percent(pairs.RISK))


FRUIT = ("banana", "strawberr", "avocado", "lemon", "raspberr", "clementine")
CLEAR_MARKETS = ("middle", "1 shop", "2 shops", "5 shops")
PRODUCTS = "39,123"  # so many the command counts in the real orders; results/ do not hold it


def held(product):
    """[share of the orders with this hidden product] for each shop, the largest shop first."""
    here = rows("hidden", product=product)
    assert [r["shop"] for r in here] == list(range(here[0]["shops"])) == [0, 1, 2]
    return [r["held"] / r["baskets"] for r in here]


def missing_explained():
    """In %: of the baskets that strangers at first sight miss, those that the shops explain."""
    return percent(np.median([
        (r["expected"] - r["with_shops"]) / (r["expected"] - r["together"])
        for r in group("strangers at first sight")]))  # fmt: skip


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
    yield from new_orders_and_hidden_products()
    yield from cuts_and_less_data()
    assert all(r["gone"] == 0 and r["still"] == r["rules"] > 0 for r in table("rules"))
    yield ("All rules stay rules inside their shop.",)


def new_orders_and_hidden_products():
    halves = rows("shops", setting="halves")
    yield ("Of every {} orders of the other half that could mix own products of two shops, {} do. "
           "By chance it would be {}.", f"{1000:,}", per_thousand(halves, "mixed"),
           per_thousand(halves, "mixed_by_chance"))
    facts = sorted(table("shop_facts"), key=lambda r: -r["baskets"])
    assert [r["shop"] for r in facts] == [0, 1, 2]
    large, second, small = (f"{r['median_products']:.0f}" for r in facts)
    yield ("Only {} products are sold there and nowhere else, and its orders are small: typically "
           "{} products, against {} and {} in the other shops.", facts[2]["own"], small, large,
           second)
    tried = {r["product"] for r in table("hidden")}
    rare = [name for name in tried if held(name)[2] < shops_experiment.RARE]
    assert not any(min(held(name)[:2]) < shops_experiment.RARE for name in tried)
    yield ("But {} of the {} best-sellers that I hid are in under {}% of its orders, and the "
           "program could not know that.", len(rare), len(tried),
           f"{100 * shops_experiment.RARE:g}")
    assert held("Bag of Organic Bananas")[2] > 0.1 and held("Banana")[2] < 0.005
    judged = {r["aisle"] for r in table("aisles") if r["judged"]}
    first, second = ({r["aisle"] for r in rows("aisles", shop=k) if r["own"]} for k in (0, 1))
    yield ("Both shops also have products of their own in {} of the {} aisles.",
           len(judged & first & second), len(judged))
    letter, again = report.shop_letters(RESULTS), rows("organic")
    organic = {letter[r["shop"]]: percent(r["sold_organic"] / r["sold"]) for r in again}
    (hidden,), (found,) = ({r[key] for r in again} for key in ("hidden", "shops"))
    yield ("Of what Shop A sells, {}% is organic, of what Shop B sells {}%. So I took all {} "
           "organic products out of the baskets and started again. The program found {} shops "
           "again, and {}% of the baskets that still held something were in the same shop as "
           "before", organic["A"],
           organic["B"], f"{hidden:,}", WORDS[found],
           percent(sum(r["same"] for r in again) / sum(r["baskets"] for r in again)))
    assert {r["shops"] for r in rows("null", setting="one shop, strong tastes")} == {1}


def cuts_and_less_data():
    assert {r["shops"] for r in rows("shops", setting="10%")} == {2}
    assert {r["shops"] for r in rows("shops", setting="5%")} == {1}
    assert (shops_experiment.PARTS["10%"], shops_experiment.PARTS["5%"]) == (1 / 10, 1 / 20)
    yield ("With fewer orders it finds fewer shops: two from a tenth of the orders, one from a "
           "twentieth.",)
    cuts = rows("cuts", setting="halves", chosen=1)
    own = {yes: [(r["own_0"] + r["own_1"]) / r["judged"] for r in cuts if r["accepted"] == yes
                 and min(r["own_0"], r["own_1"]) >= shops.FEWEST_OWN] for yes in (0, 1)}
    assert len(own[1]) == sum(r["accepted"] for r in cuts)
    yield ("The {} real cuts are clear: at least {}% of the judged products belong to one side "
           "only. In the refused cuts one side has fewer than {} of them, or both sides together "
           "have at most {}%.", WORDS[len(rows("cuts", setting="all", chosen=1, accepted=1))],
           f"{100 * min(own[1]):.1f}", shops.FEWEST_OWN, f"{100 * max(own[0]):.1f}")
    refused, forced = (
        [r["mixed"] / r["mixed_by_chance"] for r in found if r["mixed_by_chance"]]
        for found in (rows("cuts", setting="halves", chosen=1, accepted=0),
                      rows("cuts", setting="shuffled", chosen=1, path="")))  # fmt: skip
    assert max(refused) < min(forced) / 2
    yield ("A cut that is forced on shuffled baskets is worthless: it mixes {}% of what chance "
           "gives.", percent(np.median(forced)))
    sensitive, changed = rows("shops", setting="sensitive"), shops_experiment.RULES["sensitive"]
    four = [r["direction"] for r in sensitive if r["shops"] == 4]
    assert {r["shops"] for r in sensitive} == {3, 4}
    parts = [rows("shop_sizes", setting="sensitive", direction=d) for d in four]
    ((larger, smaller),) = {tuple(percent(r["share"]) for r in part[1:3]) for part in parts}
    (whole,) = (r["share"] for r in rows("shop_sizes", setting="all", shop=1))
    assert all(abs(part[1]["share"] + part[2]["share"] - whole) < 0.02 for part in parts)
    yield ("With a more sensitive rule ({} instead of {} own products, {}% instead of {}%) Shop B "
           "falls into two parts in {} of {} runs. Both times they have {}% and {}% of all orders, "
           "so there may be two shops in it. But neither has more than {} products of its own.",
           changed["fewest"], shops.FEWEST_OWN, percent(changed["share"]),
           percent(shops.OWN_SHARE), len(four), len(sensitive), larger, smaller,
           max(r["own"] for part in parts for r in part[1:3]))
    assert len(four) == 2  # "both times"


def why_pairs_stand_out():
    parts = [of_figure(which) for which in (figures.FRIENDS, figures.STRANGERS)]
    yield ("![Two bars. Friends at first sight: {}% are still friends, {}% in between, {}% mostly "
           "the same shop. Strangers at first sight: {}% are rivals, {}% in between, {}% mostly "
           "different shops]", *(percent(share) for part in parts for share in part.values()))
    apart, close = (median(group(f"{side} at first sight"), "explained")
                    for side in ("strangers", "friends"))
    yield ("the shops explain {}% of the gap of a typical one. The largest gaps are rivals, so of "
           "all missing baskets the shops explain less, {}%.", percent(apart), missing_explained())
    yield "For a typical friend it is {}%.", percent(close)
    between = group("friends: partly shops")
    assert of_figure(figures.FRIENDS)["friends: partly shops"] > 1 / 2
    yield ("A typical one of them is together {} times as often as chance says, and still {} times "
           "with the shops known. That is right at my limit: {}% of them are still above it",
           f"{median(between, 'ratio'):.1f}", f"{median(between, 'ratio_with_shops'):.1f}",
           percent(median(between, "over")))
    yield "but the shops explain only {}%.", percent(median(between, "explained"))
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
    yield ("In the four clear settings (one, two, three or five shops, half of the products sold "
           "in one shop only, {} baskets) the program always finds the right number of shops. It "
           "also finds all {} planted rivals and {} of the {} planted friends.",
           f"{planted.MIDDLE['baskets']:,}", *found[1:])
    assert found[0] == found[1]
    fewer = {name: sum(r["shops"] < r["true_shops"] for r in markets(name))
             for name in planted.SETTINGS}
    assert set(planted.MIDDLE["shops"]) == {0.5, 0.3, 0.2}
    yield ("with {}% the program misses a shop in {} of {} markets, with {}% it always sees one "
           "shop only.", 30, fewer["30% own"], planted.SEEDS, 10)
    assert planted.SETTINGS["small third shop"]["shops"] == (0.6, 0.3, 0.1)
    yield ("A third shop with a tenth of the baskets is missed in {} of {}.",
           fewer["small third shop"], planted.SEEDS)
    assert planted.SETTINGS["5,000 baskets"] == {"baskets": 5000}
    yield ("With {} baskets instead of {} a shop is missed in {} of {}.", f"{5000:,}",
           f"{planted.MIDDLE['baskets']:,}", fewer["5,000 baskets"], planted.SEEDS)
    strong = markets("strong tastes")
    yield ("there it found too few shops in {} of {} markets, and too many in {}.",
           fewer["strong tastes"], len(strong), sum(r["shops"] > r["true_shops"] for r in strong))
    others = [r for name in planted.SETTINGS if name != "strong tastes" for r in markets(name)]
    assert not any(r["shops"] > r["true_shops"] for r in others)
    assert planted.SETTINGS["20% own"] == {"own": 20 / 100}
    yield ("With {}% own products the program calls {} other pairs rivals, and only {} with the "
           "true shops known.", 20, *(f"{median(markets('20% own'), key):.0f}"
                                      for key in ("other_rivals", "other_rivals_true")))


def planted_shops(setting):
    return len(planted.parameters(setting, False)["shops"])


def other_methods():
    found = figures.market_rows(RESULTS)
    ahead, equal, behind, none = figures.market_counts(found)
    assert not behind and len(ahead) + len(equal) + none == len(found)
    assert set(planted.SETTINGS) - {"1 shop", "5,000 baskets"} == {row[0] for row in found}
    counts = [WORDS[n] for n in (len(found), len(ahead), len(equal), none)]
    yield ("![Baskets placed in the right shop in {} kinds of made-up markets: never-together is "
           "over two points ahead of the best other method in {}, about equal in {}, and in {} no "
           "method finds the shops]", *counts)
    assert CLEAR == 2 / 100
    medians = report.opponent_medians(RESULTS)
    mixture, mine = ({s: columns[name][0] for s, (columns, _) in medians.items()}
                     for name in ("Mixture", "never-together"))
    easy, hard = ("middle", "2 shops", "no tastes"), ("5 shops", "strong tastes")
    assert all(abs(mixture[s] - mine[s]) <= CLEAR for s in easy)
    assert ahead == list(hard)
    yield ("With five shops it falls behind ({}% against {}%), and with strong tastes far behind "
           "({}% against {}%)", *(percent(x[s]) for s in hard for x in (mixture, mine)))
    assert mixture["strong tastes"] < medians["strong tastes"][1]  # worse than one shop for all
    right = [[sum(r["right_number"] for r in rows("opponents", setting=s, method=m)) for s in easy]
             for m in ("mixture, number by BIC", "never-together")]
    assert all(abs(theirs - ours) <= 1 for theirs, ours in zip(*right))  # "about as often"
    seen = {r["shops"] for r in rows("opponents", setting="strong tastes",
                                     method="mixture, number by BIC")}
    yield ("With strong tastes it always sees {} to {} shops instead of {}.", WORDS[min(seen)],
           WORDS[max(seen)], WORDS[planted_shops("strong tastes")])
    yield ("So the lead of my program is clear in {} of the {} settings only. In {} it is about "
           "equal to the best other method, and in {} no method finds the shops.",
           *(WORDS[n] for n in (len(ahead), len(found), len(equal), none)))
    yield "These markets have only {} each.", f"{opponents.BASKETS:,}"
    ours = {s: rows("opponents", setting=s, method="never-together") for s in mine}
    exact = {s: sum(r["right_number"] for r in ours[s]) for s in mine}
    assert not any(r["shops"] > r["true_shops"] for s in ("middle", "5 shops") for r in ours[s])
    assert {r["true_shops"] for r in ours["middle"]} == {3}
    yield ("In the middle setting the program finds all three shops in {} of {} markets, and with "
           "five shops it finds all in {} of {}.", exact["middle"], len(ours["middle"]),
           exact["5 shops"], len(ours["5 shops"]))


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
    yield ("The command judges all pairs of the {} best-selling products",
           f"{cli._file_parser().get_default('top'):,}")
    yield ("The {} orders take about {} seconds on a laptop with {} GB of memory.",
           f"{every['baskets']:,}", f"{median(table('command'), 'seconds'):.0f}", 8)
    yield "and run (about {} hours)", f"{sum(e['seconds'] for e in SETUP.values()) / 3600:.0f}"
    yield "and the names of {} products.", len(product_names())
    yield "runs it on the first {} orders.", f"{notebook.ORDERS:,}"
    counted = table("notebook")
    assert all(r["notebook"] == r["mine"] for r in counted)
    yield "all {} numbers of the notebook that I counted again are right.", len(counted)


def learned_and_limits():
    easy_ones = [n for n in report.METHODS if n not in report.TOLD_NOTHING and n != "Mixture"]
    yield ("At first I compared the program with {} standard methods only, and it was never "
           "behind.", WORDS[len(easy_ones)])
    for columns, _ in report.opponent_medians(RESULTS).values():
        assert columns["never-together"][0] >= max(columns[n][0] for n in easy_ones)
    yield ("Measured, the shops explain {}% of a typical friendship.",
           percent(median(group("friends at first sight"), "explained")))
    classes = report.grouped(rows("chance_sizes", data="shuffled"), "least").values()
    (high,) = {percent(sum(report.column(here, "plain")) / sum(report.column(here, "together")) - 1)
               for here in classes}
    yield "My first formula was about {}% too high.", high
    (small,) = rows("shop_facts", shop=2)
    yield ("The third shop looked doubtful: few orders, small baskets, {} products of its own.",
           WORDS[small["own"]])
    strong = markets("strong tastes")
    yield ("In {} of {} made-up markets with strong tastes the program found too many shops",
           sum(r["shops"] > r["true_shops"] for r in strong), len(strong))
    mix = pair("Organic Baby Spinach", "Trail Mix")
    assert mix["kind"] == "rivals"
    yield ("Organic baby spinach and a trail mix are rivals for the program ({} times together, {} "
           "expected with the shops known)", mix["together"], f"{mix['with_shops']:.0f}")
    few, many = 6, 100
    yield ("the expected numbers are too high: by {}% for {} products in baskets of two, by {}% "
           "for {} products.", percent(too_high(few)), few, percent(too_high(many)), many)


def too_high(products):
    """All pairs of so many products, each in one basket: by which share the formula is off."""
    first, second = np.triu_indices(products, 1)
    baskets = np.repeat(np.arange(len(first)), 2)
    B = matrix(baskets, np.column_stack([first, second]).ravel(), (len(first), products))
    return chance.expected(chance.fit(B), [0, 1])[0, 1] - 1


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
    "Four things make the shops hard to find.": "a word; the four follow, each with its numbers",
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
    links += re.findall(r"()\[(!\[[^\]]*\]\([^)]*\))\]\(([^)]*)\)", README)  # a picture as a link
    assert len(links) > 8
    for image, alt, target in links:
        if target.startswith("#"):
            titles = re.findall(r"^#+ (.*)$", README, re.MULTILINE)
            assert target[1:] in {
                re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-") for t in titles
            }
        elif not target.startswith("https://"):
            assert linked_file(target).exists(), target
        assert alt.strip() or not image, target


def test_the_page_loads_nothing_from_the_internet():
    for path in [*ROOT.glob("web/*.js"), ROOT / "web" / "index.html", ROOT / "web" / "style.css"]:
        code = re.sub(r"<a\s[^>]*>", "", path.read_text(encoding="utf-8"))
        found = re.search(r"""https?:|["'(]//\w|@import|\bfetch\(|XMLHttpRequest""", code)
        assert not found, path.name
