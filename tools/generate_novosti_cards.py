#!/usr/bin/env python3
"""
tools/generate_novosti_cards.py -- kartice za FB/IG »Kaj je novega na Meteorecu« (21. 12. 2026).

  novosti-1  vse novosti zadnjega meseca na eni kartici (12 vnosov z datumi objave)
  novosti-2  Bel božič na Rečici (ansambel ECMWF + GFS, /bela-recica/)
  novosti-3  Vreme za sprehod (najboljše okno, /vreme-za-sprehod/)
  novosti-4  WeatherNext 3 proti meritvi (data/test-napovedi.json)

Številke kartic 2 in 3 so prebrane iz ISTIH generiranih strani (`bela-recica/index.html`, `vreme-za-sprehod/index.html`),
številke kartice 4 iz `data/test-napovedi.json`; nič ni vtipkano, razen opisov novosti. Če stran ne vsebuje pričakovanega
besedila, generator pade (kartica ne sme trditi nečesa, česar stran ne pravi). Samo zunanji podatki; notranjih meritev
ne bere. Na FB/IG ne objavlja. Izris: HTML + SVG, Chromium (Playwright), pisava Inter.

Usage:
    python3 tools/generate_novosti_cards.py [--out-dir docs/fb-kartice-2026-12]
"""
import argparse
import html
import json
import os
import re
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NB = " "
MINUS = "−"
W, H = 1080, 1350


def num(x, d=1):
    s = f"{x:.{d}f}".replace(".", ",")
    return MINUS + s[1:] if s.startswith("-") else s


def page_text(slug):
    """Besedilo strani brez skript, stilov in SVG (za branje številk)."""
    s = open(os.path.join(ROOT, slug, "index.html"), encoding="utf-8").read()
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", "", s, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))


def grab(text, pattern, what):
    m = re.search(pattern, text)
    if not m:
        raise SystemExit(f"✗ na strani ni najdeno: {what} (vzorec {pattern!r}); kartica ne sme ugibati")
    return m


# ── podatki ──────────────────────────────────────────────────────────────────────────────────────────────

def collect():
    b = page_text("bela-recica")
    s = page_text("vreme-za-sprehod")
    d = {}
    m = grab(b, r"(\d+) od (\d+) scenarijev ima ob 7\. uri snežno odejo", "delež scenarijev božič")
    d["bel_n"], d["bel_all"] = int(m[1]), int(m[2])
    m = grab(b, r"Pričakovana temperatura na božič: najnižja (-?[\d–−]+) °C, najvišja (-?[\d–−]+) °C", "temperatura na božič")
    d["bel_tmin"], d["bel_tmax"] = m[1], m[2]
    m = grab(b, r"posodobljeno (\d+\. \d+\. \d{4})", "datum osvežitve")
    d["bel_upd"] = m[1]
    m = grab(b, r"Gornji Grad \(428 m\): (\d+) od (\d+) božičev; Luče: (\d+) od (\d+) božičev", "zgodovina božičev")
    d["hist"] = {"gg": (int(m[1]), int(m[2])), "luce": (int(m[3]), int(m[4]))}
    d["verdict"] = grab(b, r"Božič 2026 · Rečica ob Savinji (Zelen božič|Bel božič[^0-9]*?|[A-ZČŠŽ][^0-9]{3,40}?) \d+ od", "oznaka")[1].strip()

    m = grab(s, r"Jutri, (\d+\. \d+\.) Najboljše okno za sprehod: ([\d.]+–[\d.]+) Občutena temperatura (-?\d+) do (-?\d+) °c, veter do (\d+) km/h, ([a-zčšž ]+)\.",
             "okno za jutri")
    d["sp_date"], d["sp_okno"], d["sp_t0"], d["sp_t1"], d["sp_wind"], d["sp_rain"] = m.groups()
    m = grab(s, r"Najugodnejši dan je (\w+) \((\w+)\)", "najugodnejši dan")
    d["sp_best_day"], d["sp_best_lvl"] = m[1], m[2]
    d["sp_gen"] = grab(s, r"izračunano (\d+\. \d+\. \d{4})", "datum izračuna")[1]
    five = re.findall(r"(Danes|Jutri|pon|tor|sre|čet|pet|sob|ned) (odlično|dobro|zahtevno|neprimerno) (\d+) toč", s)
    if len(five) < 5:
        raise SystemExit("✗ na strani ni petih dni z oceno")
    d["sp_days"] = [(n if n in ("Danes", "Jutri") else n.capitalize(), lvl) for n, lvl, _ in five[:5]]

    t = json.load(open(os.path.join(ROOT, "data", "test-napovedi.json"), encoding="utf-8"))
    names = dict(t["ai_models"], **t["ai_reference"])
    names["best_match"] = "Open-Meteo Best Match"
    r1 = t["ai_results"]["1"]
    if "wn3_station_head" not in r1["models"]:
        raise SystemExit("✗ WN3 ni v primerjavi AI modelov")
    d["ai"] = sorted(((names[k], v["tmax"]["mae"], v["tmin"]["mae"], k == "wn3_station_head")
                      for k, v in r1["models"].items()), key=lambda r: r[1])
    d["ai_n"] = r1["n"]
    return d


# ── slog ─────────────────────────────────────────────────────────────────────────────────────────────────

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:%(W)dpx;height:%(H)dpx;overflow:hidden}
body{font-family:Inter,sans-serif;color:#eef2f8;font-variant-numeric:tabular-nums;
  background:radial-gradient(900px 520px at 8%% -6%%,rgba(51,140,237,.38),transparent 70%%),
   radial-gradient(700px 460px at 100%% 8%%,rgba(152,135,239,.30),transparent 70%%),
   radial-gradient(900px 500px at 55%% 112%%,rgba(231,102,36,.22),transparent 70%%),
   linear-gradient(180deg,#0e1a33,#0b1424 60%%);
  padding:56px 70px 52px;display:flex;flex-direction:column;position:relative}
body:after{content:"";position:absolute;inset:0;pointer-events:none;opacity:.55;
  background-image:radial-gradient(rgba(255,255,255,.09) 1.5px,transparent 1.5px);background-size:30px 30px;
  -webkit-mask-image:linear-gradient(180deg,#000,transparent 55%%)}
body>*{position:relative;z-index:1}
.top{display:flex;align-items:center;gap:20px}
.top img{width:76px;height:76px;border-radius:18px}
.brand b{display:block;font-size:36px;font-weight:800;letter-spacing:.02em}
.brand span{font-size:24px;color:#a9b6cc}
.tag{margin-left:auto;background:linear-gradient(135deg,#ffd75e,#f5a524);color:#2a1a00;font-weight:900;font-size:26px;
  letter-spacing:.14em;padding:12px 24px;border-radius:999px;box-shadow:0 0 0 6px rgba(245,165,36,.18)}
.tag.bl{background:linear-gradient(135deg,#8ec5ff,#4a9bf0);color:#06203f;box-shadow:0 0 0 6px rgba(74,155,240,.2)}
.kick{margin-top:40px;font-size:26px;font-weight:600;color:#a9b6cc;letter-spacing:.04em}
h1{font-size:72px;line-height:1.04;font-weight:800;letter-spacing:-.02em;margin-top:16px}
h1 em{font-style:normal;color:#ff9a5c}
.lead{font-size:29px;line-height:1.35;color:#c9d3e4;margin-top:20px}
.panel{margin-top:24px;background:rgba(17,31,55,.78);border:2px solid rgba(160,185,225,.16);border-radius:28px;padding:26px 24px 20px}
.ph{display:flex;justify-content:space-between;align-items:baseline;font-size:24px;color:#a9b6cc;margin:0 6px 12px}
.ph b{color:#eef2f8;font-weight:700}
.big{display:flex;gap:56px;margin-top:22px}
.big div b{display:block;font-size:74px;font-weight:800;line-height:1;letter-spacing:-.02em}
.big div span{display:block;font-size:24px;color:#a9b6cc;margin-top:10px;line-height:1.3}
.c-or{color:#ff9a5c}.c-bl{color:#9fc6ff}.c-gr{color:#7fe0a6}.c-ye{color:#ffd75e}
.spacer{flex:1}
.an,.url,.kick,h1,.lead{font-variant-numeric:normal}
.foot{border-top:2px solid rgba(160,185,225,.14);padding-top:18px;margin-top:20px;display:flex;justify-content:space-between;align-items:flex-end;gap:24px}
.foot p{font-size:21px;line-height:1.4;color:#8f9cb3}
.foot p b{color:#ffcf70;font-weight:700}
.url{font-size:30px;font-weight:800;color:#fff;white-space:nowrap;background:rgba(51,140,237,.22);border:2px solid rgba(51,140,237,.6);
  padding:12px 22px;border-radius:16px}
/* naslovnica */
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:26px}
.tile{background:rgba(17,31,55,.78);border:2px solid rgba(160,185,225,.16);border-radius:26px;padding:22px 24px 22px;position:relative;overflow:hidden}
.tile .ic{width:64px;height:64px;border-radius:18px;display:flex;align-items:center;justify-content:center;margin-bottom:14px}
.tile .ic svg{width:38px;height:38px}
.tile b{display:block;font-size:31px;font-weight:800;line-height:1.1}
.tile span{display:block;font-size:23px;color:#a9b6cc;margin-top:8px;line-height:1.3}
.tile .nw{position:absolute;top:18px;right:18px;font-size:17px;font-weight:900;letter-spacing:.12em;background:#ffd75e;color:#2a1a00;padding:5px 12px;border-radius:999px}
.all{display:grid;grid-template-columns:1fr 1fr;gap:12px 16px;margin-top:22px}
.it{position:relative;background:rgba(17,31,55,.78);border:2px solid rgba(160,185,225,.16);border-radius:22px;padding:42px 16px 16px 16px;
  display:grid;grid-template-columns:50px 1fr;gap:12px;align-items:center;min-height:128px}
.it.nw{border-color:rgba(127,224,166,.5);background:rgba(63,185,120,.10)}
.it .dt{position:absolute;top:12px;left:18px;font-size:19px;font-weight:800;letter-spacing:.04em}
.it .ic2{width:50px;height:50px;border-radius:14px;background:rgba(255,255,255,.07);display:flex;align-items:center;justify-content:center;margin-top:8px}
.it .ic2 svg{width:30px;height:30px}
.it b{display:block;font-size:26px;font-weight:800;line-height:1.1}
.it span{display:block;font-size:20px;color:#a9b6cc;margin-top:4px;line-height:1.22}
/* božič */
.ringwrap{display:flex;gap:34px;align-items:center;margin-top:24px}
.ring{position:relative;width:300px;height:300px;flex:none}
.ring .v{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}
.ring .v b{font-size:104px;font-weight:800;line-height:1;letter-spacing:-.03em}
.ring .v span{font-size:25px;color:#a9b6cc;margin-top:6px}
.facts{display:flex;flex-direction:column;gap:16px;font-size:27px;line-height:1.3;color:#c9d3e4}
.facts b{color:#fff;font-weight:800}
.dotsrow{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.dotsrow i{width:22px;height:22px;border-radius:50%%;border:3px solid rgba(160,185,225,.42);display:block}
.hist{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:6px}
.hist div{background:rgba(255,255,255,.05);border-radius:18px;padding:16px 20px}
.hist b{font-size:46px;font-weight:800;color:#fff}.hist span{display:block;font-size:22px;color:#a9b6cc;margin-top:4px}
/* sprehod */
.win{margin-top:22px;border-radius:28px;padding:26px 30px;background:linear-gradient(135deg,rgba(63,185,120,.28),rgba(63,185,120,.08));border:2px solid rgba(127,224,166,.5)}
.win .t{font-size:84px;font-weight:800;letter-spacing:-.02em;line-height:1}
.win p{font-size:27px;color:#d6f5e3;margin-top:12px;line-height:1.35}
.win small{display:block;font-size:22px;color:#9fd6b4;margin-top:10px;letter-spacing:.04em;font-weight:700}
.days{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-top:6px}
.day{border-radius:20px;padding:16px 8px 14px;text-align:center;background:rgba(255,255,255,.05);border:2px solid rgba(160,185,225,.14)}
.day b{display:block;font-size:26px;font-weight:800}.day span{display:block;font-size:20px;margin-top:6px;font-weight:700}
.day i{display:block;height:12px;border-radius:6px;margin:12px 14px 0}
.chips{display:flex;flex-wrap:wrap;gap:12px;margin:4px 0 4px}
.chips span{border:2px solid rgba(160,185,225,.26);border-radius:999px;padding:10px 22px;font-size:25px;font-weight:600;color:#dfe6f2}
.bell{margin-top:22px;display:flex;flex-direction:column;gap:6px;border-left:6px solid #ffd75e;padding:6px 0 6px 22px}
.bell b{font-size:30px;font-weight:800}.bell span{font-size:25px;color:#c9d3e4;line-height:1.35}
/* časovnica */
.tl{position:relative;margin-top:30px;padding-left:0;display:flex;flex-direction:column;gap:20px}
.tl:before{content:"";position:absolute;left:144px;top:30px;bottom:30px;width:4px;border-radius:2px;background:linear-gradient(180deg,#9fc6ff,#ff9a5c)}
.ev{display:grid;grid-template-columns:104px 56px 1fr;align-items:center;gap:14px}
.ev .dt{font-size:28px;font-weight:800;text-align:right;color:#dfe6f2}
.ev .dot{width:36px;height:36px;border-radius:50%%;margin-left:10px;border:6px solid #0e1a33;box-shadow:0 0 0 3px currentColor;background:currentColor}
.ev .bx{background:rgba(17,31,55,.78);border:2px solid rgba(160,185,225,.16);border-radius:22px;padding:18px 24px}
.ev .bx b{display:block;font-size:29px;font-weight:800;line-height:1.1}
.ev .bx span{display:block;font-size:22px;color:#a9b6cc;margin-top:5px;line-height:1.25}
.ev.now .bx{border-color:rgba(255,215,94,.6);background:rgba(255,215,94,.08)}
/* modeli */
.ab{display:grid;grid-template-columns:330px 1fr 112px 92px;align-items:center;gap:16px;padding:12px 10px;border-radius:16px;font-size:25px}
.ab .an{color:#c9d3e4}.ab .at{height:18px;background:rgba(160,185,225,.10);border-radius:9px;overflow:hidden}
.ab .at i{display:block;height:100%%;background:#6b7a95;border-radius:9px}
.ab b{text-align:right;font-weight:700}.ab em{font-style:normal;text-align:right;color:#a9b6cc;font-size:23px}
.ab.me{background:rgba(231,102,36,.14);outline:2px solid rgba(231,102,36,.55)}
.ab.me .an{color:#fff;font-weight:800}.ab.me .at i{background:#ff9a5c}
.abh{display:grid;grid-template-columns:330px 1fr 112px 92px;gap:16px;padding:0 10px 8px;font-size:21px;color:#7f8ca3}
.abh span:nth-child(3),.abh span:nth-child(4){text-align:right}
/* seznam */
.rows{display:flex;flex-direction:column;gap:16px;margin-top:26px}
.row{display:flex;gap:22px;align-items:center;background:rgba(17,31,55,.78);border:2px solid rgba(160,185,225,.16);border-radius:26px;padding:22px 26px}
.row .ic{width:84px;height:84px;border-radius:22px;display:flex;align-items:center;justify-content:center;flex:none}
.row .ic svg{width:48px;height:48px}
.row b{display:block;font-size:34px;font-weight:800;line-height:1.1}
.row span{display:block;font-size:24px;color:#a9b6cc;margin-top:8px;line-height:1.3}
.row em{margin-left:auto;font-style:normal;font-size:21px;font-weight:800;color:#ffd75e;white-space:nowrap;align-self:flex-start;letter-spacing:.06em}
"""

# ikone (SVG, 24 × 24, stroke)
def ic(path, color):
    return (f'<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" '
            f'stroke-linejoin="round">{path}</svg>')

ICONS = {
    "snow": ic('<path d="M12 2v20M4.9 6.5l14.2 11M19.1 6.5L4.9 17.5M9 3.5l3 2.5 3-2.5M9 20.5l3-2.5 3 2.5"/>', "#bfe0ff"),
    "walk": ic('<circle cx="13" cy="4.5" r="2"/><path d="M12.5 8.5l-2.5 4 3 2.5v5M10 12.5l-3 1.5M13 8.5l3 3 3 .5M13 15l3 2.5"/>', "#7fe0a6"),
    "ai": ic('<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3M9.5 14.5l2.5-5 2.5 5M10.3 13h3.4"/>', "#ffd75e"),
    "map": ic('<path d="M3 6.5l6-2.5 6 2.5 6-2.5v13.5l-6 2.5-6-2.5-6 2.5z"/><path d="M9 4v13.5M15 6.5V20"/>', "#9fc6ff"),
    "cam": ic('<rect x="3" y="7" width="18" height="12" rx="3"/><circle cx="12" cy="13" r="3.2"/><path d="M8 7l1.4-2.4h5.2L16 7"/>', "#ff9a5c"),
    "tv": ic('<rect x="2.5" y="4.5" width="19" height="13" rx="2.5"/><path d="M8 21h8M12 17.5V21"/>', "#c4b5fd"),
    "trophy": ic('<path d="M8 4h8v5a4 4 0 0 1-8 0zM8 6H4.5a3 3 0 0 0 3.5 4M16 6h3.5A3 3 0 0 1 16 10M12 13v4M8.5 20h7M10 17h4"/>', "#ffd75e"),
    "doc": ic('<path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6"/>', "#9fc6ff"),
    "sun": ic('<circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>', "#ffd75e"),
    "strato": ic('<path d="M3 17h18M5 13h14M8 9h8M12 3v3M6.5 5.5l1.5 1.5M17.5 5.5L16 7"/>', "#7fe0f0"),
}


def page(body, tag=None, tagcls=""):
    logo = "file://" + os.path.join(ROOT, "icon-512.png")
    top = (f'<div class="top"><img src="{logo}" alt=""><div class="brand"><b>METEOREC</b>'
           f'<span>Rečica ob Savinji</span></div>'
           + (f'<span class="tag {tagcls}">{tag}</span>' if tag else "") + "</div>")
    return (f'<!DOCTYPE html><html lang="sl"><head><meta charset="utf-8"><style>{CSS % {"W": W, "H": H}}</style></head>'
            f'<body>{top}{body}</body></html>')


def foot(url, note="Zunanje meritve postaje IREICA1 in modelske napovedi. Ni uradna napoved: za opozorila velja ARSO."):
    return f'<div class="spacer"></div><div class="foot"><p>{note}</p><span class="url">{url}</span></div>'


# ── kartice ──────────────────────────────────────────────────────────────────────────────────────────────

def card1(d):
    """Vse novo v zadnjem mesecu na eni kartici. Datumi so datumi objave (zgodovina gita: združeni PR-ji)."""
    items = [
        ("24. 11.", "snow", "#9fc6ff", "Snežna karta", "animacija sneženja do +48 h"),
        ("3. 12.", "tv", "#c4b5fd", "Meteorec TV", "stran za televizor"),
        ("8. 12.", "ai", "#ffd75e", "WeatherNext 3", "Googlov AI model, 15 dni po urah"),
        ("8. 12.", "strato", "#7fe0f0", "Stratosfera", "ansambel AIFS ENS, 51 članov"),
        ("12. 12.", "cam", "#ff9a5c", "Vremenska kamera", "slika doline in časovni zdrs"),
        ("13. 12.", "ai", "#ffd75e", "Model MTR", "pas P10–P90, umerjen po sezoni"),
        ("13. 12.", "doc", "#9fc6ff", "Jug ogrel dolino", "članek z animacijo, 40 sekund"),
        ("15. 12.", "sun", "#ffd75e", "Najkrajši dan", "sonce v dolini, članek z animacijo"),
        ("19. 12.", "map", "#9fc6ff", "Modelske karte", "relief, gladkejši izris, izolinije"),
        ("21. 12.", "snow", "#7fe0a6", "Bel božič", "verjetnost snežne odeje na Rečici"),
        ("21. 12.", "walk", "#7fe0a6", "Vreme za sprehod", "najboljša ura dneva za pot"),
        ("21. 12.", "trophy", "#7fe0a6", "Prehiti model", "kartica vaše sezone za deljenje"),
    ]
    cells = "".join(
        f'<div class="it{" nw" if dt == "21. 12." else ""}"><span class="dt" style="color:{col}">{dt}</span>'
        f'<div class="ic2">{ICONS[ic_]}</div><div><b>{t}</b><span>{sub}</span></div></div>'
        for dt, ic_, col, t, sub in items)
    body = ('<p class="kick">Zadnji mesec na strani</p>'
            '<h1>Vse <em>novo</em> na Meteorecu</h1>'
            f'<p class="lead" style="font-size:27px;margin-top:14px">Dvanajst novosti od 24. novembra do danes.</p>'
            f'<div class="all">{cells}</div>' + foot("meteorec.si"))
    return page(body, "DECEMBER 2026")


def card2(d):
    n, allm = d["bel_n"], d["bel_all"]
    pct = round(100 * n / allm)
    col = "#7fe0a6" if pct < 25 else "#ffd75e" if pct < 60 else "#9fc6ff"
    circ = 2 * 3.14159265 * 120
    ring = (f'<svg viewBox="0 0 300 300" width="300" height="300"><circle cx="150" cy="150" r="120" fill="none" '
            f'stroke="rgba(160,185,225,.16)" stroke-width="26"/><circle cx="150" cy="150" r="120" fill="none" stroke="{col}" '
            f'stroke-width="26" stroke-linecap="round" stroke-dasharray="{circ * pct / 100:.1f} {circ:.1f}" '
            f'transform="rotate(-90 150 150)"/></svg>')
    dots = "".join('<i style="background:{c};border-color:{c}"></i>'.format(c="#bfe0ff") if k < n else "<i></i>"
                   for k in range(allm))
    gg, lu = d["hist"]["gg"], d["hist"]["luce"]
    verdict = d["verdict"]
    body = ('<p class="kick">Nova stran · 24., 25. in 26. december</p>'
            '<h1>Bo na Rečici <em>bel božič?</em></h1>'
            f'<p class="lead">Vsak od {allm} napovednih scenarijev (ECMWF in GFS) pove, ali bo ob 7. uri na tleh vsaj 1{NB}cm snega.</p>'
            f'<div class="ringwrap"><div class="ring">{ring}<div class="v"><b style="color:{col}">{pct}{NB}%</b><span>{n} od {allm}</span></div></div>'
            f'<div class="facts"><div><b>{verdict}</b></div>'
            f'<div>Na božič <b>{d["bel_tmin"]} do {d["bel_tmax"]}{NB}°C</b></div>'
            f'<div>Posodobljeno {d["bel_upd"]}</div></div></div>'
            f'<div class="panel"><div class="ph"><span><b>Vsaka pika je en scenarij</b> · polna = sneg</span></div>'
            f'<div class="dotsrow">{dots}</div></div>'
            f'<div class="panel"><div class="ph"><span><b>Kako je bilo prejšnja leta</b> · snežna odeja ≥ 1{NB}cm na božič</span></div>'
            f'<div class="hist"><div><b>{gg[0]} od {gg[1]}</b><span>Gornji Grad, 428{NB}m</span></div>'
            f'<div><b>{lu[0]} od {lu[1]}</b><span>Luče</span></div></div></div>'
            + foot("meteorec.si/bela-recica",
                   "Modelski približek, delež scenarijev ni umerjena verjetnost. Zgodovina: postaji ARSO Gornji Grad in Luče; "
                   "vir: Agencija Republike Slovenije za okolje."))
    return page(body, "NOVO")


def card3(d):
    lvl_col = {"odlično": "#7fe0a6", "dobro": "#b7e07f", "zahtevno": "#ffb35c", "neprimerno": "#ff7b72"}
    okno = d["sp_okno"].replace("–", f"{NB}–{NB}")
    t0, t1 = d["sp_t0"], d["sp_t1"]
    days = d["sp_days"]
    row = "".join(f'<div class="day"><b>{n}</b><span style="color:{lvl_col[l]}">{l}</span><i style="background:{lvl_col[l]}"></i></div>'
                  for n, l in days)
    body = ('<p class="kick">Nova stran · vsak dan sproti</p>'
            '<h1>Kdaj je najlepše <em>iti ven?</em></h1>'
            '<p class="lead">Šest vremenskih dejavnikov v eni oceni, stran pa poišče najboljše okno dneva.</p>'
            f'<div class="win"><small>NAJBOLJŠE OKNO · JUTRI, {d["sp_date"].replace(" ", NB)}</small><div class="t c-gr">{okno}</div>'
            f'<p>Občutena temperatura {t0} do {t1}{NB}°C, veter do {d["sp_wind"]}{NB}km/h, {d["sp_rain"]}.</p></div>'
            f'<div class="panel"><div class="ph"><span><b>Naslednjih 5 dni</b></span></div><div class="days">{row}</div></div>'
            '<div class="chips" style="margin-top:22px">'
            '<span>dež</span><span>nevihta</span><span>veter</span><span>občutena temperatura</span><span>spolzka tla</span><span>megla</span></div>'
            '<div class="bell"><b>Opozorilo na telefon</b><span>Sami izberete raven in dan: obvestilo pride enkrat, ko ocena ustreza.</span></div>'
            + foot("meteorec.si/vreme-za-sprehod",
                   "Modelska napoved Open-Meteo za Rečico, ne meritev. Pripomoček, ne varnostna garancija; za gore velja ARSO."))
    return page(body, "NOVO")


def card4(d):
    me = next(r for r in d["ai"] if r[3])
    mx = max(r[1] for r in d["ai"])
    bars = "".join(
        f'<div class="ab{" me" if r[3] else ""}"><span class="an">{"Google " if r[3] else ""}{r[0] if not r[3] else "WeatherNext 3"}</span>'
        f'<span class="at"><i style="width:{100 * r[1] / mx:.0f}%"></i></span><b>±{num(r[1])}{NB}°C</b><em>{num(r[2])}{NB}°C</em></div>'
        for r in d["ai"])
    body = ('<p class="kick">Preverba · napoved dan prej</p>'
            '<h1>Googlov AI model <em>proti meritvi</em></h1>'
            f'<p class="lead">WeatherNext 3 je od decembra na Meteorecu: 15 dni po urah, 64 različic vremena. Koliko se je zmotil za naslednji dan? '
            f'Isti {d["ai_n"]} dni za vse modele.</p>'
            f'<div class="big"><div><b class="c-or">±{num(me[1])}{NB}°C</b><span>najvišja temperatura</span></div>'
            f'<div><b class="c-bl">±{num(me[2])}{NB}°C</b><span>najnižja temperatura</span></div></div>'
            '<div class="panel"><div class="abh"><span>model</span><span></span><span>najvišja</span><span>najnižja</span></div>'
            + bars + '</div>'
            + foot("meteorec.si/weathernext",
                   "<b>Eksperimentalni podatki</b>, niso validirani za rabo v praksi. Za opozorila velja ARSO. "
                   "Podatki: © Google LLC, WeatherNext 3."))
    return page(body, "NOVO")


RENDER_JS = r"""
const { chromium } = require('playwright');
(async () => {
  const jobs = JSON.parse(process.argv[1]);
  const b = await chromium.launch();
  for (const [src, out, w, h] of jobs) {
    const pg = await b.newPage({ viewport: { width: w, height: h } });
    await pg.goto('file://' + src);
    await pg.evaluate(() => document.fonts.ready);
    const over = await pg.evaluate(() => {
      const f = document.querySelector('.foot');
      return f ? Math.ceil(f.getBoundingClientRect().bottom) - innerHeight + 40 : 0;
    });
    if (over > 0) { console.error(`${src}: vsebina sega ${over} px čez rob`); process.exit(2); }
    await pg.screenshot({ path: out, type: 'png' });
    await pg.close();
  }
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "docs", "fb-kartice-2026-12"))
    a = ap.parse_args()
    d = collect()
    src = tempfile.mkdtemp(prefix="novosti-cards-")
    os.makedirs(a.out_dir, exist_ok=True)
    jobs = []
    for i, fn in enumerate((card1, card2, card3, card4), 1):
        p = os.path.join(src, f"novosti-{i}.html")
        open(p, "w", encoding="utf-8").write(fn(d))
        jobs.append([p, os.path.join(os.path.abspath(a.out_dir), f"novosti-{i}.png"), W, H])
    env = dict(os.environ)
    try:
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        env["NODE_PATH"] = root + (os.pathsep + env["NODE_PATH"] if env.get("NODE_PATH") else "")
    except OSError:
        pass
    subprocess.run(["node", "-e", RENDER_JS, json.dumps(jobs)], check=True, env=env)
    for j in jobs:
        print("✓", os.path.relpath(j[1], ROOT))


if __name__ == "__main__":
    main()
