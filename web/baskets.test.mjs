// The calculations of the page against fixtures.json (numpy and scipy) and against a made-up truth.
// Run with: node --test web/baskets.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { describe, test } from "node:test";

const N = createRequire(import.meta.url)("./baskets.js");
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

  test("friends, strangers and neither", () => {
    const limit = Math.log(1e-4);
    assert.equal(N.kind(41, 20, limit), 1);
    assert.equal(N.kind(40, 20, limit), 0, "friends need more than twice the number");
    assert.equal(N.kind(3, 1, limit), 0, "three times as often, but too few to tell");
    assert.equal(N.kind(3, 20, limit), -1);
    assert.equal(N.kind(4, 20, limit), 0, "strangers need less than a fifth");
    assert.equal(N.kind(0, 5, limit), 0, "too few expected to tell");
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
