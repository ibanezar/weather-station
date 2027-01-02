#!/usr/bin/env python3
"""Blok »Zima doslej« v članku o zimi 2026/27: izmerjeni potek na postaji IREICA1 proti prejšnjim zimam.

Primerja ISTO število dni od 1. decembra (ne cele zime) in samo meritve postaje (brez src == "era5").
Teče dnevno v seo-smart-routine.yml; po 28. februarju ostane zadnji zapis. Brez mreže.

Usage: python3 tools/generate_zima_doslej.py
"""
import datetime
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTICLE = os.path.join(ROOT, "blog", "zima-2026-2027-el-nino-napoved.html")
YEAR = 2026                    # zima 2026/27: 1. 12. 2026 – 28. 2. 2027
MIN_DAYS = 5                   # manj dni ne pove ničesar
RE = re.compile(r"(<!-- zima-doslej:start[^>]*-->\n).*?([ \t]*<!-- zima-doslej:end -->)", re.S)


def num(x, d=1):
    s = f"{x:.{d}f}"
    if float(s) == 0:
        s = s.lstrip("-")
    return s.replace(".", ",").replace("-", "−")


def dni(n):
    return {1: "dan", 2: "dneva", 3: "dnevi", 4: "dnevi"}.get(n % 100, "dni")


def winter(hist, year, n=None):
    """Prvih n dni zime (od 1. 12.): povprečna temperatura, padavine, dnevi z zmrzaljo. None, če manjka > 10 % dni."""
    start = datetime.date(year, 12, 1)
    if n is None:
        last = max(hist)
        n = min((datetime.date.fromisoformat(last) - start).days + 1, (datetime.date(year + 1, 3, 1) - start).days)
    rows = [hist.get((start + datetime.timedelta(days=i)).isoformat()) for i in range(max(n, 0))]
    rows = [r for r in rows if r and r.get("src") != "era5" and r.get("tempAvg") is not None and r.get("tempLow") is not None]
    if n < 1 or len(rows) < 0.9 * n:
        return None
    return {"year": year, "n": n, "t": sum(r["tempAvg"] for r in rows) / len(rows),
            "p": sum(r.get("precipTotal") or 0 for r in rows), "frost": sum(r["tempLow"] < 0 for r in rows)}


def build(hist):
    now = winter(hist, YEAR)
    if not now or now["n"] < MIN_DAYS:
        return None
    prev = [w for w in (winter(hist, y, now["n"]) for y in range(2019, YEAR)) if w]
    if len(prev) < 3:
        return None
    end = datetime.date(YEAR, 12, 1) + datetime.timedelta(days=now["n"] - 1)
    mt, mp = (sum(w[k] for w in prev) / len(prev) for k in ("t", "p"))
    diff = now["t"] - mt
    word = ("podobna povprečju" if abs(diff) < 0.3 else
            f"za {num(abs(diff))} °C {'toplejša' if diff > 0 else 'hladnejša'} od povprečja")
    warmer = sum(w["t"] > now["t"] for w in prev)
    rank = ("najtoplejši začetek" if warmer == 0 else "najhladnejši začetek" if warmer == len(prev)
            else f"{warmer + 1}. najtoplejši začetek")
    rows = "".join(
        ("<tr class='hl'>" if w is now else "<tr>") + f"<td>{w['year']}/{w['year'] + 1}</td><td>{num(w['t'])} °C</td>"
        f"<td>{num(w['p'], 0)} mm</td><td>{w['frost']}</td></tr>" for w in [now, *reversed(prev)])
    return (
        f'    <h2 id="zima-doslej">Zima {YEAR}/{str(YEAR + 1)[2:]} doslej: meritve na Rečici</h2>\n'
        f"    <p><strong>Zima je doslej {word}.</strong> Od 1. decembra do {end.day}. {end.month}. {end.year} je bila povprečna temperatura "
        f"{num(now['t'])} °C, v istih dneh prejšnjih {len(prev)} zim pa {num(mt)} °C. To je {rank} od {len(prev) + 1} izmerjenih zim. "
        f"Padlo je {num(now['p'], 0)} mm (povprečje {num(mp, 0)} mm), pod ničlo pa se je ohladilo {now['frost']} {dni(now['frost'])}.</p>\n"
        f'    <div class="zima-table-wrap" tabindex="0" role="region" aria-label="Tabela: Zima 2026/27 doslej"><table class="zima-table">\n'
        f"      <tr><th>Prvih {now['n']} dni</th><th>Povp.</th><th>Padavine</th><th>Zmrzal</th></tr>\n"
        f"      {rows}\n    </table></div>\n"
        f"    <p><em>Meritve postaje IREICA1, osveženo vsak dan. Stolpec »Zmrzal« je število dni z najnižjo temperaturo pod 0 °C. Snežne odeje postaja ne meri.</em></p>\n"
    ), end


def patch(html, block, end):
    if not RE.search(html):
        return html
    out = RE.sub(lambda m: m.group(1) + block + m.group(2), html, count=1)
    if out != html:
        out = re.sub(r'("dateModified": *")([^"]*)',
                     lambda m: m.group(1) + max(m.group(2), (end + datetime.timedelta(days=1)).isoformat()), out, count=1)
    return out


def main():
    with open(os.path.join(ROOT, "history.json"), encoding="utf-8") as f:
        hist = json.load(f)
    res = build(hist)
    if not res:
        print("Zima doslej: premalo dni, blok ostane nespremenjen.")
        return
    with open(ARTICLE, encoding="utf-8") as f:
        old = f.read()
    new = patch(old, *res)
    if new != old:
        with open(ARTICLE, "w", encoding="utf-8") as f:
            f.write(new)
        print(f"Zima doslej: posodobljeno do {res[1]}.")


if __name__ == "__main__":
    main()
