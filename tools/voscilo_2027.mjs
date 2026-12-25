// Novoletna voščila 2027 za FB/IG (1080 × 1350). Predloga: tools/voscilo_2027.html, besedila: docs/fb-voscilo-2027.md. ROČNO orodje, ničesar ne objavi.
//   node tools/voscilo_2027.mjs [mapa=docs/fb-kartice-2026-12] [1 2 3 4]
// Kartica 4 bere dnevne povprečne zunanje temperature iz history.json: pred objavo jo izriši znova, da zajame zadnje dni leta.
import { createServer } from "node:http";
import { readFile, mkdir } from "node:fs/promises";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
const { chromium } = createRequire(import.meta.url)("playwright");
const ROOT = fileURLToPath(new URL("..", import.meta.url)), MIME = { html: "text/html", js: "text/javascript", css: "text/css", json: "application/json", webp: "image/webp", jpg: "image/jpeg", svg: "image/svg+xml", woff2: "font/woff2" };
const srv = createServer(async (q, r) => { const p = decodeURIComponent(q.url.split("?")[0]); try { const b = await readFile(ROOT + p); r.writeHead(200, { "content-type": MIME[p.split(".").pop()] || "application/octet-stream" }); r.end(b); } catch { r.writeHead(404); r.end(); } });
await new Promise(r => srv.listen(0, "127.0.0.1", r));
const [mapa = "docs/fb-kartice-2026-12", ...izbor] = process.argv.slice(2); await mkdir(mapa, { recursive: true });
const br = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
for (const v of izbor.length ? izbor : ["1", "2", "3", "4"]) {
  const page = await br.newPage({ viewport: { width: 1080, height: 1350 } });
  page.on("pageerror", e => { console.error(v, e.message); process.exitCode = 1; });
  await page.goto(`http://127.0.0.1:${srv.address().port}/tools/voscilo_2027.html`); await page.evaluate(n => window.pripravi(n), v);
  await page.screenshot({ path: `${mapa}/voscilo-2027-${v}.jpg`, type: "jpeg", quality: 93 }); await page.close(); console.log(`${mapa}/voscilo-2027-${v}.jpg`);
}
await br.close(); srv.close();
