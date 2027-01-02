#!/usr/bin/env python3
"""
tools/inject_arso_warnings.py — aktivna opozorila ARSO na /nevihte/.

Zakaj: doslej je vsako opozorilo dobilo svojo blog objavo. GA4 (21. 7. – 17. 8.)
pokaže, da jih nihče ne bere — 5 objav, 10 ogledov, **0 sekund** povprečnega
časa branja; v Search Consoleu skupaj en klik. Objave torej niso prinesle
obiska, so pa redčile blog (12 od 99 objav) in sitemap ter šle na FB/IG.

Opozorilo je stanje, ne novica: velja nekaj ur in se prekliče. Zato gre na
obstoječo stran /nevihte/, ki je za to tema, in ne v ločeno objavo z datumom.

Delovni tok na GitHubu zamuja ure, zato nevihte/opozorila.js v brskalniku posnetek
osveži z /arso-warning. build_body() in gradi() v tej datoteki sta namerna
podvojitev (test_parity.arso_blok).

Blok med markerjema WX-ARSO. Ko opozoril ni, blok to izrecno pove — prazen blok
bi bral kot okvara.

15. člen ZDMHS: kdor povzame opozorilo ARSO, mora navesti vir in čas izdaje.
Oboje ostaja v izpisu, ker je zahteva vezana na povzemanje, ne na to, kje je
povzetek objavljen. Čas izdaje in razvrstitev gradita isti funkciji kot doslej
(uvoženi iz generate_arso_newsjack_post) — ne podvajaj ju.

Wired into:
  .github/workflows/arso-newsjack.yml

Usage:
  python3 tools/inject_arso_warnings.py [--dry-run]
"""
import hashlib
import html
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import okvir  # noqa: E402 — emoji kategorij → ikone iz sklada
from generate_arso_newsjack_post import (CATEGORY, DEFAULT_CAT, KEYWORD_CATEGORY, LOCAL_TZ, classify,  # noqa: E402
                                         fetch_alerts, fmt_issued, parse_dt)

PAGE = os.path.join(ROOT, "nevihte", "index.html")
START = "<!-- WX-ARSO:START (auto: tools/inject_arso_warnings.py) -->"
END = "<!-- WX-ARSO:END -->"
JS = os.path.join(ROOT, "nevihte", "opozorila.js")
# stopnja ARSO → (pridevnik, naslov kartice, barva pike); ista tabela v nevihte/opozorila.js
RAVNI = {"red": ("rdeča", "Rdeče opozorilo", "--s3"),
         "orange": ("oranžna", "Oranžno opozorilo", "--s2"),
         "yellow": ("rumena", "Rumeno opozorilo", "--s1")}
VRSTNI = list(RAVNI)


def esc(s):
    return html.escape(str(s or ""), quote=True)


def sklon(n):
    """Slovenska števna oblika: ednina, dvojina, 3–4, 5+.

    Brez tega bi pisalo »je aktivnih 4 opozorila«. Odloča zadnji dve števki,
    ker 102 sledi isti obliki kot 2.
    """
    r100, r10 = n % 100, n % 10
    if r100 != 11 and r10 == 1:
        return f"je aktivno <strong>{n}</strong> opozorilo"
    if r100 not in (12, 13, 14) and r10 == 2:
        return f"sta aktivni <strong>{n}</strong> opozorili"
    if r100 not in (12, 13, 14) and r10 in (3, 4):
        return f"so aktivna <strong>{n}</strong> opozorila"
    return f"je aktivnih <strong>{n}</strong> opozoril"


def _veljavna(alerts, now_utc):
    """Brez poteklih, najhujša stopnja najprej."""
    def potekla(a):
        do = parse_dt(a.get("validEnd")) if a.get("validEnd") else None
        return do is not None and do.tzinfo is not None and do < now_utc

    return sorted((a for a in alerts if not potekla(a)),
                  key=lambda a: VRSTNI.index(a.get("level")) if a.get("level") in VRSTNI else len(VRSTNI))


def kategorije():
    """Kar nevihte/opozorila.js potrebuje za kartice; emoji so tu že zamenjani z ikonami."""
    def k(c):
        return {"glava": okvir.brez_emoji(f'{c.get("icon", "⚠️")} {esc(c.get("label", "vreme"))}'),
                "nasvet": c.get("practical", ""), "url": c.get("link_url", ""),
                "napis": okvir.brez_emoji(esc(c.get("link_label", "")))}

    return {"vrste": {t: k(c) for t, c in CATEGORY.items()}, "besede": KEYWORD_CATEGORY, "privzeto": k(DEFAULT_CAT)}


def build_body(alerts, issued, now_utc):
    stamp, exact = fmt_issued(issued, now_utc)
    # Samo datum, brez ure: workflow teče vsakih 15 minut in ura v besedilu bi
    # ob vsakem zagonu ustvarila commit, tudi ko se opozorila niso spremenila
    # (~96 commitov na dan iz čistega šuma). Za svežino aktivnih opozoril je
    # merodajen čas izdaje ARSO, ki je v izpisu tako ali tako.
    checked = (f'<time datetime="{now_utc.astimezone(LOCAL_TZ):%Y-%m-%d}">'
               f'{now_utc.astimezone(LOCAL_TZ):%-d. %-m. %Y}</time>')
    alerts = _veljavna(alerts, now_utc)

    if not alerts:
        return okvir.brez_emoji(
            '  <p class="archive-intro">Za severovzhodno Slovenijo trenutno <strong>ni '
            f'aktivnih opozoril</strong> ARSO. Preverjeno {checked}.</p>')

    cards = []
    for a in alerts:
        cat = classify(a) or {}
        raven = RAVNI.get(a.get("level"))
        glava = (f'<i class="ok-pika" style="--c:var({raven[2]})"></i> {raven[1]}' if raven
                 else f'{cat.get("icon", "⚠️")} {esc(cat.get("label", "vreme"))}')
        text = a.get("text") or a.get("desc") or a.get("more") or ""
        do = f' data-do="{esc(a["validEnd"])}"' if a.get("validEnd") else ""
        # `practical` je nasvet, kaj storiti — edino, kar je objava dodala
        # čez golo ARSO besedilo, zato ga obdržimo.
        practical = cat.get("practical", "")
        link = ""
        if cat.get("link_url") and cat.get("link_label"):
            link = (f'\n      <p class="muted-note" style="margin:.5rem 0 0">'
                    f'<a href="{esc(cat["link_url"])}">{esc(cat["link_label"])}</a></p>')
        cards.append(
            f'    <div class="card" style="margin-bottom:.9rem"{do}>\n'
            f'      <div class="clabel">{glava}</div>\n'
            f'      <p class="archive-intro" style="margin:0">{esc(text) or "—"}</p>'
            + (f'\n      <p style="margin:.6rem 0 0">{practical}</p>' if practical else "")
            + link + '\n    </div>')
    najvisja = RAVNI.get(alerts[0].get("level"))
    najvisja = f'Najvišja stopnja: <strong>{najvisja[0]}</strong>. ' if najvisja else ""
    return okvir.brez_emoji(
        f'  <p class="archive-intro">Za severovzhodno Slovenijo {sklon(len(alerts))} '
        f'ARSO. {najvisja}Vir: Agencija RS za okolje, '
        f'{esc(stamp)}; preverjeno {checked}. '
        f'Uradno besedilo in opozorila za vso Slovenijo so na '
        f'<a href="https://meteo.arso.gov.si/met/sl/warning/" target="_blank" '
        f'rel="noopener">strani ARSO</a>.</p>\n'
        + "\n".join(cards))


def frame(body):
    """Cel blok med markerjema: posnetek + skripta, ki ga v brskalniku osveži. Uporablja ga tudi generate_nevihte_page.py."""
    with open(JS, "rb") as f:
        ver = hashlib.md5(f.read()).hexdigest()[:8]
    kat = json.dumps(kategorije(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return (f'{START}\n'
            f'  <h2 id="opozorila">Aktivna opozorila ARSO</h2>\n'
            f'  <div id="arso-blok">\n{body}\n  </div>\n'
            f'  <script type="application/json" id="arso-kat">{kat}</script>\n'
            f'  <script src="/nevihte/opozorila.js?v={ver}" defer></script>\n'
            f'  {END}')


def build_block(alerts, issued, now_utc):
    return frame(build_body(alerts, issued, now_utc))


def main():
    dry = "--dry-run" in sys.argv[1:]
    if not os.path.exists(PAGE):
        print(f"ERROR: {PAGE} ne obstaja.", file=sys.stderr)
        return 1
    page = open(PAGE, encoding="utf-8").read()
    if START not in page or END not in page:
        print("ERROR: markerjev WX-ARSO ni v /nevihte/ — poženi najprej "
              "tools/generate_nevihte_page.py.", file=sys.stderr)
        return 1

    now_utc = datetime.now(timezone.utc)
    try:
        alerts, issued = fetch_alerts()
    except Exception as e:
        # Raje staro stanje kot prazna stran; workflow naj zaradi tega ne pade.
        print(f"ARSO vir ni dosegljiv ({e}) — blok ostane nespremenjen.", file=sys.stderr)
        return 0

    block = build_block(alerts, issued, now_utc)
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, page, flags=re.S)

    if dry:
        print(f"--dry-run: {len(alerts)} opozoril; "
              f"{'sprememba' if new != page else 'brez sprememb'}")
        return 0
    if new != page:
        open(PAGE, "w", encoding="utf-8").write(new)
        print(f"nevihte/index.html: {len(alerts)} aktivnih opozoril ARSO.")
    else:
        print("nevihte/index.html: opozorila brez sprememb.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
