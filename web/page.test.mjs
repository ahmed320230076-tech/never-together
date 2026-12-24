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
/* The red, green and blue of the pair in this row and column of the square. */
const colourAt = (row, column) => run(`{ const c = document.getElementById("square");
  const cell = (c.clientWidth - 20) / 60;
  const at = (place) => Math.round((20 + (place + 0.5) * cell) * devicePixelRatio);
  const copy = Object.assign(document.createElement("canvas"), { width: c.width, height: c.height });
  const context = copy.getContext("2d", { willReadFrequently: true }); // else the browser warns
  context.drawImage(c, 0, 0);
  [...context.getImageData(at(${column}), at(${row}), 1, 1).data].slice(0, 3) }`);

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

  test("Find the shops tells every cut and sorts the square into blocks", async () => {
    await go();
    const noise = await picture();
    await click("#find");
    await found();
    assert.notEqual(await picture(), noise);
    const lines = await cutLines();
    assert.equal(lines.length, main.cuts.length);
    assert.equal(lines[0], `Cut 1: ${main.cuts[0].own} of 60 products are sold on one side only. Two shops.`);
    assert.match(lines.at(-1), /^Cut 5: \d of \d+ products are sold on one side only\. This part stays whole\.$/);
    assert.equal(await text("message"),
      "Three shops found. Blue blocks: products of two different shops almost never lie in one basket.");
    const [a, b] = apart();
    const [red, , blue] = await colourAt(a, b);
    assert.ok(blue > red + 60, `not blue: ${red}, ${blue}`);
    const [inside, , less] = await colourAt(a, a + 1);
    assert.ok(inside > less + 20, `not orange: ${inside}, ${less}`);
  });

  test("with the shops known the blue blocks fade, and the pairs are counted", async () => {
    await go();
    await click("#find");
    await found();
    await click("#take");
    const [a, b] = apart();
    assert.deepEqual(await colourAt(a, b), [255, 255, 255]);
    const count = (when, kind) => main.pairs.filter((pair) => pair[when] === kind).length;
    assert.equal(await text("friends"), `${count("before", 1)} pairs looked like friends. ` +
      `With the shops known ${count("after", 1)} are left. 5 pairs of friends were planted.`);
    assert.equal(await text("rivals"), `${count("before", -1)} pairs looked like rivals. ` +
      `With the shops known ${count("after", -1)} are left. 5 pairs of rivals were planted.`);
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
    await click("#again");
    await until(`document.getElementById("square").toDataURL() === ${JSON.stringify(noise)}`, "the noise again");
    assert.deepEqual([await text("friends"), await text("score"), await cutLines()], ["", "", []]);
    assert.equal(await run(`document.getElementById("marks").hidden`), true);
  });

  test("a pair is read out, by the mouse and by the arrow keys", async () => {
    await go();
    await click("#find");
    await found();
    const [a, b] = apart();
    const say = (row, column, chance = main.plain, how = "expected by chance") => {
      const [i, j] = [main.order[row], main.order[column]];
      const E = chance[i * 60 + j];
      const shown = E < 9.95 ? E.toFixed(1) : Math.round(E).toLocaleString("en-US");
      return `${main.market.names[i]} and ${main.market.names[j]}: ${main.counts[i * 60 + j]} together, ${shown} ${how}.`;
    };
    await run(`document.getElementById("square").scrollIntoView()`);
    const { x, y, cell } = await run(`{ const box = document.getElementById("square").getBoundingClientRect();
      ({ x: box.x, y: box.y, cell: (box.width - 20) / 60 }) }`);
    const at = (place) => 20 + (place + 0.5) * cell;
    await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: x + at(b), y: y + at(a) });
    assert.equal(await text("cell"), say(a, b));
    await run(`document.getElementById("square").focus()`);
    await press("ArrowRight", 39);
    assert.equal(await text("cell"), say(a, b + 1));
    await press("ArrowDown", 40);
    assert.equal(await text("cell"), say(a + 1, b + 1));
    await click("#take");
    assert.equal(await text("cell"), say(a + 1, b + 1, main.inShops, "expected by chance with the shops known"));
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
    assert.match((await cutLines())[0], new RegExp(`^Cut 1: ${last.cuts[0].own} of ${last.cuts[0].judged} `));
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
