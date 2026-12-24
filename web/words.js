/* What the page says, in words. No page access: in the browser it is the global `Words`, in Node a module. */
(function (root) {
  "use strict";

  const WORDS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"];

  const count = (number) => number.toLocaleString("en-US");
  const plural = (number, word) => `${count(number)} ${word}${number === 1 ? "" : "s"}`;
  /* A small expected number keeps one digit after the point: 0.4 is not 0. */
  const amount = (E) => (E < 9.95 ? E.toFixed(1) : count(Math.round(E)));

  /* The names of shop g of k, the long one first; -1: sold in several shops. */
  function shopNames(g, k) {
    if (g < 0) return ["in several shops", "several"];
    if (k === 1) return ["one shop"];
    const letter = String.fromCharCode(65 + g);
    return [`Shop ${letter}`, letter];
  }

  /* cut.own: how many products each of the two sides has for itself, the larger number first. */
  function cutLine(cut, number) {
    const [larger, smaller] = cut.own;
    const own = `${plural(larger, "product")} ${larger === 1 ? "is" : "are"} sold on one side only, ` +
      `and ${count(smaller)} on the other side only, of ${count(cut.judged)} judged`;
    const then = cut.accepted ? `${WORDS[cut.shops]} shops.` : "Too few, so this part stays whole.";
    return `Cut ${number}: ${own}. ${then}`;
  }

  function foundLine(shops) {
    if (shops === 1) return "No cut that was tried leaves both sides with enough products of their own: one shop.";
    return `${WORDS[shops]} shops found. Blue blocks: products of two different shops almost never lie in one basket.`;
  }

  /* How many pairs looked like friends (kind 1) or rivals (-1), how many of them still do with the shops known, and
     how many pairs look so only now. */
  function verdict(pairs, kind) {
    const before = pairs.filter((pair) => pair.before === kind);
    const after = pairs.filter((pair) => pair.after === kind);
    const left = after.filter((pair) => pair.before === kind).length;
    return { before: before.length, left, more: after.length - left };
  }

  /* `planted` is the list of the planted pairs of this kind. */
  function sentence(pairs, kind, shops, planted) {
    const { before, left, more } = verdict(pairs, kind);
    const what = kind === 1 ? "friends" : "rivals";
    const still = left === 0 ? "none still does" : left === 1 ? "1 still does" : `${count(left)} still do`;
    const extra = more ? `, and ${plural(more, "new pair")} ${more === 1 ? "shows" : "show"} up` : "";
    const rest = shops === 1 ? "With one shop nothing changes." : `With the shops known, ${still}${extra}.`;
    const were = planted.length === 1 ? "was" : "were";
    return `${plural(before, "pair")} looked like ${what}. ${rest} ${plural(planted.length, "pair")} of ${what} ${were} planted.`;
  }

  /* How many of the planted pairs are found. `right` is the share of the baskets that are in the right shop. */
  function scoreLine(pairs, { rivals, friends }, right) {
    const hits = (list, kind) =>
      pairs.filter((pair) => pair.after === kind && list.some(([i, j]) => i === pair.i && j === pair.j)).length;
    return `With its shops the program finds ${hits(rivals, -1)} of the ${rivals.length} planted pairs of rivals and ` +
      `${hits(friends, 1)} of the ${friends.length} planted pairs of friends. ` +
      `It put ${Math.floor(100 * right)}% of the baskets in the right shop.`;
  }

  root.Words = { count, plural, amount, shopNames, cutLine, foundLine, verdict, sentence, scoreLine };
  if (typeof module !== "undefined") module.exports = root.Words;
})(globalThis);
