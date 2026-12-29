// Posname animacijo /prvo-sonce/ v MP4 (brez zvoka) ali posamezne sličice. Montaža je v tools/prvo_sonce_video.html.
//   node tools/prvo_sonce_video.mjs <izhod.mp4> <širina> <višina> [od_s] [do_s] [fps=30]
//   node tools/prvo_sonce_video.mjs --slika <izhod.jpg> <širina> <višina> <s>
//   node tools/prvo_sonce_video.mjs --kraj <izhod.jpg> <širina> <višina> "Kranj"
//   node tools/prvo_sonce_video.mjs --og og/prvo-sonce-2027.jpg 1200 630
//   --stran tools/brez_sonca_video.html (prvi argument): isti snemalnik za drugo montažo (/brez-sonca/)
// Daljši posnetek razdeli na kose (od–do) in jih združi z ffmpeg concat: izris v programskem WebGL je počasen.
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
const { chromium } = createRequire(import.meta.url)("playwright");
const ROOT = fileURLToPath(new URL("..", import.meta.url)), MIME = { html: "text/html", js: "text/javascript", css: "text/css", json: "application/json", webp: "image/webp", woff2: "font/woff2" };
const srv = createServer(async (q, r) => { const p = decodeURIComponent(q.url.split("?")[0]); try { const b = await readFile(ROOT + p); r.writeHead(200, { "content-type": MIME[p.split(".").pop()] || "application/octet-stream" }); r.end(b); } catch { r.writeHead(404); r.end(); } });
await new Promise(r => srv.listen(0, "127.0.0.1", r));
const a = process.argv.slice(2), stran = a[0] === "--stran" ? a.splice(0, 2)[1] : "tools/prvo_sonce_video.html", og = a[0] === "--og", kraj = a[0] === "--kraj", slika = og || kraj || a[0] === "--slika"; if (slika) a.shift();
const [out, W, H, A, B, F = "30"] = a;
const br = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] }), page = await br.newPage({ viewport: { width: 800, height: 600 } });
page.on("pageerror", e => { console.error(e.message); process.exitCode = 1; });
await page.goto(`http://127.0.0.1:${srv.address().port}/${stran}`); await page.evaluate(gs => { window.GS = gs; return window.ready; }, slika ? 1 : .75);   // WebGL pri 75 % ločljivosti, napisi pri polni
const frame = async t => Buffer.from((await page.evaluate(([t, w, h]) => window.risi(t, w, h), [t, +W, +H])).split(",")[1], "base64");
if (og) await writeFile(out, Buffer.from((await page.evaluate(([w, h]) => window.og(w, h), [+W, +H])).split(",")[1], "base64"));
else if (kraj) await writeFile(out, Buffer.from((await page.evaluate(([i, w, h]) => window.kartica(i, w, h), [A, +W, +H])).split(",")[1], "base64"));
else if (slika) await writeFile(out, await frame(+A));
else {
  const dur = await page.evaluate(() => window.DUR), fps = +F, i0 = Math.round((A ? +A : 0) * fps), i1 = Math.round((B ? +B : dur) * fps);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", F, "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] });
  const done = new Promise((ok, no) => ff.on("close", c => c ? no(new Error("ffmpeg " + c)) : ok()));
  for (let i = i0; i < i1; i++) if (!ff.stdin.write(await frame(i / fps))) await new Promise(r => ff.stdin.once("drain", r));
  ff.stdin.end(); await done;
}
await br.close(); srv.close();
