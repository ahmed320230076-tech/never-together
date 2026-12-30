# Never together

[![tests](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

In 131,209 grocery orders, bananas and the bag of organic bananas were bought together 28 times. By
chance it would have been 2,942 times.

The usual lists of what is often bought together cannot show a pair like this one: it is too rare to
be on them. This project looks for what is missing, and asks why. There are two reasons:

- **Rivals.** Whoever has one kind of bananas in the basket does not need the other.
- **Different shops.** Bananas and packaged grape tomatoes were bought together once, and by chance it
  would have been 121 times. One does not replace the other. It looks as if no shop sells both.

The difference matters. If one rival is sold out, the other can take its place. A product from another
shop cannot. The orders come from Instacart, a service that shops for its customers in many grocery
stores, and they do not say in which. So the program finds the shops from the baskets alone, and then
it can tell the two reasons apart.

What I found, for all pairs of the 1,000 best-selling products (of 39,123). The shops were learnt from
one half of the orders, and the pairs were counted in the other half:

1. **The orders fall into three groups that behave like shops.** They have 59%, 31% and 10% of the
   orders. As a test I hid the product Banana (bananas sold one by one) from the program, and looked
   for it afterwards: it is in 15% of the orders of the first shop, in 17% of the second, but only in
   0.2% of the third.
2. **Most pairs that avoid each other are sold in different shops.** 196 pairs are together less than a
   fifth as often as by chance. For 82% of them the shops explain more than half of the gap. The very
   largest gaps are rivals, though. Of all the baskets that are missing, the shops explain 50%.
3. **The shops explain little of what is bought together.** 1,726 pairs look like friends: together more
   than twice as often as by chance. For 5% of them the shops explain more than half of it. I had
   expected the opposite, and the first version of this program even said so.
4. **The real rivals stay.** With the shops known, 36 pairs avoid each other inside a shop. 81% of them
   stand in one aisle, for example organic and other strawberries. For random pairs with the same
   expected number it is 14%. The program never reads the aisles.
5. **The usual measure leans towards friends.** I shuffled the baskets until nothing went together any
   more. The usual measure, the lift, still said "more often than by chance" for 69% of all pairs. This
   program says it for 46%.
6. **It finds shops that I hid.** In 200 of 200 made-up supermarkets with one, two, three or five
   shops the program found the right number. These were clear cases: 20,000 baskets, and half of the
   products sold in one shop only. When only a tenth of the products were, it did not find the shops.

![Animation of the web page: a square of all pairs of products looks like noise, then blue blocks show the shops, then only the planted rivals and friends are left](web/demo.gif)

**Try it.** Download the project and open `web/index.html` in a browser. It makes up a supermarket
with hidden shops, rivals and friends. Press "Find the shops" and watch the pattern appear. There is
nothing to install, and it loads nothing from the internet.

## How it works

**What chance would give.** Every product keeps its sales, every basket keeps its size, and apart from
that everything is mixed. A product that sells well then meets many others, and in a large basket
everything meets everything. The program gives every product a number x and every basket size a number
y, and says that product i lies in basket b with the probability

x<sub>i</sub> y<sub>b</sub> / (1 + x<sub>i</sub> y<sub>b</sub>)

It chooses the numbers so that all sales and all sizes come out right (De Bie 2011). Added up over all
baskets, this gives the expected number for any two products. A small correction is needed, because
the products of one basket compete for its places (Hájek 1964). The formula stands at the top of
[`chance.py`](src/nevertogether/chance.py).

**Finding the shops.** Two products that sell well and never meet are a trace of two shops. The program
puts the baskets with the one on the left side and those with the other on the right side. All other
baskets follow the products they hold, again and again, until there are two groups. It tries up to six
such pairs and two random splits. A cut counts only if each side has at least 10 *own products*, which
means that 99% of their sales are on this side of the cut, and if both sides together have at least 15%
of all products that sell enough to be judged. Then both sides are cut again, until no cut is good
enough. So nobody has to say how many shops there are. The 3,000 best-selling products are used for
this.

At the end the own products are counted anew, now against all other shops together. So a shop can have
fewer than 10. The smallest shop below was cut off from the second one with 40 own products, but most
of these are sold in the first one, too, and 8 are left.

![The same 60 products twice: in random order the square of their pairs looks like noise, sorted by shop it falls into blocks](results/figures/story.png)

The blue blocks are partly made by the choice of the products, because an own product is hardly sold
anywhere else. The real test comes below: the same shops in new baskets.

**Friends and rivals.** First the program looks at every pair without the shops. That is what *at first
sight* means on this page. *Friends* are together more than twice as often as expected, *strangers* less
than a fifth as often. Then it works out what chance would give inside every shop, and adds the shops
up. A basket that could come from two shops counts in both, by its share. Now every pair gets its kind:

| Kind | Meaning |
|---|---|
| friends | together more than twice as often as expected inside their shops |
| rivals | together less than a fifth as often as expected inside their shops |
| same shop | looked like friends at first sight, but the shops explain more than half of it |
| different shops | seemed to avoid each other, but the shops explain more than half of it |
| in between | looked like one or the other, and is no longer sure, but the shops explain less than half (`partly shops` in the file `pairs.csv`) |
| neither | all others, which is nearly every pair |

A friend or a rival must also be more than luck: the chance to see even one false one among all pairs is
kept at about 1%.

Most of the parts are known: the model of chance (De Bie 2011), shuffled baskets as a measure of
chance (Gionis et al. 2007), groups of baskets as a mixture (Dempster et al. 1977), and the search for
products that avoid each other (Savasere et al. 1998). Mine are the start from pairs that never meet,
the rule when to cut, and the use of the shops to say why a pair is rare.

## Results

All tables are written by `experiments/report.py` from the files in [`results/`](results).
[`results/summary.md`](results/summary.md) has the longer versions and more tables.

### Pairs that never meet

<!-- results:never -->
| Products | Together | Expected by chance | Expected with the shops known | Why |
| --- | --: | --: | --: | --- |
| Banana + Bag of Organic Bananas | 28 | 2,942 | 2,674 | rivals |
| Organic Strawberries + Strawberries | 69 | 754 | 651 | rivals |
| Organic Avocado + Organic Hass Avocado | 34 | 581 | 772 | rivals |
| Banana + Organic Banana | 9 | 460 | 475 | rivals |
| Bag of Organic Bananas + Organic Banana | 23 | 384 | 455 | rivals |
| Large Lemon + Organic Lemon | 16 | 310 | 381 | rivals |
| Banana + Clementines | 50 | 267 | 43 | different shops |
| Organic Avocado + Small Hass Avocado | 18 | 251 | 312 | rivals |
| Organic Hass Avocado + Small Hass Avocado | 19 | 247 | 319 | rivals |
| Organic Raspberries + Raspberries | 28 | 199 | 143 | rivals |

From all baskets: the pairs that are far rarer than chance says, those with the largest expected number first.
<!-- /results -->

Nine of these ten pairs are the same fruit twice. The other one is bananas and clementines, and there
the shops explain everything: 50 times together, and 43 times is what chance gives with the shops
known.

### Is "by chance" right?

I shuffled the real baskets: products change places between two baskets, again and again, until
nothing goes together any more. Every basket keeps its size and every product its sales.

<!-- results:chance -->
| Expected number | Shuffled: pairs above it | Shuffled: friends | Shuffled: strangers | Real: pairs above it | Real: friends | Real: strangers |
| --- | --: | --: | --: | --: | --: | --: |
| Usual lift | 69.4% | 10 | 0 | 57.6% | 9,673 | 308 |
| This program | 46.1% | 0 | 0 | 42.9% | 3,789 | 778 |

499,500 pairs of the 1,000 most sold products. Shuffled baskets keep the size of every basket and the sales of every product; nothing goes together in them, so every friend there is false. Median of 20 shuffled data sets. In the shuffled baskets the pairs are together 0.998 to 1.000 times as often as this program expects (5 size classes of the expected number). These are all orders. The table of friends and strangers counts one half of them, and with fewer orders fewer pairs can be told from luck, so it has fewer of both.
<!-- /results -->

In the shuffled baskets this program's expected numbers are right to 0.2%. The lift (Brin et al. 1997)
says how many times as often as expected two products are together, and "expected" comes from their
sales only. It does not know that a large basket brings many products together, so its expected numbers
are too low. (Why 46% and not 50%? Small counts lie below their mean more often than above it.)

### The hidden shops

<!-- results:shops -->
| Shop | Share of the baskets | Own products | For example |
| --- | --: | --: | --- |
| Shop A | 58.6% | 544 | Organic Garlic; Organic Garnet Sweet Potato (Yam); Organic Whole String Cheese |
| Shop B | 31.3% | 447 | Cage Free Brown Eggs-Large, Grade A; Grade A Large White Eggs; Fridge Pack Cola |
| Shop C | 10.2% | 8 | Packaged Grape Tomatoes; Trail Mix; 0% Greek Strained Yogurt |

A shop is a group of baskets that the program finds; it may be a region or a warehouse as well. An own product has 99% of its sales in one shop. Found on all baskets. Found again from one half of the baskets (10 runs): 3 shops in 10 runs. Of 1,000 new baskets with two or more own products, 15 mix two shops; by chance it would be 634. Each half names about 790 own products; about 500 are named by both halves, and all of these in the same shop (median of 5 halvings). Own products of both Shop A and Shop B stand in 71 of 131 aisles.
<!-- /results -->

The orders do not name their shop, so nobody can check this list. But the shops can be tested on what
the program has not seen.

**New orders.** The shops come from one half of the orders. Of every 1,000 orders of the other half that
could mix own products of two shops, 15 do. By chance it would be 634.

**Hidden products.** I took a best-seller out of the data. The program found the shops in one half of
the orders and sorted the other half, all without this product. Then I looked where it is:

<!-- results:hidden -->
| Hidden product | Shops found | Shop A | Shop B | Shop C |
| --- | --: | --: | --: | --: |
| Banana | 3 | 15.03% | 17.49% | 0.22% |
| Bag of Organic Bananas | 3 | 15.13% | 3.34% | 14.17% |
| Organic Strawberries | 3 | 11.17% | 2.52% | 6.41% |
| Organic Baby Spinach | 3 | 10.86% | 0.74% | 5.81% |
| Large Lemon | 3 | 7.98% | 4.63% | 0.03% |
| Organic Avocado | 3 | 8.02% | 2.68% | 0.02% |
| Organic Hass Avocado | 3 | 8.41% | 1.35% | 0.06% |
| Strawberries | 3 | 3.89% | 5.90% | 7.95% |

Each product was taken out of the baskets, the shops were found from one half of them and the other half was placed without it. The cells: in how many of the baskets of each shop it is then. Shops are lettered by size; a basket that holds nothing else cannot be placed and is left out. Of the 40 best-selling products, 28 are in under 0.1% of the baskets of one shop.
<!-- /results -->

This is the best evidence for the small Shop C. Only 8 products are sold there and nowhere else, and
its orders are small: typically 4 products, against 9 and 10 in the other shops. But 28 of the 40
best-sellers that I hid are in under 0.1% of its orders, and the program could not know that. It looks
like a shop with a small choice: it has bags of organic bananas, but hardly any single ones.

**Or are these kinds of customers?** This is the strongest doubt. Of what Shop A sells, 40% is organic, of
what Shop B sells 8%. So I took all 4,251 organic products out of the baskets and started again. The
program found three shops again, and 96% of the baskets that still held something were in the same shop as
before ([table](results/summary.md)). Both shops also have products of their own in 71 of the 131 aisles.
And in made-up supermarkets with one shop and strong tastes the program never saw a second shop.

This is no proof. With several shops and strong tastes it sometimes saw too many, so another kind of
customer could still hide behind a shop.

With fewer orders it finds fewer shops: two from a tenth of the orders, one from a twentieth.

### Where it stops

<!-- results:cuts -->
| Cut | Runs | Own products of the judged ones | New baskets that mix both sides, as share of chance |
| --- | --: | --: | --: |
| first cut | 10 | 26.5% (25.9% to 27.2%) | 2.0% (1.8% to 2.3%) |
| second cut | 10 | 73.4% (73.1% to 74.3%) | 1.1% (0.8% to 1.4%) |
| refused cuts | 30 | 2.8% (0.8% to 14.9%) | 6.9% (0.0% to 29.4%) |
| shuffled baskets, cut by force | 5 | 1.5% (1.4% to 1.6%) | 109.2% (88.2% to 120.7%) |

Shops found on one half of the baskets, the new baskets from the other half. Median (smallest to largest). The last column: of the new baskets with two or more own products, how many hold products of both sides, as a share of how many would by chance. 0% means that no new basket crosses the cut, 100% that the cut means nothing to them. The last row is a control: both halves shuffled, so that nothing goes together, and the best first cut taken although it is refused. Left out of the last column: 8 cuts where nothing can be mixed, as for a cut with own products on one side only.
<!-- /results -->

The two real cuts are clear: at least 25.9% of the judged products belong to one side only. In the
refused cuts one side has fewer than 10 of them, or both sides together have at most 3.1%.

A cut that is forced on shuffled baskets is worthless: it mixes 109% of what chance gives. The refused cuts
are far below that, so there is something left inside the shops, but not enough to call it a shop. With a
more sensitive rule (5 instead of 10 own products, 5% instead of 15%) Shop B falls into two parts in 2 of 10
runs. Both times they have 18% and 14% of all orders, so there may be two shops in it. But neither has
more than 4 products of its own.

### Why pairs stand out

<!-- results:friends -->
| Kind of pair | Pairs | Times expected | With the shops | Explained | One aisle | One aisle, similar pairs |
| --- | --: | --: | --: | --: | --: | --: |
| Friends at first sight | 1,726 | 4.2 | 2.6 | 15% | 48.1% | 7.5% |
| of these: still friends | 734 | 6.6 | 5.2 | 3% | 65.2% | 6.7% |
| of these: mostly the same shop | 94 | 8.9 | 1.4 | 64% | 22.2% | 4.5% |
| of these: in between | 902 | 2.9 | 2.0 | 22% | 37.4% | 8.6% |
| Friends only seen with the shops known | 24 | 2.2 | 3.0 | -12% | 38.8% | 9.1% |
| Strangers at first sight | 196 | 0.044 | 0.15 | 91% | 15.8% | 11.3% |
| of these: rivals | 28 | 0.065 | 0.058 | -9% | 78.9% | 14.3% |
| of these: mostly different shops | 162 | 0.040 | 0.27 | 93% | 4.9% | 10.5% |
| of these: in between | 7 | 0.083 | 0.12 | 39% | 31.0% | 10.6% |
| Rivals only seen with the shops known | 6.5 | 0.18 | 0.14 | -38% | 95.5% | 8.2% |

Shops from one half of the baskets, pairs counted in the other half: median of 10 runs, so the parts need not add up. Times expected: together divided by the expected number, typical (median) pair; With the shops: the same with the shops known. Explained: how much of the difference from chance is gone when the shops are known, typical pair; below 0 the shops make the pair even more remarkable. In between: the shops explain less than half, and what is left is no longer over twice (under a fifth of) the expected number, or could be luck. Similar pairs are random pairs with nearly the same expected number. The program never reads the aisles. Pairs of the 1,000 most sold products. Counted in missing baskets the shops explain 50% of what the strangers miss.
<!-- /results -->

![Two bars. Friends at first sight: 42% are still friends, 52% in between, 5% mostly the same shop. Strangers at first sight: 14% are rivals, 4% in between, 82% mostly different shops](results/figures/friends.png)

Products of two shops hardly ever meet, and for most strangers that is the reason: the shops explain 91%
of the gap of a typical one. The largest gaps are rivals, so of all missing baskets the shops explain
less, 50%.

For a typical friend it is 15%. Most friends are in between. A typical one of them is together 2.9 times
as often as chance says, and still 2.0 times with the shops known. That is right at my limit: 52% of them
are still above it, but by so little that it can be luck. So the program no longer calls them friends,
but the shops explain only 22%.

Could this measure see friends that only the shops have made? Yes. In made-up markets with three
shops, where nothing else brings products together, the shops explain 83% of a typical friendship.

### The rivals

<!-- results:rivals -->
| Products | Together | Expected with the shops known | One aisle |
| --- | --: | --: | --: |
| Banana + Bag of Organic Bananas | 28 | 2,674 | yes |
| Organic Avocado + Organic Hass Avocado | 34 | 772 | yes |
| Organic Strawberries + Strawberries | 69 | 651 | yes |
| Banana + Organic Banana | 9 | 475 | yes |
| Bag of Organic Bananas + Organic Banana | 23 | 455 | yes |
| Large Lemon + Organic Lemon | 16 | 381 | yes |
| Organic Hass Avocado + Small Hass Avocado | 19 | 319 | yes |
| Organic Avocado + Small Hass Avocado | 18 | 312 | yes |
| Organic Raspberries + Raspberries | 28 | 143 | no |
| Organic Avocado + Hass Avocado | 3 | 139 | no |
| Organic Hass Avocado + Hass Avocado | 12 | 136 | no |
| Organic Hass Avocado + Hass Avocados | 7 | 116 | no |

Rivals: under a fifth of the expected number inside a shop. From all baskets, the largest expected number first. The last 4 rows: the largest rivals from different aisles that are not listed above.
<!-- /results -->

All pairs in this table are the same fruit twice, also those that stand in two aisles. The program
knows neither the names nor the aisles.

With the shops known, some rivals appear that nobody can see at first sight. Organic whole milk and
organic 2% milk were bought together 19 times. By chance it would have been 83 times: that is rare, but
not under a fifth. Both are mostly sold in the same shop, though, and with the shops known it would have
been 106 times.

### The rules of my notebook

The notebook that this project started from ([more below](#what-changed-from-my-notebook)) lists rules of
the kind "whoever buys this often buys that as well". Do they only show what one shop sells?

<!-- results:rules -->
| Support | Rules | Still a rule inside their shop | Only the same shop |
| --- | --: | --: | --: |
| 1% | 12 | 12 | 0 |
| 0.5% | 55 | 55 | 0 |

The rules of my notebook (confidence 0.2, usual lift above 1) on all baskets, then the usual lift again inside the shop with most of the baskets that hold the rule.
<!-- /results -->

All rules stay rules inside their shop. The shops matter for what is missing, not for what the
best-sellers do.

### Made-up supermarkets, where the truth is known

<!-- results:planted -->
| Setting | Right number of shops | Too many | Baskets in the right shop | Planted rivals found | Planted friends found | Other pairs called so (rivals, friends) | The same with the true shops |
| --- | --: | --: | --: | --: | --: | --: | --: |
| middle | 50 of 50 | 0 of 50 | 92.9% | 10 of 10 | 10 of 10 | 18, 96 | 18, 95 |
| 1 shop | 50 of 50 | 0 of 50 | 100.0% | 10 of 10 | 10 of 10 | 23, 140 | 23, 140 |
| 2 shops | 50 of 50 | 0 of 50 | 96.8% | 10 of 10 | 10 of 10 | 20, 119 | 20, 118 |
| 5 shops | 50 of 50 | 0 of 50 | 83.8% | 10 of 10 | 9 of 10 | 16, 80 | 15, 84 |
| small third shop | 29 of 50 | 0 of 50 | 92.9% | 10 of 10 | 10 of 10 | 29, 108 | 20, 100 |
| 10% own | 0 of 50 | 0 of 50 | 49.9% | 10 of 10 | 10 of 10 | 46, 181 | 21, 134 |
| 20% own | 0 of 50 | 0 of 50 | 50.4% | 10 of 10 | 10 of 10 | 52, 183 | 20, 133 |
| 30% own | 9 of 50 | 0 of 50 | 72.5% | 10 of 10 | 10 of 10 | 46, 144 | 22, 122 |
| no tastes | 50 of 50 | 0 of 50 | 93.1% | 10 of 10 | 10 of 10 | 0, 0 | 0, 0 |
| strong tastes | 20 of 50 | 5 of 50 | 76.5% | 10 of 10 | 8.5 of 10 | 2,242, 2,942 | 2,194, 2,882 |
| 5,000 baskets | 41 of 50 | 0 of 50 | 92.4% | 10 of 10 | 7 of 10 | 3.5, 7 | 2, 6.5 |

Made-up supermarkets with known shops; middle: three shops, half of the products own, 20,000 baskets. Each other setting changes one thing. 10% own: only a tenth of the products are sold in one shop only. Tastes: kinds of customers who buy some products more often than others do. The last column: the same counts when the program is told the true shops. Markets for each setting: 50. Shares and pairs: medians.
<!-- /results -->

In the four clear settings (one, two, three or five shops, half of the products sold in one shop only,
20,000 baskets) the program always finds the right number of shops. It also finds all 2,000 planted
rivals and 1,920 of the 2,000 planted friends. The other pairs that it calls rivals or friends are
mostly no mistakes there: tastes make pairs that meet rarely or often, and with the true shops known
there are about as many. Without tastes there are none.

Four things make the shops hard to find. If few products belong to one shop only, the shops look
alike: with 30% the program misses a shop in 41 of 50 markets, with 10% it always sees one shop only. A
third shop with a tenth of the baskets is missed in 21 of 50. With 5,000 baskets instead of 20,000 a shop
is missed in 9 of 50. And customers with strong tastes look like shops of their own: there it found too
few shops in 25 of 50 markets, and too many in 5.

A missed shop also spoils the list of rivals: products that are only sold in different shops then pass
as rivals. With 20% own products the program calls 52 other pairs rivals, and only 20 with the true
shops known.

### Other methods

<!-- results:opponents -->
| Setting | never-together (told nothing) | Right number of shops | Mixture, number by BIC (told nothing) | Right number of shops | Mixture | k-means | Topic model | Co-clustering | All in one shop |
| --- | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| middle | **91.7%** | 14 of 20 | **92.6%** | 14 of 20 | **93.1%** | 63.8% | 90.1% | 87.4% | 50.3% |
| 2 shops | **96.7%** | 20 of 20 | **96.7%** | 20 of 20 | **96.7%** | **94.9%** | **96.3%** | **96.4%** | 59.9% |
| 5 shops | **68.3%** | 7 of 20 | 36.7% | 1 of 20 | 54.7% | 31.3% | 41.1% | 41.9% | 20.6% |
| small third shop | **86.6%** | 0 of 20 | **86.6%** | 1 of 20 | 70.9% | 65.5% | 68.3% | **85.9%** | 60.1% |
| 10% own | 50.1% | 0 of 20 | 26.9% | 4 of 20 | 37.9% | 38.4% | 36.5% | 49.8% | 50.1% |
| 20% own | 50.2% | 0 of 20 | 32.1% | 8 of 20 | 37.9% | 41.7% | 37.2% | 50.2% | 50.2% |
| 30% own | **70.4%** | 0 of 20 | **70.9%** | 6 of 20 | 60.3% | 41.6% | 43.1% | 51.0% | 50.2% |
| no tastes | **92.4%** | 15 of 20 | **92.9%** | 16 of 20 | **92.9%** | 86.1% | 90.5% | **91.3%** | 50.3% |
| strong tastes | **72.7%** | 2 of 20 | 26.0% | 0 of 20 | 37.9% | 38.0% | 37.8% | 38.4% | 50.3% |

Median share of baskets in the right shop, in made-up markets of 5,000 baskets. Markets for each setting: 20. Only the first two methods have to find the number of shops, the others are told. Mixture: all groups fitted at once, the likeliest of 10 random starts. Number by BIC: the same for 1 to 8 groups, and the usual criterion chooses (Schwarz 1978). Each of the last three was tried in two variants; shown is the better one in this setting, which is a favour to them. Bold: every method within 2 points of the best of its row, if the best is at least 2 points above all in one shop. In 10% own, 20% own no method finds the shops.
<!-- /results -->

![Baskets placed in the right shop in nine kinds of made-up markets: never-together is over two points ahead of the best other method in two, about equal in five, and in two no method finds the shops](results/figures/markets.png)

Its closest relative is the plain *mixture*. It uses the same formulas, but it fits all shops at once and
never asks whether a product is sold in one shop only. Where the shops are easy to find, it is as good as
my program. With five shops it falls behind (55% against 68%), and with strong tastes far behind (38%
against 73%): there it finds the tastes, not the shops.

Somebody has to tell the mixture how many shops there are, though. If it chooses the number itself, with
the usual criterion (BIC), it is right about as often as my program in the easy settings. With strong
tastes it always sees four to seven shops instead of three.

So the lead of my program is clear in two of the nine settings only. In five it is about equal to the best
other method, and in two no method finds the shops.

Its weak spot is few orders. These markets have only 5,000 each. In the middle setting the program finds
all three shops in 14 of 20 markets, and with five shops it finds all in 7 of 20. When it misses one, it
takes two shops for one.

It is a home game, though. I made these markets up with the idea that the program uses: some products
are sold in one shop only. Where all shops sell the same things, only in other amounts, another method
may win.

### Where there is nothing to find

<!-- results:null -->
| Market | Shops invented | Friends | Rivals | Friends at first sight: explained | Strangers at first sight: explained |
| --- | --: | --: | --: | --: | --: |
| one shop, no tastes | 0 of 100 (at most 0) | 0 of 100 (at most 0) | 0 of 100 (at most 0) | - | - |
| one shop | 0 of 100 (at most 0) | 100 of 100 (at most 228) | 100 of 100 (at most 62) | - | - |
| one shop, strong tastes | 0 of 100 (at most 0) | 100 of 100 (at most 4,214) | 100 of 100 (at most 3,455) | - | - |
| three shops, no tastes | 0 of 100 (at most 0) | 0 of 100 (at most 0) | 0 of 100 (at most 0) | 83% | 100% |

Made-up supermarkets without any planted pair: in how many markets there were any, and the largest number in one market. Without tastes every friend or rival is invented; tastes make real ones. Explained: how much of the difference from chance the found shops explain, typical pair, median of the markets.
<!-- /results -->

In the 200 markets without tastes there is nothing to find, and the program finds nothing. With three
shops a typical one of them shows 378 friends and 752 strangers at first sight. With the shops known,
not one of them is left. And with one shop the program never sees a second one, even when tastes are
strong.

## Use it on your own data

Python 3.11 or newer.

```bash
pip install -e .
nevertogether orders.csv --basket order_id --product product_id --names products.csv --out pairs.csv
nevertogether demo --seed 1     # a made-up supermarket, nothing else is needed
```

The file needs one line for each product in a basket. The file with the names needs a column titled like
the one of the products, and one called `product_name`. The command judges all pairs of the 1,000
best-selling products (`--top` changes that). It prints the shops and the clearest pairs, and writes
every pair that stands out, with its kind, to `pairs.csv`. The 131,209 orders take about 15 seconds on a
laptop with 8 GB of memory. The end of the demo, where the truth is known:

```text
The truth: 3 shops (50%, 30%, 20% of the baskets). Found: 3 shops; 93% of the baskets are in the right one.
Planted rivals found: 10 of 10. Other pairs called rivals: 32.
Planted friends found: 10 of 10. Other pairs called friends: 176.
(Tastes also make pairs meet often or rarely, so the other pairs are not all wrong.)
```

## The data

The orders are "The Instacart Online Grocery Shopping Dataset 2017". Its [terms](https://gist.github.com/jeremystan/582eba13d6ee27ed465c43dc78934700)
allow to analyse the data for non-commercial purposes, but not to pass it on. So this repository holds
no orders and no list of products, only results: counts, shares, and the names of 89 products. The
tests and the web page use made-up baskets.

Instacart's own page for the data is gone, and so is the one on Kaggle (December 2026). If you have the
files `order_products__train.csv` and `products.csv`, put them into one folder and run (about 3 hours)

```bash
pip install -e ".[experiments]"
python experiments/run.py --data FOLDER    # without --data: only the made-up supermarkets
python experiments/report.py               # the tables on this page
python experiments/figures.py
```

## What changed from my notebook

[My notebook](notebooks/original_notebook.ipynb) builds FP-Growth from scratch (Han et al. 2000) and
runs it on the first 10,000 orders. It lists what is often bought together. One sentence of it says
that `Banana` and `Bag of Organic Bananas` "almost never appear in the same basket", and there it
stops. This project starts at that sentence.

FP-Growth is still here, and all 30 numbers of the notebook that I counted again are right. It now
answers one more question: do its rules hold inside one shop?

## Files

| File | What it does |
|---|---|
| `src/nevertogether/baskets.py` | reads the baskets from a CSV file |
| `src/nevertogether/chance.py` | what chance would give, and shuffled baskets to check it |
| `src/nevertogether/shops.py` | finds the shops |
| `src/nevertogether/pairs.py` | gives every pair its kind |
| `src/nevertogether/market.py` | makes up supermarkets with a known truth |
| `src/nevertogether/fpgrowth.py` | FP-Growth and rules, from my notebook |
| `src/nevertogether/report.py`, `src/nevertogether/cli.py` | the text of the command, and the command |
| `experiments/` | one file for each experiment, `run.py`, `report.py` (tables) and `figures.py` |
| `results/` | the numbers behind this page |
| `web/` | the page: `baskets.js` is the whole method in JavaScript (with smaller limits, for its small supermarket), `page.js` draws, `words.js` holds the sentences |
| `tests/` | the tests |

The tests need no real baskets: `pip install -e ".[dev]"`, then `python -m pytest`. They
compare the formulas with sums over all cases and with shuffled baskets, the page's JavaScript with
the Python program, and every number on this page with the files in `results/`.

## What I learned

- **Count what is explained, not what falls below a limit.** The first version of the program said that
  most friends are friends only because they are sold in the same shop: with the shops known, they fell
  below the limit. But most of them fell only a little. Measured, the shops explain 15% of a typical
  friendship.
- **Check what "by chance" gives.** My first formula was about 6% too high. It looked right, and only
  the shuffled baskets showed it.
- **Learn from one half, count in the other.** A pair of products can help to make a shop. If it is
  then judged with that same shop, it explains itself.
- **Hide something, then look for it.** The third shop looked doubtful: few orders, small baskets, eight
  products of its own. Products that the program had never seen showed that it is a real group and no
  accident of the method.
- **Look for the closest rival, not for the easy ones.** At first I compared the program with three
  standard methods only, and it was never behind. The plain mixture, its closest relative, was missing.
  With it most of the lead was gone.

## Limitations

- What I call a shop can also be a region, a warehouse or a kind of customer. The orders cannot tell.
- Strong tastes can look like shops. In 5 of 50 made-up markets with strong tastes the program found too
  many shops.
- Shops that sell nearly the same things, or have few baskets, are missed.
- One product under two names looks like a pair of rivals.
- Not every pair of rivals is a choice between two things. Organic baby spinach and a trail mix are
  rivals for the program (5 times together, 42 expected with the shops known), but they may just be two
  different errands.
- The command finds the shops and judges the pairs with the same baskets. So do the lists of single pairs
  and the rules on this page. The table of friends and strangers and the tests of the shops do not: they
  learn from one half of the orders and count in the other.
- With very few products the expected numbers are too high: by 11% for 6 products in baskets of two, by 1%
  for 100 products.

## References

- Brin, S., Motwani, R., Silverstein, C. (1997). Beyond market baskets: generalizing association rules
  to correlations. *SIGMOD*. [doi:10.1145/253260.253327](https://doi.org/10.1145/253260.253327)
- De Bie, T. (2011). Maximum entropy models and subjective interestingness: an application to tiles in
  binary databases. *Data Mining and Knowledge Discovery* 23.
  [doi:10.1007/s10618-010-0209-3](https://doi.org/10.1007/s10618-010-0209-3)
- Dempster, A., Laird, N., Rubin, D. (1977). Maximum likelihood from incomplete data via the EM
  algorithm. *Journal of the Royal Statistical Society B* 39.
  [doi:10.1111/j.2517-6161.1977.tb01600.x](https://doi.org/10.1111/j.2517-6161.1977.tb01600.x)
- Dhillon, I. S. (2001). Co-clustering documents and words using bipartite spectral graph
  partitioning. *KDD*. [doi:10.1145/502512.502550](https://doi.org/10.1145/502512.502550)
- Gionis, A., Mannila, H., Mielikäinen, T., Tsaparas, P. (2007). Assessing data mining results via swap
  randomization. *ACM Transactions on Knowledge Discovery from Data* 1.
  [doi:10.1145/1297332.1297338](https://doi.org/10.1145/1297332.1297338)
- Hájek, J. (1964). Asymptotic theory of rejective sampling with varying probabilities from a finite
  population. *Annals of Mathematical Statistics* 35.
  [doi:10.1214/aoms/1177700375](https://doi.org/10.1214/aoms/1177700375)
- Han, J., Pei, J., Yin, Y. (2000). Mining frequent patterns without candidate generation. *SIGMOD*.
  [doi:10.1145/342009.335372](https://doi.org/10.1145/342009.335372)
- Savasere, A., Omiecinski, E., Navathe, S. (1998). Mining for strong negative associations in a large
  database of customer transactions. *ICDE*.
  [doi:10.1109/ICDE.1998.655812](https://doi.org/10.1109/ICDE.1998.655812)
- Schwarz, G. (1978). Estimating the dimension of a model. *Annals of Statistics* 6.
  [doi:10.1214/aos/1176344136](https://doi.org/10.1214/aos/1176344136) (the criterion BIC)
- Strona, G., Nappo, D., Boccacci, F., Fattorini, S., San-Miguel-Ayanz, J. (2014). A fast and unbiased
  procedure to randomize ecological binary matrices with fixed row and column totals. *Nature
  Communications* 5. [doi:10.1038/ncomms5114](https://doi.org/10.1038/ncomms5114) (how the baskets are
  shuffled)
- The data: "The Instacart Online Grocery Shopping Dataset 2017".

## License

[MIT](LICENSE).
