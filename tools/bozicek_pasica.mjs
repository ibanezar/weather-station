// Vprega za božično pasico na naslovnici: 12 sličic galopa pod seboj. Pasica in njena vprega.webp sta bili odstranjeni 26. 12. 2026,
// skripta ostaja za naslednji december. Rabi zagnan strežnik v korenu:
//   python3 -m http.server 8123 &  node tools/bozicek_pasica.mjs <izhod.png>
// Riše jo ista koda kot stran (Prizor.team), samo pot je ravna in počasno zibanje miruje, da se zanka sklene.
import { createRequire } from "node:module";
import { writeFileSync } from "node:fs";
const { chromium } = createRequire("/")("playwright"), b = await chromium.launch(), p = await b.newPage(); p.on("pageerror", e => { console.error(e.message); process.exitCode = 1; });
await p.goto("http://localhost:8123/bozicek/logo-kapa.svg"); await p.goto("http://localhost:8123/zasebnost.html"); await p.addScriptTag({ url: "/bozicek/prizor.js" });
const u = await p.evaluate(async () => {
  const P = BozicekPrizor, im = s => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = s; }), N = P.JEL.n, W = 1360, H = 356, un = 1.52, sl = [282, 212];
  const glow = (r, g, b) => { const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d"), q = x.createRadialGradient(32, 32, 0, 32, 32, 32), s = r + "," + g + "," + b; q.addColorStop(0, "rgba(255,255,255,1)"); q.addColorStop(.14, `rgba(${s},.9)`); q.addColorStop(.4, `rgba(${s},.28)`); q.addColorStop(1, `rgba(${s},0)`); x.fillStyle = q; x.fillRect(0, 0, 64, 64); return c; };
  const rnd = (i, j) => { const s = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return s - Math.floor(s); }, c = document.createElement("canvas"); c.width = W; c.height = H * N; const x = c.getContext("2d");
  const Z = Object.create(P.Prizor.prototype); Z.vpr = new P.Vprega(await im("/bozicek/jeleni.webp"), await im("/bozicek/sani.webp")); Z.sp = { gold: glow(255, 206, 110), white: { width: 1, height: 1 }, red: glow(255, 60, 40) };
  Z.sp.white = document.createElement("canvas"); Z.D = { pot: m => [m, 0], smer: () => 1 }; Z.proj = (_, a) => [sl[0] + a, sl[1], 1];
  for (let f = 0; f < N; f++) {
    Z.sparks = () => { x.save(); x.globalCompositeOperation = "lighter"; for (let i = 0; i < 80; i++) { const a = (rnd(i, 1) + f / N) % 1, q = rnd(i, 2) * .8 + a * .2, X = sl[0] - 120 - q * 190, Y = sl[1] + 34 + (rnd(i, 3) - .5) * (24 + 120 * q), r = (4 + 17 * Math.pow(rnd(i, 4), 3)) * (1 - q * .6) * 1.6; x.globalAlpha = (1 - q) * Math.sin(Math.PI * a); x.drawImage(Z.sp.gold, X - r, Y - r, 2 * r, 2 * r); } x.restore(); };
    x.save(); x.beginPath(); x.rect(0, f * H, W, H); x.clip(); x.translate(0, f * H); Z.team(x, { min: 0, t: (f + .5) / N / 1.45, tb: .02 }, { px: 1, ov: 0 }, un, W, H, [0, 0]); x.restore();
  }
  return c.toDataURL();
});
writeFileSync(process.argv[2], Buffer.from(u.split(",")[1], "base64")); await b.close();
