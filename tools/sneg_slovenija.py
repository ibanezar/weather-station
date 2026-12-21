#!/usr/bin/env python3
"""Sneg po Sloveniji kot besedilo in tabela v HTML (berljivo brez JavaScripta), za tri strani z različnim namenom:

  /zima/meja-snezenja/  do katere višine sneži: snow_line_html()  (model, slovenske točke iz data/snegofili.json)
  /zima/snezna-karta/   kje sneži in kje bo največ snega: snow_map_kratko()  (isti vir)
  /snegofili/           koliko snega leži: depth_table_html()  (MERITEV: ARSO, data/arso-snow-slo.json)

Model in meritev se ne zlivata v isto tabelo. Posnetek, starejši od MAX_AGE_H, se ne prikaže.
Notranjih meritev ni; postaja IREICA1 tu ne nastopa (snega ne meri).
"""
import csv
import html as _html
import json
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POINTS = os.path.join(ROOT, "data", "snegofili.json")
SNAPSHOT = os.path.join(ROOT, "data", "arso-snow-slo.json")
LIVE_CSV = os.path.join(ROOT, "data", "arso-snow-live.csv")
MAX_AGE_H = 36
WET_MM = 0.1            # ista meja kot region_summary() v generate_snegofili_page.py
REGIONS = ("Gorenjska in Julijci", "Kamniško-Savinjske Alpe", "Savinjska in Štajerska")
TZ = ZoneInfo("Europe/Ljubljana")


def _n(x, d=1):
    return "—" if x is None else f"{x:.{d}f}".replace(".", ",").replace("-", "−")


def _cm(v):
    return "0 cm" if not v else "pod 1 cm" if v < 1 else f"{_n(v)} cm"


def _utc(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def load_points(path=POINTS, now=None):
    """(slovenske točke, čas posnetka za izpis) ali ([], None), če posnetka ni ali je prestar."""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return [], None
    t = _utc(d.get("generated_at"))
    if t is None or (now or datetime.now(timezone.utc)) - t > timedelta(hours=MAX_AGE_H):
        return [], None
    pts = [p for p in d.get("tocke", []) if p.get("drzava") == "SI" and p.get("snow_line_m") is not None]
    order = {r: i for i, r in enumerate(REGIONS)}
    pts.sort(key=lambda p: (order.get(p.get("regija"), len(order)), -p["elevation_m"]))
    return pts, d.get("generated_at_local")


def now_state(p):
    if (p.get("precip_now_mm") or 0) < WET_MM:
        return "brez padavin"
    return "sneži" if p.get("snow_now_possible") else "dežuje"


def line_range(pts):
    """Najnižja in najvišja meja sneženja med točkami; pod 0 m pomeni do nižin."""
    v = [max(0, p["snow_line_m"]) for p in pts]
    return min(v), max(v)


def range_phrase(lo, hi):
    if hi <= 0:
        return "v nižinah"
    if lo <= 0:
        return f"od nižin do {hi} m"
    return f"pri {lo} m" if lo == hi else f"med {lo} in {hi} m"


def snowing_sentence(pts):
    s = [p["ime"] for p in pts if now_state(p) == "sneži"]
    if not s:
        return f"Na nobeni od {len(pts)} spremljanih slovenskih točk takrat po modelu ni snežilo."
    return f"Po modelu je takrat snežilo na {len(s)} od {len(pts)} spremljanih slovenskih točk: {_html.escape(', '.join(s))}."


def most_next24(pts):
    p = max(pts, key=lambda p: p.get("next24_cm") or 0)
    if (p.get("next24_cm") or 0) < 1:
        return "V naslednjih 24 urah model na nobeni od teh točk ne napoveduje vsaj 1 cm novega snega."
    return (f"V naslednjih 24 urah je največ novega snega napovedanega na točki {_html.escape(p['ime'])} "
            f"({p['elevation_m']} m): {_cm(p['next24_cm'])}.")


def snow_line_html(pts, stamp):
    """Razdelek za /zima/meja-snezenja/: meja sneženja po slovenskih krajih."""
    if not pts:
        return ""
    lo, hi = line_range(pts)
    rows = "\n".join(
        f'      <tr><td>{_html.escape(p["ime"])}<br><small>{p["elevation_m"]} m</small></td>'
        f'<td>{max(0, p["snow_line_m"]) or "do nižin"}</td><td>{now_state(p)}</td><td>{_cm(p.get("next24_cm"))}</td></tr>'
        for p in pts)
    return f'''  <h2 id="slovenija">Meja sneženja po Sloveniji</h2>
  <p class="archive-intro">Osveženo {stamp}: meja sneženja na spremljanih točkah v Sloveniji je {range_phrase(lo, hi)}.
  {snowing_sentence(pts)}</p>
  <div class="table-scroll" tabindex="0">
  <table class="data-table">
    <caption>Modelska ocena (Open-Meteo): ničta izoterma, znižana za 250 m. Če je kraj nad mejo in so padavine, tam sneži.
    Nov sneg je za naslednjih 24 ur. To niso meritve; izmerjena višina snega je na strani
    <a href="/snegofili/#izmerjeno">Snegofili</a>.</caption>
    <thead><tr><th>Kraj</th><th>Meja (m)</th><th>Ob osvežitvi</th><th>Nov sneg</th></tr></thead>
    <tbody>
{rows}
    </tbody>
  </table>
  </div>'''


def snow_line_faq(pts, stamp):
    if not pts:
        return []
    lo, hi = line_range(pts)
    return [("Kakšna je meja sneženja v Sloveniji danes?",
             f"Po modelski oceni (osveženo {stamp}) je na spremljanih točkah v Sloveniji {range_phrase(lo, hi)}. "
             "Po posameznih krajih, od Kranjske Gore do Rogle, je v tabeli »Meja sneženja po Sloveniji«.")]


def snow_map_kratko(pts, stamp):
    """»Na kratko« nad snežno karto: karto nariše šele brskalnik, ta odgovor je v HTML."""
    if not pts:
        return ""
    return (f'  <p class="archive-intro tnc-answer"><strong>Na kratko</strong> (osveženo {stamp}): {snowing_sentence(pts)} '
            f'{most_next24(pts)} Novejše stanje po urah pokaže karta spodaj, višino pa '
            f'<a href="/zima/meja-snezenja/#slovenija">meja sneženja po Sloveniji</a>.</p>\n')


# ── Izmerjena snežna odeja (ARSO) ───────────────────────────────────────────

def merge_snapshot(rows, old, now=None):
    """Zadnja izmerjena višina odeje po postajah. Postaja višine ne pošlje ob vsakem opazovanju, zato
    prazno polje ne izbriše prejšnje meritve; meritev, starejša od MAX_AGE_H, izpade."""
    now = now or datetime.now(timezone.utc)
    best = {r["id"]: r for r in old or []}
    for r in rows:
        if r.get("snow_cm") is None or not r.get("valid_utc") or not r.get("id"):
            continue
        prev = best.get(r["id"])
        if prev is None or r["valid_utc"] >= prev["valid_utc"]:
            best[r["id"]] = {k: r.get(k) for k in ("id", "name", "alt_m", "snow_cm", "valid_utc")}
    out = [r for r in best.values() if _utc(r["valid_utc"]) and now - _utc(r["valid_utc"]) <= timedelta(hours=MAX_AGE_H)]
    return sorted(out, key=lambda r: r["id"])


def write_snapshot(rows, path=SNAPSHOT, now=None):
    try:
        with open(path, encoding="utf-8") as f:
            old = json.load(f)["postaje"]
    except (OSError, ValueError, KeyError):
        old = []
    out = merge_snapshot(rows, old, now)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"vir": "Agencija Republike Slovenije za okolje", "postaje": out}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return len(out)


def load_depths(now=None, snapshot=SNAPSHOT, live_csv=LIVE_CSV):
    """Postaje s svežo izmerjeno višino: vsa Slovenija iz posnetka, sicer okolica Rečice iz dnevnika."""
    rows = []
    try:
        with open(snapshot, encoding="utf-8") as f:
            rows = json.load(f)["postaje"]
    except (OSError, ValueError, KeyError):
        pass
    out = merge_snapshot(rows, [], now)
    if out:
        return out
    try:
        with open(live_csv, encoding="utf-8", newline="") as f:
            rows = [{**r, "alt_m": float(r["alt_m"] or 0), "snow_cm": float(r["snow_cm"])}
                    for r in csv.DictReader(f) if r["snow_cm"]]
    except (OSError, ValueError, KeyError):
        return []
    return merge_snapshot(rows, [], now)


def depth_table_html(rows):
    """Tabela izmerjene višine odeje za /snegofili/ (največ snega zgoraj)."""
    if not rows:
        return ""
    rows = sorted(rows, key=lambda r: (-r["snow_cm"], -(r["alt_m"] or 0)))
    snowy = [r for r in rows if r["snow_cm"] >= 1]
    if snowy:
        lead = (f'Največ snega je izmerjenega na postaji <b>{_html.escape(snowy[0]["name"])}</b> '
                f'({_n(snowy[0]["alt_m"], 0)} m): <b>{_n(snowy[0]["snow_cm"], 0)} cm</b>. '
                f'Vsaj 1 cm snega leži na {len(snowy)} od {len(rows)} postaj s svežo meritvijo.')
    else:
        lead = f'Na nobeni od {len(rows)} postaj s svežo meritvijo ni vsaj 1 cm snega.'

    def when(r):
        t = _utc(r["valid_utc"]).astimezone(TZ)
        return f"{t.day}. {t.month}. ob {t.hour}.{t.minute:02d}"

    def table(rs, label):
        body = "".join(
            f'<tr><th scope="row">{_html.escape(r["name"])}<br><small>{_n(r["alt_m"], 0)} m</small></th>'
            f'<td><b>{_n(r["snow_cm"], 0)} cm</b></td><td>{when(r)}</td></tr>' for r in rs)
        return (f'<div class="sg-tblwrap" tabindex="0" role="region" aria-label="{label} (drsno vodoravno)">'
                '<table class="sg-tbl"><thead><tr><th scope="col">Postaja</th><th scope="col">Snežna odeja</th>'
                f'<th scope="col">Izmerjeno</th></tr></thead><tbody>{body}</tbody></table></div>')

    # Postaj brez snega je v mili zimi ~60: zložene, sicer je seznam na telefonu predolg.
    bare = [r for r in rows if r["snow_cm"] < 1]
    main = table(snowy, "Izmerjena višina snežne odeje po postajah ARSO") if snowy else ""
    fold = (f'<details class="sg-fold"><summary>Postaje brez snega ({len(bare)})</summary>'
            f'{table(bare, "Postaje ARSO brez snežne odeje")}</details>') if bare else ""
    return f'''  <h3>Višina snega po postajah ARSO</h3>
  <p class="archive-intro">{lead}</p>
  {main}
  {fold}
  <p class="muted-note">Vir: ARSO, samodejne postaje, ki merijo višino snega. Postaje brez meritve v zadnjih {MAX_AGE_H} urah niso navedene.</p>
'''
