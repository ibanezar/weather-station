#!/usr/bin/env python3
"""Bloki za krajevne strani. Za /vreme-recica-ob-savinji/ in /vreme-mozirje/:

  WX-24H — zadnjih 24 ur, IZMERJENO na postaji IREICA1 (stavek, graf, tabela);
           polni ga urni tools/inject_current_weather.py --live iz urnih meritev,
           ki jih tako ali tako prenese za naslovno stran (nobenega novega klica).
  WX-CMP — primerjava krajev za danes in jutri, NAPOVED Open-Meteo; polni ga urni
           tools/inject_forecast.py iz napovedi, ki jih že prenese za krajevne strani.

Za ostale kraje (Nazarje, Ljubno, Gornji Grad, Luče, Solčava, Kamp Menina, Logarska):

  WX-SUM — napoved za ta kraj v stavkih (danes, nocoj, jutri, naslednji dnevi), iz istih
           odgovorov Open-Meteo. Številke so za vsako stran svoje, zato besedilo ni podvojeno.

  WX-OKR — samo na strani Logarska dolina: napoved po dnevih za Okrešelj (višina koče).

Meritev in napoved sta namenoma ločena bloka in tako označena. generate_seo_pages.py
zapiše samo markerja z rezervnim besedilom. Stran brez markerjev se tiho izpusti,
zato prva bloka nista na vseh krajevnih straneh: meritev iz Rečice je za Solčavo ali Luče
premalo povedna, enaka tabela na vseh straneh pa bi bila podvojena vsebina.
Notranjih meritev tu ni: bereta se samo zunanja temperatura in vlaga, dež in veter.
"""
import re
from datetime import datetime, timedelta, timezone

H24_START = "<!-- WX-24H:START (auto: tools/inject_current_weather.py) -->"
H24_END = "<!-- WX-24H:END -->"
CMP_START = "<!-- WX-CMP:START (auto: tools/inject_forecast.py) -->"
CMP_END = "<!-- WX-CMP:END -->"
SUM_START = "<!-- WX-SUM:START (auto: tools/inject_forecast.py) -->"
SUM_END = "<!-- WX-SUM:END -->"
OKR_START = "<!-- WX-OKR:START (auto: tools/inject_forecast.py) -->"
OKR_END = "<!-- WX-OKR:END -->"
OKR_ELEV = 1378       # m, Frischaufov dom na Okrešlju

MIN_HOURS = 20        # manj izmerjenih ur od 24 = povzetka ne objavimo
MAX_AGE_H = 3         # zadnja meritev starejša = postaja ne oddaja
KEEP_OLD_H = 6        # ob neuspelem prenosu star blok obdržimo največ toliko časa
SNOW_T = 0.5          # °C; pod tem je padavina verjetno sneg (ista meja kot precip_kind())

MES_GEN = ["", "januarja", "februarja", "marca", "aprila", "maja", "junija", "julija",
           "avgusta", "septembra", "oktobra", "novembra", "decembra"]


def _num(x, d=1):
    if x is None:
        return "—"
    s = f"{x:.{d}f}"
    if float(s) == 0:
        s = s.lstrip("-")
    return s.replace(".", ",").replace("-", "−")


def _when(dt):
    return f"{dt.day}. {MES_GEN[dt.month]} ob {dt.hour}.{dt.minute:02d}"


def replace_block(html, start, end, block):
    """Zamenja blok med markerjema; stran brez markerjev vrne nespremenjeno."""
    if start not in html or end not in html:
        return html
    return re.sub(re.escape(start) + r".*?" + re.escape(end), lambda _: block, html,
                  count=1, flags=re.S)


# ── Zadnjih 24 ur (meritev) ─────────────────────────────────────────────────

def _heading24(town):
    where = "v Rečici ob Savinji" if town is None else "na najbližji postaji"
    return f'  <h2 id="zadnjih-24-ur">Izmerjeno {where} v zadnjih 24 urah</h2>'


def fallback_24h(town=None):
    return (f'{H24_START}\n{_heading24(town)}\n'
            f'  <p>Povzetek zadnjih 24 ur trenutno ni na voljo. Pretekli dnevi so v '
            f'<a href="/vreme/">vremenskem arhivu</a>.</p>\n  {H24_END}')


def last_24h(observations, now=None):
    """Zadnjih 24 izmerjenih ur iz urnih zapisov WU ali None (premalo ur, stara meritev).

    precipTotal je kumulativa od polnoči, zato je dež ure razlika do prejšnjega zapisa;
    po polnoči se šteje od 0. Če manjka kateri zapis tik pred polnočjo, konca tistega
    dne ne poznamo: vsota je takrat None in ne prenizka številka."""
    now = now or datetime.now(timezone.utc)
    recs = {}
    for o in observations or []:
        try:
            t = datetime.strptime(o["obsTimeLocal"], "%Y-%m-%d %H:%M:%S")
        except (KeyError, TypeError, ValueError):
            continue
        if (o.get("metric") or {}).get("tempAvg") is not None:
            recs[t.replace(minute=0, second=0)] = (t, o)
    if not recs:
        return None
    hours = sorted(recs)
    last_t, last_o = recs[hours[-1]]
    try:
        utc = datetime.fromisoformat(last_o["obsTimeUtc"].replace("Z", "+00:00"))
    except (KeyError, AttributeError, ValueError):
        return None
    if now - utc > timedelta(hours=MAX_AGE_H):
        return None

    out = []
    for h in [x for x in hours if x > hours[-1] - timedelta(hours=24)]:
        o = recs[h][1]
        m = o.get("metric") or {}
        t = m["tempAvg"]
        rain, total = None, m.get("precipTotal")
        prev = max((x for x in hours if x < h), default=None)
        if total is not None:
            if prev is not None and prev.date() == h.date():
                before = (recs[prev][1].get("metric") or {}).get("precipTotal")
                rain = max(0.0, total - before) if before is not None else None
            elif prev is not None and prev.hour == 23 and h - prev < timedelta(hours=24):
                rain = total
        out.append({"h": h, "t": t,
                    "hi": m.get("tempHigh") if m.get("tempHigh") is not None else t,
                    "lo": m.get("tempLow") if m.get("tempLow") is not None else t,
                    "rain": rain, "gust": m.get("windspeedHigh"),
                    "hum": o.get("humidityAvg")})
    if len(out) < MIN_HOURS:
        return None
    end = hours[-1] + timedelta(hours=1) if last_t.minute >= 55 else last_t.replace(second=0)
    return {"rows": out, "start": out[0]["h"], "end": end, "utc": utc}


def _chart_24h(rows):
    """Črta temperature; pod njo, če je deževalo, stolpci dežja s svojo lestvico."""
    wet = any((r["rain"] or 0) > 0 for r in rows)
    W, L, R, top, plot = 400, 32, 8, 16, 120
    rain_h = 54 if wet else 0
    H = top + plot + rain_h + 24
    lo, hi = min(r["t"] for r in rows), max(r["t"] for r in rows)
    pad = max(hi - lo, 1) * 0.12
    lo, hi = lo - pad, hi + pad
    t0 = rows[0]["h"]
    step = (W - L - R) / 24

    def x(r):
        return L + step * ((r["h"] - t0).total_seconds() / 3600 + 0.5)

    def y(v):
        return top + plot * (1 - (v - lo) / (hi - lo))

    warm, cold = max(rows, key=lambda r: r["t"]), min(rows, key=lambda r: r["t"])
    aria = (f"Urna povprečja temperature v zadnjih 24 urah: od {_num(cold['t'])} °C "
            f"do {_num(warm['t'])} °C")
    if wet:
        aria += "; pod črto so stolpci padavin po urah"
    p = [f'<svg viewBox="0 0 {W} {H}" style="width:100%;max-width:600px;height:auto;display:block" role="img" '
         f'aria-label="{aria}" preserveAspectRatio="xMidYMid meet">']
    for v in (lo, (lo + hi) / 2, hi):
        p.append(f'<line x1="{L}" y1="{y(v):.1f}" x2="{W - R}" y2="{y(v):.1f}" stroke="rgba(255,255,255,.08)"/>'
                 f'<text x="{L - 5}" y="{y(v) + 3:.1f}" text-anchor="end" font-size="11" '
                 f'fill="var(--muted)">{_num(v, 0)}°</text>')
    pts = " ".join(f"{x(r):.1f},{y(r['t']):.1f}" for r in rows)
    p.append(f'<polyline points="{pts}" fill="none" stroke="#fb923c" stroke-width="2.2" '
             f'stroke-linecap="round" stroke-linejoin="round"/>')
    if wet:
        top_r = max(r["rain"] or 0 for r in rows)
        base, labelled = top + plot + rain_h, False
        for r in rows:
            if r["rain"]:
                bh = max((rain_h - 18) * r["rain"] / top_r, 1)
                p.append(f'<rect x="{x(r) - step * .35:.1f}" y="{base - bh:.1f}" width="{step * .7:.1f}" '
                         f'height="{bh:.1f}" fill="#60a5fa" rx="2"/>')
                if r["rain"] == top_r and not labelled:
                    labelled = True
                    p.append(f'<text x="{x(r):.1f}" y="{base - bh - 3:.1f}" text-anchor="middle" '
                             f'font-size="11" fill="#60a5fa">{_num(top_r)} mm</text>')
    for r in rows:
        if r["h"].hour % 3 == 0:
            p.append(f'<text x="{x(r) - step / 2:.1f}" y="{H - 6}" text-anchor="middle" font-size="11" '
                     f'fill="var(--muted)">{r["h"].hour}h</text>')
    p.append("</svg>")
    return "".join(p)


def build_24h(data, town=None, where=None):
    """`town` = kraj v mestniku, `where` = lega postaje glede na kraj; oboje None v Rečici."""
    rows = data["rows"]
    hi, lo = max(rows, key=lambda r: r["hi"]), min(rows, key=lambda r: r["lo"])
    gusts = [r for r in rows if r["gust"] is not None]
    rain = None if any(r["rain"] is None for r in rows) else sum(r["rain"] for r in rows)

    def span(r):
        return f"med {r['h'].hour}. in {r['h'].hour + 1}. uro"

    s = [f"Najvišja temperatura je bila <strong>{_num(hi['hi'])} °C</strong> ({span(hi)}), "
         f"najnižja <strong>{_num(lo['lo'])} °C</strong> ({span(lo)})."]
    if rain is not None:
        s.append("Dežemer padavin ni izmeril." if rain < 0.05 else
                 f"Dežemer je izmeril <strong>{_num(rain)} mm</strong> padavin.")
    if lo["lo"] <= SNOW_T:
        s.append("Sneg zazna slabo, zato je ob sneženju količina lahko prenizka."
                 if rain is not None else "")
    if gusts:
        g = max(gusts, key=lambda r: r["gust"])
        s.append(f"Najmočnejši sunek vetra je dosegel {_num(g['gust'])} km/h.")
    if len(rows) < 24:
        s.append(f"Izmerjenih je {len(rows)} od 24 ur.")
    if town:
        s.append(f"Meritve so s postaje IREICA1 v Rečici ob Savinji ({where}); v {town} "
                 f"meritev nimamo.")
    text = " ".join(x for x in s if x)

    trs = []
    for i in range(0, len(rows), 3):
        c = rows[i:i + 3]
        r3 = None if any(r["rain"] is None for r in c) else sum(r["rain"] for r in c)
        g3 = max((r["gust"] for r in c if r["gust"] is not None), default=None)
        hums = [r["hum"] for r in c if r["hum"] is not None]
        end = data["end"] if i + 3 >= len(rows) else rows[i + 3]["h"]
        trs.append(f"      <tr><td>{c[0]['h'].hour}.00–{end.hour}.{end.minute:02d}</td>"
                   f"<td>{_num(sum(r['t'] for r in c) / len(c))}</td><td>{_num(r3)}</td>"
                   f"<td>{_num(g3)}</td>"
                   f"<td>{_num(sum(hums) / len(hums), 0) if hums else '—'}</td></tr>")

    iso = data["utc"].strftime("%Y-%m-%dT%H:%MZ")
    return (f'{H24_START}\n{_heading24(town)}\n'
            f'  <p id="wx-24h" data-utc="{iso}">Od {_when(data["start"])} do {_when(data["end"])}: '
            f'{text[0].lower() + text[1:]}</p>\n'
            f'  <div style="margin:1rem 0">{_chart_24h(rows)}</div>\n'
            f'  <div class="table-scroll" tabindex="0">\n  <table class="data-table">\n'
            f'    <caption>Meritve postaje IREICA1 po treh urah: povprečna temperatura in vlaga, '
            f'vsota padavin, najmočnejši sunek vetra. Osveženo vsako uro.</caption>\n'
            f'    <thead><tr><th>Ura</th><th>Temperatura (°C)</th><th>Padavine (mm)</th>'
            f'<th>Sunek (km/h)</th><th>Vlaga (%)</th></tr></thead>\n    <tbody>\n'
            + "\n".join(trs) + f'\n    </tbody>\n  </table>\n  </div>\n  {H24_END}')


def patch_24h(html, observations, place=None, now=None):
    """Vstavi povzetek zadnjih 24 ur. Prenos ni uspel (observations je None): star blok
    ostane, dokler ni prestar; postaja ne oddaja ali je ur premalo: rezervno besedilo."""
    if H24_START not in html:
        return html
    now = now or datetime.now(timezone.utc)
    town, where = place or (None, None)
    if observations is None:
        m = re.search(r'id="wx-24h" data-utc="([^"]+)"', html)
        if m:
            t = datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))
            if now - t <= timedelta(hours=KEEP_OLD_H):
                return html
        return replace_block(html, H24_START, H24_END, fallback_24h(town))
    data = last_24h(observations, now)
    return replace_block(html, H24_START, H24_END,
                         build_24h(data, town, where) if data else fallback_24h(town))


# ── Primerjava krajev (napoved) ─────────────────────────────────────────────

CMP_HEAD = '  <h2 id="primerjava-krajev">Primerjava krajev v dolini: danes in jutri</h2>'


def fallback_cmp():
    return (f'{CMP_START}\n{CMP_HEAD}\n'
            f'  <p>Primerjava napovedi po krajih se osveži vsako uro.</p>\n  {CMP_END}')


def build_cmp(places, own, now):
    """places: [(slug, ime, višina, odgovor Open-Meteo)], prvi je Rečica (merilo za razlike).
    own: slug strani. None, če je krajev premalo za primerjavo ali Rečice ni."""
    day = now.strftime("%Y-%m-%d")
    nxt = (now + timedelta(days=1)).strftime("%Y-%m-%d")
    rows = []
    for slug, name, elev, om in places:
        d = (om or {}).get("daily") or {}
        try:
            i, j = d["time"].index(day), d["time"].index(nxt)
            v = {k: (d[f][i], d[f][j]) for k, f in (("hi", "temperature_2m_max"),
                                                    ("lo", "temperature_2m_min"),
                                                    ("p", "precipitation_sum"))}
        except (KeyError, ValueError, IndexError):
            continue
        if any(x is None for pair in v.values() for x in pair):
            continue
        rows.append({"slug": slug, "name": name, "elev": elev, **v})
    if len(rows) < 3 or rows[0]["slug"] != places[0][0]:
        return None

    # Popoldne je današnji višek mimo, zato stavek govori o jutrišnjem dnevu.
    k = 1 if now.hour >= 15 else 0
    word = ("Danes", "Jutri")[k]
    top, low = max(rows, key=lambda r: r["hi"][k]), min(rows, key=lambda r: r["hi"][k])
    a, b = round(top["hi"][k]), round(low["hi"][k])
    if a == b:
        s = [f"{word} med kraji skoraj ne bo razlik: povsod do okrog {_num(a, 0)} °C."]
    else:
        s = [f"{word} bo po napovedi najtopleje v kraju {top['name']} (do {_num(a, 0)} °C), "
             f"najmanj pa se bo ogrelo v kraju {low['name']} (do {_num(b, 0)} °C)."]
    mine = next((r for r in rows if r["slug"] == own), None)
    if mine and mine is not rows[0]:
        diff = mine["hi"][k] - rows[0]["hi"][k]
        rel = ("približno toliko kot" if abs(diff) < 0.5 else
               f"{_num(abs(diff))} °C {'več' if diff > 0 else 'manj'} kot")
        s.append(f"Za {_acc(mine['name'])} kaže do {_num(mine['hi'][k], 0)} °C, {rel} za Rečico ob Savinji.")
    wet = max(rows, key=lambda r: r["p"][k])
    if wet["p"][k] >= 1:
        if wet["p"][k] - min(r["p"][k] for r in rows) >= 1:
            s.append(f"Največ padavin kaže za {_acc(wet['name'])}: {_num(wet['p'][k], 0)} mm.")
        else:
            s.append(f"Padavin bo povsod približno enako, do {_num(wet['p'][k], 0)} mm.")

    trs = []
    for r in rows:
        name = (f"<strong>{r['name']}</strong>" if r["slug"] == own
                else f'<a href="/{r["slug"]}/">{r["name"]}</a>')
        trs.append(f"      <tr><td>{name}</td><td>{r['elev']}</td>" + "".join(
            f"<td>{_num(r['hi'][n], 0)} / {_num(r['lo'][n], 0)}</td><td>{_num(r['p'][n])}</td>"
            for n in (0, 1)) + "</tr>")
    return (f'{CMP_START}\n{CMP_HEAD}\n  <p>{" ".join(s)}</p>\n'
            f'  <div class="table-scroll" tabindex="0">\n  <table class="data-table">\n'
            f'    <caption>Napoved Open-Meteo za koordinate vsakega kraja, ne meritve: najvišja / najnižja '
            f'temperatura in vsota padavin. Hladnega zraka, ki se ob jasnih nočeh nabere na dnu doline, '
            f'model pogosto ne ujame. Osveženo {_when(now)}.</caption>\n'
            f'    <thead><tr><th>Kraj</th><th>Višina (m)</th><th>Danes (°C)</th><th>Danes (mm)</th>'
            f'<th>Jutri (°C)</th><th>Jutri (mm)</th></tr></thead>\n    <tbody>\n'
            + "\n".join(trs) + f'\n    </tbody>\n  </table>\n  </div>\n  {CMP_END}')


def _acc(name):
    """Tožilnik imena kraja za »napoved za …« (večina imen je enaka imenovalniku)."""
    return {"Rečica ob Savinji": "Rečico ob Savinji", "Solčava": "Solčavo",
            "Logarska dolina": "Logarsko dolino"}.get(name, name)


# ── Napoved v stavkih za en kraj ────────────────────────────────────────────

DAN_TOZ = ["v ponedeljek", "v torek", "v sredo", "v četrtek", "v petek", "v soboto", "v nedeljo"]
WET_H = 0.1           # mm/h; manj je v modelu šum
WET_SUM = 0.2         # mm; manjša vsota se ne omeni kot padavine


def _sum_head(kraj):
    """`kraj` je zveza s predlogom (»v Nazarjah«); injektor jo prebere iz atributa."""
    return f'  <h2 id="danes-jutri" data-kraj="{kraj}">Vreme {kraj} danes in jutri</h2>'


def fallback_sum(kraj):
    return (f'{SUM_START}\n{_sum_head(kraj)}\n'
            f'  <p>Povzetek napovedi se osveži vsako uro.</p>\n  {SUM_END}')


def sum_place(html):
    """Zveza s predlogom iz bloka WX-SUM ali None, če ga stran nima."""
    m = re.search(re.escape(SUM_START) + r'.*?data-kraj="([^"]+)".*?' + re.escape(SUM_END), html, re.S)
    return m.group(1) if m else None


def _hours(om, lo, hi):
    """Urne vrednosti z lo < žig <= hi. Padavine z žigom T veljajo za uro pred T."""
    h = om["hourly"]
    snow = h.get("snowfall") or [None] * len(h["time"])
    out = []
    for i, iso in enumerate(h["time"]):
        t = datetime.fromisoformat(iso)
        if lo < t <= hi and h["temperature_2m"][i] is not None:
            out.append({"h": t, "t": h["temperature_2m"][i], "p": h["precipitation"][i] or 0,
                        "pop": h["precipitation_probability"][i] or 0, "snow": snow[i] or 0})
    return out


def _rain_text(rows):
    total = sum(r["p"] for r in rows)
    wet = [r["h"] for r in rows if r["p"] >= WET_H]
    if total < WET_SUM or not wet:
        pop = max(r["pop"] for r in rows)
        return ("padavin model ne kaže" if pop < 40 else
                f"padavin model skoraj ne kaže, verjetnost zanje pa je do {_num(pop, 0)} %")
    gaps = any(b - a > timedelta(hours=3) for a, b in zip(wet, wet[1:]))
    txt = (f"padavine {'s presledki ' if gaps else ''}med {(wet[0] - timedelta(hours=1)).hour}. "
           f"in {wet[-1].hour or 24}. uro, skupaj {_num(total, 0 if total >= 10 else 1)} mm")
    snow = sum(r["snow"] for r in rows)
    if snow >= 0.5:
        txt += f" (od tega približno {_num(snow, 0) if snow >= 1.5 else '1'} cm snega)"
    return txt


def build_sum(om, kraj, base, now):
    """Napoved za kraj v stavkih. `base` = napoved za Rečico (za razliko) ali None; `now` lokalni čas.
    None, če ur za danes in jutri ni dovolj."""
    now = now.replace(tzinfo=None)
    mid = datetime(now.year, now.month, now.day) + timedelta(days=1)
    morning, end = mid + timedelta(hours=8), mid + timedelta(hours=24)
    day = _hours(om, now, mid - timedelta(hours=4))
    night = _hours(om, max(now, mid - timedelta(hours=4)), morning)
    tom = _hours(om, morning, end)
    if len(night) < 8 or len(tom) < 14:
        return None
    p = []
    if len(day) >= 3:
        p.append(f"<strong>Danes</strong> do večera bo do {_num(max(r['t'] for r in day), 0)} °C, {_rain_text(day)}.")
    cold = min(night, key=lambda r: r["t"])
    p.append(f"<strong>Nocoj in ponoči</strong> se ohladi na {_num(cold['t'], 0)} °C, {_rain_text(night)}.")
    warm = max(tom, key=lambda r: r["t"])
    p.append(f"<strong>Jutri</strong> bo najtopleje okrog {warm['h'].hour}. ure, {_num(warm['t'], 0)} °C, {_rain_text(tom)}.")
    ref = _hours(base, morning, end) if base else []
    if len(ref) == len(tom):
        d = warm["t"] - max(r["t"] for r in ref)
        p[-1] += (" Najvišja temperatura bo podobna kot v Rečici ob Savinji." if abs(d) < 0.5 else
                  f" Najvišja temperatura bo za {_num(abs(d))} °C {'višja' if d > 0 else 'nižja'} kot v Rečici ob Savinji.")

    dd = om["daily"]
    rest = [(datetime.fromisoformat(t), hi, lo, pr) for t, hi, lo, pr in
            zip(dd["time"], dd["temperature_2m_max"], dd["temperature_2m_min"], dd["precipitation_sum"])
            if datetime.fromisoformat(t) >= mid + timedelta(days=1) and None not in (hi, lo, pr)]
    week = ""
    if len(rest) >= 3:
        def when(r):
            return DAN_TOZ[r[0].weekday()]
        a, b, c = max(rest, key=lambda r: r[1]), min(rest, key=lambda r: r[2]), max(rest, key=lambda r: r[3])
        week = (f"  <p><strong>Naslednji dnevi:</strong> najtopleje bo {when(a)} ({_num(a[1], 0)} °C), "
                f"najhladneje pa {when(b)} ({_num(b[2], 0)} °C). "
                + (f"Največ padavin kaže {when(c)}, {_num(c[3], 0 if c[3] >= 10 else 1)} mm." if c[3] >= 1
                   else "Omembe vrednih padavin model ne kaže.") + "</p>\n")
    return (f'{SUM_START}\n{_sum_head(kraj)}\n{"".join(f"  <p>{x}</p>{chr(10)}" for x in p)}{week}'
            f'  <p class="muted-note">Napoved Open-Meteo za ta kraj, ne meritev. Osveženo {_when(now)}. '
            f'Podrobno: <a href="#po-urah">po urah</a> · <a href="#napoved">za 7 dni</a>.</p>\n  {SUM_END}')


DAN_IME = ["Ponedeljek", "Torek", "Sreda", "Četrtek", "Petek", "Sobota", "Nedelja"]
OKR_HEAD = '  <h2 id="okreselj">Vreme na Okrešlju: napoved po dnevih</h2>'


def fallback_okr():
    return (f'{OKR_START}\n{OKR_HEAD}\n  <p class="archive-intro">Napoved za Okrešelj se osveži vsako uro.</p>\n  {OKR_END}')


def build_okr(om, now):
    """Pet dni za Okrešelj iz urnih vrednosti na višini koče. None, če ni vsaj treh polnih dni."""
    now = now.replace(tzinfo=None)
    first = datetime(now.year, now.month, now.day)
    days = []
    for i in range(5):
        lo = first + timedelta(days=i)
        rows = _hours(om, max(lo, now) if i == 0 else lo, lo + timedelta(days=1))
        if len(rows) >= (3 if i == 0 else 24):
            days.append((lo, rows))
    if len(days) < 3:
        return None

    def name(d):
        k = (d - first).days
        return ("Danes" if k == 0 else "Jutri" if k == 1 else DAN_IME[d.weekday()]) + f", {d.day}. {d.month}."
    c = ' style="padding:.5rem .4rem;font-size:.85rem;width:auto"'   # brez drsnika pri 360 px
    trs = "".join(
        f"<tr><th{c}>{name(d)}</th><td{c}>{_num(min(r['t'] for r in h), 0)} do {_num(max(r['t'] for r in h), 0)} °C</td>"
        f"<td{c}>{_num(sum(r['p'] for r in h))} mm</td><td{c}>{_num(sum(r['snow'] for r in h), 0)} cm</td></tr>" for d, h in days)
    d, h = next(x for x in days if x[0] > first)
    snow = sum(r["snow"] for r in h)
    lead = (f"<strong>Na Okrešlju ({OKR_ELEV} m) bo {'jutri' if (d - first).days == 1 else name(d).lower()} od {_num(min(r['t'] for r in h), 0)} do "
            f"{_num(max(r['t'] for r in h), 0)} °C</strong>, {_rain_text(h)}"
            + (f", po modelu približno {_num(snow, 0)} cm novega snega." if snow >= 1 and "snega" not in _rain_text(h) else "."))
    return (f'{OKR_START}\n{OKR_HEAD}\n  <p class="archive-intro">{lead}</p>\n'
            f'  <div style="overflow-x:auto" tabindex="0" role="region" aria-label="Napoved za Okrešelj"><table class="stats">'
            f"<thead><tr><th{c}>Dan</th><th{c}>Temperatura</th><th{c}>Padavine</th><th{c}>Nov sneg</th></tr></thead><tbody>{trs}</tbody></table></div>\n"
            f'  <p class="muted-note">Napoved Open-Meteo, preračunana na višino Frischaufovega doma, ne meritev. Pri današnjem dnevu so upoštevane samo ure do polnoči. V krnici so veter, sneg in nevihte lahko '
            f"precej drugačni, plazovne nevarnosti pa ta napoved ne zajema. Pred turo preverite gorsko napoved in plazovni bilten ARSO. Osveženo {_when(now)}.</p>\n  {OKR_END}")
