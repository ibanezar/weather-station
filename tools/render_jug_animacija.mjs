// Posname animacijo (tools/jug_animacija.py) v MP4: korak za korakom pokliče window.jaSeek(t), ffmpeg sestavi film.
// node tools/render_jug_animacija.mjs <vhod.html> <izhod.mp4> <širina> <višina> <trajanje_s> [fps=30] [poster.jpg@t]
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const [html, out, W, H, DUR, FPS = "30", POSTER] = process.argv.slice(2);
const w = +W, h = +H, dur = +DUR, fps = +FPS;
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
await page.goto("file://" + html);
await page.evaluate(() => document.fonts && document.fonts.ready);
const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps), "-i", "-",
  "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] });
const done = new Promise((res, rej) => { ff.on("close", c => c === 0 ? res() : rej(new Error("ffmpeg " + c))); });
const n = Math.round(dur * fps);
for (let i = 0; i <= n; i++) {
  await page.evaluate(t => window.jaSeek(t), i / fps);
  const buf = await page.screenshot({ type: "png" });
  if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
}
ff.stdin.end();
await done;
if (POSTER) {
  const [p, t] = POSTER.split("@");
  await page.evaluate(tt => window.jaSeek(tt), +t);
  await page.screenshot({ path: p, type: "jpeg", quality: 90 });
}
await browser.close();
