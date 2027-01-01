#!/usr/bin/env python3
"""Ocena snega iz urne napovedi Open-Meteo za krajevne strani (inject_forecast.py, kraji_okvir.py, town_blocks.py).

NAMERNA PODVOJITEV cuSnow(), cuDaySky() in cuHourCode() iz app.js, da naslovnica in krajevna stran isti dan povesta isto;
preverja jo test_parity.sneg_v_obetih. Model padavine pri 1-1,5 °C šteje za dež, v dolini pa takrat lahko sneži: zato štejejo
ure s padavinami ob ledišču, ne povprečje dneva. Praga slonita na eni noči (26. 11. 2026) in nista umerjena.
"""
import math
from datetime import datetime

MAX_C, LIKELY_C, MIN_MM = 2, 1.6, 1
SNOW_CODES, ICE_CODES = (71, 73, 75, 77, 85, 86), (56, 57, 66, 67)
RAIN_CODES = (51, 53, 55, 61, 63, 65, 80, 81, 82)


def _r(x):
    return math.floor(x + .5)          # kot Math.round v JS


def _r5(x):
    return _r(x / 5) * 5 if x >= 5 else _r(x)


def arso_sneg(a):
    """Beseda ARSO o snegu za dan ali »«."""
    t = ((a or {}).get("shortFcst_sl") or "").lower()
    return t if "snež" in t or "sneg" in t else ""


def ura_sneg(code, mm, t):
    """Ali uro s padavinami štejemo za sneg (koda modela ali dež ob ledišču)."""
    return bool(mm and mm > 0 and (code in SNOW_CODES or (t is not None and t <= LIKELY_C and code in RAIN_CODES)))


def oceni(ure, arso=None):
    """`ure`: [(datetime, °C, mm, koda)] enega dneva. None, če padavin ob ledišču skoraj ni."""
    mm = sure = tw = pred = po = 0
    first, last = None, 0
    for h, t, p, c in ure:
        if not p or p <= 0 or t is None or c in ICE_CODES:
            continue
        model = c in SNOW_CODES
        if not model and t > MAX_C:
            if first is None:
                pred += p
            else:
                po += p
            continue
        mm += p
        tw += p * t
        sure += p if model else 0
        last = h.hour
        first = last if first is None else first
    if mm < MIN_MM:
        return None
    kdaj = "" if last - first >= 12 else "zvečer" if first >= 18 else "popoldne" if first >= 12 else "dopoldne" if first >= 6 else "ponoči"
    likely = sure > 0 or tw / mm <= LIKELY_C or bool(arso_sneg(arso))
    return {"mm": mm, "sure": sure, "likely": likely, "before": pred, "after": po, "when": kdaj,
            "lo": _r5(max(sure * .5, mm * .25 if likely else 0)), "hi": max(1, _r5(mm))}


def dan(om, iso, arso=None, od=None):
    """Ocena za koledarski dan `iso`; `od`: prva ura, ki še šteje (za današnji dan)."""
    h = om.get("hourly") or {}
    kode = h.get("weather_code")
    if not kode or not h.get("precipitation"):
        return None
    ure = [(datetime.fromisoformat(t), h["temperature_2m"][i], h["precipitation"][i], kode[i])
           for i, t in enumerate(h["time"]) if t[:10] == iso and (od is None or t >= od)]
    return oceni(ure, arso)


def opis(code, sn):
    """Kako sneg spremeni opis dneva: »sneg«, »dež, nato sneg«, »sneg, nato dež« ali »« (velja koda modela)."""
    if code in SNOW_CODES:
        return "sneg"
    if not sn or not sn["likely"] or (code or 0) >= 95 or code in ICE_CODES:
        return ""
    delez = sn["mm"] / (sn["mm"] + sn["before"] + sn["after"])
    if delez < .25:
        return ""
    return "sneg" if delez >= .6 else "dež, nato sneg" if sn["before"] >= sn["after"] else "sneg, nato dež"


def razpon(sn):
    return (f"{sn['lo']}–{sn['hi']}" if 0 < sn["lo"] < sn["hi"] else f"do {sn['hi']}") + "\u00a0cm"
