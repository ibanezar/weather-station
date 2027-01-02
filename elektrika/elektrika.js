/* /elektrika/ — kdaj je elektrika najcenejša (2. 1. 2027). ROČNO pisan; ovoj strani: tools/generate_elektrika_page.py, strežnik: worker.js (»Elektrika«), test: tools/test_elektrika.mjs. */
(function () {
"use strict";
// <elektrika-jedro> Isti blok je v elektrika/elektrika.js in worker.js: spremeni oba (tools/test_elektrika.mjs primerja besedilo).
// Časovni bloki omrežnine od 1. 1. 2027 (Ur. l. RS 76/25) in postavke za energijo za leto 2027 (Agencija za energijo, c/kWh brez DDV).
const EL_BLOKI = [[6, 3, 5, 4, 5], [12, 1, 3, 3, 4], [17, 2, 4, 4, 5], [20, 1, 3, 3, 4], [22, 2, 3, 3, 4], [24, 3, 5, 4, 5]];   // [do ure, delavnik višja, delavnik nižja, prost višja, prost nižja]
const EL_POSTAVKE = { 2027: [0, 2.174, 2.114, 1.969, 1.626, 1.886] };   // leto → [_, blok 1 … blok 5]; novo leto = nova vrstica
const EL_PRAZNIKI = ["01-01", "01-02", "02-08", "04-27", "05-01", "05-02", "06-25", "08-15", "10-31", "11-01", "12-25", "12-26"];
function _elPlusDan(d, n) { return new Date(Date.parse(d + "T12:00:00Z") + n * 864e5).toISOString().slice(0, 10); }
function _elVelikaNoc(l) {
  const a = l % 19, b = Math.floor(l / 100), c = l % 100, e = (19 * a + b - Math.floor(b / 4) - Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3) + 15) % 30;
  const f = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - e - (c % 4)) % 7, g = e + f - 7 * Math.floor((a + 11 * e + 22 * f) / 451) + 114;
  return l + "-" + String(Math.floor(g / 31)).padStart(2, "0") + "-" + String(g % 31 + 1).padStart(2, "0");
}
function _elProst(d) {
  const t = new Date(d + "T12:00:00Z").getUTCDay();
  return t === 0 || t === 6 || EL_PRAZNIKI.includes(d.slice(5)) || d === _elPlusDan(_elVelikaNoc(Number(d.slice(0, 4))), 1);
}
function _elBlok(d, h) {
  const m = Number(d.slice(5, 7)), visja = m >= 11 || m <= 2;
  return EL_BLOKI.find(v => h < v[0])[(_elProst(d) ? 3 : 1) + (visja ? 0 : 1)];
}
// Postavka omrežnine za energijo; za leto brez vpisanih postavk 0 (takrat šteje samo cena na borzi).
function _elOmreznina(d, h) { const p = EL_POSTAVKE[d.slice(0, 4)]; return p ? p[_elBlok(d, h)] : 0; }
function _elLokalno(ms) {
  const s = new Date(ms).toLocaleString("sv-SE", { timeZone: "Europe/Ljubljana" });
  return { d: s.slice(0, 10), h: Number(s.slice(11, 13)) };
}
// [[unix s, EUR/MWh], …] (15 ali 60 min) → ure {ms, d, h, borza, cena} v c/kWh; cena = borza + omrežnina za energijo.
function _elUre(tocke) {
  const m = new Map();
  for (const [s, p] of tocke || []) {
    if (typeof s !== "number" || typeof p !== "number" || !isFinite(p)) continue;
    const k = Math.floor(s / 3600) * 3600e3, x = m.get(k) || [0, 0];
    x[0] += p; x[1]++; m.set(k, x);
  }
  return [...m].sort((a, b) => a[0] - b[0]).map(([ms, x]) => {
    const l = _elLokalno(ms), borza = x[0] / x[1] / 10;
    return { ms, d: l.d, h: l.h, borza, cena: borza + _elOmreznina(l.d, l.h) };
  });
}
// Cel dan ima 24 ur, ob premiku ure 23 ali 25.
function _elImaDan(ure, d) { return ure.filter(u => u.d === d).length >= 23; }
// Najcenejše strnjeno okno `n` ur v dnevu `d`; noc = false: samo med 6. in 22. uro; odMs: ure, ki so že mimo, ne štejejo.
function _elOkno(ure, d, n, noc, odMs) {
  const u = ure.filter(x => x.d === d && (noc || (x.h >= 6 && x.h < 22)) && !(odMs && x.ms + 3600e3 <= odMs));
  let naj = null;
  for (let i = 0; i + n <= u.length; i++) {
    if (u[i + n - 1].ms - u[i].ms !== (n - 1) * 3600e3) continue;
    let s = 0, b = 0;
    for (let j = i; j < i + n; j++) { s += u[j].cena; b += u[j].borza; }
    if (!naj || s / n < naj.cena - 1e-9) naj = { od: u[i].ms, do: u[i].ms + n * 3600e3, hOd: u[i].h, hDo: u[i + n - 1].h + 1, cena: s / n, borza: b / n };
  }
  return naj;
}
function _elRazpon(o) { return "od " + o.hOd + ". do " + o.hDo + ". ure"; }
function _elSt(x) { return (Math.round(x * 10) / 10).toFixed(1).replace(".", ",").replace("-", "−"); }
// </elektrika-jedro>
const api = { EL_BLOKI, EL_POSTAVKE, _elPlusDan, _elVelikaNoc, _elProst, _elBlok, _elOmreznina, _elLokalno, _elUre, _elImaDan, _elOkno, _elRazpon, _elSt };
if (typeof module !== "undefined" && module.exports) { module.exports = api; return; }
const API = "https://api.meteorec.si", AK = "wx-elektrika";
const $ = id => document.getElementById(id);
const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
let nast = { ur: 2, noc: false, jutri: true, zacetek: true, vklop: false };
try { nast = Object.assign(nast, JSON.parse(localStorage.getItem(AK) || "{}")); } catch (_) {}
const shrani = () => { try { localStorage.setItem(AK, JSON.stringify(nast)); } catch (_) {} };
let ure = [], izbran = null;

// ── omrežnina (brez strežnika) ──
function bloki() {
  const z = _elLokalno(Date.now()), box = $("el-bloki"), odseki = [];
  for (let h = 0; h < 24; h++) {
    const b = _elBlok(z.d, h), zad = odseki[odseki.length - 1];
    if (zad && zad.b === b) zad.do = h + 1; else odseki.push({ b, od: h, do: h + 1 });
  }
  $("el-zdaj").textContent = "Zdaj velja blok " + _elBlok(z.d, z.h) + ". Danes je " + (_elProst(z.d) ? "dela prost dan." : "delavnik.");
  box.textContent = "";
  for (const o of odseki) {
    const li = el("li", o.od <= z.h && z.h < o.do ? "on" : "");
    li.append(el("span", "", o.od + "–" + o.do + " h"), el("b", "", "blok " + o.b)); box.append(li);
  }
}

// ── cene ──
function kartica(d, danes) {
  const o = _elOkno(ure, d, nast.ur, nast.noc, danes ? Date.now() : 0), dan = ure.filter(u => u.d === d), c = $(danes ? "el-danes" : "el-jutri");
  c.textContent = ""; c.append(el("div", "clabel", danes ? "Najceneje do konca dneva" : "Najceneje jutri"));
  if (!dan.length) { c.append(el("p", "", "Cene za jutri so običajno objavljene zgodaj popoldne.")); return; }
  if (!o) { c.append(el("p", "", "Danes v izbranih urah ni več dovolj časa.")); return; }
  const drag = dan.reduce((a, b) => (b.cena > a.cena ? b : a));
  c.append(el("div", "el-big", _elRazpon(o)),
    el("p", "", "Povprečno " + _elSt(o.cena) + " c/kWh. Najdražja ura dneva je " + _elRazpon({ hOd: drag.h, hDo: drag.h + 1 }) + ": " + _elSt(drag.cena) + " c/kWh."));
}
function graf() {
  const d = izbran, u = ure.filter(x => x.d === d), box = $("el-graf"), z = Date.now(), o = _elOkno(ure, d, nast.ur, nast.noc, d === _elLokalno(z).d ? z : 0);
  box.textContent = ""; $("el-tab").textContent = "";
  if (!u.length) return;
  const W = Math.max(260, box.clientWidth), H = 200, L = 30, B = 22, T = 8, NS = "http://www.w3.org/2000/svg";
  const mx = Math.max(1, ...u.map(x => x.cena)), mn = Math.min(0, ...u.map(x => x.cena)), raz = mx - mn;
  const korak = [1, 2, 5, 10, 20, 50, 100].find(k => raz / k <= 5) || 200;
  const vrh = Math.ceil(mx / korak) * korak, dno = Math.floor(mn / korak) * korak, y = v => T + (vrh - v) / (vrh - dno) * (H - T - B), sl = (W - L) / u.length, w = Math.min(24, sl - 2);
  const s = (t, a, txt) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (txt != null) e.textContent = txt; return e; };
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img", "aria-label": "Cena elektrike po urah; vse vrednosti so v tabeli pod grafom" });
  for (let v = dno; v <= vrh + 1e-9; v += korak) svg.append(s("line", { x1: L, x2: W, y1: y(v), y2: y(v), class: v === 0 ? "os" : "mr" }), s("text", { x: L - 6, y: y(v) + 4, "text-anchor": "end" }, String(v).replace("-", "−")));
  const opis = $("el-opis"), priv = "Najcenejše okno je obarvano zeleno. Za posamezno uro se dotaknite stolpca.";
  const pokazi = x => { opis.textContent = _elRazpon({ hOd: x.h, hDo: x.h + 1 }) + ": " + _elSt(x.cena) + " c/kWh (borza " + _elSt(x.borza) + ", omrežnina " + _elSt(x.cena - x.borza) + ", blok " + _elBlok(x.d, x.h) + ")"; };
  opis.textContent = priv;
  u.forEach((x, i) => {
    const cx = L + i * sl, a = y(0), h = Math.max(1, Math.abs(a - y(x.cena))), r = Math.min(4, w / 2, h), x0 = cx + (sl - w) / 2, x1 = x0 + w, k = x.cena >= 0 ? 1 : -1, e = a - k * h;
    const g = s("g", { class: (o && x.ms >= o.od && x.ms < o.do ? "naj" : "") + (x.ms + 3600e3 <= z ? " mimo" : "") });
    g.append(s("path", { d: `M${x0},${a}V${e + k * r}Q${x0},${e} ${x0 + r},${e}H${x1 - r}Q${x1},${e} ${x1},${e + k * r}V${a}Z` }), s("rect", { x: cx, y: 0, width: sl, height: H, fill: "transparent" }));
    g.addEventListener("pointerenter", () => pokazi(x)); g.addEventListener("click", () => pokazi(x));
    svg.append(g);
    if (x.h % 6 === 0) svg.append(s("text", { x: cx + sl / 2, y: H - 5, "text-anchor": "middle" }, x.h + " h"));
  });
  svg.addEventListener("pointerleave", () => { opis.textContent = priv; });
  box.append(svg);
  for (const x of u) { const tr = el("tr"); [x.h + "–" + (x.h + 1) + " h", _elSt(x.borza), _elSt(x.cena), _elBlok(x.d, x.h)].forEach(t => tr.append(el("td", "", t))); $("el-tab").append(tr); }
}
function izris() {
  const d = _elLokalno(Date.now()).d, j = _elPlusDan(d, 1), bd = $("el-dan-d"), bj = $("el-dan-j");
  kartica(d, true); kartica(j, false);
  bj.disabled = !_elImaDan(ure, j);
  if (izbran !== j || bj.disabled) izbran = d;
  bd.setAttribute("aria-pressed", izbran === d); bj.setAttribute("aria-pressed", izbran === j);
  bd.onclick = () => { izbran = d; izris(); }; bj.onclick = () => { izbran = j; izris(); };
  graf();
}
function nalozi() {
  return fetch(API + "/elektrika").then(r => r.json()).then(j => {
    ure = j && j.ok ? _elUre(j.tocke) : [];
    if (!_elImaDan(ure, _elLokalno(Date.now()).d)) throw new Error("ni cen");
    $("el-stanje").hidden = true; $("el-cene").hidden = false; izris(); alarm();
  }).catch(() => { ure = []; $("el-stanje").hidden = false; $("el-stanje").textContent = "Cen z borze trenutno ni mogoče prikazati. Časovni bloki omrežnine na tej strani veljajo."; $("el-cene").hidden = true; });
}

// ── obvestila (Web Push) ──
let alarmOn = false;
function alarm() {
  if (alarmOn) return; alarmOn = true;
  const on = $("el-on"), off = $("el-off"), msg = $("el-msg"), cj = $("el-a-jutri"), cz = $("el-a-zacetek");
  cj.checked = nast.jutri; cz.checked = nast.zacetek; $("el-alarm").hidden = false;
  const stoji = (window.matchMedia && matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true;
  const ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  if (ios && !stoji) { $("el-ios").hidden = false; on.disabled = true; return; }
  if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) { on.disabled = true; msg.textContent = "Ta brskalnik obvestil ne podpira."; return; }
  const pokazi = () => {
    off.hidden = !nast.vklop; on.textContent = nast.vklop ? "Shrani izbiro" : "Vklopi obvestila";
    msg.textContent = nast.vklop ? "Obvestila so vklopljena: najcenejše okno za " + nast.ur + " h" + (nast.noc ? ", ves dan." : ", med 6. in 22. uro.") : "";
  };
  pokazi();
  const b64 = s => Uint8Array.from(atob((s + "=".repeat((4 - s.length % 4) % 4)).replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));
  const post = async (pot, telo) => {
    const r = await fetch(API + pot, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(telo) }), j = await r.json();
    if (!r.ok) throw new Error(j.error || "HTTP " + r.status);
    return j;
  };
  const reg = async () => { await navigator.serviceWorker.register("/sw.js"); return navigator.serviceWorker.ready; };
  on.addEventListener("click", async () => {
    if (!cj.checked && !cz.checked) { msg.textContent = "Izberite vsaj eno obvestilo."; return; }
    on.disabled = true;
    try {
      if (await Notification.requestPermission() !== "granted") throw new Error("obvestila za to stran niso dovoljena; dovolite jih v nastavitvah brskalnika");
      const g = await reg(); let sub = await g.pushManager.getSubscription();
      if (!sub) { const v = await (await fetch(API + "/push/vapid")).json(); sub = await g.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64(v.publicKey) }); }
      await post("/push/subscribe", { site: "elektrika", subscription: sub.toJSON(), ur: nast.ur, noc: nast.noc, jutri: cj.checked, zacetek: cz.checked });
      Object.assign(nast, { jutri: cj.checked, zacetek: cz.checked, vklop: true }); shrani(); pokazi();
    } catch (e) { msg.textContent = "Ni uspelo: " + e.message + "."; }
    on.disabled = false;
  });
  off.addEventListener("click", async () => {
    off.disabled = true;
    try {
      const sub = await (await reg()).pushManager.getSubscription();
      if (sub) await post("/push/unsubscribe", { site: "elektrika", endpoint: sub.endpoint });
      nast.vklop = false; shrani(); pokazi(); msg.textContent = "Obvestila so izklopljena, izbira je izbrisana s strežnika.";
    } catch (e) { msg.textContent = "Ni uspelo: " + e.message + "."; }
    off.disabled = false;
  });
}

const spremeni = () => {
  nast.ur = Number($("el-ur").value); nast.noc = $("el-noc").checked; shrani();
  if (ure.length) izris();
  if (nast.vklop) $("el-msg").textContent = "Da bodo novo izbiro upoštevala tudi obvestila, pritisnite »Shrani izbiro«.";
};
$("el-ur").value = String(nast.ur); $("el-noc").checked = nast.noc;
$("el-ur").addEventListener("change", spremeni); $("el-noc").addEventListener("change", spremeni);
bloki(); nalozi();
// Odprta aplikacija: nova ura premakne okno, popoldne pridejo cene za jutri. Poizvedba največ na 15 minut in samo, ko je stran vidna.
let zadnja = Date.now(), rt;
const osvezi = () => { if (document.hidden || Date.now() - zadnja < 15 * 60e3) return; zadnja = Date.now(); bloki(); nalozi(); };
setInterval(osvezi, 60e3); document.addEventListener("visibilitychange", osvezi);
addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (ure.length) graf(); }, 150); });
})();
