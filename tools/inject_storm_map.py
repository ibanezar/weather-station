#!/usr/bin/env python3
"""
tools/inject_storm_map.py — vgradi dnevno nevihtno karto Slovenije na
/nevihte/.

Bere og/storm-map/latest.json (piše ga tools/generate_storm_map.py) in
zapiše blok med markerja WX-STORMMAP. Isti vzorec kot
tools/inject_arso_warnings.py: markerja mora na stran zapisati generator
(generate_nevihte_page.py) vnaprej, sicer skript javi napako in konča z 1.

Wired into: .github/workflows/storm-map.yml

Usage:
  python3 tools/inject_storm_map.py [--dry-run]
"""
import datetime
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import okvir  # noqa: E402
PAGE = os.path.join(ROOT, "nevihte", "index.html")
LATEST = os.path.join(ROOT, "og", "storm-map", "latest.json")
START = "<!-- WX-STORMMAP:START (auto: tools/inject_storm_map.py) -->"
END = "<!-- WX-STORMMAP:END -->"


def esc(s):
    return html.escape(str(s or ""), quote=True)


def build_block(meta):
    date = esc(meta.get("date", ""))
    level = esc(meta.get("national_level", "—"))
    place = esc(meta.get("national_place", "—"))
    image = esc(meta.get("image", ""))
    # tools/nevihte-forecast.yml zdaj to pokliče tudi zjutraj, s še včerajšnjo
    # (ali starejšo, če je storm-map.yml zaradi zamude GitHubovega crona
    # zamudil svoje okno) karto — brez opombe bi besedilo trdilo "danes" za
    # dan, ki to ni. Datum je zato vedno izpisan, opomba o starosti pa se
    # doda samo, kadar karta res ni od danes (isto načelo kot renderFreshness()
    # v meteogasilec/gasilec.js: stare vrednosti ne skrivamo, samo označimo).
    is_today = meta.get("date") == datetime.date.today().isoformat()
    try:
        star = (datetime.date.today() - datetime.date.fromisoformat(meta["date"])).days
        date = okvir.seo_datum(meta["date"])
    except (KeyError, ValueError):
        star = 0
    if star > 3:   # storm-map.yml je pozimi na premoru: karta ne sme biti videti kot današnja in obljubljati nove do 7.00
        return (
            f'{START}\n'
            f'  <h2 id="karta">Nevihtna karta Slovenije</h2>\n'
            f'  <p class="archive-intro">Karta trenutno ne izhaja. Zadnja je z dne <strong>{date}</strong>: najvišji potencial '
            f'{level.lower()}, bliže {place}. Trenutno oceno za Rečico kaže vrh te strani.</p>\n'
            f'  <details class="ok-tab"><summary>Pokaži karto z dne {date}</summary><img src="{image}" alt="Nevihtna karta Slovenije, {date}" loading="lazy" width="1080" height="1350" '
            f'style="width:100%;height:auto;max-width:720px;border-radius:14px;display:block;margin:.6rem auto 0"></details>\n'
            f'  {END}'
        )
    note = (
        "" if is_today else
        f'  <p class="muted-note" style="margin:.5rem 0 0">Prikazana karta je iz {date} — '
        f'današnja bo na voljo predvidoma do 7.00.</p>\n'
    )
    # Pozni tek (storm_map_gate.LATE_END): karta, nastala po 8:00, ne sme trditi,
    # da je »izdana do 7:00« — ocena velja za preostanek dneva od izdaje naprej.
    try:
        issued = datetime.datetime.fromisoformat(meta.get("issued_at", ""))
        late = is_today and issued.hour >= 8
        issued_hm = f"{issued.hour}.{issued:%M}"
    except ValueError:
        late, issued_hm = False, ""
    if late:
        note += (f'  <p class="muted-note" style="margin:.5rem 0 0">Karta je nastala šele ob {issued_hm} '
                 f'(zamuda samodejnega zagona), zato velja ocena za preostanek dneva od takrat naprej.</p>\n')
    return (
        f'{START}\n'
        f'  <h2 id="karta">Nevihtna karta Slovenije — danes</h2>\n'
        f'  <p class="archive-intro">Najvišji nevihtni potencial za {date} je <strong>{level}</strong>, '
        f'pričakovan bliže {place}. Karta prikazuje oceno po vsej Sloveniji iz iste formule kot zgornji '
        f'indeksi (Open-Meteo) — ni uradno opozorilo ARSO, ob običajnem teku izdana do 7.00 zjutraj.</p>\n'
        f'  <img src="{image}" alt="Nevihtna karta Slovenije, {date}" loading="lazy" width="1080" height="1350" '
        f'style="width:100%;height:auto;max-width:720px;border-radius:16px;display:block;margin:0 auto">\n'
        f'{note}'
        f'  {END}'
    )


def main():
    dry = "--dry-run" in sys.argv[1:]
    if not os.path.exists(PAGE):
        print(f"ERROR: {PAGE} ne obstaja.", file=sys.stderr)
        return 1
    page = open(PAGE, encoding="utf-8").read()
    if START not in page or END not in page:
        print("ERROR: markerjev WX-STORMMAP ni v /nevihte/ — poženi najprej "
              "tools/generate_nevihte_page.py.", file=sys.stderr)
        return 1

    try:
        meta = json.load(open(LATEST, encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Karta ni na voljo ({e}) — blok ostane nespremenjen.", file=sys.stderr)
        return 0

    block = build_block(meta)
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, page, flags=re.S)

    if dry:
        print(f"--dry-run: {meta.get('national_level')}; "
              f"{'sprememba' if new != page else 'brez sprememb'}")
        return 0
    if new != page:
        open(PAGE, "w", encoding="utf-8").write(new)
        print(f"nevihte/index.html: karta posodobljena ({meta.get('national_level')}).")
    else:
        print("nevihte/index.html: karta brez sprememb.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
