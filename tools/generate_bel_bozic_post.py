#!/usr/bin/env python3
"""
tools/generate_bel_bozic_post.py -- »Božič bo letos bel? 😅« (15. 12. 2026).

Ročni podatkovni članek, nadaljevanje članka »Bel božič v Savinjski dolini: kako pogost je?« (27. 10.), ki je pisal,
naj napoved spremljamo približno teden dni pred božičem. Vse številke so izračunane iz posnetka data/bel-bozic-1215.json
(tools/bel_bozic_data.py: ECMWF IFS ENS in HRES, odprti podatki 0,25°, zadnjih pet tekov ob 00 in 12 UTC), iz history.json
(postaja IREICA1, samo zunanja polja) in iz arhiva ARSO za Črnivec (data/crnivec-arso.json).
Strukturo zgodbe varujejo assert-i: če se napoved obrne (npr. sneg v dolini postane verjeten), generator pade --
članek je treba prenoviti, ne zaobiti asserta.

Članek je posnetek na dan objave. Postaja IREICA1 snega ne meri; notranjih meritev članek ne uporablja (glej CLAUDE.md).
Meja dež/sneg je naša poenostavitev (isto pravilo kot v člankih 9., 12. in 21. 11.), 1 mm padavin = 1 cm snega.

NASLOV: naročilo je bilo »Božič bo letos bel 😅«. Podatki trditve v dolini ne podpirajo (sneg ob Rečici pokaže 4 % članov
ansambla), zato je naslov vprašanje; navodila (docs/slog-pisanja.md) prepovedujejo naslove, ki jih besedilo ne izpolni.
Za izvirno obliko spremeni samo konstanto TITLE.

Usage:
    python3 tools/bel_bozic_data.py                      # osveži posnetek (omrežje)
    python3 tools/generate_bel_bozic_post.py [--dry-run] [--text] [--wire] [--force]
"""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from generate_slane_se_ni_post import STYLE as BASE_STYLE, num, fig, tiles, legend  # noqa: E402  (skupni pomočniki, ne podvojeni)

STYLE = BASE_STYLE.replace("</style>", ".sg-m{fill:var(--muted)}.sg-i{fill:var(--text)}.sg-g{stroke:var(--card-border)}"
    ".tn-wrap{overflow-x:auto;margin:.2rem 0 .6rem}.tn-tbl{border-collapse:collapse;width:100%;min-width:420px;font-size:.9rem;font-variant-numeric:tabular-nums}"
    ".tn-tbl th,.tn-tbl td{padding:.45rem .6rem;border-bottom:1px solid var(--card-border);text-align:right;color:var(--text)}"
    ".tn-tbl th:first-child,.tn-tbl td:first-child{text-align:left}.tn-tbl th{font-weight:600;color:var(--muted);font-size:.8rem}"
    ".tn-tbl .tn-hit{color:#93c5fd;font-weight:600}.tn-photo-v{max-width:420px;margin-left:auto;margin-right:auto}</style>")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "bel-bozic-1215.json")
HISTORY = os.path.join(ROOT, "history.json")
CRNIVEC = os.path.join(ROOT, "data", "crnivec-arso.json")
SLUG = "bozic-bo-letos-bel-ecmwf-1215"
TITLE = "Božič bo letos bel? 😅"
OG_TITLE = "Božič bo letos\nbel?"            # slika OG brez emojija (pisava ga ne izriše)
TEXT_OUT = os.path.join(ROOT, "docs", "lektura-bel-bozic.txt")
NBSP = " "
LINK = 'style="color:var(--blue)"'
PHOTO = ("sneg-prihodnji-teden-sreda-cetrtek-1121", "foto-1.jpg", 880, 1318)   # Filipova arhivska fotografija, že v repozitoriju

DAYS = ["2026-12-24", "2026-12-25", "2026-12-26"]
DAY_S = {"2026-12-24": "24. 12.", "2026-12-25": "25. 12.", "2026-12-26": "26. 12."}
TGS = ["valley", "model", "1000"]
# barve iz preverjene palete semaforja (isti vrstni red kot na /tocnost-napovedi/: sosednji pari so preizkušeni)
COL = {"valley": "#3987e5", "model": "#d55181", "1000": "#9085e9"}


def a(href, text):
    return f'<a href="{href}" {LINK}>{text}</a>'


def nbsp(s):
    return re.sub(r"(\d) (°C|%|mm|cm|m\b|UTC)", lambda m: m.group(1) + NBSP + m.group(2), s)


def pc(x):
    return f"{x}{NBSP}%"


def of_n(p, n):
    """Delež p (%) iz n članov -> »2 od 50 članov«."""
    k = round(p * n / 100.0)
    return f"{k} od {n} članov"


def run_label(init):
    t = datetime.datetime.fromisoformat(init)
    return f"{t.day}. {t.month}. ob {t:%H} UTC"


# ───────────────────────── podatki ─────────────────────────

class Snap:
    def __init__(self):
        self.S = json.load(open(DATA, encoding="utf-8"))
        self.runs = self.S["runs"]            # najnovejši tek je prvi
        self.last = self.runs[0]
        self.elevs = self.S["elevs"]

    def ens(self, tg, run=None):
        return (run or self.last)["ens"][tg]

    def day(self, tg, day, run=None):
        return self.ens(tg, run)["days"][day]

    def tri(self, tg, run=None):
        return self.ens(tg, run)["tri_dni"]

    def hres(self, tg, day, run=None):
        return (run or self.last)["hres"][tg]["days"][day]


def base_rates():
    """Zgodovinska primerjava iz meritev (isto merilo kot v članku z 27. 10.): hladen padavinski dan 24.-26. 12. v Rečici
    in snežna odeja ≥ 1 cm na božični dan na Črnivcu (ARSO)."""
    H = json.load(open(HISTORY, encoding="utf-8"))
    H = H.get("days", H)
    rec = []
    for y in range(2019, 2026):
        hit = False
        for d in (24, 25, 26):
            r = H.get(f"{y}-12-{d}")
            assert r and r.get("src") != "era5", (y, d)       # samo meritve postaje
            if (r.get("precipTotal") or 0) >= 0.2 and r.get("tempAvg") is not None and r["tempAvg"] <= 1.0:
                hit = True
        rec.append((y, hit))
    cr = json.load(open(CRNIVEC, encoding="utf-8"))
    byd = {row[0]: row for row in cr["days"]}
    cro = []
    for y in range(2021, 2026):
        row = byd.get(f"{y}-12-25")
        assert row and row[1] is not None, y
        cro.append((y, row[1] >= 1))
    return rec, cro


# ───────────────────────── grafi (inline SVG) ─────────────────────────

def fig_days(S):
    """Delež članov z vsaj 1 cm snega: tri višine × trije dnevi in vsi trije dnevi skupaj."""
    groups = [(DAY_S[d], lambda tg, d=d: S.day(tg, d)["cm1"]) for d in DAYS] + [("24.–26. 12.", lambda tg: S.tri(tg)["cm1"])]
    lx, x0, x1 = 100, 108, 368
    bh, gap, ggap = 15, 3, 14
    gh = 3 * bh + 2 * gap
    H = 8 + len(groups) * (gh + ggap) + 22
    X = lambda v: x0 + v / 100.0 * (x1 - x0)
    out = [f'<svg viewBox="0 0 460 {H}" role="img" aria-label="{{ARIA}}" font-family="Inter,sans-serif">']
    for v in (0, 25, 50, 75, 100):
        out.append(f'<line x1="{X(v):.1f}" y1="4" x2="{X(v):.1f}" y2="{H - 20}" class="sg-g" stroke-width="1"/>')
        out.append(f'<text x="{X(v):.1f}" y="{H - 5}" text-anchor="middle" font-size="12" class="sg-m">{v}{NBSP}%</text>')
    aria = []
    for k, (name, fn) in enumerate(groups):
        y0 = 8 + k * (gh + ggap)
        out.append(f'<text x="{lx}" y="{y0 + gh / 2 + 4:.1f}" text-anchor="end" font-size="13" font-weight="600" class="sg-i">{name}</text>')
        vals = []
        for j, tg in enumerate(TGS):
            v = fn(tg)
            vals.append(v)
            y = y0 + j * (bh + gap)
            if v > 0:
                out.append(f'<rect x="{x0}" y="{y}" width="{max(X(v) - x0, 2):.1f}" height="{bh}" rx="2" fill="{COL[tg]}"/>')
            out.append(f'<text x="{X(v) + 6:.1f}" y="{y + 12}" font-size="12" font-weight="600" class="sg-i">{v}{NBSP}%</text>')
        aria.append(f"{name}: dolina {vals[0]} %, okoli 620 m {vals[1]} %, okoli 1000 m {vals[2]} %")
    out.append("</svg>")
    return "".join(out).replace("{ARIA}", "Delež članov ansambla z vsaj 1 cm snega. " + "; ".join(aria))


def fig_runs(S):
    """Delež članov z vsaj 1 cm snega med 24. in 26. 12. v petih zaporednih tekih."""
    runs = list(reversed(S.runs))                      # od najstarejšega
    W, H = 480, 236
    px0, px1, py0, py1 = 52, 392, 18, 176
    ymax = 70.0
    X = lambda i: px0 + i * (px1 - px0) / (len(runs) - 1)
    Y = lambda v: py1 - v / ymax * (py1 - py0)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{{ARIA}}" font-family="Inter,sans-serif">']
    for v in (0, 20, 40, 60):
        out.append(f'<line x1="{px0}" y1="{Y(v):.1f}" x2="{px1}" y2="{Y(v):.1f}" class="sg-g" stroke-width="1"/>')
        out.append(f'<text x="{px0 - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="12" class="sg-m">{v}{NBSP}%</text>')
    aria = []
    place = {"1000": -9, "model": 17, "valley": 17}      # navpični odmik oznake vrednosti od točke
    for tg in TGS:
        vals = [S.tri(tg, r)["cm1"] for r in runs]
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{COL[tg]}" stroke-width="2.2" stroke-linejoin="round"/>')
        for i, v in enumerate(vals):
            out.append(f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="3.6" fill="{COL[tg]}"/>')
            out.append(f'<text x="{X(i):.1f}" y="{Y(v) + place[tg]:.1f}" text-anchor="middle" font-size="12" font-weight="600" class="sg-i">{v}</text>')
        name = {"valley": "dolina", "model": "okoli 620 m", "1000": "okoli 1000 m"}[tg]
        out.append(f'<text x="{px1 + 12}" y="{Y(vals[-1]) + 4:.1f}" font-size="12" font-weight="600" fill="{COL[tg]}">{name}</text>')
        aria.append(f"{name}: " + ", ".join(str(v) for v in vals) + " %")
    for i, r in enumerate(runs):
        t = datetime.datetime.fromisoformat(r["init"])
        out.append(f'<text x="{X(i):.1f}" y="{py1 + 20}" text-anchor="middle" font-size="12" class="sg-i">{t.day}. {t.month}.</text>')
        out.append(f'<text x="{X(i):.1f}" y="{py1 + 35}" text-anchor="middle" font-size="12" class="sg-m">{t:%H} UTC</text>')
    out.append("</svg>")
    return "".join(out).replace("{ARIA}", "Delež članov ansambla z vsaj 1 cm snega med 24. in 26. decembrom po tekih od 13. 12. ob 00 UTC do 15. 12. ob 00 UTC. " + "; ".join(aria))


def table_hres(S):
    rows = []
    for r in reversed(S.runs):
        cells = []
        hit = False
        for d in DAYS:
            v = S.hres("valley", d, r)
            cm, mm = v["cm50"], v["mm50"]
            hit = hit or cm >= 1
            cells.append(f'<td class="{"tn-hit" if cm >= 1 else ""}">{num(cm, 1)}{NBSP}cm</td>')
        rows.append(f'<tr><th scope="row">{run_label(r["init"])}</th>{"".join(cells)}</tr>')
    head = "".join(f'<th scope="col">{DAY_S[d]}</th>' for d in DAYS)
    return (f'<div class="tn-wrap"><table class="tn-tbl"><caption class="vs-note" style="text-align:left;caption-side:top;margin:0 0 .4rem">'
            f'Deterministični tek ECMWF (HRES): napovedan sneg v Rečici (366{NBSP}m)</caption>'
            f'<thead><tr><th scope="col">Tek</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


# ───────────────────────── članek ─────────────────────────

def build_article(S):
    L = S.last
    assert L["init"] == "2026-12-15T00" and S.S["fetched_at"].startswith("2026-12-15"), "posnetek ni z dne 15. 12."
    n = L["ens_n"]
    assert n == 50, n
    assert len(S.runs) == 5 and [r["init"] for r in S.runs][-1] == "2026-12-13T00"

    v25, v24, v26 = (S.day("valley", d) for d in ("2026-12-25", "2026-12-24", "2026-12-26"))
    m25, k25 = S.day("model", "2026-12-25"), S.day("1000", "2026-12-25")
    t_v, t_m, t_k = S.tri("valley"), S.tri("model"), S.tri("1000")
    # trditve zgodbe
    assert v25["cm1"] <= 10 and t_v["cm1"] <= 25, "v dolini je sneg na božič že verjeten: članek je treba prenoviti"
    assert 30 <= t_m["cm1"] <= 60 and 40 <= t_k["cm1"] <= 70, (t_m["cm1"], t_k["cm1"])
    assert m25["cm1"] > v25["cm1"] and k25["cm1"] >= m25["cm1"]
    for d in DAYS:
        h = S.hres("valley", d)
        assert h["cm50"] < 0.5 and h["mm50"] < 1.0, ("HRES ni več suh", d, h)     # »skoraj brez padavin«
    old = S.runs[-1]
    assert S.hres("valley", "2026-12-25", old)["cm50"] >= 1 and S.hres("valley", "2026-12-26", old)["cm50"] >= 1, "tek 13. 12. ob 00 UTC ne kaže več snega"
    for r in S.runs[:-1]:
        assert max(S.hres("valley", d, r)["cm50"] for d in DAYS) < 0.5, "poznejši HRES teki niso več (skoraj) suhi"
    runs_v = [S.tri("valley", r)["cm1"] for r in S.runs]
    assert min(runs_v) >= 10 and max(runs_v) <= 25, runs_v           # »stabilno 14–22 %«
    z_exact = S.S["model_elev_m"]
    assert 550 <= z_exact <= 700, z_exact
    corr = 0.65 * (z_exact - 366) / 100.0
    z_model = int(round(z_exact / 10.0)) * 10        # višina je izračunana iz tlaka (±50 m), zato je zaokrožena
    assert 1.4 <= corr <= 2.0, corr

    rec, cro = base_rates()
    rec_hits = [y for y, h in rec if h]
    cro_hits = [y for y, h in cro if h]
    assert rec_hits == [2021, 2025] and len(rec) == 7, rec_hits        # kot v članku z 27. 10.
    assert cro_hits == [2024, 2025] and len(cro) == 5, cro_hits
    cold_any = t_v["cold_any"]
    assert cold_any is not None and 10 <= cold_any <= 35, cold_any

    prior = open(os.path.join(ROOT, "blog", "bela-bozic-zgornja-savinjska-dolina-1027.html"), encoding="utf-8").read()
    assert "Ali bo letos bel božič?" in prior and "teden dni pred božičem" in prior

    t13 = S.hres("valley", "2026-12-25", old), S.hres("valley", "2026-12-26", old)
    later_max = max(S.hres("valley", d, r)["cm50"] for r in S.runs[:-1] for d in DAYS)
    ph, pw, pwh = PHOTO[1], PHOTO[2], PHOTO[3]

    lead = (f"V Rečici je bel božič po današnjem teku ECMWF malo verjeten: vsaj 1 cm novega snega 25. decembra pokaže {of_n(v25['cm1'], n)} ansambla "
            f"({pc(v25['cm1'])}), deterministični tek pa je tisti dan skoraj suh. Na višinah je drugače: okoli 1000 m sneg med 24. in 26. decembrom pokaže "
            f"več kot polovica članov ({pc(t_k['cm1'])}).")

    p1 = [
        "<strong>Kratek odgovor:</strong> bel božič je mogoč, a v dolini ni najverjetnejši scenarij. Pogledal sem zadnji tek ECMWF, ki je danes na voljo "
        f"(15. 12. ob 00 UTC): {n} članov ansambla in deterministični tek (HRES). Za vsak član sem izračunal, koliko snega bi padlo na treh višinah: v Rečici "
        f"na višini postaje (366 m), na višini, ki jo model sam vidi pod postajo (okoli {z_model} m), in na 1000 m.",
        tiles([
            (pc(v25["cm1"]), "", f"članov ansambla ima na božični dan v Rečici vsaj 1 cm snega ({of_n(v25['cm1'], n)})", False),
            (pc(t_v["cm1"]), "", "isto v kateri koli od dni 24.–26. 12. v Rečici", False),
            (pc(t_m["cm1"]), "", f"isto okoli {z_model} m (višina, na kateri model vidi površje)", False),
            (pc(t_k["cm1"]), "", "isto okoli 1000 m", True),
        ]),
        "Štejem samo sneg, ki pade. Da bi bil božič v dolini res bel, bi moral sneg tudi obležati, zato je to zgornja ocena, ne napoved snežne odeje.",
        (f'<figure class="post-photo tn-photo-v"><img src="/img/blog/{PHOTO[0]}/{ph}" alt="Cesta, prekrita s snegom, med zasnežennimi smrekami; v daljavi stoji oseba, nizko sonce obarva krošnje oranžno." '
         f'width="{pw}" height="{pwh}" loading="lazy"><figcaption>Arhivska fotografija (20. 1. 2019), ilustracija: ne prikazuje letošnjega snega. Foto: Filip Eremita.</figcaption></figure>'),
    ]

    p2 = [
        f"Odprti podatki ECMWF so na mreži 0,25° (celica meri približno 28 × 20 km). Za Rečico je to mešanica doline in grebenov Kamniško-Savinjskih Alp: iz tlaka "
        f"sem izračunal, da model tam vidi površje na okoli {z_model} m, postaja pa stoji na 366 m. Zrak je zato v modelu približno {num(corr, 1)}{NBSP}°C hladnejši, "
        "kot je v dolini, in se prej približa meji za sneg.",
        f"Na zemljevidih, ki kažejo neposreden izhod modela, je zato sneg videti verjetnejši, kot bo v dolini: okoli {z_model} m ga na božični dan pokaže {pc(m25['cm1'])} članov, v dolini {pc(v25['cm1'])}.",
        fig("Delež članov ansambla z vsaj 1 cm snega", fig_days(S) + legend([("dolina (366 m)", COL["valley"], ""), (f"okoli {z_model} m (višina celice)", COL["model"], ""), ("okoli 1000 m", COL["1000"], "")]),
            "Vsak stolpec je delež od 50 članov ansambla ECMWF (tek 15. 12. ob 00 UTC), pri katerih sneg v tem dnevu (po UTC) preseže 1 cm. Zadnja skupina šteje člane, "
            "ki imajo 1 cm snega v katerem koli od treh dni."),
        "Deterministični tek (HRES) je 24., 25. in 26. decembra v Rečici skoraj brez padavin (do 0,1 mm na dan), zato snega za božič tam ne boste videli. "
        "Možnost sneženja pokaže šele ansambel: del članov ima padavine in dovolj hladen zrak. Če ste sneg videli na kakšnem zemljevidu, preverite, za kateri tek gre in ali je to deterministični tek ali ansambel.",
    ]

    p3 = [
        f"Deterministični tek je v petih zaporednih tekih pokazal sneg v dolini samo enkrat: tek 13. 12. ob 00 UTC je za božič in štefanovo napovedal "
        f"{num(t13[0]['cm50'], 1)} in {num(t13[1]['cm50'], 1)}{NBSP}cm. Naslednji teki so suhi ali skoraj suhi (največ {num(later_max, 1)}{NBSP}cm). "
        f"Ansambel je ves ta čas pokazal podobno: v dolini {min(runs_v)}–{max(runs_v)}{NBSP}% članov s snegom med 24. in 26. decembrom.",
        fig("Delež članov z vsaj 1 cm snega med 24. in 26. 12., po tekih", fig_runs(S),
            "Teki ob 00 in 12 UTC (lokalni čas je UTC + 1 h). Tek ob 12 UTC danes izide šele zvečer in številke se lahko spremenijo."),
        table_hres(S),
        "Za napoved na deset dni je to pričakovano: posamezen tek preskakuje, ansambel pa pove, kako negotovo je. Za presojo je zanesljivejši ansambel, "
        "in njegova ocena za dolino se je v petih tekih le malo spremenila.",
    ]

    p4 = [
        f"Za primerjavo: na postaji IREICA1 je bil od 2019 do 2025 hladen padavinski dan (vsaj 0,2 mm padavin in povprečna temperatura do 1 °C) med 24. in 26. decembrom "
        f"v {len(rec_hits)} od {len(rec)} let ({' in '.join(str(y) for y in rec_hits)}). Na Črnivcu (848 m) je ARSO na božični dan izmeril vsaj 1 cm snežne odeje "
        f"v {len(cro_hits)} od {len(cro)} let ({' in '.join(str(y) for y in cro_hits)}). (Vir: Agencija Republike Slovenije za okolje.)",
        f"Ansambel ima tak hladen padavinski dan v Rečici v kateri koli od treh dni pri {of_n(cold_any, n)} ({pc(cold_any)}). To je isti red velikosti kot običajno tveganje "
        f"({len(rec_hits)} od {len(rec)} let, torej {round(100 * len(rec_hits) / len(rec))}{NBSP}%; vzorec je majhen), ne nad njim. Podrobnosti po letih so v članku "
        + a("/blog/bela-bozic-zgornja-savinjska-dolina-1027.html", "Bel božič v Savinjski dolini: kako pogost je?") + ".",
    ]

    omej = [
        "<ul>"
        "<li><strong>Deset dni vnaprej je negotovo.</strong> Ansambel pokaže razpon možnosti, ni pa verjetnost v strogem smislu: 50 članov je majhen vzorec, model pa se lahko sistematično moti.</li>"
        "<li><strong>Sneg, ki pade, ni sneg, ki obleži.</strong> Izračun ne pozna temperature tal, dežja po snegu in taljenja. Postaja IREICA1 snega ne meri.</li>"
        f"<li><strong>Višina je popravljena z gradientom.</strong> Temperaturo modela sem premaknil za 0,65 °C na 100 m (v dolini {num(corr, 1)}{NBSP}°C toplejše). Ob temperaturni inverziji je v dolini hladneje, kot to ocenjuje izračun.</li>"
        "<li><strong>Meja dež/sneg je moja poenostavitev:</strong> pri 0,5 °C ali manj je vsa padavina sneg, pri 2,5 °C ali več dež, vmes delež pada. 1 mm padavin štejem kot 1 cm snega. Izračun uporablja 6-urna okna: okno z manj kot 0,6 mm padavin štejem za suho, sicer pa za temperaturo vzamem sredino med najnižjo in najvišjo vrednostjo v oknu.</li>"
        "<li><strong>Samo en vir.</strong> Pogledal sem samo ECMWF (odprti podatki IFS), drugih ansamblov (GEFS, ICON-EPS) nisem primerjal.</li>"
        "<li><strong>To ni uradno opozorilo ali napoved.</strong> Za ukrepanje veljata ARSO in URSZR.</li>"
        "</ul>",
    ]

    p6 = [
        "Za božič še ni smiselno načrtovati po snegu. Bolj uporabna bo napoved od približno 23. decembra naprej, ko božič pride v doseg kratkoročnih modelov: "
        + a("/zima/snezna-karta/", "snežna karta") + " (ICON-D2, do 48 ur vnaprej) pokaže, kje sneži po urah, " + a("/zima/meja-snezenja/", "meja sneženja") + " pa do katere višine sneži v dolini. "
        "Višje lege spremljajte na strani " + a("/vreme-v-gorah/", "Vreme v gorah") + ".",
        "Članek je posnetek z dne 15. 12. 2026: ob novem teku se številke spremenijo.",
        '<p class="vs-note" style="margin-top:1.5rem"><strong>Uporaba vsebine:</strong> Besedilo, grafe in podatke lahko povzemate samo z '
        'navedbo avtorja (Filip Eremita, Meteorec) in neposredno povezavo na ta članek. Za prepis ali vdelavo grafov in izračunov se '
        'predhodno dogovorite z avtorjem.</p>',
    ]

    desc = (f"Ansambel ECMWF pokaže sneg na božični dan v Rečici pri {pc(v25['cm1'])} članov, okoli 1000 m pri {pc(k25['cm1'])}. Zakaj je napoved na deset dni negotova.")
    assert len(desc) <= 160, len(desc)
    assert len(TITLE) <= 60
    sections = [
        {"label": "01 — odgovor", "heading": "V dolini malo verjetno, na višinah možno", "id": "odgovor", "paragraphs": p1},
        {"label": "02 — zemljevid", "heading": "Zakaj je na zemljevidu videti več snega kot v dolini", "id": "zemljevid", "paragraphs": p2},
        {"label": "03 — stabilnost", "heading": "Posamezen tek skače, ansambel ostaja enak", "id": "teki", "paragraphs": p3},
        {"label": "04 — običajno", "heading": "Kako redek je bel božič?", "id": "obicajno", "paragraphs": p4},
        {"label": "05 — omejitve", "heading": "Česa izračun ne pove?", "id": "omejitve", "paragraphs": omej},
        {"label": "06 — praktično", "heading": "Kdaj bo napoved bolj zanesljiva", "id": "prakticno", "paragraphs": p6},
    ]
    lead = nbsp(lead)
    for sec in sections:
        sec["paragraphs"] = [x if ("<svg" in x or "<script" in x or "<table" in x or "<figure" in x) else nbsp(x) for x in sec["paragraphs"]]
    return {
        "title": TITLE, "meta_description": desc,
        "tags": ["božič", "sneg", "ECMWF", "napoved", "december", "dolina"],
        "section_label": "Podatkovna analiza", "og_photo": "misty-valley", "og_accent_hex": "#93c5fd",
        "lead": lead, "sections": sections, "callout": None,
        "sources_note": ("Viri: ECMWF IFS ENS in HRES, odprti podatki 0,25° (CC BY 4.0), teki od 13. 12. ob 00 UTC do 15. 12. ob 00 UTC 2026; "
                         "meritve postaje IREICA1 (zunanji senzor) in opazovanja ARSO na Črnivcu (Vir: Agencija Republike Slovenije za okolje). "
                         "Izračun snega in popravek na višino: Meteorec. Podatki posnetka: data/bel-bozic-1215.json."),
    }


def plain_text(article):
    def clean(h):
        h = re.sub(r"<script.*?</script>", "", h, flags=re.S)
        h = re.sub(r"<svg.*?</svg>", "", h, flags=re.S)
        h = re.sub(r"<style.*?</style>", "", h, flags=re.S)
        h = re.sub(r"</?(h3|h4|figcaption|caption|li|p|div|b|tr|table)[^>]*>", "\n", h)
        h = re.sub(r"</t[dh]>", " | ", h)
        h = re.sub(r"<[^>]+>", "", h)
        h = h.replace("&shy;", "").replace("&lt;", "<").replace(NBSP, " ")
        h = re.sub(r"[ \t]+\n", "\n", h)
        return re.sub(r"\n{3,}", "\n\n", h).strip()
    out = [article["title"], "", "META OPIS: " + article["meta_description"], "", "UVOD", clean(article["lead"]), ""]
    for s in article["sections"]:
        out += [f'{s["label"].upper()} -- {s["heading"]}', ""]
        for p in s["paragraphs"]:
            c = clean(p)
            if c:
                out += [c, ""]
    out += ["VIRI", clean(article["sources_note"])]
    return "\n".join(out) + "\n"


def main():
    dry, wire, force = "--dry-run" in sys.argv, "--wire" in sys.argv, "--force" in sys.argv
    article = build_article(Snap())
    if "--text" in sys.argv:
        open(TEXT_OUT, "w", encoding="utf-8").write(plain_text(article))
        print("✓ besedilo za lekturo:", os.path.relpath(TEXT_OUT, ROOT))
    if dry:
        print(plain_text(article))
        return
    path = os.path.join(ROOT, "blog", f"{SLUG}.html")
    if os.path.exists(path) and not force:
        print(f"blog/{SLUG}.html že obstaja -- brez ponovne objave (--force za prepis).")
        return
    import generate_forecast_test_post as ftp
    today = datetime.date.today()
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    ftp.TODAY = today.isoformat()
    slug, html, entry, og_meta = ftp.build_html(
        article, today.year, today.month, now_utc, slug=SLUG, back=("/blog/", "← Vsi članki"),
        og_title=OG_TITLE, meta_note="podatkovna analiza",
        nav_label="O postaji", nav_href="/o-postaji.html")
    lead = f'<p class="lead">{article["lead"]}</p>'
    assert html.count(lead) == 1, "uvoda ni mogoče najti za vstavitev sloga"
    html = html.replace(lead, STYLE + "\n" + lead, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ zapisano: blog/{slug}.html ({round(len(html) / 1024)} kB)")
    if wire or "--og" in sys.argv:
        try:
            from generate_og_images import make_og
            make_og({"slug": slug, **og_meta})
            print(f"✓ OG slika: og/{slug}.jpg")
        except Exception as e:  # noqa: BLE001
            print(f"⚠ OG slika preskočena: {e}")
    if wire:
        from generate_monthly_post import wire_all
        wire_all(entry, entry["url"])
        print("✓ blog.json, blog/index.html, sitemap.xml, blog/rss.xml, teme in sorodni članki osveženi.")


if __name__ == "__main__":
    main()
