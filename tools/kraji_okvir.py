#!/usr/bin/env python3
"""Vrh, ploščice in grafi krajevnih strani (/vreme-mozirje/ …) v skupnem okvirju (okvir.py).

Trije bloki z markerji, ki jih urno polnita injektorja (generator zapiše samo rezervno besedilo):

  WX-VRH — velika številka in oznaki pod njo. Atribut data-vir pove, kaj sme stati tu:
             »postaja«: IZMERJENA temperatura IREICA1 (Rečica in kraji do NAJDLJE_KM ob njej), polni inject_current_weather.py;
             »model«:   napoved Open-Meteo za tekočo uro v kraju, polni inject_forecast.py. Tam je meritev iz Rečice premalo povedna.
           Kadar postaja ne oddaja, izmerjene številke ni (data-stanje="brez") in jo inject_forecast.py nadomesti z modelsko, tako označeno.
  WX-ODG — stavek o danes/nocoj in jutri (napoved), polni inject_forecast.py.
  WX-PLO — štiri ploščice istega vira kot WX-VRH.

Izmerjeno in napovedano je vedno poimenovano in se ne zliva. Notranjih meritev tu ni.
"""
import re
from datetime import datetime, timedelta

import okvir as ok
import sneg_napoved as SN
from town_blocks import SNOW_T, WET_H, WET_SUM, _hours, _num, _sneg, replace_block

VRH_START, VRH_END = "<!-- WX-VRH:START (auto: inject_current_weather.py, inject_forecast.py) -->", "<!-- WX-VRH:END -->"
ODG_START, ODG_END = "<!-- WX-ODG:START (auto: tools/inject_forecast.py) -->", "<!-- WX-ODG:END -->"
PLO_START, PLO_END = "<!-- WX-PLO:START (auto: inject_current_weather.py, inject_forecast.py) -->", "<!-- WX-PLO:END -->"
NAJDLJE_KM = 5          # do te razdalje od postaje je izmerjena temperatura povedna tudi za kraj (Mozirje, Nazarje, Kamp Menina)
VECER_H = 15            # od te ure govori stavek o noči in jutri: današnji višek je mimo
VRH_RE = re.compile(r'<div data-vir="(\w+)" data-kje="([^"]*)" data-stanje="(\w+)">')

# WMO koda → ikona iz sklada naslovnice in beseda za bralnike zaslona
WMO = [((0,), "sun", "jasno"), ((1, 2), "cloud-sun", "delno oblačno"), ((3,), "cloud", "oblačno"), ((45, 48), "cloud-fog", "megla"),
       ((51, 53, 55, 56, 57), "cloud-drizzle", "rosenje"), ((61, 63, 65, 66, 67, 80, 81, 82), "cloud-rain", "dež"),
       ((71, 73, 75, 77, 85, 86), "snowflake", "sneg"), ((95, 96, 99), "cloud-lightning", "nevihta")]
DNEVI = ["pon", "tor", "sre", "čet", "pet", "sob", "ned"]


def je_okvir(html):
    """Stran, ki je generator še ni zgradil v okvirju, novih blokov ne sme dobiti (nima sloga zanje)."""
    return "okvir/okvir.css" in html


def _cel(x):
    return _num(x, 0)


def _ura(dt):
    return f"{dt.hour}.{dt.minute:02d}"


def _dat(dt):
    return f"{dt.day}. {dt.month}."


# ── vrh ─────────────────────────────────────────────────────────────────────

def _vrh(vir, kje, stanje, vrednost, enota, cipi):
    return (f'{VRH_START}\n<div data-vir="{vir}" data-kje="{kje}" data-stanje="{stanje}">{ok.velika_html((vrednost, enota), cipi)}</div>\n{VRH_END}')


def vrh_brez(vir, kje):
    return _vrh(vir, kje, "brez", "Osvežujem", "", [("podatek se osveži vsako uro", None)])


def vrh_izmerjen(vir, kje, t, dt):
    """`kje`: »« na strani Rečice, sicer npr. »3 km stran« (piše ga generator)."""
    return _vrh(vir, kje, "izmerjeno", _num(t), "°C",
                [("izmerjeno na Rečici" + (f", {kje}" if kje else ""), "--s0"), (f"{_dat(dt)} ob {_ura(dt)}", None)])


def vrh_model(vir, kje, om, now):
    """Modelska temperatura za tekočo uro; None, če napoved te ure nima."""
    t, ura = _zdaj(om, now), now + timedelta(minutes=30)     # najbližja polna ura
    if t is None:
        return None
    zakaj = "postaja trenutno ne oddaja" if vir == "postaja" else "ni meritev"
    return _vrh(vir, kje, "model", _cel(t), "°C", [(f"napoved za {_dat(ura)} ob {ura.hour}.00", "--purple"), (zakaj, None)])


def stanje_vrha(html):
    """(vir, kje, stanje) z vrha strani ali None, če vrha ni."""
    m = VRH_RE.search(html)
    return m.groups() if m else None


def _zdaj(om, now):
    h = om["hourly"]
    try:
        return h["temperature_2m"][h["time"].index((now + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:00"))]
    except ValueError:
        return None


# ── stavek ──────────────────────────────────────────────────────────────────

def _dez(rows):
    """Kratka oblika padavin za stavek na vrhu; ista pragova kot _rain_text() v town_blocks.py."""
    total, wet = sum(r["p"] for r in rows), [r["h"] for r in rows if r["p"] >= WET_H]
    if total < WET_SUM or not wet:
        pop = max(r["pop"] for r in rows)
        return "brez padavin" if pop < 40 else f"padavine so mogoče ({_cel(pop)}\u00a0%)"
    if total < 0.5:
        return "skoraj brez padavin"
    a, b = (wet[0] - timedelta(hours=1)).hour, wet[-1].hour or 24
    sneg = sum(r["snow"] for r in rows)
    kaj = "sneg" if sneg >= 0.5 and max(r["t"] for r in rows if r["p"] >= WET_H) <= SNOW_T else "sneg in dež" if sneg >= 0.5 else "dež"
    sn = _sneg(rows)
    if sn:                                  # model šteje za dež, pri tej temperaturi pa verjetno sneži
        kaj = {"sneg": "verjetno sneg", "dež, nato sneg": "dež, nato verjetno sneg", "sneg, nato dež": "verjetno sneg, nato dež"}.get(SN.opis(61, sn), kaj)
    return f"{kaj} med {a}. in {b}. uro"


def odgovor(om, now, tmax=None, izmerjeno=None):
    """Stavek: danes (do 15. ure) ali nocoj, nato jutri. `tmax` {datum: °C} je MTR za Rečico, kjer ga ima; sicer Open-Meteo.
    `izmerjeno`: trenutna meritev; napovedani današnji višek ne sme biti pod njo."""
    now = now.replace(tzinfo=None)
    mid = datetime(now.year, now.month, now.day) + timedelta(days=1)
    dan, noc = _hours(om, now, mid - timedelta(hours=4)), _hours(om, max(now, mid - timedelta(hours=4)), mid + timedelta(hours=8))
    jutri = _hours(om, mid + timedelta(hours=8), mid + timedelta(hours=24))
    if len(noc) < 8 or len(jutri) < 14:
        return None
    tmax = tmax or {}
    if now.hour < VECER_H and len(dan) >= 3:
        d = om["daily"]
        kandidati = [tmax.get(now.strftime("%Y-%m-%d")), izmerjeno, max(r["t"] for r in dan)]
        if kandidati[0] is None and now.strftime("%Y-%m-%d") in d["time"]:
            kandidati.append(d["temperature_2m_max"][d["time"].index(now.strftime("%Y-%m-%d"))])
        prvi = f"Danes do {_cel(max(k for k in kandidati if k is not None))}\u00a0°C, {_dez(dan)}."
    else:
        prvi = f"Ponoči se ohladi na {_cel(min(r['t'] for r in noc))}\u00a0°C, {_dez(noc)}."
    tj = tmax.get(mid.strftime("%Y-%m-%d"))
    drugi = f"Jutri do {_cel(tj if tj is not None else max(r['t'] for r in jutri))}\u00a0°C, {_dez(jutri)}."
    vir = "Napoved Open-Meteo" + (", temperatura MTR" if tj is not None else "") + f", osveženo {_dat(now)} ob {_ura(now)}"
    return f'{ODG_START}\n<p class="ok-odg"><b>{prvi}</b> {drugi}</p><p class="ok-vir">{vir}</p>\n{ODG_END}'


def odgovor_brez(besedilo="Napoved za danes in jutri se osveži vsako uro."):
    return f'{ODG_START}\n<p class="ok-odg">{besedilo}</p>\n{ODG_END}'


# ── ploščice ────────────────────────────────────────────────────────────────

def _plo(k):
    return f"{PLO_START}\n" + "\n".join(k) + f"\n{PLO_END}"


def ploscice_brez():
    return _plo([ok.ploscica(i, b, n, "—", "", "se osveži vsako uro") for i, b, n in
                 (("droplets", "--cyan", "Vlaga"), ("wind", "--green", "Veter"), ("cloud-rain", "--blue", "Padlo danes"), ("compass", "--purple", "Zračni tlak"))])


def ploscice_izmerjene(obs, dez):
    """`dez`: vsota od polnoči (inject_current_weather jo popravi za preizkusni zamik dežemera)."""
    m = obs.get("metric", {})
    n = lambda x, d=1: _num(x, d)  # noqa: E731
    vir = "izmerjeno na Rečici"
    mraz = m.get("temp") is not None and m["temp"] <= SNOW_T
    return _plo([
        ok.ploscica("droplets", "--cyan", "Vlaga", n(obs.get("humidity"), 0), "%", f"rosišče {n(m.get('dewpt'))}\u00a0°C, {vir}" if m.get("dewpt") is not None else vir),
        ok.ploscica("wind", "--green", "Veter", n(m.get("windSpeed"), 0), "km/h", f"sunki do {n(m.get('windGust'), 0)}\u00a0km/h, {vir}" if m.get("windGust") is not None else vir),
        ok.ploscica("cloud-rain", "--blue", "Padlo danes", n(dez), "mm", "od polnoči" + ("; snega dežemer skoraj ne zazna" if mraz else f", {vir}")),
        ok.ploscica("compass", "--purple", "Zračni tlak", n(m.get("pressure"), 0), "hPa", f"na morski gladini, {vir}"),
    ])


def ploscice_model(om, now, arso=None):
    d = om["daily"]
    try:
        i = d["time"].index(now.strftime("%Y-%m-%d"))
        dan = [{k: d[f][j] for k, f in (("hi", "temperature_2m_max"), ("lo", "temperature_2m_min"), ("p", "precipitation_sum"),
                                       ("pop", "precipitation_probability_max"), ("v", "wind_speed_10m_max"))} for j in (i, i + 1)]
    except (ValueError, IndexError):
        return None
    a, b = dan
    raz = lambda x: f"{_cel(x['lo'])} do {_cel(x['hi'])}"  # noqa: E731
    pop = lambda x: f", verjetnost {_cel(x['pop'])}\u00a0%" if x["pop"] is not None else ""  # noqa: E731
    sneg = []
    for j in (i, i + 1):
        sn = sneg_dne(om, d["time"][j], now, arso)
        sneg.append(f", sneg {SN.razpon(sn)}" if sn and sn["likely"] else "")
    return _plo([
        ok.ploscica("thermometer", "--amber", "Danes", raz(a), "°C", "napoved za cel dan"),
        ok.ploscica("cloud-rain", "--blue", "Padavine danes", _num(a["p"]), "mm", "napoved za cel dan" + pop(a) + sneg[0]),
        ok.ploscica("calendar", "--amber", "Jutri", raz(b), "°C", f"napoved; padavine {_num(b['p'])}\u00a0mm{pop(b)}{sneg[1]}"),
        ok.ploscica("wind", "--green", "Veter danes", _cel(a["v"]), "km/h", "najmočnejši po napovedi (brez sunkov)"),
    ])


# ── grafi: dve risbi (telefon 340, računalnik 600 enot), izbere jo širina kartice ────────

def _dve(risba, *a, **k):
    return risba(340, "ok-tel", *a, **k) + risba(600, "ok-pc", *a, **k)


def _svg(w, h, razred, aria, telo):
    return f'<svg viewBox="0 0 {w} {h}" class="ok-gr {razred}" role="img" aria-label="{aria}">{telo}</svg>'


def _crta(pt, barva, w=2.6):
    return f'<path d="M{"L".join(f"{a:.1f} {b:.1f}" for a, b in pt)}" fill="none" stroke="var({barva})" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'


def _t(x, y, s, m=False, sidro="middle"):
    return f'<text{" class=\"m\"" if m else ""} x="{x:.1f}" y="{y:.1f}" text-anchor="{sidro}">{s}</text>'


def _graf_ur(w, razred, ure, aria, dec, sneg=()):
    """Črta temperature z oznako na vsake 3 ure, pod njo stolpci padavin (samo, če so)."""
    moker = any((p or 0) > 0 for _, _, p in ure)
    T, D = 118, 46 if moker else 0
    h = T + D + 24
    ts = [t for _, t, _ in ure]
    lo, hi = min(ts), max(ts)
    raz = max(hi - lo, 2)
    x = lambda i: 16 + (w - 32) * i / max(1, len(ure) - 1)  # noqa: E731
    y = lambda t: 28 + (T - 44) * (1 - (t - lo) / raz)  # noqa: E731
    pt = [(x(i), y(t)) for i, t in enumerate(ts)]
    p = [f'<path d="M{"L".join(f"{a:.1f} {b:.1f}" for a, b in pt)}L{pt[-1][0]:.1f} {T}L{pt[0][0]:.1f} {T}Z" fill="var(--amber)" opacity=".13"/>',
         f'<path d="M8 {T + D}H{w - 8}" stroke="var(--mreza)"/>', _crta(pt, "--amber")]
    if moker:
        top, sir, zapisan = max(p_ or 0 for *_, p_ in ure), (w - 32) / len(ure) * .7, False
        for i, (_, _, mm) in enumerate(ure):
            if mm:
                v = max((D - 18) * mm / top, 1.5)
                p.append(f'<rect x="{x(i) - sir / 2:.1f}" y="{T + D - v:.1f}" width="{sir:.1f}" height="{v:.1f}" rx="2" fill="var({"--cyan" if i in sneg else "--blue"})"/>')
                if mm == top and not zapisan:
                    zapisan = True
                    p.append(_t(min(max(x(i), 26), w - 26), T + D - v - 4, f"{_num(mm)}\u00a0mm", True))
    for i, (dt, t, _) in enumerate(ure):
        if i % 3 == 0:
            a = "start" if i == 0 else "end" if x(i) > w - 14 else "middle"
            p += [f'<circle cx="{x(i):.1f}" cy="{y(t):.1f}" r="3.4" fill="var(--amber)"/>', _t(x(i) - (6 if i == 0 else 0), y(t) - 10, f"{_num(t, dec)}°", True, a),
                  _t(x(i) - (6 if i == 0 else 0), h - 6, f"{dt.hour}.00" if w > 400 else f"{dt.hour}h", False, a)]
    return _svg(w, h, razred, aria, "".join(p))


def graf_ur(ure, aria, dec=0, sneg=()):
    """`ure`: [(datetime, °C, mm ali None)] po vrsti; `sneg`: zaporedne številke ur, ki jih štejemo za sneg (svoja barva in legenda)."""
    legenda = ('<p class="ok-leg"><span><i style="--c:var(--cyan)"></i>verjetno sneg (mm vode)</span><span><i style="--c:var(--blue)"></i>dež</span></p>' if sneg else "")
    return _dve(_graf_ur, ure, aria, dec, sneg) + legenda


# oblak s kapljami in zrni (Lucide cloud-hail): dež, nato sneg
DEZ_SNEG = ('<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M16 14v2"/><path d="M8 14v2"/><path d="M12 16v2"/>'
            '<path d="M16 20h.01"/><path d="M8 20h.01"/><path d="M12 22h.01"/>')


def _ikona(kod, x, y, v=22):
    if kod == "mes":
        return (f'<g transform="translate({x - v / 2:.1f} {y:.1f}) scale({v / 24:.3f})" fill="none" stroke="var(--cyan)" stroke-width="2" '
                f'stroke-linecap="round" stroke-linejoin="round">{DEZ_SNEG}</g>')
    for kode, ime, _ in WMO:
        if kod in kode:
            ok.ikona(ime)
            barva = {"sun": "--amber", "cloud-sun": "--amber", "cloud-lightning": "--amber", "cloud": "--muted", "cloud-fog": "--muted", "snowflake": "--cyan"}.get(ime, "--blue")
            return (f'<g transform="translate({x - v / 2:.1f} {y:.1f}) scale({v / 24:.3f})" fill="none" stroke="var({barva})" stroke-width="2" '
                    f'stroke-linecap="round" stroke-linejoin="round">{ok._SKLAD[ime]}</g>')
    return ""


def _graf_dni(w, razred, dni, aria):
    """Dan je stolpec: ikona, najvišja, razpon, najnižja, padavine in njihova verjetnost. Črtica z zeleno piko je MTR (Rečica)."""
    h, zg, sp = 262, 76, 168
    vse = [v for d in dni for v in (d["hi"], d["lo"], d.get("mhi"), d.get("mlo")) if v is not None]
    lo, hi = min(vse), max(vse)
    raz = max(hi - lo, 1)
    sir = (w - 12) / len(dni)
    y = lambda v: zg + (sp - zg) * (1 - (v - lo) / raz)  # noqa: E731
    p = []
    for i, d in enumerate(dni):
        c, r = 6 + sir * (i + .5), min(sir * .3, 14)
        mtr = d.get("mhi") is not None and d.get("mlo") is not None
        cs = c + (r * .75 if mtr else 0)
        vrh_, dno = min(y(d["hi"]), y(d["mhi"]) if mtr else 999), max(y(d["lo"]), y(d["mlo"]) if mtr else 0)
        p += [_t(c, 14, "danes" if d["danes"] else DNEVI[d["dt"].weekday()], True), _t(c, 29, _dat(d["dt"])), _ikona(d.get("wmo"), c, 34)]
        if mtr:
            cm = c - r * .75
            p.append(f'<rect x="{cm - r / 2:.1f}" y="{y(d["mhi"]):.1f}" width="{r:.1f}" height="{max(y(d["mlo"]) - y(d["mhi"]), 5):.1f}" rx="{r / 2:.1f}" fill="var(--green)"/>')
        p.append(f'<rect x="{cs - r / 2:.1f}" y="{y(d["hi"]):.1f}" width="{r:.1f}" height="{max(y(d["lo"]) - y(d["hi"]), 5):.1f}" rx="{r / 2:.1f}" fill="var(--amber)"/>')
        # številki sta na strani Rečice MTR (kot na naslovnici), kjer ga ima; drugje Open-Meteo
        a, b = (d["mhi"], d["mlo"]) if mtr else (d["hi"], d["lo"])
        p += [_t(c, vrh_ - 6, f"{_cel(a)}°", True), _t(c, dno + 15, f"{_cel(b)}°"),
              _t(c, 219, f"{_num(d['p'])}" if d["p"] < 9.95 else _cel(d["p"]), d["p"] >= WET_SUM), _t(c, 234, "mm")]
        if d["pop"] is not None:
            p.append(_t(c, 254, f"{_cel(d['pop'])}\u00a0%"))
    p.insert(0, f'<path d="M8 201H{w - 8}" stroke="var(--mreza)"/>')
    return _svg(w, h, razred, aria, "".join(p))


def graf_dni(om, now, mos=None, arso=None):
    d, dni = om["daily"], []
    kode = d.get("weather_code") or [None] * len(d["time"])
    for i, iso in enumerate(d["time"]):
        if None in (d["temperature_2m_max"][i], d["temperature_2m_min"][i]):
            continue
        m = (mos or {}).get(iso) or {}
        o = SN.opis(kode[i], sneg_dne(om, iso, now, arso))
        dni.append({"dt": datetime.fromisoformat(iso), "danes": iso == now.strftime("%Y-%m-%d"), "hi": d["temperature_2m_max"][i], "lo": d["temperature_2m_min"][i],
                    "p": d["precipitation_sum"][i] or 0, "pop": d["precipitation_probability_max"][i], "wmo": "mes" if "nato" in o else 73 if o else kode[i], "opis": o, "mhi": m.get("tmax"), "mlo": m.get("tmin")})
    if len(dni) < 2:
        return ""
    ime = {k: b for kk, _, b in WMO for k in kk}
    aria = "Napoved po dnevih: " + "; ".join(
        f"{DNEVI[x['dt'].weekday()]} {_dat(x['dt'])} {x['opis'] or ime.get(x['wmo'], '')} od {_cel(x['lo'])} do {_cel(x['hi'])} °C, {_num(x['p'])} mm".replace("  ", " ") for x in dni)
    legenda = ('<p class="ok-leg"><span><i style="--c:var(--green)"></i>MTR, naš model za Rečico (številke za dneve, ki jih pokriva)</span><span><i style="--c:var(--amber)"></i>Open-Meteo</span></p>'
               if any(x["mhi"] is not None for x in dni) else "")
    return _dve(_graf_dni, dni, aria) + legenda


def sneg_dne(om, iso, now, arso=None):
    """Ocena snega za dan; pretekle ure današnjega dne ne štejejo."""
    return SN.dan(om, iso, (arso or {}).get(iso), now.strftime("%Y-%m-%dT%H:00") if iso == now.strftime("%Y-%m-%d") else None)


def sneg_odstavek(om, now, arso=None, kraj_arso=""):
    """Pod grafom po dnevih: koliko snega in kdaj (naša ocena), ločeno pa dnevi, ko ga napoveduje ARSO. »«, če snega ni."""
    nase, po_arso = [], []
    for iso in om["daily"]["time"]:
        if iso < now.strftime("%Y-%m-%d"):
            continue
        dt, sn = datetime.fromisoformat(iso), sneg_dne(om, iso, now, arso)
        ime = f"{DNEVI[dt.weekday()]}. {_dat(dt)}"
        if sn:
            nase.append(f"{ime} {sn['when'] + ' ' if sn['when'] else ''}{'' if sn['likely'] else 'možen, '}{SN.razpon(sn)}")
        if SN.arso_sneg((arso or {}).get(iso)):
            po_arso.append(ime)
    p = ""
    if nase:
        p += ("<b>Sneg:</b> " + "; ".join(nase) + ". To je naša ocena iz padavin in temperature po urah: ob ledišču model še piše dež, čeprav lahko že sneži. "
              "Zgornja številka velja, če ves čas sneži in se sneg prime.")
    if po_arso:
        p += (" " if p else "") + f"<b>ARSO</b>{f' ({kraj_arso})' if kraj_arso else ''} napoveduje sneg: {', '.join(po_arso)}"
        p += "" if p.endswith(".") else "."
    return f'<p class="ok-pj">{p}</p>' if p else ""


def tabela(povzetek, html):
    """Tabela pod grafom: v HTML je vedno, na strani se odpre na klik."""
    return f'<details class="ok-tab"><summary>{povzetek}</summary>\n{html}\n  </details>'


def napolni_model(html, om, now, mos=None, arso=None):
    """Vrh, stavek in ploščice iz napovedi; izmerjenih vrednosti ne prepiše."""
    s = stanje_vrha(html)
    if not s:
        return html
    vir, kje, stanje = s
    now = now.replace(tzinfo=None)
    izm = None
    if stanje == "izmerjeno":
        m = re.search(r'data-stanje="izmerjeno"><div class="ok-velika">([−\d,]+)', html)
        izm = float(m.group(1).replace("−", "-").replace(",", ".")) if m else None
    else:
        for a, b, blok in ((VRH_START, VRH_END, vrh_model(vir, kje, om, now)), (PLO_START, PLO_END, ploscice_model(om, now, arso))):
            html = replace_block(html, a, b, blok) if blok else html
    odg = odgovor(om, now, {k: v.get("tmax") for k, v in (mos or {}).items()}, izm)
    return replace_block(html, ODG_START, ODG_END, odg) if odg else html


def napolni_izmerjeno(html, obs, dez):
    """Izmerjena temperatura in ploščice na straneh z data-vir="postaja". Brez sveže meritve se stara odstrani."""
    s = stanje_vrha(html)
    if not s or s[0] != "postaja":
        return html
    vir, kje, _ = s
    t = ((obs or {}).get("metric") or {}).get("temp")
    if t is None:
        return replace_block(replace_block(html, VRH_START, VRH_END, vrh_brez(vir, kje)), PLO_START, PLO_END, ploscice_brez())
    dt = datetime.strptime(obs["obsTimeLocal"], "%Y-%m-%d %H:%M:%S")
    return replace_block(replace_block(html, VRH_START, VRH_END, vrh_izmerjen(vir, kje, t, dt)), PLO_START, PLO_END, ploscice_izmerjene(obs, dez))
