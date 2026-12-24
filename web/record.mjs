// Plays the story of the page in a headless browser and writes demo.gif.
// Run with: node web/record.mjs   (PYTHON picks a Python that has Pillow)
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { click, close, errors, open, PAGE, picture, run, send, until, view } from "./browser.mjs";

const OUT = fileURLToPath(new URL("./demo.gif", import.meta.url));
// Identical frames become one longer frame; all frames share one palette of 48 colours.
const BUILD = `
import sys
from pathlib import Path
from PIL import Image, ImageChops
folder, out = Path(sys.argv[1]), sys.argv[2]
frames, times = [], []
for line in (folder / "times.txt").read_text().split():
    name, time = line.split(":")
    frame = Image.open(folder / name).convert("RGB")
    if frames and ImageChops.difference(frame, frames[-1]).getbbox() is None:
        continue
    frames.append(frame)
    times.append(int(time))
times.append(int(sys.argv[3]))
picks = [frames[0], frames[len(frames) // 3], frames[len(frames) // 2], frames[-1]]
sample = Image.new("RGB", (frames[0].width, frames[0].height * len(picks)))
for row, frame in enumerate(picks):
    sample.paste(frame, (0, row * frame.height))
palette = sample.quantize(48, method=Image.Quantize.MEDIANCUT)
small = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
durations = [max(20, b - a) for a, b in zip(times, times[1:])]
small[0].save(out, save_all=True, append_images=small[1:], duration=durations, loop=0, optimize=True)
print(len(small), "frames,", sum(durations) / 1000, "seconds")
`;

const ready = `document.getElementById("take").getAttribute("aria-disabled") === "false"`;
const STEP = 120; // milliseconds
const folder = mkdtempSync(join(tmpdir(), "never-frames-"));
const times = [];
let clip;
let clock = 0;

async function frame() {
  const name = `${String(times.length).padStart(4, "0")}.png`;
  writeFileSync(join(folder, name), await picture(clip));
  times.push(`${name}:${clock}`);
}

/* The page's animation clock is in our hand: every step is one picture, STEP apart, however slow the computer is. */
async function play(hold) {
  while (await run(`window.next !== null`)) {
    clock += STEP;
    await run(`{ const draw = next; next = null; draw(${clock}); }`);
    await frame();
  }
  await frame(); // the still picture at the end stays for a while
  clock += hold;
}
/* The search runs in short steps with the page drawn in between. Here they are held back and run one by one, so that
   every cut gets its picture, however fast the computer is. */
async function search() {
  await run(`window.steps = []; window.timeout = setTimeout; window.setTimeout = (step) => steps.push(step)`);
  await click("#find");
  let told = 0;
  while (await run(`steps.length > 0`)) {
    await run(`steps.shift()()`);
    const cuts = await run(`document.querySelectorAll("#cuts li").length`);
    if (cuts === told) continue;
    told = cuts;
    await frame();
    clock += 800; // time to read the line
  }
  await run(`window.setTimeout = timeout`);
}
const top = (selector) => run(`document.querySelector("${selector}").getBoundingClientRect().top + scrollY`);
const bottom = (selector) => run(`document.querySelector("${selector}").getBoundingClientRect().bottom + scrollY`);

try {
  await open();
  await view(720, { height: 1100 });
  await send("Page.navigate", { url: PAGE });
  await until(`document.getElementById("find")?.getAttribute("aria-disabled") === "false"`);
  // The story is played once before, to see how many lines the words take: then the square does not jump.
  await click("#find");
  await until(ready);
  await click("#take");
  await click("#truth");
  const room = await run(`document.getElementById("story").offsetHeight`);
  await click("#again");
  await run(`document.getElementById("story").style.minHeight = "${room}px"`);
  await run(`document.activeElement.blur()`);
  const y = Math.floor(await top(".buttons")) - 8;
  clip = { x: 0, y, width: 720, height: Math.ceil(await bottom(".legend")) + 10 - y, scale: 1 };
  await run(`window.next = null; window.requestAnimationFrame = (draw) => { next = draw; return 1; }`);
  await play(2200); // noise
  await search();
  await until(ready);
  await play(3000); // the rows move into blocks
  await click("#take");
  await play(2800); // the rivals and friends that stay
  await click("#truth");
  await play(2600); // the planted pairs
  if (errors.length) throw new Error(errors.join("\n"));
  writeFileSync(join(folder, "times.txt"), times.join("\n"));
  const built = spawnSync(process.env.PYTHON ?? "python", ["-c", BUILD, folder, OUT, String(clock)], { encoding: "utf8" });
  if (built.status !== 0) throw new Error(built.stderr || String(built.error));
  console.log(`${built.stdout.trim()}, ${clip.width} x ${clip.height}, ${statSync(OUT).size} bytes`);
} finally {
  await close();
  rmSync(folder, { recursive: true, force: true });
}
