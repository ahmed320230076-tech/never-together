# Results

Written by `python experiments/report.py` from the CSV files here.

## What never meets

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
| Organic Avocado + Hass Avocados | 6 | 184 | 113 | rivals |
| Organic Hass Avocado + Hass Avocados | 7 | 182 | 116 | rivals |

From all baskets: the pairs that are far rarer than chance says, those with the largest expected number first.

## Is the expected number right?

| Expected number | Shuffled: pairs above it | Shuffled: friends | Shuffled: strangers | Real: pairs above it | Real: friends | Real: strangers |
| --- | --: | --: | --: | --: | --: | --: |
| Usual lift | 69.4% (69.3% to 69.5%) | 10 (5 to 18) | 0 | 57.6% | 9,673 | 308 |
| This program | 46.1% (45.9% to 46.2%) | 0 | 0 | 42.9% | 3,789 | 778 |

499,500 pairs of the 1,000 most sold products. Shuffled baskets keep the size of every basket and the sales of every product; nothing goes together in them, so every friend there is false. Median of 20 shuffled data sets. In the shuffled baskets the pairs are together 0.998 to 1.000 times as often as this program expects (5 size classes of the expected number). These are all orders. The table of friends and strangers counts one half of them, and with fewer orders fewer pairs can be told from luck, so it has fewer of both.

## The hidden shops

| Shop | Share of the baskets | Own products | For example |
| --- | --: | --: | --- |
| Shop A | 58.6% | 544 | Organic Garlic; Organic Garnet Sweet Potato (Yam); Organic Whole String Cheese; Grated Parmesan; Grape White/Green Seedless |
| Shop B | 31.3% | 447 | Cage Free Brown Eggs-Large, Grade A; Grade A Large White Eggs; Fridge Pack Cola; Coke Classic; Super Soft Taco Flour Tortillas |
| Shop C | 10.2% | 8 | Packaged Grape Tomatoes; Trail Mix; 0% Greek Strained Yogurt; Zero Calorie Cola; Extra Fancy Unsalted Mixed Nuts |

A shop is a group of baskets that the program finds; it may be a region or a warehouse as well. An own product has 99% of its sales in one shop. Found on all baskets. Found again from one half of the baskets (10 runs): 3 shops in 10 runs. Of 1,000 new baskets with two or more own products, 15 (13 to 16) mix two shops; by chance it would be 634 (616 to 641). Each half names about 790 (760 to 810) own products; about 500 (480 to 510) are named by both halves, and all of these in the same shop (median of 5 halvings). Own products of both Shop A and Shop B stand in 71 of 131 aisles.

## Accepted and refused cuts

| Cut | Runs | Own products of the judged ones | New baskets that mix both sides, as share of chance |
| --- | --: | --: | --: |
| first cut | 10 | 26.5% (25.9% to 27.2%) | 2.0% (1.8% to 2.3%) |
| second cut | 10 | 73.4% (73.1% to 74.3%) | 1.1% (0.8% to 1.4%) |
| refused cuts | 30 | 2.8% (0.8% to 14.9%) | 6.9% (0.0% to 29.4%) |
| shuffled baskets, cut by force | 5 | 1.5% (1.4% to 1.6%) | 109.2% (88.2% to 120.7%) |

Shops found on one half of the baskets, the new baskets from the other half. Median (smallest to largest). The last column: of the new baskets with two or more own products, how many hold products of both sides, as a share of how many would by chance. 0% means that no new basket crosses the cut, 100% that the cut means nothing to them. The last row is a control: both halves shuffled, so that nothing goes together, and the best first cut taken although it is refused. Left out of the last column: 8 cuts where nothing can be mixed, as for a cut with own products on one side only.

## A product hidden from the finder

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
| Limes | 3 | 6.05% | 3.10% | 0.02% |
| Organic Raspberries | 3 | 5.96% | 1.93% | 0.08% |
| Organic Blueberries | 3 | 4.10% | 2.31% | 6.11% |
| Organic Whole Milk (27845) | 3 | 5.61% | 0.73% | 1.01% |
| Organic Cucumber | 3 | 5.16% | 1.26% | 0.02% |
| Organic Zucchini | 3 | 5.32% | 1.04% | 0.00% |
| Organic Yellow Onion | 3 | 4.88% | 1.13% | 0.02% |
| Organic Garlic | 3 | 5.17% | 0.13% | 0.00% |
| Seedless Red Grapes | 3 | 3.86% | 2.00% | 2.15% |
| Asparagus | 3 | 4.06% | 1.44% | 0.02% |
| Organic Grape Tomatoes | 3 | 4.46% | 0.74% | 0.03% |
| Organic Red Onion | 3 | 4.75% | 0.40% | 0.00% |
| Yellow Onions | 3 | 3.58% | 2.31% | 0.02% |
| Organic Baby Carrots | 3 | 3.75% | 0.54% | 3.51% |
| Honeycrisp Apple | 3 | 3.64% | 1.40% | 0.00% |
| Organic Cilantro | 3 | 4.03% | 0.84% | 0.03% |
| Organic Lemon | 3 | 4.07% | 0.58% | 0.03% |
| Sparkling Water Grapefruit | 3 | 3.23% | 1.97% | 0.03% |
| Raspberries | 3 | 1.93% | 1.78% | 8.06% |
| Organic Fuji Apple | 3 | 2.84% | 2.64% | 0.03% |
| Small Hass Avocado | 3 | 3.28% | 1.30% | 0.00% |
| Broccoli Crown | 3 | 2.84% | 1.89% | 0.00% |
| Organic Baby Arugula | 3 | 3.32% | 0.62% | 0.00% |
| Red Peppers | 3 | 2.77% | 2.16% | 0.00% |
| Organic Large Extra Fancy Fuji Apple | 3 | 3.23% | 0.83% | 0.00% |
| Original Hummus | 3 | 3.53% | 0.22% | 0.03% |
| Organic Blackberries | 3 | 2.61% | 1.77% | 0.81% |
| Organic Gala Apples | 3 | 3.21% | 0.85% | 0.02% |
| Fresh Cauliflower | 3 | 2.98% | 0.94% | 0.02% |
| Organic Half & Half | 3 | 2.36% | 1.46% | 1.36% |
| Michigan Organic Kale | 3 | 3.06% | 0.59% | 0.02% |
| Organic Small Bunch Celery | 3 | 3.16% | 0.53% | 0.02% |

Each product was taken out of the baskets, the shops were found from one half of them and the other half was placed without it. The cells: in how many of the baskets of each shop it is then. Shops are lettered by size; a basket that holds nothing else cannot be placed and is left out. Of the 40 best-selling products, 28 are in under 0.1% of the baskets of one shop.

## Friends and strangers

| Kind of pair | Pairs | Expected 20 or more | Times expected | With the shops | Explained | One aisle | One aisle, similar pairs |
| --- | --: | --: | --: | --: | --: | --: | --: |
| Friends at first sight | 1,726 (1,680 to 1,770) | 578 (558 to 608) | 4.2 (4.1 to 4.4) | 2.6 (2.6 to 2.7) | 15% (14% to 15%) | 48.1% (46.6% to 49.6%) | 7.5% (7.1% to 7.7%) |
| of these: still friends | 734 (722 to 745) | 184 (167 to 197) | 6.6 (6.5 to 7.7) | 5.2 (5.1 to 6.0) | 3% (3% to 4%) | 65.2% (64.0% to 66.4%) | 6.7% (6.0% to 7.1%) |
| of these: mostly the same shop | 94 (85 to 103) | 2.5 (1 to 5) | 8.9 (8.5 to 9.2) | 1.4 (1.3 to 1.5) | 64% (60% to 68%) | 22.2% (19.1% to 26.4%) | 4.5% (3.5% to 6.4%) |
| of these: in between | 902 (858 to 933) | 393 (383 to 419) | 2.9 (2.9 to 3.0) | 2.0 (2.0 to 2.1) | 22% (21% to 22%) | 37.4% (35.0% to 38.3%) | 8.6% (7.9% to 9.0%) |
| Friends only seen with the shops known | 24 (19 to 33) | 12 (7 to 18) | 2.2 (2.0 to 2.4) | 3.0 (2.6 to 4.1) | -12% (-17% to -9%) | 38.8% (12.5% to 52.6%) | 9.1% (6.7% to 13.2%) |
| Strangers at first sight | 196 (185 to 208) | 180 (164 to 187) | 0.044 (0.043 to 0.046) | 0.15 (0.13 to 0.22) | 91% (90% to 92%) | 15.8% (14.7% to 17.5%) | 11.3% (10.6% to 12.7%) |
| of these: rivals | 28 (24 to 32) | 28 (24 to 32) | 0.065 (0.056 to 0.075) | 0.058 (0.054 to 0.065) | -9% (-11% to -8%) | 78.9% (75.0% to 81.5%) | 14.3% (11.6% to 18.6%) |
| of these: mostly different shops | 162 (151 to 170) | 147 (132 to 151) | 0.040 (0.039 to 0.044) | 0.27 (0.23 to 0.33) | 93% (93% to 94%) | 4.9% (3.3% to 6.6%) | 10.5% (9.4% to 11.6%) |
| of these: in between | 7 (5 to 10) | 6.5 (4 to 9) | 0.083 (0.059 to 0.11) | 0.12 (0.093 to 0.15) | 39% (28% to 46%) | 31.0% (12.5% to 40.0%) | 10.6% (2.5% to 21.1%) |
| Rivals only seen with the shops known | 6.5 (4 to 11) | 5.5 (3 to 8) | 0.18 (0.14 to 0.23) | 0.14 (0.11 to 0.18) | -38% (-47% to -34%) | 95.5% (66.7% to 100.0%) | 8.2% (4.3% to 16.2%) |

Shops from one half of the baskets, pairs counted in the other half: median of 10 runs, so the parts need not add up. Times expected: together divided by the expected number, typical (median) pair; With the shops: the same with the shops known. Explained: how much of the difference from chance is gone when the shops are known, typical pair; below 0 the shops make the pair even more remarkable. In between: the shops explain less than half, and what is left is no longer over twice (under a fifth of) the expected number, or could be luck. Similar pairs are random pairs with nearly the same expected number. The program never reads the aisles. Pairs of the 1,000 most sold products. Counted in missing baskets the shops explain 50% (49% to 51%) of what the strangers miss.

## Rivals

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
| Organic Yellow Onion + Yellow Onions | 12 | 210 | yes |
| Organic Cucumber + Cucumber Kirby | 9 | 144 | yes |
| Organic Raspberries + Raspberries | 28 | 143 | no |
| Organic Avocado + Hass Avocado | 3 | 139 | no |
| Organic Hass Avocado + Hass Avocado | 12 | 136 | no |
| Organic Hass Avocado + Hass Avocados | 7 | 116 | no |
| Organic Avocado + Hass Avocados | 6 | 113 | no |
| Small Hass Avocado + Hass Avocado | 8 | 60 | no |
| Broccoli Crown + Organic Broccoli Florets | 9 | 50 | no |
| Small Hass Avocado + Hass Avocados | 4 | 47 | no |
| Organic Baby Spinach + Trail Mix | 5 | 42 | no |
| Soda + Romaine Hearts | 8 | 40 | no |
| 100% Raw Coconut Water + No Salt Added Black Beans | 3 | 28 | no |
| Hass Avocados + Hass Avocado Variety | 2 | 27 | no |

Rivals: under a fifth of the expected number inside a shop. From all baskets, the largest expected number first. The last 10 rows: the largest rivals from different aisles that are not listed above.

## The rules of the notebook

| Support | Rules | Still a rule inside their shop | Only the same shop |
| --- | --: | --: | --: |
| 1% | 12 | 12 | 0 |
| 0.5% | 55 | 55 | 0 |

The rules of my notebook (confidence 0.2, usual lift above 1) on all baskets, then the usual lift again inside the shop with most of the baskets that hold the rule.

## Made-up supermarkets

| Setting | Right number of shops | Too many | Baskets in the right shop | Of baskets with a product of one shop only | Planted rivals found | Planted friends found | Other pairs called so (rivals, friends) | The same with the true shops |
| --- | --: | --: | --: | --: | --: | --: | --: | --: |
| middle | 50 of 50 | 0 of 50 | 92.9% (90.3% to 95.7%) | 100.0% | 10 of 10 | 10 (8 to 10) of 10 | 18 (7 to 58), 96 (38 to 197) | 18 (6 to 59), 95 (37 to 197) |
| 1 shop | 50 of 50 | 0 of 50 | 100.0% | 100.0% | 10 of 10 | 10 (9 to 10) of 10 | 23 (7 to 52), 140 (60 to 267) | 23 (7 to 52), 140 (60 to 267) |
| 2 shops | 50 of 50 | 0 of 50 | 96.8% (95.6% to 98.0%) | 100.0% | 10 of 10 | 10 (8 to 10) of 10 | 20 (0 to 52), 119 (35 to 228) | 20 (0 to 53), 118 (38 to 227) |
| 5 shops | 50 of 50 | 0 of 50 | 83.8% (78.5% to 91.6%) | 100.0% (99.9% to 100.0%) | 10 of 10 | 9 (8 to 10) of 10 | 16 (5 to 46), 80 (25 to 187) | 15 (6 to 45), 84 (26 to 186) |
| small third shop | 29 of 50 | 0 of 50 | 92.9% (85.2% to 96.2%) | 100.0% (93.0% to 100.0%) | 10 (9 to 10) of 10 | 10 (8 to 10) of 10 | 29 (9 to 102), 108 (46 to 211) | 20 (5 to 57), 100 (41 to 189) |
| 10% own | 0 of 50 | 0 of 50 | 49.9% (49.2% to 50.9%) | 59.1% (37.2% to 83.8%) | 10 of 10 | 10 (9 to 10) of 10 | 46 (8 to 98), 181 (84 to 283) | 21 (4 to 62), 134 (49 to 208) |
| 20% own | 0 of 50 | 0 of 50 | 50.4% (49.4% to 72.2%) | 70.0% (45.6% to 91.0%) | 10 (9 to 10) of 10 | 10 (8 to 10) of 10 | 52 (10 to 167), 183 (83 to 366) | 20 (6 to 55), 133 (47 to 218) |
| 30% own | 9 of 50 | 0 of 50 | 72.5% (68.9% to 90.3%) | 86.3% (78.1% to 100.0%) | 10 (9 to 10) of 10 | 10 (8 to 10) of 10 | 46 (9 to 120), 144 (72 to 267) | 22 (8 to 55), 122 (52 to 241) |
| no tastes | 50 of 50 | 0 of 50 | 93.1% (90.0% to 96.3%) | 100.0% | 10 of 10 | 10 of 10 | 0, 0 | 0, 0 |
| strong tastes | 20 of 50 | 5 of 50 | 76.5% (41.4% to 96.2%) | 85.2% (44.9% to 100.0%) | 10 (7 to 10) of 10 | 8.5 (6 to 10) of 10 | 2,242 (594 to 3,291), 2,942 (50 to 4,397) | 2,194 (1,306 to 2,798), 2,882 (1,861 to 3,517) |
| 5,000 baskets | 41 of 50 | 0 of 50 | 92.4% (74.9% to 95.8%) | 99.9% (83.4% to 100.0%) | 10 (8 to 10) of 10 | 7 (3 to 10) of 10 | 3.5 (0 to 28), 7 (1 to 24) | 2 (0 to 11), 6.5 (1 to 24) |

Made-up supermarkets with known shops; middle: three shops, half of the products own, 20,000 baskets. Each other setting changes one thing. 10% own: only a tenth of the products are sold in one shop only. Tastes: kinds of customers who buy some products more often than others do. The last column: the same counts when the program is told the true shops. Markets for each setting: 50. Shares and pairs: medians. The column for products of one shop only counts other baskets than the largest shop holds and is not to be compared with it.

## Other methods

| Setting | never-together (told nothing) | Right number of shops | Mixture, number by BIC (told nothing) | Right number of shops | Mixture | k-means | Topic model | Co-clustering | All in one shop |
| --- | --: | --: | --: | --: | --: | --: | --: | --: | --: |
| middle | **91.7% (74.9% to 95.8%)** | 14 of 20 | **92.6% (75.2% to 95.8%)** | 14 of 20 | **93.1% (91.3% to 95.8%)** | 63.8% (37.5% to 94.2%) | 90.1% (52.4% to 94.2%) | 87.4% (60.9% to 94.5%) | 50.3% |
| 2 shops | **96.7% (95.5% to 98.1%)** | 20 of 20 | **96.7% (95.5% to 98.1%)** | 20 of 20 | **96.7% (95.5% to 98.1%)** | **94.9% (92.0% to 96.8%)** | **96.3% (94.7% to 97.5%)** | **96.4% (60.1% to 97.7%)** | 59.9% |
| 5 shops | **68.3% (20.5% to 91.4%)** | 7 of 20 | 36.7% (21.6% to 91.4%) | 1 of 20 | 54.7% (32.6% to 91.4%) | 31.3% (26.0% to 83.8%) | 41.1% (28.9% to 89.1%) | 41.9% (20.7% to 76.3%) | 20.6% |
| small third shop | **86.6% (84.3% to 88.4%)** | 0 of 20 | **86.6% (70.5% to 88.4%)** | 1 of 20 | 70.9% (58.2% to 73.1%) | 65.5% (36.3% to 71.2%) | 68.3% (58.3% to 87.8%) | **85.9% (58.6% to 87.9%)** | 60.1% |
| 10% own | 50.1% (49.1% to 51.4%) | 0 of 20 | 26.9% (26.3% to 44.9%) | 4 of 20 | 37.9% (35.8% to 40.8%) | 38.4% (34.7% to 50.6%) | 36.5% (34.5% to 39.0%) | 49.8% (40.3% to 51.4%) | 50.1% |
| 20% own | 50.2% (49.1% to 51.4%) | 0 of 20 | 32.1% (26.0% to 42.3%) | 8 of 20 | 37.9% (35.2% to 40.4%) | 41.7% (35.5% to 45.6%) | 37.2% (34.7% to 41.2%) | 50.2% (40.3% to 56.6%) | 50.2% |
| 30% own | **70.4% (49.1% to 74.3%)** | 0 of 20 | **70.9% (27.0% to 74.4%)** | 6 of 20 | 60.3% (35.9% to 62.9%) | 41.6% (36.4% to 51.6%) | 43.1% (36.5% to 63.3%) | 51.0% (49.1% to 72.1%) | 50.2% |
| no tastes | **92.4% (75.3% to 95.9%)** | 15 of 20 | **92.9% (75.1% to 95.9%)** | 16 of 20 | **92.9% (90.6% to 95.9%)** | 86.1% (77.8% to 94.8%) | 90.5% (51.9% to 94.4%) | **91.3% (75.7% to 95.7%)** | 50.3% |
| strong tastes | **72.7% (49.3% to 93.8%)** | 2 of 20 | 26.0% (25.7% to 31.7%) | 0 of 20 | 37.9% (36.9% to 39.4%) | 38.0% (36.2% to 39.2%) | 37.8% (36.7% to 63.0%) | 38.4% (36.6% to 50.9%) | 50.3% |

Median share of baskets in the right shop, in made-up markets of 5,000 baskets. Markets for each setting: 20. Only the first two methods have to find the number of shops, the others are told. Mixture: all groups fitted at once, the likeliest of 10 random starts. Number by BIC: the same for 1 to 8 groups, and the usual criterion chooses (Schwarz 1978). Each of the last three was tried in two variants; shown is the better one in this setting, which is a favour to them. Bold: every method within 2 points of the best of its row, if the best is at least 2 points above all in one shop. In 10% own, 20% own no method finds the shops.

## Where nothing is

| Market | Shops invented | Friends | Rivals | Friends at first sight: explained | Strangers at first sight: explained |
| --- | --: | --: | --: | --: | --: |
| one shop, no tastes | 0 of 100 (at most 0) | 0 of 100 (at most 0) | 0 of 100 (at most 0) | - | - |
| one shop | 0 of 100 (at most 0) | 100 of 100 (at most 228) | 100 of 100 (at most 62) | - | - |
| one shop, strong tastes | 0 of 100 (at most 0) | 100 of 100 (at most 4,214) | 100 of 100 (at most 3,455) | - | - |
| three shops, no tastes | 0 of 100 (at most 0) | 0 of 100 (at most 0) | 0 of 100 (at most 0) | 83% (76% to 88%) | 100% |

Made-up supermarkets without any planted pair: in how many markets there were any, and the largest number in one market. Without tastes every friend or rival is invented; tastes make real ones. Explained: how much of the difference from chance the found shops explain, typical pair, median of the markets.

## Three finders, made-up supermarkets

| Setting | both: right number | both: baskets right | pairs only: right number | pairs only: baskets right | random only: right number | random only: baskets right |
| --- | --: | --: | --: | --: | --: | --: |
| middle | 50 of 50 | 92.9% | 50 of 50 | 92.9% | 50 of 50 | 92.9% |
| 1 shop | 50 of 50 | 100.0% | 50 of 50 | 100.0% | 50 of 50 | 100.0% |
| 2 shops | 50 of 50 | 96.8% | 50 of 50 | 96.8% | 50 of 50 | 96.8% |
| 5 shops | 50 of 50 | 83.8% | 49 of 50 | 83.9% | 34 of 50 | 82.4% |
| small third shop | 29 of 50 | 92.9% | 29 of 50 | 92.9% | 21 of 50 | 87.6% |
| 10% own | 0 of 50 | 49.9% | 0 of 50 | 49.9% | 0 of 50 | 49.9% |
| 20% own | 0 of 50 | 50.4% | 0 of 50 | 50.4% | 0 of 50 | 49.9% |
| 30% own | 9 of 50 | 72.5% | 9 of 50 | 72.5% | 5 of 50 | 71.4% |
| no tastes | 50 of 50 | 93.1% | 50 of 50 | 93.1% | 50 of 50 | 93.1% |
| strong tastes | 20 of 50 | 76.5% | 20 of 50 | 76.5% | 0 of 50 | 49.9% |
| 5,000 baskets | 41 of 50 | 92.4% | 41 of 50 | 92.4% | 37 of 50 | 92.2% |

Made-up supermarkets. Starts from pairs that never meet (pairs only), random starts (random only), or both, as the program does.

## Three finders, real baskets

| Run | Runs | Baskets learnt from | Shops found | Own products | New baskets with two or more own products | Of 1,000 of them mix two shops | By chance |
| --- | --: | --: | --: | --: | --: | --: | --: |
| halves | 10 | 65,604 | 3 shops in 10 runs | 788 (761 to 812) | 19,333 (18,807 to 19,998) | 15 (13 to 16) | 634 (616 to 641) |
| pairs only | 10 | 65,604 | 3 shops in 10 runs | 788 (761 to 811) | 19,333 (18,807 to 19,998) | 15 (13 to 16) | 633 (616 to 641) |
| random only | 10 | 65,604 | 3 shops in 10 runs | 783 (761 to 812) | 19,298 (18,700 to 19,998) | 15 (13 to 16) | 632 (619 to 636) |

Real baskets, halves. The same three finders as above.

## Less data

| Run | Runs | Baskets learnt from | Shops found | Own products | New baskets with two or more own products | Of 1,000 of them mix two shops | By chance |
| --- | --: | --: | --: | --: | --: | --: | --: |
| halves | 10 | 65,604 | 3 shops in 10 runs | 788 (761 to 812) | 19,333 (18,807 to 19,998) | 15 (13 to 16) | 634 (616 to 641) |
| 25% | 5 | 32,802 | 3 shops in 3 runs, 2 shops in 2 runs | 441 (417 to 531) | 11,860 (11,195 to 13,722) | 18 (17 to 19) | 555 (531 to 628) |
| 10% | 5 | 13,121 | 2 shops in 5 runs | 144 (140 to 145) | 8,463 (7,676 to 8,647) | 16 (14 to 18) | 465 (428 to 491) |
| 5% | 5 | 6,560 | 1 shop in 5 runs | 0 | 0 | - | - |

A part of all real baskets to learn from, tried on a random half of the rest.

## A more sensitive rule

| Run | Runs | Baskets learnt from | Shops found | Own products | New baskets with two or more own products | Of 1,000 of them mix two shops | By chance |
| --- | --: | --: | --: | --: | --: | --: | --: |
| halves | 10 | 65,604 | 3 shops in 10 runs | 788 (761 to 812) | 19,333 (18,807 to 19,998) | 15 (13 to 16) | 634 (616 to 641) |
| sensitive | 10 | 65,604 | 4 shops in 2 runs, 3 shops in 8 runs | 775 (386 to 804) | 19,038 (11,206 to 19,765) | 15 (0.1 to 16) | 628 (39 to 637) |

Sensitive: a cut needs 5 own products on both sides and 5% of the judged ones, not 10 and 15%.

## Without the organic products

| Shop | Own products | Of these organic | Organic share of what it sells | Baskets left | In the same shop again | Its hidden own products in the same shop again |
| --- | --: | --: | --: | --: | --: | --: |
| Shop A | 544 | 209 | 40.1% | 77,696 | 96.5% | 99.0% |
| Shop B | 447 | 4 | 8.4% | 38,267 | 93.6% | 94.2% |
| Shop C | 8 | 0 | 23.8% | 12,603 | 94.9% | - |

Every product with "organic" in its name was taken out of the baskets: 4,251 products, 29.3% of everything sold. Then the program found 3 shops. Baskets left: those that still hold something. The last column: what share of its sales a typical hidden own product has in the new shop that matches.

## What kind of baskets

| Shop | Baskets | Products in a basket (median) | With one product | Own products | Baskets without any own product |
| --- | --: | --: | --: | --: | --: |
| Shop A | 79,888 | 9 | 5.3% | 544 | 33,806 |
| Shop B | 38,295 | 10 | 2.3% | 447 | 11,991 |
| Shop C | 13,026 | 4 | 13.7% | 8 | 10,386 |

All baskets, each in its likeliest shop. A basket without any own product holds none of any shop.

## Expected numbers, class by class

| Expected number | Pairs | Shuffled: this program | Shuffled: without the correction | Shuffled: usual lift | Real: this program | Real: usual lift |
| --- | --: | --: | --: | --: | --: | --: |
| 1 to 5 | 313,062 | 0.999 | 0.939 | 1.480 | 1.039 | 1.539 |
| 5 to 20 | 96,255 | 0.998 | 0.939 | 1.470 | 1.065 | 1.567 |
| 20 to 100 | 22,286 | 1.000 | 0.942 | 1.449 | 1.171 | 1.697 |
| 100 to 500 | 2,036 | 1.000 | 0.945 | 1.421 | 1.291 | 1.834 |
| 500 or more | 95 | 0.998 | 0.947 | 1.376 | 1.196 | 1.649 |

Together divided by the expected number, all pairs of a class and all shuffled data sets added up; for shuffled baskets it should be 1. Without the correction: as if the products of one basket did not compete for its places.

## Spread of the shuffled counts

| Expected number | Pairs | Mean count / expected | Variance / expected |
| --: | --: | --: | --: |
| 5.0 | 10 | 1.02 (0.89 to 1.20) | 1.11 (0.41 to 1.77) |
| 50 | 10 | 1.00 (0.97 to 1.03) | 0.86 (0.55 to 1.54) |
| 498 | 10 | 1.00 (0.98 to 1.02) | 0.78 (0.44 to 1.38) |

Single pairs in 20 shuffled data sets. A Poisson number would have a variance equal to the expected number. Near 1 the test for luck is right, below 1 it is on the careful side.

## Speed

| Support | FP-Growth, seconds | Sets found | Matrix, seconds | Sets of one and two found | Repeats |
| --- | --: | --: | --: | --: | --: |
| 2% | 0.968 (0.896 to 1.02) | 40 | 0.0177 (0.0139 to 0.018) | 40 | 3 |
| 1% | 1.34 (1.22 to 1.34) | 120 | 0.0208 (0.0202 to 0.0214) | 120 | 3 |
| 0.5% | 2.12 (1.89 to 2.27) | 364 | 0.0318 (0.0293 to 0.0369) | 363 | 3 |
| 0.2% | 3.38 (3.24 to 3.49) | 1,574 | 0.0762 (0.0631 to 0.0823) | 1,537 | 3 |

The matrix way finds sets of one and two products only. The whole command on all real baskets, reading included: 15 (14 to 17) seconds (3 runs).

## My notebook's numbers

| Support | What | Notebook | Counted here |
| --- | --- | --: | --: |
| 1% | smallest count | 100 | 100 |
| 1% | frequent sets | 124 | 124 |
| 1% | rules with confidence 0.3 | 5 | 5 |
| 1% | rules with confidence 0.5 | 0 | 0 |
| 1% | rules with confidence 0.7 | 0 | 0 |
| 2% | smallest count | 200 | 200 |
| 2% | frequent sets | 42 | 42 |
| 2% | rules with confidence 0.3 | 1 | 1 |
| 2% | rules with confidence 0.5 | 0 | 0 |
| 2% | rules with confidence 0.7 | 0 | 0 |
| 5% | smallest count | 500 | 500 |
| 5% | frequent sets | 8 | 8 |
| 5% | rules with confidence 0.3 | 0 | 0 |
| 5% | rules with confidence 0.5 | 0 | 0 |
| 5% | rules with confidence 0.7 | 0 | 0 |
| 1% | baskets with Banana | 1,403 | 1,403 |
| 1% | baskets with Bag of Organic Bananas | 1,194 | 1,194 |
| 1% | baskets with Organic Strawberries | 815 | 815 |
| 1% | baskets with Organic Baby Spinach | 738 | 738 |
| 1% | baskets with Bag of Organic Bananas + Organic Strawberries | 250 | 250 |
| 1% | baskets with Banana + Organic Avocado | 183 | 183 |
| 1% | baskets with Bag of Organic Bananas + Organic Hass Avocado | 183 | 183 |
| 1% | baskets with Bag of Organic Bananas + Organic Baby Spinach | 159 | 159 |
| 1% | baskets with Banana + Bag of Organic Bananas | 1 | 1 |
| 1% | frequent sets of size 1 | 106 | 106 |
| 1% | frequent sets of size 2 | 18 | 18 |
| 1% | frequent sets of size 3 | 0 | 0 |
| 5% | frequent sets of size 2 | 0 | 0 |
| 1% | largest confidence of a rule | 0.37 | 0.37 |
| 1% | the strongest rule is Organic Raspberries -> Bag of Organic Bananas | 1 | 1 |

The same in 30 of 30 rows.

## Rules by name

| Support | Inside the shop | Rule | Together | Usual lift | Shop | In it |
| --- | --- | --- | --: | --: | --: | --: |
| 1% | still a rule | Organic Strawberries -> Bag of Organic Bananas | 3,074 | 2.39 | A | 1.90 |
| 1% | still a rule | Organic Hass Avocado -> Bag of Organic Bananas | 2,420 | 2.81 | A | 2.18 |
| 1% | still a rule | Organic Baby Spinach -> Bag of Organic Bananas | 2,236 | 1.94 | A | 1.44 |
| 1% | still a rule | Organic Avocado -> Banana | 2,216 | 2.10 | A | 1.96 |
| 1% | still a rule | Large Lemon -> Banana | 2,158 | 1.86 | A | 1.64 |
| 1% | still a rule | Organic Baby Spinach -> Banana | 2,000 | 1.43 | A | 1.47 |
| 1% | still a rule | Strawberries -> Banana | 1,948 | 2.10 | A | 2.30 |
| 1% | still a rule | Organic Raspberries -> Bag of Organic Bananas | 1,780 | 2.72 | A | 2.17 |
| 0.5% | still a rule | Organic Strawberries -> Bag of Organic Bananas | 3,074 | 2.39 | A | 1.90 |
| 0.5% | still a rule | Organic Hass Avocado -> Bag of Organic Bananas | 2,420 | 2.81 | A | 2.18 |
| 0.5% | still a rule | Organic Baby Spinach -> Bag of Organic Bananas | 2,236 | 1.94 | A | 1.44 |
| 0.5% | still a rule | Organic Avocado -> Banana | 2,216 | 2.10 | A | 1.96 |
| 0.5% | still a rule | Large Lemon -> Banana | 2,158 | 1.86 | A | 1.64 |
| 0.5% | still a rule | Organic Baby Spinach -> Banana | 2,000 | 1.43 | A | 1.47 |
| 0.5% | still a rule | Strawberries -> Banana | 1,948 | 2.10 | A | 2.30 |
| 0.5% | still a rule | Organic Raspberries -> Bag of Organic Bananas | 1,780 | 2.72 | A | 2.17 |

The rules with most baskets of each list.

## Pairs by name

New rivals:

| Products | Together | Expected by chance | Expected with the shops known | One aisle |
| --- | --: | --: | --: | --: |
| Organic Whole Milk (27845) + Organic Reduced Fat 2% Milk | 19 | 83 | 106 | yes |
| Organic Tomato Cluster + Red Vine Tomato | 14 | 63 | 75 | yes |
| Organic Cucumber + Organic Hothouse Cucumbers | 10 | 47 | 65 | yes |
| Carrots + Organic Carrot Bunch | 10 | 49 | 65 | yes |
| Organic Yellow Onion + Sweet Onion | 9 | 44 | 52 | yes |
| Broccoli Crown + Organic Broccoli Florets | 9 | 44 | 50 | no |
| Organic Cucumber + English Seedless Cucumber | 8 | 40 | 45 | yes |
| Asparagus + Organic Large Green Asparagus | 8 | 31 | 43 | yes |
| Organic Small Bunch Celery + Organic Celery Hearts | 7 | 31 | 41 | yes |
| Soda + Romaine Hearts | 8 | 17 | 40 | no |
| Organic Whole Milk (27845) + Milk, Organic, Vitamin D | 6 | 31 | 39 | yes |
| Red Vine Tomato + Organic Roma Tomato | 6 | 31 | 38 | yes |

Different shops:

| Products | Together | Expected by chance | Expected with the shops known | One aisle |
| --- | --: | --: | --: | --: |
| Banana + Clementines | 50 | 267 | 43 | no |
| Organic Baby Spinach + Soda | 21 | 160 | 84 | no |
| Banana + Seedless Cucumbers | 20 | 137 | 29 | no |
| Large Lemon + Soda | 13 | 134 | 30 | no |
| Banana + Sparkling Water | 24 | 133 | 42 | no |
| Banana + Organic Tortilla Chips | 18 | 126 | 30 | no |
| Banana + Baby Cucumbers | 3 | 125 | 2.9 | no |
| Organic Hass Avocado + 2% Reduced Fat Milk | 18 | 123 | 55 | no |
| Banana + Organic Extra Virgin Olive Oil | 16 | 123 | 52 | no |
| Organic Avocado + Soda | 11 | 122 | 16 | no |
| Banana + Packaged Grape Tomatoes | 1 | 121 | 0.7 | no |
| Organic Hass Avocado + Soda | 3 | 121 | 8.7 | no |

Friends:

| Products | Together | Expected by chance | Expected with the shops known | One aisle |
| --- | --: | --: | --: | --: |
| Organic Strawberries + Organic Raspberries | 1,670 | 646 | 776 | no |
| Large Lemon + Limes | 1,595 | 529 | 608 | yes |
| Organic Strawberries + Organic Blueberries | 1,269 | 579 | 607 | no |
| Limes + Organic Cilantro | 1,007 | 233 | 288 | no |
| Organic Yellow Onion + Organic Garlic | 850 | 196 | 285 | yes |
| Organic Raspberries + Organic Blueberries | 694 | 300 | 296 | yes |
| Limes + Organic Red Onion | 660 | 252 | 320 | no |
| Strawberries + Raspberries | 658 | 233 | 256 | no |
| Organic Blueberries + Raspberries | 574 | 179 | 202 | no |
| Organic Red Onion + Organic Cilantro | 571 | 148 | 213 | no |
| Organic Garlic + Organic Red Onion | 563 | 175 | 271 | yes |
| Limes + Bunched Cilantro | 558 | 127 | 128 | no |

Same shop:

| Products | Together | Expected by chance | Expected with the shops known | One aisle |
| --- | --: | --: | --: | --: |
| Raspberries + Hass Avocados | 232 | 83 | 161 | yes |
| Raspberries + Clementines | 158 | 49 | 134 | yes |
| Hass Avocados + Clementines | 153 | 34 | 134 | yes |
| Organic Garlic + Shredded Parmesan | 123 | 61 | 98 | no |
| Organic Garnet Sweet Potato (Yam) + Organic Grade A Free Range Large Brown Eggs | 104 | 51 | 78 | no |
| Original Hummus + Grape White/Green Seedless | 103 | 49 | 76 | no |
| Clementines + Trail Mix | 103 | 8.1 | 60 | no |
| Organic Garlic + Shredded Mozzarella | 94 | 44 | 70 | no |
| Hass Avocados + Blackberries | 91 | 27 | 65 | no |
| Clementines + Packaged Grape Tomatoes | 91 | 9.3 | 69 | yes |
| Organic Garlic + Ground Turkey Breast | 90 | 44 | 68 | no |
| Soda + Trail Mix | 87 | 9.0 | 53 | no |
