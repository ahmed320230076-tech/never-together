// The real page in a headless browser (browser.mjs).
// Run with: node --test web/page.test.mjs (BROWSER_PATH picks the browser).
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { after, before, beforeEach, describe, test } from "node:test";
import { browser, click, close, errors, go, open, press, requests, run, send, sleep, until, view } from "./browser.mjs";

const N = createRequire(import.meta.url)("./baskets.js");
const missing = "no Chrome, Chromium or Edge found; set BROWSER_PATH";
if (!browser && process.env.CI) test("a browser is installed", () => assert.fail(missing));

/* ---------- what baskets.js says it should be ---------- */

function story({ seed = 1, shops = 3, baskets = 4000, tastes = "normal" } = {}) {
  const market = N.makeMarket({ seed, shops, baskets, tastes });
  const finder = N.createFinder(market);
  while (!finder.done) finder.step();
  const found = finder.result;
  const counts = N.together(market);
  const plain = N.expected(N.fit(market));
  const inShops = N.expectedWithShops(market, found.shares, found.k);
  const pairs = N.judge(counts, plain, inShops);
  return { market, found, counts, plain, inShops, pairs, cuts: finder.cuts, order: N.orderProducts(market, found.home) };
}

/* ---------- what a visitor sees ---------- */

const text = (id) => run(`document.getElementById("${id}").textContent`);
const picture = () => run(`document.getElementById("square").toDataURL()`);
const off = (id) => run(`document.getElementById("${id}").getAttribute("aria-disabled") === "true"`);
const cutLines = () => run(`[...document.querySelectorAll("#cuts li")].map((line) => line.textContent)`);
const found = () => until(`document.getElementById("take").getAttribute("aria-disabled") === "false"`, "the shops");
const calm = () => view(900, { motion: "reduce" });
const hide = (hidden) => `Object.defineProperty(document, "hidden", { value: ${hidden}, configurable: true });
  document.dispatchEvent(new Event("visibilitychange"))`;
const choose = (id, value, event = "change") => `{ const c = document.getElementById("${id}");
  c.value = "${value}"; c.dispatchEvent(new Event("${event}")); }`;
const start = "The rows and columns are in random order, so the square looks like noise.";
const startHash = "#seed=1&shops=3&baskets=4000&tastes=normal";

/* ---------- what is drawn: pixels at places worked out from the page's own numbers ---------- */

/* The width of one cell, after the strip of 20 pixels with the names of the shops. */
const cellSize = () => run(`(document.getElementById("square").clientWidth - 20) / 60`);
/* [red, green, blue, opacity] at these points, given in CSS pixels from the corner of the square. */
const pixels = (points) => run(`{ const c = document.getElementById("square");
  const copy = Object.assign(document.createElement("canvas"), { width: c.width, height: c.height });
  const context = copy.getContext("2d", { willReadFrequently: true }); // else the browser warns
  context.drawImage(c, 0, 0);
  ${JSON.stringify(points)}.map((point) => point.map((x) => Math.floor(x * devicePixelRatio)))
    .map(([x, y]) => [...context.getImageData(x, y, 1, 1).data]) }`);
const middleOf = (cell, place) => 20 + (place + 0.5) * cell;
/* The red, green and blue of the pair in this row and column of the square. */
async function colourAt(row, column) {
  const cell = await cellSize();
  return (await pixels([[middleOf(cell, column), middleOf(cell, row)]]))[0].slice(0, 3);
}
const ink = ([red, green, blue, opacity]) => opacity === 255 && red < 60 && green < 60 && blue < 60; // in the light colours
const diagonal = async () => {
  const cell = await cellSize();
  return pixels(Array.from({ length: 60 }, (_, place) => [middleOf(cell, place), middleOf(cell, place)]));
};
const grey = new Array(60).fill([181, 181, 181, 255]);

/* Where on the screen the pair in this row and column is. */
const onScreen = (row, column) => run(`{ const c = document.getElementById("square"); c.scrollIntoView();
  const box = c.getBoundingClientRect(), cell = (box.width - 20) / 60;
  ({ x: box.x + 20 + (${column} + 0.5) * cell, y: box.y + 20 + (${row} + 0.5) * cell }) }`);
const hover = async (row, column) => send("Input.dispatchMouseEvent", { type: "mouseMoved", ...(await onScreen(row, column)) });

describe("the page in a browser", { skip: browser ? false : missing, timeout: 120000 }, () => {
  before(open);
  beforeEach(calm);
  after(close);

  const main = story();
  /* Two products that are each sold by one shop only, and not by the same one: their places after the shops are found. */
  const apart = () => [0, 1].map((g) => main.order.findIndex((i) => main.found.home[i] === g));

  test("first view: noise, only its own files, no errors", async () => {
    await view(900);
    await go();
    assert.equal(await text("message"), start);
    assert.deepEqual([await off("find"), await off("take"), await off("truth")], [false, true, true]);
    assert.equal(await text("baskets-value"), "4,000");
    const folder = new URL("./", import.meta.url).href;
    assert.ok(requests.length >= 3, "no requests were seen");
    assert.deepEqual(requests.filter((url) => !url.startsWith(folder) && !url.startsWith("data:") && url !== "about:blank"), []);
    assert.deepEqual(errors, []);
  });

  test("the last words speak of the made-up baskets of this page, and then of the real orders", async () => {
    await go();
    const words = await run(`[...document.querySelectorAll("section > p")].at(-1).textContent.replace(/\\s+/g, " ")`);
    assert.equal(words, "In the made-up baskets of this page, the shops explain most pairs that looked like friends. " +
      "In the real orders of the README it is different: there the shops explain most of what never meets, but few of the friends.");
  });

  const sayPair = (row, column, chance = main.plain, how = "expected by chance") => {
    const [i, j] = [main.order[row], main.order[column]];
    const E = chance[i * 60 + j];
    const shown = E < 9.95 ? E.toFixed(1) : Math.round(E).toLocaleString("en-US");
    return `${main.market.names[i]} and ${main.market.names[j]}: ${main.counts[i * 60 + j]} together, ${shown} ${how}.`;
  };
  const sorted = async (hash) => {
    await go(hash);
    await click("#find");
    await found();
  };

  test("Find the shops tells every cut and sorts the square into blocks", async () => {
    await go();
    const noise = await picture();
    await click("#find");
    await found();
    assert.notEqual(await picture(), noise);
    const lines = await cutLines();
    assert.equal(lines.length, main.cuts.length);
    const [larger, smaller] = main.cuts[0].own;
    assert.equal(lines[0], `Cut 1: ${larger} products are sold on one side only, and ${smaller} on the other side only, ` +
      "of 60 judged. Two shops.");
    assert.match(lines.at(-1), /^Cut 5: \d+ products? (is|are) sold on one side only, and \d+ on the other side only, of \d+ judged\./);
    assert.match(lines.at(-1), / judged\. Too few, so this part stays whole\.$/);
    assert.equal(await text("message"),
      "Three shops found. Blue blocks: products of two different shops almost never lie in one basket.");
    const [a, b] = apart();
    const [red, , blue] = await colourAt(a, b);
    assert.ok(blue > red + 60, `not blue: ${red}, ${blue}`);
    const [inside, , less] = await colourAt(a, a + 1);
    assert.ok(inside > less + 20, `not orange: ${inside}, ${less}`);
  });

  test("with the shops known the blue blocks fade, and the pairs are counted", async () => {
    await sorted();
    const label = () => run(`document.getElementById("square").getAttribute("aria-label")`);
    assert.match(await label(), /sorted by the 3 shops found, compared with chance without shops\./);
    await click("#take");
    assert.match(await label(), /compared with chance with the shops known\./);
    const [a, b] = apart();
    assert.deepEqual(await colourAt(a, b), [255, 255, 255]);
    const count = (when, kind) => main.pairs.filter((pair) => pair[when] === kind).length;
    assert.equal(await text("friends"), `${count("before", 1)} pairs looked like friends. ` +
      `With the shops known, ${count("after", 1)} still do. 5 pairs of friends were planted.`);
    assert.equal(await text("rivals"), `${count("before", -1)} pairs looked like rivals. ` +
      `With the shops known, ${count("after", -1)} still do. 5 pairs of rivals were planted.`);
    assert.ok(count("before", 1) > 100 && count("after", 1) === 5);
    assert.equal(await off("take"), true);
    assert.equal(await text("message"), "");
  });

  test("Show the truth marks the planted pairs and counts the baskets, Start again goes back", async () => {
    await go();
    const noise = await picture();
    await click("#find");
    await found();
    await click("#take");
    const before = await picture();
    await click("#truth");
    assert.notEqual(await picture(), before, "no marks");
    assert.equal(await run(`document.getElementById("marks").hidden`), false);
    const right = N.rightShare(main.found.shop, main.found.k, main.market.truth.shop, 3);
    assert.equal(await text("score"), "With its shops the program finds 5 of the 5 planted pairs of rivals and 5 of the 5 " +
      `planted pairs of friends. It put ${Math.floor(100 * right)}% of the baskets in the right shop.`);
    assert.equal(await off("truth"), true, "Show the truth can be pressed again");
    await click("#again");
    await until(`document.getElementById("square").toDataURL() === ${JSON.stringify(noise)}`, "the noise again");
    assert.deepEqual([await text("friends"), await text("rivals"), await text("score"), await cutLines()], ["", "", "", []]);
    assert.equal(await text("message"), start);
    assert.equal(await run(`document.getElementById("marks").hidden`), true);
  });

  test("a ring marks every planted pair of rivals, a dot every planted pair of friends", async () => {
    await sorted();
    await click("#truth");
    const cell = await cellSize();
    const radius = Math.max(4, 0.7 * cell);
    const all = Array.from({ length: 3600 }, (_, at) => [Math.floor(at / 60), at % 60]); // [row, column]
    // For every cell its middle, and left, right, above and below where a ring passes.
    const colours = await pixels(all.flatMap(([row, column]) => [[0, 0], [-1, 0], [1, 0], [0, -1], [0, 1]]
      .map(([x, y]) => [middleOf(cell, column) + x * radius, middleOf(cell, row) + y * radius])));
    const cellsWith = (test) => all.filter((_, at) => test(colours.slice(5 * at, 5 * at + 5).map(ink))).map(String).sort();
    const planted = (pairs) => pairs.flatMap(([a, b]) => {
      const [row, column] = [a, b].map((product) => main.order.indexOf(product));
      return [String([row, column]), String([column, row])];
    }).sort();
    assert.deepEqual(cellsWith(([middle]) => middle), planted(main.market.truth.friends), "dots");
    assert.deepEqual(cellsWith(([, ...around]) => around.every(Boolean)), planted(main.market.truth.rivals), "rings");
  });

  test("the shops are named from A, above and left of their blocks, with a line between them", async () => {
    await go();
    await run(`window.names = []; const write = CanvasRenderingContext2D.prototype.fillText;
      CanvasRenderingContext2D.prototype.fillText = function (name, x, y) {
        const at = this.getTransform().transformPoint({ x, y });
        if (name) names.push(JSON.stringify([name, Math.round(at.x), Math.round(at.y)]));
        return write.call(this, name, x, y);
      }`);
    await click("#find");
    await found();
    const cell = await cellSize();
    const homes = main.order.map((product) => main.found.home[product]);
    const firsts = homes.map((g, at) => (g === homes[at - 1] ? null : at)).filter((at) => at !== null);
    const blocks = firsts.map((first, n) => ({ g: homes[first], first, end: firsts[n + 1] ?? 60 }));
    assert.deepEqual(blocks.map((block) => block.g), [0, 1, 2, -1]);
    const written = (await run(`[...new Set(names)]`)).map((entry) => JSON.parse(entry));
    for (const [side, along, across] of [["above", 1, 2], ["left", 2, 1]]) {
      const row = written.filter((entry) => entry[across] === 10).sort((a, b) => a[along] - b[along]);
      assert.equal(row.length, blocks.length, `${side}: ${row}`);
      row.forEach((entry, n) => {
        const { g, first, end } = blocks[n];
        assert.match(entry[0], g < 0 ? /several/ : new RegExp(`^(Shop )?${"ABC"[g]}$`), side);
        assert.ok(Math.abs(entry[along] - (20 + ((first + end) / 2) * cell)) <= 1, `${side}: ${entry}`);
      });
    }
    // In the strip, where nothing else is drawn: opaque on a line, empty in the middle of a block away from its name.
    const opacity = async (place) => (await pixels([[20 + place * cell, 1], [1, 20 + place * cell]])).map((pixel) => pixel[3]);
    for (const { first, end } of blocks) {
      for (const at of await opacity((first + end) / 2)) assert.equal(at, 0, `inside the block from ${first}`);
      if (end < 60) for (const at of await opacity(end)) assert.ok(at > 60, `no line after place ${end}: ${at}`);
    }
  });

  test("the framed cell is the one that is read out, and the diagonal is grey", async () => {
    await sorted();
    assert.deepEqual(await diagonal(), grey);
    const [a, b] = apart();
    const [row, column] = [a + 2, b + 3];
    await hover(row, column);
    assert.equal(await text("cell"), sayPair(row, column));
    const cell = await cellSize();
    const top = (r, c) => [middleOf(cell, c), 20 + r * cell]; // the middle of the upper edge of a cell
    const [framed, mirrored] = (await pixels([top(row, column), top(column, row)])).map(ink);
    assert.deepEqual([framed, mirrored], [true, false]);
  });

  test("a new window width draws the square again", async () => {
    await view(900, { motion: "reduce" });
    await sorted();
    await view(500, { motion: "reduce" });
    await until(`{ const c = document.getElementById("square"); c.clientWidth < 500 && c.width === c.clientWidth }`, "a new drawing");
    assert.deepEqual(await diagonal(), grey);
  });

  test("a tap on the square reads a pair", async () => {
    await view(375, { height: 700, motion: "reduce" });
    await sorted();
    const [a, b] = apart();
    await send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [await onScreen(a, b)] });
    await send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    await until(`document.getElementById("cell").textContent !== ""`, "a pair after a tap");
    assert.equal(await text("cell"), sayPair(a, b));
  });

  test("the legend goes from less, in blue, to more, in orange", async () => {
    await go();
    const words = await run(`[...document.querySelectorAll(".words-of-bar span")]
      .sort((a, b) => a.getBoundingClientRect().x - b.getBoundingClientRect().x).map((span) => span.textContent)`);
    assert.deepEqual(words, ["8 times less", "as chance says", "8 times more"]);
    assert.equal(await run(`getComputedStyle(document.querySelector(".bar")).backgroundImage`),
      "linear-gradient(90deg, rgb(23, 87, 172), rgb(255, 255, 255), rgb(194, 65, 12))");
  });

  test("a pair is read out, by the mouse and by the arrow keys", async () => {
    await sorted();
    const [a, b] = apart();
    await hover(a, b);
    assert.equal(await text("cell"), sayPair(a, b));
    await run(`document.getElementById("square").focus()`);
    await press("ArrowRight", 39);
    assert.equal(await text("cell"), sayPair(a, b + 1));
    await press("ArrowDown", 40);
    assert.equal(await text("cell"), sayPair(a + 1, b + 1));
    await click("#take");
    assert.equal(await text("cell"), sayPair(a + 1, b + 1, main.inShops, "expected by chance with the shops known"));
    await run(`document.getElementById("square").focus()`);
    for (let n = 0; n < 62; n++) await press("ArrowUp", 38);
    for (let n = 0; n < 62; n++) await press("ArrowLeft", 37);
    const first = main.order[0];
    assert.equal(await text("cell"), `${main.market.names[first]}: in ${main.counts[first * 61].toLocaleString("en-US")} baskets.`);
    assert.match(await run(`document.getElementById("square").getAttribute("aria-label")`), /sorted by the 3 shops found/);
  });

  test("the rows move, and come to rest", async () => {
    await view(900);
    await go();
    await click("#find");
    await found();
    await sleep(100);
    const early = await picture();
    await sleep(300);
    assert.notEqual(await picture(), early, "nothing moves");
    await sleep(1500);
    const arrived = await picture();
    await sleep(200);
    assert.equal(await picture(), arrived);
    await click("#take");
    await sleep(100);
    const fading = await picture();
    await sleep(1200);
    assert.notEqual(await picture(), fading, "the colours did not fade step by step");
  });

  test("with reduced motion the square is sorted at once", async () => {
    await go();
    await click("#find");
    await found();
    await sleep(100);
    const first = await picture();
    await sleep(400);
    assert.equal(await picture(), first);
  });

  test("the keyboard alone works, and focus can be seen", async () => {
    await go();
    const enter = async (id) => {
      await run(`document.getElementById("${id}").focus()`);
      await press("Enter", 13);
    };
    await enter("new");
    await until(`location.hash.startsWith("#seed=2&")`);
    await enter("again");
    await until(`location.hash.startsWith("#seed=1&")`);
    await enter("find");
    await found();
    await enter("take");
    await enter("truth");
    assert.match(await text("score"), /the right shop/);
    await run(`document.getElementById("shops").focus()`);
    await press("ArrowDown", 40);
    await until(`location.hash.includes("shops=4&")`);
    await run(`document.getElementById("baskets").focus()`);
    await press("ArrowRight", 39);
    await until(`location.hash.includes("baskets=8000&")`);
    await run(`document.getElementById("tastes").focus()`);
    await press("ArrowDown", 40);
    await until(`location.hash.endsWith("tastes=strong")`);
    await press("Tab", 9);
    assert.notEqual(await run(`getComputedStyle(document.activeElement).outlineStyle`), "none");
  });

  test("Tab reaches every control, and each shows that it has the focus", async () => {
    await go();
    const reached = [];
    for (let n = 0; n < 10; n++) {
      await press("Tab", 9);
      const [name, style, width] = await run(`{ const e = document.activeElement, s = getComputedStyle(e);
        [e.id || e.tagName, s.outlineStyle, parseFloat(s.outlineWidth)] }`);
      assert.ok(style === "solid" && width >= 2, `no visible focus on ${name}: ${style}, ${width}`);
      reached.push(name);
    }
    assert.deepEqual(reached, ["shops", "baskets", "tastes", "new", "find", "take", "truth", "again", "square", "SUMMARY"]);
  });

  test("every control has a name, and a click on the word Baskets reaches the slider", async () => {
    await go();
    const { nodes } = await send("Accessibility.getFullAXTree");
    const roles = ["combobox", "slider", "button", "DisclosureTriangle", "application"];
    const controls = nodes.filter((node) => !node.ignored && roles.includes(node.role.value))
      .map((node) => `${node.role.value.replace("DisclosureTriangle", "button")}: ${node.name?.value ?? ""}`);
    assert.deepEqual(controls.sort(), [
      "application: All pairs of 60 products, in random order, compared with chance without shops. Arrow keys read one pair.",
      "button: Find the shops", "button: New baskets", "button: Read more: chance, and the rule for a cut", "button: Show the truth",
      "button: Start again", "button: Take the shops into account", "combobox: Shops", "combobox: Tastes", "slider: Baskets",
    ]);
    // A screen reader hears a new line of the story alone.
    assert.equal(await run(`document.getElementById("story").getAttribute("aria-atomic")`), "false");
    await click(`label[for="baskets"]`);
    assert.equal(await run("document.activeElement.id"), "baskets");
    assert.equal(await run("location.hash"), "", "the click moved the slider");
  });

  test("new baskets wait until the slider rests, a button in between acts on its newest value", async () => {
    await go();
    // Count the markets that are made, and drag the slider over five values, 30 milliseconds apart.
    await run(`window.made = []; const make = Never.makeMarket;
      Never.makeMarket = (settings) => (made.push([settings.baskets, performance.now()]), make(settings));
      window.move = (value) => { const slider = document.getElementById("baskets");
        slider.value = value; slider.dispatchEvent(new Event("input")); window.moved = performance.now(); };
      window.drag = ([value, ...rest]) => { move(value); if (rest.length) setTimeout(drag, 30, rest); };
      drag([1, 0, 1, 2, 3])`);
    await until(`made.at(-1)?.[0] === 8000`, "the baskets of the last value");
    const [made, moved] = await run(`[made, moved]`);
    assert.deepEqual(made.map(([baskets]) => baskets), [8000], "baskets were made while the slider moved");
    assert.ok(made[0][1] - moved >= 140, `only ${made[0][1] - moved} ms after the last movement`);
    await run(`made.length = 0; move(0); document.getElementById("find").click()`);
    assert.deepEqual(await run(`made.map(([baskets]) => baskets)`), [1000]);
    await found();
    assert.equal((await cutLines()).length, story({ baskets: 1000 }).cuts.length);
    assert.equal(await run(`made.length`), 1);
  });

  test("after seed 1,000,000 comes 1, and a broken address is replaced when the page opens", async () => {
    await go("#seed=1000000");
    assert.equal(await run("location.hash"), "#seed=1000000&shops=3&baskets=4000&tastes=normal");
    await click("#new");
    assert.equal(await run("location.hash"), startHash);
    for (const address of ["#seed=1000001&shops=9", "#seed=-1&shops=9&baskets=3000&tastes=x"]) {
      await go(address);
      assert.equal(await run("location.hash"), startHash, address);
    }
  });

  test("one shop: the page says so, and nothing changes with it", async () => {
    await go("#shops=1");
    await click("#find");
    await found();
    assert.equal(await text("message"),
      "No cut that was tried leaves both sides with enough products of their own: one shop.");
    await click("#take");
    assert.match(await text("friends"), /^\d+ pairs looked like friends\. With one shop nothing changes\. 5 pairs/);
  });

  test("a control moved quickly leaves the page at its last value", async () => {
    await go();
    await run([0, 3, 1, 2, 0].map((v) => choose("baskets", v, "input")).join("") + choose("shops", 2));
    await sleep(300);
    assert.equal(await run("location.hash"), "#seed=1&shops=2&baskets=1000&tastes=normal");
    assert.equal(await text("baskets-value"), "1,000");
    await click("#find");
    await found();
    const last = story({ shops: 2, baskets: 1000 });
    assert.equal((await cutLines()).length, last.cuts.length);
    const [larger, smaller] = last.cuts[0].own;
    assert.match((await cutLines())[0],
      new RegExp(`^Cut 1: ${larger} .* and ${smaller} on the other side only, of ${last.cuts[0].judged} judged\\.`));
  });

  test("buttons pressed during the search do not start it twice, a change ends it", async () => {
    await go("#baskets=8000");
    await run(`{ const find = document.getElementById("find"); find.click(); find.click();
      document.getElementById("take").click(); document.getElementById("truth").click(); }`);
    await found();
    assert.equal((await cutLines()).length, story({ baskets: 8000 }).cuts.length);
    assert.equal(await text("friends"), "");
    await click("#again");
    await run(`document.getElementById("find").click(); ${choose("shops", 2)}`);
    await sleep(900);
    assert.deepEqual(await cutLines(), [], "the old search went on");
    assert.equal(await text("message"), start);
    assert.deepEqual([await off("find"), await off("take")], [false, true]);
  });

  test("a hidden tab does no work", async () => {
    await view(900);
    await go();
    await run(`document.getElementById("find").click(); ${hide(true)}`);
    await sleep(700);
    assert.deepEqual(await cutLines(), [], "it searched in a hidden tab");
    await run(hide(false));
    await found();
    await sleep(100);
    await run(hide(true));
    const still = await picture();
    await sleep(400);
    assert.equal(await picture(), still, "it moved in a hidden tab");
    const hash = await run("location.hash");
    await run(choose("shops", 2));
    await sleep(300);
    assert.equal(await picture(), still, "it made baskets in a hidden tab");
    assert.notEqual(await run("location.hash"), hash);
    await run(hide(false));
    await until(`document.getElementById("square").toDataURL() !== ${JSON.stringify(still)}`);
  });

  test("the address holds the state; wrong values give the start", async () => {
    await go("#seed=7&shops=2&baskets=2000&tastes=none");
    const values = () => run(`["shops", "baskets", "tastes"].map((id) => document.getElementById(id).value)`);
    assert.deepEqual(await values(), ["2", "1", "none"]);
    await click("#new");
    await until(`location.hash === "#seed=8&shops=2&baskets=2000&tastes=none"`);
    for (const address of ["#seed=-1&shops=9&baskets=3000&tastes=x", "#seed=1.5&shops=&baskets=%20&tastes=__proto__"]) {
      await go(address);
      assert.deepEqual(await values(), ["3", "2", "normal"], address);
    }
    await run(`location.hash = "#shops=4"`);
    await until(`document.getElementById("shops").value === "4"`);
  });

  for (const font of ["", "Verdana"]) {
    test(`375 pixels wide ${font}: nothing scrolls sideways, buttons are 44 pixels, names stay in their blocks`, async () => {
      await view(375, { height: 700, motion: "reduce" });
      await go("#shops=4");
      if (font) await run(`document.body.style.fontFamily = "${font}"`);
      await run(`window.names = []; const write = CanvasRenderingContext2D.prototype.fillText;
        CanvasRenderingContext2D.prototype.fillText = function (name, x, y) {
          if (name) names.push({ name, left: this.getTransform().b ? y : x, width: this.measureText(name).width });
          return write.call(this, name, x, y);
        }`);
      await click("#find");
      await found();
      await click("#take");
      await click("#truth");
      await run(`document.querySelectorAll("details").forEach((d) => (d.open = true))`);
      assert.equal(await run("innerWidth"), 375);
      assert.ok((await run("document.documentElement.scrollWidth")) <= 375);
      const low = await run(`[...document.querySelectorAll("button, select, input, summary")]
        .filter((e) => e.getBoundingClientRect().height < 44).map((e) => e.id || e.textContent)`);
      assert.deepEqual(low, []);
      const [names, width] = await run(`[names, document.getElementById("square").clientWidth]`);
      assert.ok(names.length > 4, "no names were written");
      const across = names.filter((n) => n.left > 10).sort((a, b) => a.left - b.left);
      across.forEach((n, at) => {
        const next = across[at + 1];
        assert.ok(n.left + n.width / 2 <= (next && next.left > n.left ? next.left - next.width / 2 : width), n.name);
      });
      assert.ok(width > 250 && width <= 375);
    });
  }

  test("a finger on the square still scrolls the page", async () => {
    await go();
    assert.equal(await run(`getComputedStyle(document.getElementById("square")).touchAction`), "pan-y");
  });

  test("dark mode has its own colours, also in the square", async () => {
    await view(900, { motion: "reduce", scheme: "dark" });
    await go();
    await click("#find");
    await found();
    assert.equal(await run(`getComputedStyle(document.body).backgroundColor`), "rgb(11, 11, 11)");
    const [a, b] = apart();
    assert.deepEqual(await colourAt(a, b), [111, 168, 245]);
    await view(900, { motion: "reduce" });
    await until(`getComputedStyle(document.body).backgroundColor === "rgb(249, 249, 249)"`);
    await sleep(100);
    assert.deepEqual(await colourAt(a, b), [23, 87, 172]);
  });

  test("nothing went wrong on the way", async () => {
    await go();
    await send("Page.navigate", { url: "about:blank" });
    assert.deepEqual(errors, []);
  });
});
