/* All calculations of the page, with no page access. In the browser it is the global `Never`, in Node a module.
   A set of baskets is {n, products, start, items}: basket b holds items[start[b]] .. items[start[b + 1] - 1]. */
(function (root) {
  "use strict";

  /* ---------- chance with a seed ---------- */

  /* Mulberry32: small, and the same seed gives the same numbers in every browser. */
  function random(seed) {
    let state = seed >>> 0;
    return () => {
      state = (state + 0x6d2b79f5) >>> 0;
      let t = Math.imul(state ^ (state >>> 15), state | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  const normal = (next) => Math.sqrt(-2 * Math.log(1 - next())) * Math.cos(2 * Math.PI * next());

  /* ---------- baskets ---------- */

  function fromLists(lists, products) {
    const start = new Int32Array(lists.length + 1);
    lists.forEach((list, b) => (start[b + 1] = start[b] + list.length));
    const items = new Int32Array(start[lists.length]);
    lists.forEach((list, b) => items.set(list, start[b]));
    return { n: lists.length, products, start, items };
  }

  const basket = (data, b) => data.items.subarray(data.start[b], data.start[b + 1]);

  /* Only the baskets named in `index`, in this order. */
  function part(data, index) {
    return fromLists(Array.from(index, (b) => basket(data, b)), data.products);
  }

  /* In how many baskets each product is; `weight` counts each basket only in part. */
  function sales(data, weight = null) {
    const q = new Float64Array(data.products);
    for (let b = 0; b < data.n; b++) {
      const w = weight ? weight[b] : 1;
      for (let at = data.start[b]; at < data.start[b + 1]; at++) q[data.items[at]] += w;
    }
    return q;
  }

  /* For every pair the baskets with both, as a table of products x products. The diagonal is the sales. */
  function together(data) {
    const P = data.products;
    const counts = new Float64Array(P * P);
    for (let b = 0; b < data.n; b++) {
      const list = basket(data, b);
      for (const i of list) for (const j of list) counts[i * P + j]++;
    }
    return counts;
  }

  /* ---------- the made-up supermarket ---------- */

  const RIVALS = ["bread", "milk", "coffee", "butter", "cola"];
  const FRIENDS = [["pasta", "tomato sauce"], ["chips", "salsa"], ["buns", "burgers"], ["tea", "honey"], ["crackers", "cheese"]];
  const OTHERS = ("apples,bananas,pears,oranges,lemons,grapes,carrots,onions,potatoes,tomatoes,lettuce,spinach,peppers,garlic," +
    "mushrooms,eggs,yogurt,cream,rice,flour,sugar,salt,oil,vinegar,oats,jam,nuts,raisins,juice,water,soup,beans,peas,corn," +
    "fish,chicken,ham,ice cream,cookies,soap").split(",");
  const NAMES = [...RIVALS.flatMap((name) => [`${name} A`, `${name} B`]), ...FRIENDS.flat(), ...OTHERS];
  /* How large the shops are. Unequal, so that "Shop A" means something. */
  const SHARES = { 1: [1], 2: [0.55, 0.45], 3: [0.45, 0.33, 0.22], 4: [0.35, 0.27, 0.22, 0.16] };
  const SIZES = [1000, 2000, 4000, 8000];
  /* How strongly the four kinds of taste change what a household likes. */
  const TASTES = { none: 0, normal: 0.4, strong: 1 };
  const MADE = {
    shared: 15, // of the products without a plant, how many every shop sells
    rival: 0.11, // popularity of a rival, and of a friend; the others have 1 / (rank + 5)
    friend: 0.012,
    differ: 0.25, // how differently two shops sell a shared product
    size: 8, // the usual size of a basket
    swap: 0.98, // of two rivals in one basket, one is put back this often
    add: 0.8, // a friend brings the other one along this often
  };

  /* Which shop sells each product (-1: every shop), and how popular it is there. */
  function shelves(next, shops) {
    const home = new Int8Array(NAMES.length).fill(-1);
    const popular = new Float64Array(NAMES.length);
    const planted = 2 * RIVALS.length + 2 * FRIENDS.length;
    const rank = OTHERS.map((_, r) => r);
    for (let r = rank.length - 1; r > 0; r--) {
      const other = Math.floor(next() * (r + 1));
      [rank[r], rank[other]] = [rank[other], rank[r]];
    }
    for (let i = 0; i < NAMES.length; i++) {
      const pair = Math.floor(i / 2) % RIVALS.length; // both of a pair are sold in the same shop
      if (i < planted) {
        popular[i] = i < 2 * RIVALS.length ? MADE.rival : MADE.friend;
        if (shops > 1) home[i] = pair % shops;
      } else {
        popular[i] = 1 / (rank[i - planted] + 5);
        if (shops > 1 && i - planted >= MADE.shared) home[i] = (i - planted) % shops;
      }
    }
    return { home, popular };
  }

  /* For every shop and taste: the logarithm of how much each product is wanted (-Infinity: not sold). */
  function wishes(next, shops, strength) {
    const { home, popular } = shelves(next, shops);
    const local = Array.from({ length: shops }, () => NAMES.map(() => MADE.differ * normal(next)));
    const taste = Array.from({ length: 4 }, () => NAMES.map(() => strength * normal(next)));
    const wish = local.map((here, s) => taste.map((like) => popular.map((p, i) =>
      home[i] === -1 || home[i] === s ? Math.log(p) + (home[i] === -1 ? here[i] : 0) + like[i] : -Infinity)));
    return { home, wish };
  }

  /* The plants: friends come together, of two rivals one goes back to the shelf. */
  function plant(next, chosen) {
    const first = 2 * RIVALS.length;
    for (let i = first; i < first + 2 * FRIENDS.length; i += 2) {
      if (chosen.has(i) !== chosen.has(i + 1) && next() < MADE.add) chosen.add(i).add(i + 1);
    }
    for (let i = 0; i < first; i += 2) {
      if (chosen.has(i) && chosen.has(i + 1) && next() < MADE.swap) chosen.delete(next() < 0.5 ? i : i + 1);
    }
  }

  function makeMarket({ seed, shops, baskets, tastes }) {
    const next = random(seed);
    const { home, wish } = wishes(next, shops, TASTES[tastes]);
    const shop = new Uint8Array(baskets);
    const lists = [];
    const key = new Float64Array(NAMES.length);
    const order = NAMES.map((_, i) => i);
    for (let b = 0; b < baskets; b++) {
      let pick = next();
      let s = 0;
      while (s < shops - 1 && pick >= SHARES[shops][s]) pick -= SHARES[shops][s++];
      shop[b] = s;
      const here = wish[s][Math.floor(next() * 4)];
      const size = Math.max(1, Math.min(20, Math.round(MADE.size * Math.exp(0.6 * normal(next) - 0.18))));
      // The `size` largest of log(wish) + Gumbel noise are a draw without putting back.
      for (let i = 0; i < NAMES.length; i++) key[i] = here[i] - Math.log(-Math.log(next() + 1e-12));
      order.sort((i, j) => key[j] - key[i]);
      const chosen = new Set(order.slice(0, size).filter((i) => here[i] > -Infinity));
      plant(next, chosen);
      lists.push([...chosen].sort((i, j) => i - j));
    }
    const pairs = (from, count) => Array.from({ length: count }, (_, p) => [from + 2 * p, from + 2 * p + 1]);
    const truth = { shops, shop, home, rivals: pairs(0, RIVALS.length), friends: pairs(2 * RIVALS.length, FRIENDS.length) };
    return { ...fromLists(lists, NAMES.length), names: NAMES, truth };
  }

  /* ---------- chance ---------- */

  /* P(product i in basket b) = x_i y_b / (1 + x_i y_b), with x and y such that every product keeps its sales and every
     basket its size. Baskets of one size have the same y, so only the sizes are fitted (a maximum entropy model).
     `room` is the sum of P (1 - P) over all products, for each size. */
  function fit(data, weight = null, tolerance = 1e-6) {
    const q = sales(data, weight);
    const many = new Map(); // size of basket -> how many baskets (with weights: their sum)
    for (let b = 0; b < data.n; b++) {
      const size = data.start[b + 1] - data.start[b];
      const w = weight ? weight[b] : 1;
      if (size && w) many.set(size, (many.get(size) ?? 0) + w);
    }
    const sizes = [...many.keys()].sort((a, b) => a - b);
    const count = sizes.map((size) => many.get(size));
    const total = sizes.reduce((sum, size, s) => sum + size * count[s], 0);
    const x = Array.from(q, (sold) => sold / Math.sqrt(total || 1));
    const y = sizes.map((size) => size / Math.sqrt(total || 1));
    let error = Infinity;
    for (let round = 0; round < 5000 && error > tolerance; round++) {
      sizes.forEach((size, s) => (y[s] = size / x.reduce((sum, xi) => sum + xi / (1 + xi * y[s]), 0)));
      error = 0;
      for (let i = 0; i < data.products; i++) {
        if (!q[i]) continue;
        const has = x[i] * y.reduce((sum, ys, s) => sum + (count[s] * ys) / (1 + x[i] * ys), 0);
        error = Math.max(error, Math.abs(has - q[i])); // the margin before this round's change
        x[i] *= q[i] / has;
      }
    }
    const room = y.map((ys) => x.reduce((sum, xi) => sum + (xi * ys) / (1 + xi * ys) ** 2, 0));
    return { x, y, sizes, count, room };
  }

  /* For every pair: how many baskets are expected to hold both. The products of a basket compete for its places, so
     two of them meet a little less often than p_i p_j says. A basket with one product holds no pair and is left out. */
  function expected({ x, y, sizes, count, room }) {
    const P = x.length;
    const E = new Float64Array(P * P);
    y.forEach((ys, s) => {
      if (sizes[s] === 1) return;
      const p = x.map((xi) => (xi * ys) / (1 + xi * ys));
      const q = p.map((pi) => pi * (1 - pi));
      for (let i = 0; i < P; i++) {
        for (let j = 0; j < P; j++) E[i * P + j] += count[s] * (p[i] * p[j] - (room[s] ? (q[i] * q[j]) / room[s] : 0));
      }
    });
    return E.map((value) => Math.max(0, value));
  }

  /* With shops: chance inside each shop, with every basket counted by the share that belongs there, added up.
     shares[b * k + s] is the share of basket b in shop s. */
  function expectedWithShops(data, shares, k, tolerance = 1e-6) {
    const E = new Float64Array(data.products ** 2);
    for (let s = 0; s < k; s++) {
      const weight = Float64Array.from({ length: data.n }, (_, b) => shares[b * k + s]);
      const inside = expected(fit(data, weight, tolerance));
      inside.forEach((value, at) => (E[at] += value));
    }
    return E;
  }

  /* The logarithm of the chance to see so few (or so many) by luck, from the Poisson distribution. */
  function logLuck(k, E) {
    if (E <= 0) return k ? -Infinity : 0;
    let logFactorial = 0;
    for (let m = 2; m <= k; m++) logFactorial += Math.log(m);
    const logOne = k * Math.log(E) - E - logFactorial;
    let sum = 1;
    let term = 1;
    if (k > E) {
      for (let m = k + 1; term > 1e-17 * sum; m++) sum += term *= E / m;
    } else {
      for (let m = k; m > 0 && term > 1e-17 * sum; m--) sum += term *= m / E;
    }
    return Math.min(0, logOne + Math.log(sum));
  }

  /* ---------- friends and rivals ---------- */

  /* 1: friends, -1: rivals, 0: neither. `limit` is divided among all pairs, so that luck rarely passes. */
  function kind(k, E, limit) {
    if (k > 2 * E) return E > 0 && logLuck(k, E) < limit ? 1 : 0; // E = 0: the formula was cut off there
    if (k < E / 5) return logLuck(k, E) < limit ? -1 : 0;
    return 0;
  }

  /* Every pair: together, expected, and what it is without and with the shops. */
  function judge(counts, plain, shops = null) {
    const P = Math.round(Math.sqrt(counts.length));
    const limit = Math.log(0.01 / ((P * (P - 1)) / 2));
    const pairs = [];
    for (let i = 0; i < P; i++) {
      for (let j = i + 1; j < P; j++) {
        const at = i * P + j;
        const pair = { i, j, together: counts[at], expected: plain[at], before: kind(counts[at], plain[at], limit) };
        if (shops) {
          pair.inShops = shops[at];
          pair.after = kind(counts[at], shops[at], limit);
        }
        pairs.push(pair);
      }
    }
    return pairs;
  }

  /* Where a pair stands between 8 times less (-1) and 8 times more (1) than expected, on a logarithmic scale. A pair with
     fewer than 3 baskets, both seen and expected, says nothing and stays in the middle. */
  function shade(k, E) {
    if (k < 3 && E < 3) return 0;
    return Math.max(-1, Math.min(1, Math.log2(k / E) / 3));
  }

  /* ---------- finding the shops ---------- */

  /* The limits for this small market: 60 products and at most 8,000 baskets. The page tells them under "Read more". */
  const RULE = {
    own: 0.99, sold: 30, seen: 10, each: 3, share: 0.15, smallest: 200, // which cut is kept
    take: 6, expected: 5, apart: 0.02, // which pairs start a cut
    rounds: 30, randomRounds: 40, lastRounds: 10, // of the mixture
  };

  /* Pairs that should meet often and (almost) never do, the most expected first, every product once. */
  function startPairs(data, take = RULE.take) {
    const P = data.products;
    const counts = together(data);
    let ordered = 0; // pairs of places in the same basket
    for (let b = 0; b < data.n; b++) ordered += (data.start[b + 1] - data.start[b]) * (data.start[b + 1] - data.start[b] - 1);
    const scale = ordered / (data.items.length ** 2 || 1);
    const never = [];
    for (let i = 0; i < P; i++) {
      for (let j = i + 1; j < P; j++) {
        const E = counts[i * P + i] * counts[j * P + j] * scale;
        if (E >= RULE.expected && counts[i * P + j] <= RULE.apart * E) never.push({ i, j, E });
      }
    }
    never.sort((a, b) => b.E - a.E);
    const used = new Set();
    const pairs = [];
    for (const { i, j } of never) {
      if (pairs.length === take || used.has(i) || used.has(j)) continue;
      used.add(i).add(j);
      pairs.push([i, j]);
    }
    return pairs;
  }

  /* One round of the usual mixture of k groups (EM): from the share of every basket in every group to what each group
     buys, and from that back to new shares. */
  function mixtureStep(data, shares, k) {
    const P = data.products;
    const q = sales(data);
    const base = q.map((sold) => sold + 0.001);
    const all = base.reduce((a, b) => a + b, 0);
    const logs = new Float64Array(P * k);
    const size = new Float64Array(k);
    for (let b = 0; b < data.n; b++) {
      for (let g = 0; g < k; g++) {
        const share = shares[b * k + g];
        size[g] += share;
        for (let at = data.start[b]; share && at < data.start[b + 1]; at++) logs[data.items[at] * k + g] += share;
      }
    }
    for (let g = 0; g < k; g++) {
      let sum = 0;
      // A little of the overall shares is added, so that no product has the chance 0.
      for (let i = 0; i < P; i++) sum += logs[i * k + g] += (20 * base[i]) / all;
      for (let i = 0; i < P; i++) logs[i * k + g] = Math.log(logs[i * k + g] / sum);
    }
    return place(data, logs, size.map((s) => Math.log(s / data.n + 1e-9)), k);
  }

  /* The share of each basket in each group: how likely its products are there. */
  function place(data, logs, prior, k) {
    const shares = new Float64Array(data.n * k);
    const like = new Float64Array(k);
    for (let b = 0; b < data.n; b++) {
      like.set(prior);
      for (let at = data.start[b]; at < data.start[b + 1]; at++) {
        for (let g = 0; g < k; g++) like[g] += logs[data.items[at] * k + g];
      }
      let best = like[0];
      for (let g = 1; g < k; g++) best = Math.max(best, like[g]);
      let sum = 0;
      for (let g = 0; g < k; g++) sum += like[g] = Math.exp(like[g] - best);
      for (let g = 0; g < k; g++) shares[b * k + g] = like[g] / sum;
    }
    return shares;
  }

  /* The group with the largest share, for every basket. */
  function sides(shares, k) {
    return Uint8Array.from({ length: shares.length / k }, (_, b) => {
      let best = 0;
      for (let g = 1; g < k; g++) if (shares[b * k + g] > shares[b * k + best]) best = g;
      return best;
    });
  }

  /* The products that almost only one of two sides buys, among those sold often enough to tell. */
  function ownProducts(data, side) {
    const all = sales(data);
    const second = sales(data, side);
    const w = second.reduce((a, b) => a + b, 0) / data.items.length;
    const own = [[], []];
    let judged = 0;
    for (let i = 0; i < data.products; i++) {
      if (all[i] < RULE.sold || all[i] * Math.min(w, 1 - w) < RULE.seen) continue;
      judged++;
      if (second[i] >= RULE.own * all[i]) own[1].push(i);
      else if (all[i] - second[i] >= RULE.own * all[i]) own[0].push(i);
    }
    return { judged, own };
  }

  /* The shares from which a cut is tried: one product of a pair against the other, or two random shares. */
  function starts(data) {
    const fromPair = ([i, j]) => {
      const shares = new Float64Array(data.n * 2);
      for (let b = 0; b < data.n; b++) {
        const list = basket(data, b);
        if (list.includes(i) !== list.includes(j)) shares[b * 2 + (list.includes(i) ? 0 : 1)] = 1;
      }
      return { shares, rounds: RULE.rounds };
    };
    const atRandom = (seed) => {
      const next = random(seed);
      const shares = new Float64Array(data.n * 2);
      for (let b = 0; b < data.n; b++) shares[b * 2 + 1] = 1 - (shares[b * 2] = next());
      return { shares, rounds: RULE.randomRounds };
    };
    return [...startPairs(data).map(fromPair), atRandom(1), atRandom(2)];
  }

  function tryStart(data, { shares, rounds }) {
    for (let round = 0; round < rounds; round++) shares = mixtureStep(data, shares, 2);
    const side = sides(shares, 2);
    const { judged, own: lists } = ownProducts(data, side);
    const own = lists.map((list) => list.length).sort((a, b) => b - a); // how many for each side, the larger number first
    return { side, judged, own, found: own[0] + own[1], usable: own[1] >= RULE.each };
  }

  /* The best of all starts: the most own products, but own products on both sides come first. */
  const better = (a, b) => !b || (a.usable !== b.usable ? a.usable : a.found > b.found);

  /* Cuts the baskets in two, then each part again, one start at a time, so that the page stays alive.
     step() does one piece of work; `cuts` grows by one entry for every part that was tried. */
  function createFinder(data) {
    const waiting = [Int32Array.from({ length: data.n }, (_, b) => b)];
    const leaves = [];
    let now = null; // the part that is being tried
    const finder = { cuts: [], done: false, result: null, step };

    function open() {
      const index = waiting.shift();
      if (index.length < RULE.smallest) return leaves.push(index);
      const inside = part(data, index);
      now = { index, inside, left: starts(inside), best: null };
    }

    function close() {
      const { index, best } = now;
      const accepted = best.usable && best.found >= RULE.share * best.judged;
      if (accepted) for (const s of [0, 1]) waiting.push(index.filter((_, b) => best.side[b] === s));
      else leaves.push(index);
      const shops = leaves.length + waiting.length;
      finder.cuts.push({ baskets: index.length, judged: best.judged, own: best.own, accepted, shops });
      now = null;
    }

    function step() {
      if (finder.done) return;
      if (now) {
        const tried = tryStart(now.inside, now.left.shift());
        if (better(tried, now.best)) now.best = tried;
        if (!now.left.length) close();
      } else if (waiting.length) open();
      else {
        finder.result = settle(data, leaves);
        finder.done = true;
      }
    }
    return finder;
  }

  /* After the last cut: all shops compete for every basket for a few rounds. Shop 0 (A) is the largest. */
  function settle(data, leaves) {
    const k = leaves.length;
    let shares = new Float64Array(data.n * k);
    leaves.forEach((index, g) => index.forEach((b) => (shares[b * k + g] = 1)));
    for (let round = 0; round < RULE.lastRounds && k > 1; round++) shares = mixtureStep(data, shares, k);
    const size = Array.from({ length: k }, (_, g) => shares.reduce((sum, v, at) => (at % k === g ? sum + v : sum), 0));
    const order = [...size.keys()].sort((a, b) => size[b] - size[a]);
    const sorted = shares.map((_, at) => shares[at - (at % k) + order[at % k]]);
    return { k, shares: sorted, shop: sides(sorted, k), home: homes(data, sorted, k) };
  }

  /* The shop that has at least 99% of the sales of a product, or -1. */
  function homes(data, shares, k) {
    const all = sales(data);
    const home = new Int8Array(data.products).fill(-1);
    for (let g = 0; g < k; g++) {
      const here = sales(data, Float64Array.from({ length: data.n }, (_, b) => shares[b * k + g]));
      here.forEach((sold, i) => {
        if (all[i] >= RULE.sold && sold >= RULE.own * all[i]) home[i] = g;
      });
    }
    return home;
  }

  function findShops(data) {
    const finder = createFinder(data);
    while (!finder.done) finder.step();
    return { ...finder.result, cuts: finder.cuts };
  }

  /* The order of the products in the square: by shop, then those of several shops; in each the most sold first. */
  function orderProducts(data, home) {
    const q = sales(data);
    const group = (i) => (home[i] < 0 ? 99 : home[i]);
    return [...q.keys()].sort((a, b) => group(a) - group(b) || q[b] - q[a] || a - b);
  }

  /* The share of baskets in the right shop, when each found shop stands for one true shop, in the best way. */
  function rightShare(found, k, truth, shops) {
    const table = Array.from({ length: k }, () => new Array(shops).fill(0));
    found.forEach((g, b) => table[g][truth[b]]++);
    const best = (g, used) => {
      if (g === k) return 0;
      let most = best(g + 1, used); // this found shop stands for none
      for (let s = 0; s < shops; s++) if (!(used & (1 << s))) most = Math.max(most, table[g][s] + best(g + 1, used | (1 << s)));
      return most;
    };
    return best(0, 0) / found.length;
  }

  root.Never = {
    random, fromLists, basket, part, sales, together, makeMarket, fit, expected, expectedWithShops, logLuck, kind, judge, shade,
    startPairs, mixtureStep, sides, ownProducts, better, createFinder, findShops, orderProducts, rightShare,
    NAMES, SHARES, SIZES, TASTES, RULE,
  };
  if (typeof module !== "undefined") module.exports = root.Never;
})(globalThis);
