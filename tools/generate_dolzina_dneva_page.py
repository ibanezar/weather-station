#!/usr/bin/env python3
"""
/dolzina-dneva/ — dolžina dneva danes, sončni vzhod in zahod ter tabela po mesecih.

Trajna stran za poizvedbe »dolžina dneva (danes, po mesecih, 2027, tabela)« (GSC, okt.–dec. 2026: ~1.000 prikazov,
2 klika; do zdaj je nanje odgovarjal le oktobrski članek). Razmejitev namenov:
  - /dolzina-dneva/            = koliko je dolg dan danes in po datumih, računsko (ravno obzorje);
  - /sonce-v-dolini/           = kdaj sonce zares posije čez hrib v posameznem kraju;
  - blog/krajsanje-dneva-…1005 = zakaj se dan krajša in kako temperatura zaostaja (enkraten članek).

Izračun: enačbe NOAA (Meeus), zenit 90,833° (refrakcija + polmer sonca), brez klicev na zunanje vire.
Pravilnost proti knjižnici astral je bila preverjena ob uvedbi (največ 1 min); test_dolzina_dneva.py drži znane vrednosti.

Stran se zgradi dnevno (seo-smart-routine.yml). Da ob izpadlem teku ne laže, ima vgrajena besedila za naslednjih
SPAN dni in JS samo izbere današnje: formula in besedilo sta zato na enem mestu, v Pythonu.
"""
import datetime
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_seo_pages import (  # noqa: E402
    ROOT, MES_NOM, MES_GEN, page_shell, crumbs_html, crumbs_schema, faq_schema, webpage_schema,
)

URL = "/dolzina-dneva/"
OUT = os.path.join(ROOT, "dolzina-dneva", "index.html")
TZ = ZoneInfo("Europe/Ljubljana")
LAT, LON = 46.325779, 14.921137  # IREICA1
SPAN = 45  # dni vgrajenih besedil za JS
DAY = datetime.timedelta(days=1)
DNEVI = ["ponedeljek", "torek", "sreda", "četrtek", "petek", "sobota", "nedelja"]

# Središča krajev (zaokroženo na 0,01°, kar pomeni nekaj sekund razlike).
CITIES = [
    ("Rečica ob Savinji", LAT, LON), ("Ljubljana", 46.05, 14.51), ("Maribor", 46.56, 15.65),
    ("Celje", 46.23, 15.26), ("Kranj", 46.24, 14.36), ("Koper", 45.55, 13.73),
    ("Nova Gorica", 45.96, 13.65), ("Novo mesto", 45.80, 15.17), ("Murska Sobota", 46.66, 16.17),
]


# ── Izračun ──────────────────────────────────────────────────────────────────
def _sun(jd):
    """(deklinacija v °, enačba časa v minutah) za julijanski dan."""
    t = (jd - 2451545.0) / 36525
    l0 = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360
    m = math.radians(357.52911 + t * (35999.05029 - 0.0001537 * t))
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    c = (math.sin(m) * (1.914602 - t * (0.004817 + 0.000014 * t))
         + math.sin(2 * m) * (0.019993 - 0.000101 * t) + math.sin(3 * m) * 0.000289)
    om = math.radians(125.04 - 1934.136 * t)
    lam = math.radians(l0 + c - 0.00569 - 0.00478 * math.sin(om))
    eps = math.radians(23.439291 - 0.0130042 * t + 0.00256 * math.cos(om))
    decl = math.degrees(math.asin(math.sin(eps) * math.sin(lam)))
    y = math.tan(eps / 2) ** 2
    l2 = math.radians(2 * l0)
    eqt = 4 * math.degrees(y * math.sin(l2) - 2 * e * math.sin(m) + 4 * e * y * math.sin(m) * math.cos(l2)
                           - 0.5 * y * y * math.sin(2 * l2) - 1.25 * e * e * math.sin(2 * m))
    return decl, eqt


def sun_minutes(d, lat=LAT, lon=LON):
    """(vzhod, zahod) v minutah lokalnega časa dneva d."""
    jd0 = d.toordinal() + 1721424.5  # 0.00 UTC
    out = []
    for sign in (1, -1):
        ut = 720 - 4 * lon
        for _ in range(3):  # položaj sonca ob samem vzhodu oziroma zahodu
            decl, eqt = _sun(jd0 + ut / 1440)
            la, de = math.radians(lat), math.radians(decl)
            ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(la) * math.cos(de))
                                        - math.tan(la) * math.tan(de)))
            ut = 720 - 4 * (lon + sign * ha) - eqt
        out.append(ut)
    off = TZ.utcoffset(datetime.datetime(d.year, d.month, d.day, 12)).total_seconds() / 60
    return out[0] + off, out[1] + off


def dur(d):
    r, s = sun_minutes(d)
    return s - r


def year_days(y):
    d = datetime.date(y, 1, 1)
    return [d + DAY * i for i in range((datetime.date(y + 1, 1, 1) - d).days)]


def turning(day, direction):
    """Najbližji solsticij pred (−1) ali za (+1) dnem: (datum, 'zimski'|'poletni')."""
    for i in range(1, 200):
        d = day + DAY * i * direction
        a, b, c = dur(d - DAY), dur(d), dur(d + DAY)
        if b < a and b <= c:
            return d, "zimski"
        if b > a and b >= c:
            return d, "poletni"
    raise ValueError("solsticija ni v 200 dneh")


def year_facts(y):
    days = year_days(y)
    ln = {d: dur(d) for d in days}
    dst = [d for d in days if TZ.utcoffset(datetime.datetime(d.year, d.month, d.day, 12))
           != TZ.utcoffset(datetime.datetime((d - DAY).year, (d - DAY).month, (d - DAY).day, 12))]
    win = [d for d in days if d >= dst[1]]
    return {
        "days": days, "len": ln, "dst": dst,
        "short": min(days, key=ln.get), "long": max(days, key=ln.get),
        "early_set": min(win, key=lambda d: sun_minutes(d)[1]),
        "late_rise": max([d for d in days if d < dst[0]], key=lambda d: sun_minutes(d)[0]),
        "early_rise": min([d for d in days if dst[0] <= d < dst[1]], key=lambda d: sun_minutes(d)[0]),
        "late_set": max([d for d in days if dst[0] <= d < dst[1]], key=lambda d: sun_minutes(d)[1]),
        "eq": [min((d for d in days if lo <= d.month <= hi), key=lambda d: abs(ln[d] - 720)) for lo, hi in ((2, 4), (9, 10))],
        "fast": max((d for d in days if d.month in (2, 3, 4)), key=lambda d: dur(d) - dur(d - DAY)),
    }


# ── Zapis ────────────────────────────────────────────────────────────────────
def hm(m, sep="."):
    """Ura: v besedilu s piko (Pravopis), v tabeli z dvopičjem."""
    m = round(m)
    return f"{m // 60}{sep}{m % 60:02d}"


def hmin(m):
    m = round(m)
    return f"{m // 60} h {m % 60} min"


def ms(x):
    """Razlika v minutah in sekundah, brez predznaka."""
    s = round(abs(x) * 60)
    if s < 60:
        return f"{s} s"
    return f"{s // 60} min" + (f" {s % 60} s" if s % 60 else "")


def mins(x):
    """Večja razlika na minuto natančno."""
    m = round(abs(x))
    return hmin(m) if m >= 60 else f"{m} min"


def dm(d):
    return f"{d.day}. {MES_GEN[d.month]}"


def fields(d):
    """Vsa besedila, ki so odvisna od dneva. Statični HTML in JS uporabita ista."""
    r, s = sun_minutes(d)
    n = s - r
    diff = n - dur(d - DAY)
    prev, prev_k = turning(d, -1) if d != turning(d - DAY, 1)[0] else (d, turning(d - DAY, 1)[1])
    nxt, nxt_k = turning(d, 1)
    same = round(abs(diff) * 60) == 0
    if prev == d:
        since = ("Danes je najkrajši dan leta, odslej se dan spet daljša." if prev_k == "zimski"
                 else "Danes je najdaljši dan leta, odslej se dan krajša.")
    else:
        kaj, naj = ("daljši", "najkrajšega") if prev_k == "zimski" else ("krajši", "najdaljšega")
        delta = abs(n - dur(prev))
        amt = ms(delta) if delta < 10 else mins(delta)
        since = f"Od {naj} dneva v letu ({dm(prev)}) je {kaj} za {amt}."
        if delta < 1 / 60:  # prvi dan po solsticiju: razlika pod sekundo
            since = f"{naj[:-3].capitalize()}i dan v letu je bil {dm(prev)}, zdaj se dan {'daljša' if prev_k == 'zimski' else 'krajša'}."
    return {
        "date": f"{DNEVI[d.weekday()]}, {dm(d)} {d.year}",
        "len": hmin(n), "rise": hm(r), "set": hm(s), "noon": hm((r + s) / 2),
        "diff": "enako dolg kot včeraj" if same else f"za {ms(diff)} {'daljši' if diff > 0 else 'krajši'} kot včeraj",
        "since": since,
        "next": (f"{'Najdaljši' if nxt_k == 'poletni' else 'Najkrajši'} dan bo {dm(nxt)} {nxt.year}: "
                 f"{hmin(dur(nxt))} dnevne svetlobe."),
    }


def f_span(f, k):
    return f'<span data-f="{k}">{f[k]}</span>'


# ── Deli strani ──────────────────────────────────────────────────────────────
def graph(Y, today):
    W, H, L, R, T, B = 720, 280, 54, 12, 14, 30
    days, ln = Y["days"], Y["len"]
    X = lambda i: L + i * (W - L - R) / (len(days) - 1)
    V = lambda m: T + (17 * 60 - m) * (H - T - B) / (10 * 60)  # os 7–17 h
    pts = " ".join(f"{X(i):.1f},{V(ln[d]):.1f}" for i, d in enumerate(days) if i % 4 == 0 or i == len(days) - 1)
    g = "".join(f'<line x1="{L}" x2="{W - R}" y1="{V(h * 60):.1f}" y2="{V(h * 60):.1f}" class="dd-grid"/>'
                f'<text x="{L - 6}" y="{V(h * 60) + 4:.1f}" text-anchor="end">{h} h</text>' for h in (8, 10, 12, 14, 16))
    mon = "".join(f'<text x="{X(i + 15):.1f}" y="{H - 8}" text-anchor="middle">{MES_NOM[d.month][:3]}</text>'
                  for i, d in enumerate(days) if d.day == 1)
    lo, hi = Y["short"], Y["long"]
    marks = "".join(
        f'<circle cx="{X(days.index(d)):.1f}" cy="{V(ln[d]):.1f}" r="4" class="dd-dot"/>'
        f'<text x="{X(days.index(d)):.1f}" y="{V(ln[d]) + dy:.1f}" text-anchor="{anc}" class="dd-lab">'
        f'{d.day}. {d.month}.: {hmin(ln[d])}</text>' for d, anc, dy in ((lo, "end", 24), (hi, "middle", 44)))
    now = ""
    if today in ln and abs((today - lo).days) > 25 and abs((today - hi).days) > 25:
        i = days.index(today)
        now = (f'<circle cx="{X(i):.1f}" cy="{V(ln[today]):.1f}" r="5" class="dd-now"/>'
               f'<text x="{X(i):.1f}" y="{V(ln[today]) + 20:.1f}" text-anchor="middle" class="dd-lab">{today.day}. {today.month}.</text>')
    return (f'<svg class="dd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="Dolžina dneva v letu {lo.year}: '
            f'najkrajši dan {dm(lo)} {hmin(ln[lo])}, najdaljši {dm(hi)} {hmin(ln[hi])}.">'
            f'{g}{mon}<polyline points="{pts}" class="dd-line"/>{marks}{now}</svg>')


def month_table(y):
    rows = []
    for m in range(1, 13):
        a, mid = datetime.date(y, m, 1), datetime.date(y, m, 15)
        nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
        ch = dur(nxt) - dur(a)
        r, s = sun_minutes(mid)
        rows.append(f'<tr><th scope="row">{MES_NOM[m]}</th><td>{hmin(dur(a))}</td><td>{hm(r, ":")}</td>'
                    f'<td>{hm(s, ":")}</td><td>{hmin(s - r)}</td><td>{"+" if ch > 0 else "−"}{mins(ch)}</td></tr>')
    return ('<div class="table-scroll" tabindex="0" role="region" aria-label="Dolžina dneva po mesecih">'
            '<table class="data-table"><thead><tr><th scope="col">Mesec</th>'
            '<th scope="col">Dolžina 1. v mesecu</th><th scope="col">Vzhod 15.</th><th scope="col">Zahod 15.</th>'
            '<th scope="col">Dolžina 15.</th><th scope="col">Sprememba v mesecu</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def daily_tables(y):
    out = []
    for m in range(1, 13):
        rows = "".join(
            f'<tr><td>{d.day}. {m}.</td><td>{hm(r, ":")}</td><td>{hm(s, ":")}</td><td>{hmin(s - r)}</td></tr>'
            for d in year_days(y) if d.month == m for r, s in [sun_minutes(d)])
        out.append(f'<details><summary>{MES_NOM[m].capitalize()} {y}</summary><table class="data-table dd-day"><thead><tr>'
                   '<th scope="col">Dan</th><th scope="col">Vzhod</th><th scope="col">Zahod</th>'
                   f'<th scope="col">Dolžina</th></tr></thead><tbody>{rows}</tbody></table></details>')
    return '<div class="faq">' + "".join(out) + "</div>"


def city_table(d):
    rows = "".join(f'<tr><th scope="row">{n}</th><td>{hm(r, ":")}</td><td>{hm(s, ":")}</td><td>{hmin(s - r)}</td></tr>'
                   for n, la, lo in CITIES for r, s in [sun_minutes(d, la, lo)])
    return ('<div class="table-scroll" tabindex="0" role="region" aria-label="Vzhod in zahod sonca po krajih">'
            '<table class="data-table"><thead><tr><th scope="col">Kraj</th><th scope="col">Vzhod</th>'
            f'<th scope="col">Zahod</th><th scope="col">Dolžina dneva</th></tr></thead><tbody>{rows}</tbody></table></div>')


CSS = """<style>
.dd-now-card{background:var(--card-bg);border:1px solid var(--card-border);border-radius:16px;padding:1.1rem 1.3rem;margin:1.2rem 0}
.dd-big{font-family:'Space Grotesk',sans-serif;font-weight:800;font-size:clamp(2rem,9vw,3rem);line-height:1.1;margin:.2rem 0}
.dd-now-card p{margin:.35rem 0}
.dd-svg{width:100%;height:auto;margin:.6rem 0 1rem}
.dd-svg text{fill:var(--muted);font-size:12px}
.dd-svg .dd-lab{fill:var(--text);font-weight:600}
.dd-grid{stroke:var(--card-border);stroke-width:1}
.dd-line{fill:none;stroke:var(--cyan);stroke-width:2.5}
.dd-dot{fill:var(--cyan)}
.dd-now{fill:#c98500;stroke:var(--text);stroke-width:1.5}
table.dd-day{min-width:0}
.dd-day th,.dd-day td{padding-left:.4rem;padding-right:.4rem}
@media(max-width:640px){.dd-svg text{font-size:19px}}
</style>"""

JS = """<script>
(function(){
  var D=JSON.parse(document.getElementById('dd-data').textContent);
  var k=new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Ljubljana'}).format(new Date());
  if(!D[k])return;
  document.querySelectorAll('[data-f]').forEach(function(e){e.textContent=D[k][e.getAttribute('data-f')];});
})();
</script>"""


def build(today):
    # od decembra naprej ljudje iščejo tabelo za prihodnje leto
    y = today.year + (today.month == 12)
    Y = year_facts(y)
    f = fields(today)
    L = Y["len"]
    span = L[Y["long"]] - L[Y["short"]]
    title = f"Dolžina dneva danes, vzhod in zahod sonca, tabela {y}"
    desc = (f"Koliko je danes dolg dan, kdaj sonce vzide in zaide ter za koliko se dan daljša ali krajša. "
            f"Tabela po mesecih in dnevih za {y}, izračun za Slovenijo.")
    fast = Y["fast"]
    wy = today.year if today.month >= 7 else today.year - 1  # zima, ki teče ali prihaja
    wf = year_facts(wy)
    ws = wf["short"]
    lr = max((datetime.date(wy, 12, 20) + DAY * i for i in range(25)), key=lambda d: sun_minutes(d)[0])
    qa = [
        ("Kdaj se dan začne daljšati?",
         f"Takoj po zimskem solsticiju. V zimi {wy}/{str(wy + 1)[2:]} je najkrajši dan {dm(ws)} ({hmin(dur(ws))}). "
         f"Sprva se dan podaljša le za nekaj sekund na dan: do 1. januarja za {ms(dur(datetime.date(wy + 1, 1, 1)) - dur(ws))}, "
         f"do 1. februarja pa že za {mins(dur(datetime.date(wy + 1, 2, 1)) - dur(ws))}."),
        (f"Kateri je najdaljši in kateri najkrajši dan leta {y}?",
         f"Najdaljši je {dm(Y['long'])} ({hmin(L[Y['long']])}), najkrajši pa {dm(Y['short'])} ({hmin(L[Y['short']])}). "
         f"Razlika je {hmin(span)}. Izračun velja za Rečico ob Savinji."),
        ("Zakaj najkrajši dan nima najzgodnejšega zahoda?",
         f"Ker se sončno poldne iz dneva v dan malo premika. Najzgodneje sonce zaide okoli {dm(wf['early_set'])} "
         f"(ob {hm(sun_minutes(wf['early_set'])[1])}), najpozneje pa vzide okoli {dm(lr)} (ob {hm(sun_minutes(lr)[0])}). "
         "Popoldnevi se zato daljšajo že pred solsticijem, jutra pa šele v januarju."),
        ("Kdaj se dolžina dneva najhitreje spreminja?",
         f"Okoli enakonočij. {dm(fast)[0].upper() + dm(fast)[1:]} {y} je dan za {ms(L[fast] - dur(fast - DAY))} daljši kot dan prej, "
         "jeseni pa se krajša približno enako hitro."),
        ("Kdaj sta dan in noč enako dolga?",
         f"Dan je leta {y} najbližje 12 uram {dm(Y['eq'][0])} in {dm(Y['eq'][1])}. To ni natanko na enakonočje, "
         "ker vzhod štejemo od prvega roba sonca, ozračje pa sončno svetlobo še malo ukrivi čez obzorje."),
        ("Ali premik ure spremeni dolžino dneva?",
         f"Ne, premakneta se le uri vzhoda in zahoda. Leta {y} se ura premakne {dm(Y['dst'][0])} (na poletni čas) in {dm(Y['dst'][1])} (na zimski čas)."),
    ]
    crumbs = [("Meteorec", "/"), ("Dolžina dneva", None)]
    data = {(today + DAY * i).isoformat(): fields(today + DAY * i) for i in range(SPAN)}
    faq = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in qa)
    body = f'''{crumbs_html(crumbs)}
  <h1 class="page-title">Dolžina dneva danes</h1>
  <p class="post-meta">Izračun za Rečico ob Savinji (46,33° N, 14,92° E)</p>
  <div class="dd-now-card">
    <p>{f_span(f, "date")}</p>
    <p class="dd-big">{f_span(f, "len")}</p>
    <p>Sonce vzide ob <strong>{f_span(f, "rise")}</strong> in zaide ob <strong>{f_span(f, "set")}</strong>, najvišje je ob {f_span(f, "noon")}.</p>
    <p>Dan je {f_span(f, "diff")}. {f_span(f, "since")} {f_span(f, "next")}</p>
  </div>
  <p class="archive-intro">Ure veljajo za ravno obzorje. V ozki dolini sonce posije pozneje in se skrije prej:
  kdaj zares, kaže stran <a href="/sonce-v-dolini/">Sonce v dolini</a>.</p>
  <h2>Kako se dolžina dneva spreminja čez leto {y}</h2>
  {graph(Y, today)}
  <h2 id="po-mesecih">Dolžina dneva po mesecih {y}</h2>
  {month_table(y)}
  <h2 id="tabela">Vzhod in zahod sonca {y} po dnevih</h2>
  <p class="archive-intro">Izberite mesec. Ure so v veljavnem času, poletni čas je že upoštevan.</p>
  {daily_tables(y)}
  <h2>Vzhod in zahod sonca po Sloveniji</h2>
  <p class="archive-intro">Izračun za {dm(today)} {today.year}. Dlje proti vzhodu sonce vzide in zaide prej,
  dlje proti jugu pa je dan pozimi malo daljši in poleti malo krajši.</p>
  {city_table(today)}
  <h2>Pogosta vprašanja</h2>
  <div class="faq">{faq}</div>
  <h2>Kako računamo</h2>
  <p class="archive-intro">Uporabljamo enačbe ameriške agencije NOAA za položaj sonca. Vzhod in zahod štejemo, ko je zgornji rob sonca
  na ravnem obzorju, z upoštevanim povprečnim lomom svetlobe v ozračju. Resnični čas se zaradi vremena lahko razlikuje za minuto ali dve. To je izračun, ne meritev postaje.</p>
  <h2>Povezano</h2>
  <ul>
    <li><a href="/blog/krajsanje-dneva-recica-ob-savinji-1005.html">Zakaj se dan krajša in zakaj toplota zaostaja za soncem</a></li>
    <li><a href="/blog/sonce-v-dolini-najkrajsi-dan-1221.html">Najkrajši dan v dolini: koliko sonca ostane za hribi</a></li>
    <li><a href="/jutro-v-dolini/">Jutro v dolini</a></li>
    <li><a href="/nebo-nocoj/">Nebo nocoj</a></li>
  </ul>
  <script type="application/json" id="dd-data">{json.dumps(data, ensure_ascii=False, separators=(",", ":"))}</script>
  {JS}'''
    schema = "\n".join((
        webpage_schema(URL, title, desc, "2026-12-22", date_modified=today.isoformat()),
        crumbs_schema(crumbs), faq_schema(qa), CSS))
    return page_shell(title, desc, URL, schema, body)


def main():
    today = datetime.datetime.now(TZ).date()
    html = build(today)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"✓ {URL} ({today})")


if __name__ == "__main__":
    main()
