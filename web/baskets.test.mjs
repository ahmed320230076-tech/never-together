// The calculations of the page against fixtures.json (numpy and scipy), against a made-up truth and on hand-made baskets,
// and its words. Run with: node --test web/baskets.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { describe, test } from "node:test";

const require = createRequire(import.meta.url);
const N = require("./baskets.js");
const W = require("./words.js");
const fixtures = JSON.parse(readFileSync(new URL("./fixtures.json", import.meta.url), "utf8"));
const P = fixtures.products;

function close(actual, expected, what, tolerance = 1e-9) {
  assert.equal(actual.length, expected.length, `${what}: length`);
  expected.forEach((value, at) => {
    const allowed = tolerance * Math.max(1, Math.abs(value));
    assert.ok(Math.abs(actual[at] - value) <= allowed, `${what}[${at}]: ${actual[at]} instead of ${value}`);
  });
}

/* x and y are only fixed up to a common factor: the first product that is sold gets x = 1. */
function scaled({ x, y }) {
  const first = x.find((value) => value > 0);
  return { x: x.map((value) => value / first), y: y.map((value) => value * first) };
}

describe("against numpy and scipy", () => {
  fixtures.cases.forEach((given, number) => {
    const data = N.fromLists(given.lists, P);

    test(`market ${number}: counts of pairs`, () => close(N.together(data), given.together, "together", 0));

    for (const [name, weight] of [["plain", null], ["weighted", given.weight]]) {
      test(`market ${number}: the chance model, ${name}`, () => {
        const model = N.fit(data, weight, 1e-12);
        assert.deepEqual(model.sizes, given[name].sizes);
        close(model.count, given[name].count, "count");
        close(scaled(model).x, given[name].x, "x");
        close(scaled(model).y, given[name].y, "y");
        close(N.expected(model), given[name].E.flat(), "E");
      });
    }

    test(`market ${number}: one round of the mixture`, () => {
      const shares = Float64Array.from(given.shares);
      close(N.mixtureStep(data, shares, given.groups), given.step, "step");
    });

    test(`market ${number}: own products`, () => {
      const { judged, own } = N.ownProducts(data, Uint8Array.from(given.side));
      assert.equal(judged, given.own.judged);
      assert.deepEqual(own, [given.own.first, given.own.second]);
    });
  });

  test("the fixtures have own products to find", () => {
    assert.ok(fixtures.cases.some((given) => given.own.first.length && given.own.second.length));
    assert.ok(fixtures.cases.some((given) => given.own.judged < P));
  });

  test("so few or so many by luck", () => {
    for (const [k, E, log] of fixtures.luck) close([N.logLuck(k, E)], [log], `luck(${k}, ${E})`);
    assert.equal(N.logLuck(0, 0), 0);
    assert.equal(N.logLuck(3, 0), -Infinity);
  });
});

describe("counting and chance", () => {
  const market = N.makeMarket({ seed: 5, shops: 3, baskets: 1000, tastes: "normal" });

  test("counts of pairs, counted a second, slow way", () => {
    const sets = Array.from({ length: market.n }, (_, b) => new Set(N.basket(market, b)));
    const slow = [];
    for (let i = 0; i < market.products; i++) {
      for (let j = 0; j < market.products; j++) slow.push(sets.filter((set) => set.has(i) && set.has(j)).length);
    }
    assert.deepEqual(Array.from(N.together(market)), slow);
  });

  test("with the page's tolerance every product keeps its sales and every basket its size", () => {
    const model = N.fit(market);
    const sales = N.sales(market);
    const chance = (i, s) => (model.x[i] * model.y[s]) / (1 + model.x[i] * model.y[s]);
    model.sizes.forEach((size, s) => {
      const sum = model.x.reduce((total, _, i) => total + chance(i, s), 0);
      assert.ok(Math.abs(sum - size) < 1e-6, `size ${size}: ${sum}`);
    });
    sales.forEach((sold, i) => {
      const sum = model.sizes.reduce((total, _, s) => total + model.count[s] * chance(i, s), 0);
      assert.ok(Math.abs(sum - sold) < 1e-5, `product ${i}: ${sum} instead of ${sold}`);
    });
  });

  test("shares of 0 and 1 give the same as two separate fits", () => {
    const index = [...market.truth.shop.keys()];
    const halves = [0, 1].map((half) => index.filter((b) => (market.truth.shop[b] === 0) === (half === 0)));
    const shares = new Float64Array(market.n * 2);
    halves.forEach((list, half) => list.forEach((b) => (shares[b * 2 + half] = 1)));
    const together = N.expectedWithShops(market, shares, 2, 1e-12);
    const apart = halves.map((list) => N.expected(N.fit(N.part(market, list), null, 1e-12)));
    close(together, Array.from(apart[0], (value, at) => value + apart[1][at]), "E");
  });

  test("a basket with one product holds no pair", () => {
    const single = N.fromLists(Array.from({ length: 700 }, (_, b) => [b % 7]), 7);
    const E = N.expected(N.fit(single));
    E.forEach((value, at) => at % 8 && assert.equal(value, 0, `E[${at}]`));
    /* Among larger baskets they keep their part in the margins and add nothing to any pair. */
    const lists = Array.from({ length: 60 }, (_, b) => (b % 2 ? [b % 3] : [b % 4, 4 + (b % 3)]));
    const model = N.fit(N.fromLists(lists, 7), null, 1e-12);
    assert.deepEqual(model.sizes, [1, 2]);
    const silent = { ...model, count: [0, model.count[1]] };
    assert.deepEqual(N.expected(model), N.expected(silent));
  });

  test("the colour of a pair: a logarithmic scale from 8 times less to 8 times more", () => {
    assert.equal(N.shade(20, 20), 0);
    assert.equal(N.shade(40, 20), 1 / 3);
    assert.equal(N.shade(10, 40), -2 / 3);
    assert.equal(N.shade(0, 40), -1);
    assert.equal(N.shade(100, 4), 1);
    assert.equal(N.shade(0, 2.9), 0, "too few seen and expected");
    assert.equal(N.shade(8, 2), 2 / 3, "enough seen");
    assert.equal(N.shade(1, 4), -2 / 3, "enough expected");
  });

  test("friends, rivals and neither", () => {
    const limit = Math.log(1e-4);
    assert.equal(N.kind(41, 20, limit), 1);
    assert.equal(N.kind(40, 20, limit), 0, "friends need more than twice the number");
    assert.equal(N.kind(3, 1, limit), 0, "three times as often, but too few to tell");
    assert.equal(N.kind(3, 20, limit), -1);
    assert.equal(N.kind(4, 20, limit), 0, "rivals need less than a fifth");
    assert.equal(N.kind(0, 5, limit), 0, "too few expected to tell");
    assert.equal(N.kind(1, 0, limit), 0, "the formula is cut off at 0: that says nothing");
  });

  test("the limit of luck is divided by all 1,770 pairs", () => {
    const judged = (k, E) => {
      const [counts, plain] = [new Float64Array(3600), new Float64Array(3600)];
      [counts[1], plain[1]] = [k, E]; // the pair of the products 0 and 1
      return N.judge(counts, plain)[0].before;
    };
    // By luck: 15 or more of 5 expected once in 4,000, 20 or more once in 3 million, none of 8 once in 3,000.
    assert.deepEqual([judged(15, 5), judged(20, 5), judged(0, 8), judged(0, 15)], [0, 1, 0, -1]);
  });
});

/* Hand-made baskets of two shops. Each holds 2 of its shop's own products (the first numbers are A's, the next B's) and
   3 of the products that both shops sell. */
function twoShops({ each = 400, ownA = 3, ownB = 3, shared = 10 } = {}) {
  const next = N.random(1);
  const some = (first, many, how) => {
    const rest = Array.from({ length: many }, (_, at) => first + at);
    return Array.from({ length: how }, () => rest.splice(Math.floor(next() * rest.length), 1)[0]);
  };
  const lists = Array.from({ length: 2 * each }, (_, b) => {
    const own = b < each ? some(0, ownA, 2) : some(ownA, ownB, 2);
    return [...own, ...some(ownA + ownB, shared, 3)];
  });
  return { lists, products: ownA + ownB + shared };
}

const cutsOf = ({ lists, products }) => N.findShops(N.fromLists(lists, products));

describe("the rule for a cut, on hand-made baskets", () => {
  test("judged are products sold 30 times and expected 10 times on the smaller side", () => {
    /* 100 baskets on each side. A product is given by [in how many of side 0, in how many of side 1]. */
    const judged = (...products) => {
      const lists = Array.from({ length: 200 }, (_, b) =>
        products.flatMap(([first, second], i) => ((b < 100 ? b < first : b - 100 < second) ? [i] : [])));
      const side = Uint8Array.from({ length: 200 }, (_, b) => (b < 100 ? 0 : 1));
      return N.ownProducts(N.fromLists(lists, products.length), side);
    };
    assert.deepEqual(judged([30, 0], [29, 0], [0, 40]), { judged: 2, own: [[0], [2]] });
    // Side 1 has a fifth of all sold items: 50 sales are expected 10 times there, 45 only 9 times.
    assert.deepEqual(judged([100, 0], [100, 0], [55, 0], [50, 0], [45, 0], [0, 88]), { judged: 5, own: [[0, 1, 2, 3], [5]] });
  });

  test("a product belongs to a side from 99% of its sales", () => {
    const lists = Array.from({ length: 200 }, (_, b) => [
      ...(b < 99 || b === 100 ? [0] : []), ...(b < 98 || b === 100 || b === 101 ? [1] : []), ...(b >= 100 ? [2] : []),
    ]);
    const side = Uint8Array.from({ length: 200 }, (_, b) => (b < 100 ? 0 : 1));
    assert.deepEqual(N.ownProducts(N.fromLists(lists, 3), side), { judged: 3, own: [[0], [2]] });
  });

  test("a cut needs 3 own products on each side, and tells both numbers, the larger first", () => {
    const three = cutsOf(twoShops({ ownA: 3, ownB: 10 }));
    assert.equal(three.k, 2);
    assert.deepEqual(three.cuts[0].own, [10, 3]);
    const two = cutsOf(twoShops({ ownA: 10, ownB: 2 }));
    assert.equal(two.k, 1);
    assert.deepEqual(two.cuts[0].own, [10, 2]);
  });

  test("a cut needs own products that are 15% of the judged ones", () => {
    assert.equal(cutsOf(twoShops({ shared: 24 })).k, 2, "6 of 30");
    const few = cutsOf(twoShops({ shared: 54 }));
    assert.deepEqual([few.cuts[0].own, few.cuts[0].judged, few.k], [[3, 3], 60, 1], "6 of 60");
  });

  test("a part of 200 baskets is cut, a part of 199 is not", () => {
    const given = twoShops({ each: 100 });
    assert.equal(cutsOf(given).k, 2);
    const smaller = cutsOf({ ...given, lists: given.lists.slice(1) });
    assert.deepEqual([smaller.k, smaller.cuts.length], [1, 0]);
  });

  test("a start with own products on both sides goes first, then the one with more of them", () => {
    const [both, one] = [{ usable: true, found: 6 }, { usable: false, found: 21 }];
    assert.equal(N.better(both, one), true);
    assert.equal(N.better(one, both), false);
    assert.equal(N.better({ usable: true, found: 7 }, both), true);
    assert.equal(N.better(both, null), true);
  });

  test("at the end the shops compete for every basket", () => {
    const given = twoShops();
    given.lists.push([6, 7]); // two products that both shops sell
    const found = cutsOf(given);
    const share = found.shares[found.shares.length - 2];
    assert.ok(share > 0.1 && share < 0.9, `${share}: the basket belongs to both`);
  });

  test("a product belongs to a shop only from 99% of its sales", () => {
    const given = twoShops();
    const x = given.products; // one product more, sold 80 times in shop A and 20 times in shop B
    given.lists.forEach((list, b) => (b < 80 || (b >= 400 && b < 420)) && list.push(x));
    const found = cutsOf({ lists: given.lists, products: x + 1 });
    assert.equal(found.k, 2);
    assert.notEqual(found.home[0], -1);
    assert.equal(found.home[x], -1);
  });
});

describe("the words", () => {
  /* Pairs of one kind: `stay` look so with and without the shops, `go` only without them, `come` only with them. */
  const pairs = (kind, stay, go, come) => [[stay, kind, kind], [go, kind, 0], [come, 0, kind]]
    .flatMap(([many, before, after]) => Array.from({ length: many }, () => ({ before, after })));
  const planted = (many) => new Array(many).fill([0, 1]);

  test("how many pairs looked like friends, how many still do and how many are new", () => {
    const say = (kind, stay, go, come, shops = 3, many = 5) => W.sentence(pairs(kind, stay, go, come), kind, shops, planted(many));
    assert.equal(say(1, 5, 258, 0), "263 pairs looked like friends. With the shops known, 5 still do. 5 pairs of friends were planted.");
    assert.equal(say(1, 4, 3, 1, 3, 3),
      "7 pairs looked like friends. With the shops known, 4 still do, and 1 new pair shows up. 3 pairs of friends were planted.");
    assert.equal(say(-1, 1, 0, 2, 2, 1),
      "1 pair looked like rivals. With the shops known, 1 still does, and 2 new pairs show up. 1 pair of rivals was planted.");
    assert.equal(say(-1, 0, 4, 0),
      "4 pairs looked like rivals. With the shops known, none still does. 5 pairs of rivals were planted.");
    assert.equal(say(1, 9, 0, 0, 1), "9 pairs looked like friends. With one shop nothing changes. 5 pairs of friends were planted.");
  });

  test("the score counts only planted pairs", () => {
    const given = [[0, 1, -1], [2, 3, 0], [4, 5, -1], [6, 7, 1], [8, 9, 1]].map(([i, j, after]) => ({ i, j, after }));
    assert.equal(W.scoreLine(given, { rivals: [[0, 1], [2, 3]], friends: [[6, 7]] }, 0.668),
      "With its shops the program finds 1 of the 2 planted pairs of rivals and 1 of the 1 planted pairs of friends. " +
      "It put 66% of the baskets in the right shop.");
  });

  test("the line of a cut names both sides", () => {
    assert.equal(W.cutLine({ own: [19, 13], judged: 60, accepted: true, shops: 2 }, 1),
      "Cut 1: 19 products are sold on one side only, and 13 on the other side only, of 60 judged. Two shops.");
    assert.equal(W.cutLine({ own: [10, 1], judged: 58, accepted: false, shops: 3 }, 3),
      "Cut 3: 10 products are sold on one side only, and 1 on the other side only, of 58 judged. Too few, so this part stays whole.");
    assert.match(W.cutLine({ own: [1, 0], judged: 9, accepted: false }, 2), /^Cut 2: 1 product is sold on one side only, and 0 /);
    assert.match(W.cutLine({ own: [3, 3], judged: 9, accepted: true, shops: 4 }, 3), /Four shops\.$/);
  });

  test("the shops found, and their names", () => {
    assert.deepEqual([2, 3, 4].map((k) => W.foundLine(k).split(".")[0]),
      ["Two shops found", "Three shops found", "Four shops found"]);
    assert.match(W.foundLine(1), /: one shop\.$/);
    assert.deepEqual([W.shopNames(0, 3), W.shopNames(2, 3)], [["Shop A", "A"], ["Shop C", "C"]]);
    assert.deepEqual(W.shopNames(-1, 3), ["in several shops", "several"]);
    assert.deepEqual(W.shopNames(0, 1), ["one shop"]);
  });

  test("numbers: one pair, many pairs, and small expected numbers keep a digit", () => {
    assert.deepEqual([0, 1, 1770].map((n) => W.plural(n, "pair")), ["0 pairs", "1 pair", "1,770 pairs"]);
    assert.deepEqual([0.04, 0.4, 9.9, 9.96, 1234.5].map(W.amount), ["0.0", "0.4", "9.9", "10", "1,235"]);
  });

  test("Read more tells the numbers of the rule", () => {
    const html = readFileSync(new URL("./index.html", import.meta.url), "utf8");
    const more = html.match(/<details>(.*?)<\/details>/s)[1].replace(/<[^>]*>/g, "").replace(/\s+/g, " ");
    const R = N.RULE;
    const percent = (part) => `${Math.round(100 * part)}%`;
    const told = {
      own: `at least ${percent(R.own)} of its sales`,
      sold: `sold at least ${R.sold} times`,
      seen: `at least ${R.seen} times on the smaller side, going by that side's share of all sold items`,
      each: `at least ${R.each} such products`,
      share: `at least ${percent(R.share)} of the judged ones`,
      smallest: `fewer than ${R.smallest} baskets are not cut`,
      take: `up to ${R.take} pairs`,
      expected: `expected at least ${R.expected} times`,
      apart: `met at most ${percent(R.apart)} as often as by chance`,
      rounds: `then ${R.rounds} rounds of the usual mixture of two groups (EM)`,
      randomRounds: `A random split gets ${R.randomRounds} rounds`,
      lastRounds: `compete for every basket for ${R.lastRounds} rounds`,
    };
    assert.deepEqual(Object.keys(told), Object.keys(R), "a number of the rule without its words");
    for (const words of Object.values(told)) assert.ok(more.includes(words), `"${words}" is not in the text`);
    const pairsOfAll = (N.NAMES.length * (N.NAMES.length - 1)) / 2;
    assert.ok(more.includes(`0.01 divided by the ${W.count(pairsOfAll)} pairs`));
  });
});

describe("finding the shops", () => {
  for (const shops of [1, 2, 3, 4]) {
    test(`${shops} shops are found on 10 seeds`, () => {
      for (let seed = 1; seed <= 10; seed++) {
        const market = N.makeMarket({ seed, shops, baskets: 4000, tastes: "normal" });
        const found = N.findShops(market);
        assert.equal(found.k, shops, `seed ${seed}`);
        const right = N.rightShare(found.shop, found.k, market.truth.shop, shops);
        assert.ok(right > 0.95, `seed ${seed}: ${right} of the baskets`);
        found.home.forEach((g) => assert.ok(g >= -1 && g < shops));
      }
    });
  }

  test("one shop with strong tastes is never cut", () => {
    for (let seed = 1; seed <= 10; seed++) {
      for (const baskets of [1000, 4000]) {
        const found = N.findShops(N.makeMarket({ seed, shops: 1, baskets, tastes: "strong" }));
        assert.equal(found.k, 1, `seed ${seed}, ${baskets} baskets`);
        assert.ok(found.cuts.every((cut) => !cut.accepted));
      }
    }
  });

  test("planted friends and rivals are found, and nothing else", () => {
    for (let seed = 1; seed <= 5; seed++) {
      const market = N.makeMarket({ seed, shops: 3, baskets: 4000, tastes: "normal" });
      const found = N.findShops(market);
      const shops = N.expectedWithShops(market, found.shares, found.k);
      const pairs = N.judge(N.together(market), N.expected(N.fit(market)), shops);
      const names = (kind) => pairs.filter((pair) => pair.after === kind).map((pair) => [pair.i, pair.j]);
      assert.deepEqual(names(1), market.truth.friends, `friends, seed ${seed}`);
      assert.deepEqual(names(-1), market.truth.rivals, `rivals, seed ${seed}`);
      assert.ok(pairs.filter((pair) => pair.before === 1).length > 50, "no friends that are only neighbours");
    }
  });

  test("in the page's baskets the shops explain most pairs that looked like friends", () => {
    for (const shops of [2, 3, 4]) {
      for (let seed = 1; seed <= 3; seed++) {
        const market = N.makeMarket({ seed, shops, baskets: 4000, tastes: "normal" });
        const found = N.findShops(market);
        const inShops = N.expectedWithShops(market, found.shares, found.k);
        const looked = N.judge(N.together(market), N.expected(N.fit(market)), inShops).filter((pair) => pair.before === 1);
        const gone = looked.filter((pair) => pair.after !== 1).length;
        assert.ok(gone > looked.length / 2, `${shops} shops, seed ${seed}: ${gone} of ${looked.length}`);
      }
    }
  });

  test("the same seed gives the same page, another seed another one", () => {
    const make = (seed) => N.makeMarket({ seed, shops: 3, baskets: 2000, tastes: "normal" });
    assert.deepEqual(make(3), make(3));
    assert.notDeepEqual(make(3).items, make(4).items);
    assert.deepEqual(N.findShops(make(3)), N.findShops(make(3)));
  });

  test("the made-up market keeps its truth", () => {
    for (const shops of [1, 2, 3, 4]) {
      const market = N.makeMarket({ seed: 1, shops, baskets: 2000, tastes: "normal" });
      assert.equal(new Set(market.names).size, 60);
      for (let b = 0; b < market.n; b++) {
        for (const i of N.basket(market, b)) assert.ok([-1, market.truth.shop[b]].includes(market.truth.home[i]));
      }
      for (const [i, j] of [...market.truth.rivals, ...market.truth.friends]) {
        assert.equal(market.truth.home[i], market.truth.home[j]);
      }
    }
  });

  test("start pairs: every product once, and they really never meet", () => {
    const market = N.makeMarket({ seed: 2, shops: 3, baskets: 4000, tastes: "normal" });
    const pairs = N.startPairs(market);
    const counts = N.together(market);
    assert.equal(pairs.length, 6);
    assert.equal(new Set(pairs.flat()).size, 12);
    for (const [i, j] of pairs) assert.ok(counts[i * 60 + j] <= 0.02 * (counts[i * 61] * counts[j * 61]) / market.n);
  });

  test("the steps are small and the cuts are told", () => {
    const market = N.makeMarket({ seed: 3, shops: 3, baskets: 4000, tastes: "normal" });
    const finder = N.createFinder(market);
    let steps = 0;
    while (!finder.done) {
      finder.step();
      steps++;
    }
    assert.ok(steps > 20, "too few steps to stay alive");
    assert.equal(finder.cuts.filter((cut) => cut.accepted).length, 2);
    assert.equal(finder.cuts[0].baskets, 4000);
    assert.equal(finder.cuts.at(-1).shops, 3);
    for (const { own, judged } of finder.cuts) assert.ok(own[0] >= own[1] && own[0] + own[1] <= judged, `${own} of ${judged}`);
    finder.step(); // one step too many does nothing
    assert.equal(finder.result.k, 3);
  });

  test("shops are ordered by size, products by shop and sales", () => {
    const market = N.makeMarket({ seed: 3, shops: 3, baskets: 4000, tastes: "normal" });
    const found = N.findShops(market);
    const size = [0, 1, 2].map((g) => found.shop.filter((s) => s === g).length);
    assert.deepEqual(size, [...size].sort((a, b) => b - a));
    const order = N.orderProducts(market, found.home);
    assert.equal(new Set(order).size, 60);
    const sales = N.sales(market);
    const group = (i) => (found.home[i] < 0 ? 99 : found.home[i]);
    for (let at = 1; at < order.length; at++) {
      const [a, b] = [order[at - 1], order[at]];
      assert.ok(group(a) < group(b) || (group(a) === group(b) && sales[a] >= sales[b]), `place ${at}`);
    }
  });

  test("baskets in the right shop: each found shop stands for one true shop", () => {
    assert.equal(N.rightShare([1, 1, 0, 0], 2, [0, 0, 1, 1], 2), 1);
    assert.equal(N.rightShare([0, 1, 2, 2], 3, [0, 0, 1, 1], 2), 0.75);
    assert.equal(N.rightShare([0, 0, 0, 0], 1, [0, 0, 1, 2], 3), 0.5);
  });
});
