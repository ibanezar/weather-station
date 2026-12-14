#!/usr/bin/env python3
"""tools/nebo_efemeride.py -- nizkonatančni položaj lune in sonca ter pretvorba ekvatorskih koordinat v višino/azimut.

Za animacijo Ursidov (tools/ursidi_animacija.py), brez omrežja:
- luna: skrajšana Meeusova teorija (Astronomical Algorithms, pogl. 47; 13 členov dolžine, 7 členov širine), napaka ~0,3° (v času ~0,5 h za
  mlaj/uštap, nekaj minut za vzhod/zahod), dovolj za »luna je nad obzorjem« in osvetljenost na ~1 %;
- sonce: ista formula kot sonce_horizont.sun_position (višina), tu samo zaradi dolžine ekliptike pri osvetljenosti lune;
- pretvorba (ra, dec) -> (višina, azimut od severa v smeri urnega kazalca): ista konvencija kot sonce_horizont.

Luna je »nad obzorjem«, ko je topocentrična višina središča > −0,83° (zgornji rob diska + refrakcija, kot pri soncu); topocentrični popravek
je približen (horizontalni paralaksi 0,95° · cos višine). Osvetljenost = (1 − cos elongacije) / 2 (popravek zaradi razdalje je pod 0,2 %).
To NI efemerida za navigacijo; test (tools/test_ursidi_animacija.py) preveri mlaj/uštap in osvetljenost proti IMO.
"""
import math

import numpy as np

HP_MOON = 0.95        # povprečna horizontalna paralaksa lune (°)
RISE_DEG = -0.83      # zgornji rob diska + refrakcija (isto kot za sonce)


def jd_from_unix(unix_s):
    return np.asarray(unix_s, dtype=float) / 86400.0 + 2440587.5


def _t(jd):
    return (jd - 2451545.0) / 36525.0


def sun_lon(jd):
    """Navidezna ekliptična dolžina sonca (°)."""
    t = _t(jd)
    l0 = 280.46646 + t * (36000.76983 + t * 0.0003032)
    m = np.radians(357.52911 + t * (35999.05029 - 0.0001537 * t))
    c = (np.sin(m) * (1.914602 - t * (0.004817 + 0.000014 * t)) + np.sin(2 * m) * (0.019993 - 0.000101 * t) + np.sin(3 * m) * 0.000289)
    return (l0 + c - 0.00569 - 0.00478 * np.sin(np.radians(125.04 - 1934.136 * t))) % 360


def moon_ecl(jd):
    """Ekliptična dolžina in širina lune (°), skrajšana Meeusova teorija."""
    t = _t(jd)
    lp = 218.3164477 + 481267.88123421 * t
    d = np.radians(297.8501921 + 445267.1114034 * t)
    m = np.radians(357.5291092 + 35999.0502909 * t)
    mp = np.radians(134.9633964 + 477198.8675055 * t)
    f = np.radians(93.2720950 + 483202.0175233 * t)
    s = np.sin
    lon = (lp + 6.288774 * s(mp) + 1.274027 * s(2 * d - mp) + 0.658314 * s(2 * d) + 0.213618 * s(2 * mp) - 0.185116 * s(m)
           - 0.114332 * s(2 * f) + 0.058793 * s(2 * d - 2 * mp) + 0.057066 * s(2 * d - m - mp) + 0.053322 * s(2 * d + mp)
           + 0.045758 * s(2 * d - m) - 0.040923 * s(m - mp) - 0.034720 * s(d) - 0.030383 * s(m + mp))
    lat = (5.128122 * s(f) + 0.280602 * s(mp + f) + 0.277693 * s(mp - f) + 0.173237 * s(2 * d - f)
           + 0.055413 * s(2 * d - mp + f) + 0.046271 * s(2 * d - mp - f) + 0.032573 * s(2 * d + f))
    return lon % 360, lat


def ecl_to_eq(lon, lat, jd):
    """(ekliptična dolžina, širina) v °, -> (rektascenzija, deklinacija) v °."""
    t = _t(jd)
    eps = np.radians(23.439291 - 0.0130042 * t)
    lo, la = np.radians(lon), np.radians(lat)
    ra = np.degrees(np.arctan2(np.sin(lo) * np.cos(eps) - np.tan(la) * np.sin(eps), np.cos(lo))) % 360
    dec = np.degrees(np.arcsin(np.sin(la) * np.cos(eps) + np.cos(la) * np.sin(eps) * np.sin(lo)))
    return ra, dec


def lst_deg(jd, lon_east):
    """Lokalni zvezdni čas (°)."""
    t = _t(jd)
    g = 280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * t * t
    return (g + lon_east) % 360


def altaz(ra, dec, lst, lat):
    """Višina in azimut (od severa v smeri urnega kazalca), vse v °. Ista konvencija kot sonce_horizont.sun_position."""
    ha = np.radians(np.asarray(lst, dtype=float) - ra)
    la, de = np.radians(lat), np.radians(dec)
    sin_alt = np.sin(la) * np.sin(de) + np.cos(la) * np.cos(de) * np.cos(ha)
    alt = np.degrees(np.arcsin(np.clip(sin_alt, -1, 1)))
    az = (np.degrees(np.arctan2(np.sin(ha), np.cos(ha) * np.sin(la) - np.tan(de) * np.cos(la))) + 180) % 360
    return alt, az


def moon_state(unix_s, lat, lon):
    """Za polje časov UTC (s od 1970): topocentrična višina lune (°), azimut (°) in osvetljenost 0-1."""
    jd = jd_from_unix(unix_s)
    mlon, mlat = moon_ecl(jd)
    ra, dec = ecl_to_eq(mlon, mlat, jd)
    alt, az = altaz(ra, dec, lst_deg(jd, lon), lat)
    alt_topo = alt - HP_MOON * np.cos(np.radians(alt))
    elong = np.degrees(np.arccos(np.clip(np.cos(np.radians(mlat)) * np.cos(np.radians(mlon - sun_lon(jd))), -1, 1)))
    illum = (1 - np.cos(np.radians(elong))) / 2
    return alt_topo, az, illum, elong


def segments(mask):
    """Zaporedja True v maski kot [začetek, konec) indeksov."""
    segs, start = [], None
    for i, v in enumerate(mask):
        if v and start is None:
            start = i
        elif not v and start is not None:
            segs.append([start, i])
            start = None
    if start is not None:
        segs.append([start, len(mask)])
    return segs
