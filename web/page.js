/* Drawing and controls. All calculations are in baskets.js. */
(function () {
  "use strict";

  const N = globalThis.Never;
  /* The first seed (from 1 on) where three shops are found, at least 97% of the baskets are in the right one, and with the
     shops known exactly the planted friends and rivals are left. */
  const START = { seed: 1, shops: 3, baskets: 4000, tastes: "normal" };
  const MOVE = 1500; // milliseconds from the random order to the shops
  const FADE = 900; // milliseconds from one chance to the other
  const STRIP = 20; // pixels for the names of the shops above and left of the square
  const SHADES = 32; // shades on each side of the middle
  const WORDS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"];

  const $ = (id) => document.getElementById(id);
  const canvas = $("square");
  const still = matchMedia("(prefers-reduced-motion: reduce)");

  let settings = { ...START };
  let market, counts, plain; // the baskets, the pairs in them and chance without shops
  let finder, found, inShops; // the search for shops, its result and chance with them
  let order; // order[place] = product
  let places; // places[product] = its place now, between two places while it moves
  let from, to; // places at the start and end of a move
  let colours; // the shade of every pair now
  let fadeFrom, fadeTo;
  let moveStart = -1; // -1: nothing moves; 0: it starts with the next picture
  let fadeStart = -1;
  let taken = false;
  let shown = false;
  let cursor = null; // [row, column] of the pair that is read out
  let frame = 0;
  let waiting = 0; // new baskets that wait for their turn
  let ticking = 0; // the next step of the search
  let paint; // the colour strings

  /* ---------- small helpers ---------- */

  const count = (number) => number.toLocaleString("en-US");
  const plural = (number, word) => `${count(number)} ${word}${number === 1 ? "" : "s"}`;
  const amount = (E) => (E < 9.95 ? E.toFixed(1) : count(Math.round(E)));
  const enable = (id, on) => $(id).setAttribute("aria-disabled", String(!on));
  const enabled = (id) => $(id).getAttribute("aria-disabled") === "false";

  function readColours() {
    const style = getComputedStyle(document.documentElement);
    const get = (key) => style.getPropertyValue(key).trim();
    const rgb = (hex) => [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16));
    const mix = (a, b, part) => `rgb(${a.map((x, c) => Math.round(x + (b[c] - x) * part)).join(",")})`;
    const [middle, low, high] = ["--surface", "--low", "--high"].map((key) => rgb(get(key)));
    const shades = Array.from({ length: 2 * SHADES + 1 }, (_, s) =>
      mix(middle, s < SHADES ? low : high, Math.abs(s - SHADES) / SHADES));
    paint = { shades, ink: get("--ink"), surface: get("--surface"), diagonal: get("--diagonal") };
  }

  const shadesFor = (chance) => Float64Array.from(counts, (k, at) => N.shade(k, chance[at]));

  /* ---------- drawing ---------- */

  function surface() {
    const scale = devicePixelRatio || 1;
    const width = canvas.clientWidth;
    canvas.style.height = `${width}px`;
    if (canvas.width !== Math.round(width * scale)) canvas.width = canvas.height = Math.round(width * scale);
    const context = canvas.getContext("2d");
    context.setTransform(scale, 0, 0, scale, 0, 0);
    context.clearRect(0, 0, width, width);
    return { context, width, cell: (width - STRIP) / market.products };
  }

  function cells(context, cell) {
    const P = market.products;
    for (let i = 0; i < P; i++) {
      for (let j = 0; j < P; j++) {
        context.fillStyle = i === j ? paint.diagonal : paint.shades[Math.round((colours[i * P + j] + 1) * SHADES)];
        // Half a pixel more, so that no seams show between the cells.
        context.fillRect(STRIP + places[j] * cell, STRIP + places[i] * cell, cell + 0.5, cell + 0.5);
      }
    }
  }

  /* The products of one shop stand next to each other: [name, first place, one past the last]. */
  function blocks() {
    const out = [];
    order.forEach((product, at) => {
      const g = found.home[product];
      const letter = String.fromCharCode(65 + g);
      let names = [`Shop ${letter}`, letter];
      if (g < 0) names = ["in several shops", "several"];
      else if (found.k === 1) names = ["one shop"];
      if (out.at(-1)?.[0][0] === names[0]) out.at(-1)[2] = at + 1;
      else out.push([names, at, at + 1]);
    });
    return out;
  }

  /* A name is measured before it is placed: a narrow block gets the shorter name, or none. */
  const label = (context, names, length) => names.find((text) => context.measureText(text).width <= length - 4) ?? "";

  /* Names above and left of the square, with a line between the shops. */
  function strips(context, width, cell) {
    context.font = `600 12px ${getComputedStyle(document.body).fontFamily}`;
    context.textAlign = "center";
    context.textBaseline = "middle";
    for (const [names, first, end] of blocks()) {
      const text = label(context, names, (end - first) * cell);
      const middle = STRIP + ((first + end) / 2) * cell;
      context.fillStyle = paint.ink;
      context.fillText(text, middle, STRIP / 2);
      context.save();
      context.translate(STRIP / 2, middle);
      context.rotate(-Math.PI / 2);
      context.fillText(text, 0, 0);
      context.restore();
      if (end < market.products) {
        context.fillRect(STRIP + end * cell - 0.5, 0, 1, width);
        context.fillRect(0, STRIP + end * cell - 0.5, width, 1);
      }
    }
  }

  /* A ring for planted rivals, a dot for planted friends, with a halo so that they show on every colour. */
  function marks(context, cell) {
    const circle = (x, y, radius, colour, filled) => {
      context.beginPath();
      context.arc(x, y, radius, 0, 2 * Math.PI);
      context[filled ? "fillStyle" : "strokeStyle"] = colour;
      context[filled ? "fill" : "stroke"]();
    };
    const radius = Math.max(4, 0.7 * cell);
    const small = Math.max(1.8, 0.24 * cell); // the colour of a friend must stay visible around its dot
    for (const [list, dot] of [[market.truth.rivals, false], [market.truth.friends, true]]) {
      for (const [i, j] of list.flatMap(([a, b]) => [[a, b], [b, a]])) {
        const [x, y] = [j, i].map((product) => STRIP + (places[product] + 0.5) * cell);
        context.lineWidth = 4;
        circle(x, y, dot ? small : radius, paint.surface, false);
        context.lineWidth = 2;
        circle(x, y, dot ? small : radius, paint.ink, dot);
      }
    }
  }

  function draw() {
    const { context, width, cell } = surface();
    cells(context, cell);
    if (found && moveStart < 0) strips(context, width, cell);
    if (shown) marks(context, cell);
    if (cursor) {
      context.lineWidth = 2;
      context.strokeStyle = paint.ink;
      context.strokeRect(STRIP + cursor[1] * cell, STRIP + cursor[0] * cell, cell, cell);
    }
  }

  /* ---------- time ---------- */

  const moving = () => moveStart >= 0 || fadeStart >= 0;

  function animate() {
    cancelAnimationFrame(frame);
    if (!moving() || document.hidden) return;
    if (still.matches) tick(0); // nothing moves: the end is drawn at once
    else frame = requestAnimationFrame(tick);
  }

  const eased = (part) => part * part * (3 - 2 * part); // slow at both ends

  function tick(time) {
    if (moveStart >= 0) {
      moveStart ||= time;
      const part = still.matches ? 1 : Math.min(1, (time - moveStart) / MOVE);
      places = to.map((place, i) => from[i] + eased(part) * (place - from[i]));
      if (part === 1) moveStart = -1;
    }
    if (fadeStart >= 0) {
      fadeStart ||= time;
      const part = still.matches ? 1 : Math.min(1, (time - fadeStart) / FADE);
      colours = fadeTo.map((value, at) => fadeFrom[at] + part * (value - fadeFrom[at]));
      if (part === 1) fadeStart = -1;
    }
    draw();
    animate();
  }

  /* ---------- words ---------- */

  function readOut() {
    if (!cursor) {
      $("cell").textContent = "";
      return;
    }
    const [i, j] = cursor.map((place) => order[place]);
    const name = (product) => market.names[product];
    if (i === j) {
      $("cell").textContent = `${name(i)}: in ${plural(counts[i * market.products + i], "basket")}.`;
      return;
    }
    const at = i * market.products + j;
    const chance = taken ? inShops : plain;
    const how = taken ? "expected by chance with the shops known" : "expected by chance";
    $("cell").textContent = `${name(i)} and ${name(j)}: ${count(counts[at])} together, ${amount(chance[at])} ${how}.`;
  }

  function describe() {
    const state = !found ? "in random order" : `sorted by the ${plural(found.k, "shop")} found`;
    const chance = taken ? "with the shops known" : "without shops";
    canvas.setAttribute("aria-label", `All pairs of ${market.products} products, ${state}, compared with chance ${chance}. ` +
      "Arrow keys read one pair.");
  }

  function cutLine(cut, number) {
    const own = `${cut.own} of ${cut.judged} products ${cut.own === 1 ? "is" : "are"} sold on one side only`;
    const then = cut.accepted ? `${WORDS[cut.shops]} shops.` : "This part stays whole.";
    return `Cut ${number}: ${own}. ${then}`;
  }

  function foundLine() {
    if (found.k === 1) return "No cut that was tried leaves both sides with enough products of their own: one shop.";
    return `${WORDS[found.k]} shops found. Blue blocks: products of two different shops almost never lie in one basket.`;
  }

  /* How many pairs looked like friends (or rivals), and how many still do with the shops known. */
  function verdict(pairs, kind) {
    const before = pairs.filter((pair) => pair.before === kind);
    const after = pairs.filter((pair) => pair.after === kind);
    const left = after.filter((pair) => pair.before === kind).length;
    return { before: before.length, left, more: after.length - left };
  }

  function sentence(pairs, kind) {
    const { before, left, more } = verdict(pairs, kind);
    const friends = kind === 1;
    const planted = (friends ? market.truth.friends : market.truth.rivals).length;
    const looked = `${plural(before, "pair")} looked like ${friends ? "friends" : "rivals"}.`;
    const extra = more ? ` ${plural(more, "more pair")} ${more === 1 ? "shows" : "show"} up.` : "";
    const rest = found.k === 1 ? "With one shop nothing changes."
      : `With the shops known ${count(left)} ${left === 1 ? "is" : "are"} left.${extra}`;
    return `${looked} ${rest} ${planted} pairs of ${friends ? "friends" : "rivals"} were planted.`;
  }

  const judged = () => N.judge(counts, plain, inShops);

  /* How many of the planted pairs are found, and how many baskets are in the right shop. */
  function scoreLine() {
    const pairs = judged();
    const has = (list, pair) => list.some(([i, j]) => i === pair.i && j === pair.j);
    const [rivals, friends] = [[market.truth.rivals, -1], [market.truth.friends, 1]].map(([list, kind]) =>
      [pairs.filter((pair) => pair.after === kind && has(list, pair)).length, list.length]);
    const right = N.rightShare(found.shop, found.k, market.truth.shop, market.truth.shops);
    return `With its shops the program finds ${rivals[0]} of the ${rivals[1]} planted pairs of rivals and ${friends[0]} of ` +
      `the ${friends[1]} planted pairs of friends. It put ${Math.floor(100 * right)}% of the baskets in the right shop.`;
  }

  /* ---------- the story ---------- */

  function makeBaskets() {
    clearTimeout(waiting);
    waiting = 0;
    market = N.makeMarket(settings);
    counts = N.together(market);
    plain = N.expected(N.fit(market));
    const next = N.random(settings.seed + 1000);
    order = [...Array(market.products).keys()];
    for (let a = order.length - 1; a > 0; a--) {
      const b = Math.floor(next() * (a + 1));
      [order[a], order[b]] = [order[b], order[a]];
    }
    places = Float64Array.from({ length: market.products }, (_, product) => order.indexOf(product));
    colours = shadesFor(plain);
    enable("find", true);
    describe();
    draw();
    readOut();
  }

  /* Forget everything that was found. */
  function clear() {
    clearTimeout(ticking);
    finder = found = inShops = null;
    taken = shown = false;
    moveStart = fadeStart = -1;
    cursor = null;
    for (const id of ["cuts", "friends", "rivals", "score"]) $(id).replaceChildren();
    for (const id of ["find", "take", "truth"]) enable(id, false);
    $("marks").hidden = true;
    $("message").textContent = "The rows and columns are in random order, so the square looks like noise.";
    animate();
  }

  /* Something changed: start over once, with the newest values. A hidden tab waits until it is seen again. */
  function change() {
    clear();
    showControls();
    saveAddress();
    clearTimeout(waiting);
    waiting = setTimeout(() => !document.hidden && makeBaskets(), 0);
  }

  /* Buttons act on the baskets of the newest settings. */
  const flush = () => waiting && makeBaskets();

  function find() {
    flush();
    if (!enabled("find")) return;
    enable("find", false);
    finder = N.createFinder(market);
    $("message").textContent = "Looking for shops.";
    schedule();
  }

  function schedule() {
    clearTimeout(ticking);
    if (finder && !finder.done && !document.hidden) ticking = setTimeout(step, 0); // the page draws in between
  }

  function step() {
    const before = finder.cuts.length;
    finder.step();
    for (let at = before; at < finder.cuts.length; at++) {
      const line = document.createElement("li");
      line.textContent = cutLine(finder.cuts[at], at + 1);
      $("cuts").append(line);
      $("message").textContent = line.textContent; // the list stands below the square
    }
    if (!finder.done) return schedule();
    found = finder.result;
    order = N.orderProducts(market, found.home);
    from = places;
    to = Float64Array.from(places, (_, product) => order.indexOf(product));
    cursor = null;
    moveStart = 0;
    $("message").textContent = foundLine();
    enable("take", true);
    enable("truth", true);
    describe();
    readOut();
    animate();
  }

  const chanceInShops = () => (inShops ??= N.expectedWithShops(market, found.shares, found.k));

  function take() {
    if (!enabled("take")) return;
    enable("take", false);
    chanceInShops();
    taken = true;
    fadeFrom = colours;
    fadeTo = shadesFor(inShops);
    fadeStart = 0;
    const pairs = judged();
    $("message").textContent = "";
    $("friends").textContent = sentence(pairs, 1);
    $("rivals").textContent = sentence(pairs, -1);
    describe();
    readOut();
    animate();
  }

  function showTruth() {
    if (!enabled("truth")) return;
    enable("truth", false);
    chanceInShops();
    shown = true;
    $("marks").hidden = false;
    $("score").textContent = scoreLine();
    draw();
  }

  /* ---------- the controls ---------- */

  function showControls() {
    $("shops").value = settings.shops;
    $("baskets").value = N.SIZES.indexOf(settings.baskets);
    $("baskets").setAttribute("aria-valuetext", count(settings.baskets));
    $("baskets-value").textContent = count(settings.baskets);
    $("tastes").value = settings.tastes;
  }

  function saveAddress() {
    const { seed, shops, baskets, tastes } = settings;
    history.replaceState(null, "", `#seed=${seed}&shops=${shops}&baskets=${baskets}&tastes=${tastes}`);
  }

  function readAddress() {
    const given = new URLSearchParams(location.hash.slice(1));
    const whole = (key, fits) => {
      const value = Number(given.get(key) || NaN); // Number("") would be 0
      return Number.isInteger(value) && fits(value) ? value : START[key];
    };
    return {
      seed: whole("seed", (v) => v >= 1 && v <= 1e6),
      shops: whole("shops", (v) => Object.hasOwn(N.SHARES, v)),
      baskets: whole("baskets", (v) => N.SIZES.includes(v)),
      tastes: Object.hasOwn(N.TASTES, given.get("tastes")) ? given.get("tastes") : START.tastes,
    };
  }

  function set(key, value) {
    settings = { ...settings, [key]: value };
    change();
  }

  function point(row, column) {
    const last = market.products - 1;
    cursor = [Math.max(0, Math.min(last, row)), Math.max(0, Math.min(last, column))];
    readOut();
    draw();
  }

  function pointAt(event) {
    flush();
    const box = canvas.getBoundingClientRect();
    const cell = (box.width - STRIP) / market.products;
    const [column, row] = [event.clientX - box.left, event.clientY - box.top].map((x) => Math.floor((x - STRIP) / cell));
    if (row >= 0 && column >= 0 && moveStart < 0) point(row, column);
  }

  function key(event) {
    const by = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[event.key];
    if (!by) return;
    event.preventDefault();
    flush();
    const [row, column] = cursor ?? [0, 0];
    point(row + by[0], column + by[1]);
  }

  function redraw() {
    readColours();
    draw();
  }

  function listen() {
    $("shops").addEventListener("change", () => set("shops", Number($("shops").value)));
    $("tastes").addEventListener("change", () => set("tastes", $("tastes").value));
    $("baskets").addEventListener("input", () => set("baskets", N.SIZES[$("baskets").value]));
    $("new").addEventListener("click", () => set("seed", settings.seed + 1));
    $("find").addEventListener("click", find);
    $("take").addEventListener("click", take);
    $("truth").addEventListener("click", showTruth);
    $("again").addEventListener("click", () => {
      settings = { ...START };
      change();
    });
    canvas.addEventListener("pointermove", pointAt);
    canvas.addEventListener("pointerdown", pointAt);
    canvas.addEventListener("keydown", key);
    // schedule() and animate() stop what runs in a hidden tab and start it again when it is seen.
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden && waiting) makeBaskets();
      schedule();
      animate();
    });
    addEventListener("hashchange", () => {
      settings = readAddress();
      change();
    });
    addEventListener("resize", redraw);
    matchMedia("(prefers-color-scheme: dark)").addEventListener("change", redraw);
  }

  settings = readAddress();
  readColours();
  listen();
  clear();
  showControls();
  makeBaskets();
})();
