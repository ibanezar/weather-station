#!/usr/bin/env python3
"""/trendi/: povprečna temperatura po letih (izpisana že tu) in dnevni grafi vseh meritev od novembra 2019 (trendi/trendi.js).

Do 29. 12. 2026 je bila stran ročna in brez številk v HTML. Teče dnevno v seo-smart-routine.yml, ker je velika številka
povprečje zadnjih 365 dni. Bere samo zunanje meritve iz history.json; točnost MTR skripta prebere v brskalniku.

Uporaba: python3 tools/generate_trendi_page.py
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402
import okvir  # noqa: E402

URL = "/trendi/"
NASLOV = "Vremenski trendi Rečice ob Savinji — 6+ let podatkov"
OPIS = ("Kako se podnebje v Zgornji Savinjski dolini spreminja? Interaktivni grafi temperature, padavin in vetra od 2019 do danes, "
        "vsi na enem mestu.")
POLNO = 350   # toliko dni mora imeti leto, da šteje v povprečje (kot compute_climate() v seo_smart_routine.py)
ECHARTS = "https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"

CSS = """<style>
html.okvir{--tr-hot:#c2410c;--tr-avg:#475569;--tr-low:#0369a1}html.okvir[data-theme=dark]{--tr-hot:#fb923c;--tr-avg:#e2e8f0;--tr-low:#4d9ff8}
.tr-gumbi{display:flex;flex-wrap:wrap;align-items:center;gap:.4rem;margin:1.2rem 0 .7rem}.tr-gumbi>span{margin-right:.3rem;font-size:.875rem;color:var(--muted)}
.range-btn{min-height:44px;padding:0 1rem;border:1px solid var(--proga);border-radius:var(--r-pill);background:var(--card-bg);color:var(--text);font:600 .875rem/1 'Inter','Inter Fallback',sans-serif;cursor:pointer}
.range-btn:hover{border-color:currentColor}.range-btn[aria-pressed=true]{background:var(--text);border-color:var(--text);color:var(--bg)}.range-btn:disabled{opacity:.5;cursor:default}
.tr-g{display:grid;gap:.55rem;grid-template-columns:minmax(0,1fr)}.tr-g>.ok-k{margin:0}.chart-div{width:100%;height:260px;margin-top:.5rem;touch-action:pan-y}
.tr-g .ok-leg{margin-top:.3rem}.ok-leg i.crt{height:0;border-radius:0;background:none;border-top:2px dashed var(--c);vertical-align:middle}
.tr-stanje{margin:.4rem 0 0;font-size:.9375rem;color:var(--muted)}
.tr-mtr{display:flex;flex-wrap:wrap;gap:.2rem 1rem;align-items:baseline;margin:0}.tr-mtr b{font-size:var(--fs-val-wide);line-height:1.2}
.tr-zan{display:flex;flex-wrap:wrap;gap:1.2rem}.tr-zan>div{flex:1 1 280px;min-width:0}.tr-zan svg{display:block;width:100%;max-width:380px;height:auto}.tr-zan text{font:500 12px 'Inter','Inter Fallback',sans-serif;fill:var(--muted)}
#mtr-acc-body .ok-k{margin-top:.55rem}#mtr-acc-body h3{margin:0;font-size:1rem}#mtr-acc-body .tbl-x{overflow-x:auto}#mtr-acc-body .stats :is(th,td){text-align:left;padding-right:.8rem}
#mtr-acc-body:empty,#mtr-acc-loading{min-height:12rem}
@media (min-width:900px){.tr-g{grid-template-columns:repeat(2,minmax(0,1fr))}.tr-g>.sir{grid-column:1/-1}.tr-g>.sir .chart-div{height:320px}}
</style>"""

# (id, naslov, vir, legenda [(žeton barve, ime)], čez vso širino)
GRAFI = [
    ("temp", "Temperatura", "°C, po dnevih", [("--tr-hot", "najvišja"), ("--tr-avg", "povprečna"), ("--tr-low", "najnižja")], True),
    ("rain", "Padavine", "mm na dan", [], False),
    ("wind", "Veter", "km/h, najmočnejši sunek dneva", [], False),
    ("pressure", "Zračni tlak", "hPa", [("--tr-hot", "najvišji"), ("--tr-avg", "povprečni"), ("--tr-low", "najnižji")], False),
    ("dewpt", "Rosišče", "°C", [("--tr-hot", "najvišje"), ("--tr-avg", "povprečno"), ("--tr-low", "najnižje")], False),
    ("solar", "Sončno obsevanje", "W/m², dnevni vrh", [], False),
    ("uvi", "UV-indeks", "dnevni vrh", [], False),
]


def izracun(hist):
    """Povprečne temperature polnih let in zadnjih 365 dni (samo dnevi z meritvijo)."""
    dez = {}
    for d, v in hist.items():
        if v.get("precipTotal") is not None:
            dez.setdefault(d[:4], []).append(v["precipTotal"])
    t = {d: v["tempAvg"] for d, v in hist.items() if v.get("tempAvg") is not None}
    leta = {}
    for d, x in t.items():
        leta.setdefault(d[:4], []).append(x)
    leta = {y: sum(v) / len(v) for y, v in sorted(leta.items()) if len(v) >= POLNO}
    zadnji = sorted(t)[-365:]
    letos = sum(t[d] for d in zadnji) / len(zadnji)
    prej = {y: x for y, x in leta.items() if y != zadnji[-1][:4]}   # letošnje leto se z zadnjimi 365 dnevi skoraj v celoti prekriva
    return {"leta": leta, "letos": letos, "norma": sum(prej.values()) / len(prej), "prej": sorted(prej), "zadnji": zadnji[-1], "dez": {y: sum(v) for y, v in sorted(dez.items()) if len(v) >= POLNO}}


def ver(pot):
    with open(os.path.join(seo.ROOT, pot), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def telo(p):
    n = seo.num
    raz = round(p["letos"], 1) - round(p["norma"], 1)
    beseda = "enako" if abs(raz) < .05 else f"{n(abs(raz))} °C {'več' if raz > 0 else 'manj'}"
    top, hla = max(p["leta"], key=p["leta"].get), min(p["leta"], key=p["leta"].get)
    drob = seo.crumbs_html([("Meteorec", "/"), ("Trendi", None)])
    primerjava = f"povprečje let {p['prej'][0]}–{p['prej'][-1]}"
    vrh = okvir.vrh(drob, "Vremenski trendi", (n(p["letos"]), "°C"), [("Izmerjeno, postaja IREICA1", None), (f"Do {seo.fmtd(p['zadnji'])}", None)],
                    f"To je <b>{beseda}</b>{' kot' if abs(raz) < .05 else ' od'} {primerjava if abs(raz) < .05 else primerjava.replace('povprečje', 'povprečja', 1)} "
                    f"({n(p['norma'])} °C). Najtoplejše polno leto je {top}.", kaj="Povprečna temperatura zadnjih 365 dni")
    y = list(p["leta"])
    svg = okvir.graf(y, [p["leta"][k] for k in y], "°", True, ["--amber" if k == top else "--blue" for k in y],
                     "Povprečna temperatura po letih: " + ", ".join(f"{k} {n(p['leta'][k])} °C" for k in y), 1)
    leta = okvir.kartica("Povprečna temperatura po letih", "°C, polna leta meritev",
                         svg + f'<p class="ok-pj">Najtoplejše je bilo leto {top} ({n(p["leta"][top])} °C), najhladnejše {hla} ({n(p["leta"][hla])} °C). '
                         f'{len(y)} let je premalo, da bi iz njih sklepali o podnebnem trendu; mesečna povprečja so na strani <a href="/klima/">klima</a>.</p>')
    dl = list(p["dez"])
    mok, suh = max(dl, key=p["dez"].get), min(dl, key=p["dez"].get)
    dez = okvir.kartica("Padavine po letih", "mm, polna leta meritev",
                        okvir.graf(dl, [p["dez"][k] for k in dl], "", True, ["--amber" if k == mok else "--blue" for k in dl],
                                   "Padavine po letih: " + ", ".join(f"{k} {n(p['dez'][k], 0)} mm" for k in dl))
                        + f'<p class="ok-pj">Najbolj mokro je bilo leto {mok} ({n(p["dez"][mok], 0)} mm), najbolj suho {suh} ({n(p["dez"][suh], 0)} mm). '
                        f'Letos še ni konec leta, zato se vsota še povečuje. Po mesecih: <a href="/padavine/">padavine</a>.</p>'.replace("Letos še ni konec leta, zato se vsota še povečuje. ", f"Leto {seo.TODAY.year} še ni končano. " if str(seo.TODAY.year) in dl else ""))
    grafi = "\n".join(okvir.kartica(ime, vir, f'<div class="chart-div" id="chart-{k}" role="img" aria-label="{ime} po dnevih od novembra 2019, {vir}"></div>'
                                    + (f'<div class="ok-leg">{"".join(f"<span><i style=\"--c:var({c})\"></i>{t}</span>" for c, t in leg)}</div>' if leg else ""), "sir" if sir else "")
                      for k, ime, vir, leg, sir in GRAFI)
    crte = '<div class="ok-leg"><span><i style="--c:var(--tr-{0})"></i>MTR</span><span><i class="crt" style="--c:var(--tr-{0})"></i>Open-Meteo</span></div>'
    mae = "".join(okvir.kartica(f"Napaka pri {k} temperaturi", "°C, povprečje 30 dni",
                                f'<div class="chart-div" id="mtr-acc-chart-{i}" role="img" aria-label="30-dnevna povprečna absolutna napaka (MAE) za {k.replace("najvišji", "najvišjo").replace("najnižji", "najnižjo")} temperaturo: MTR in Open-Meteo"></div>'
                                + crte.format(b)) for k, i, b in (("najvišji", "tmax", "hot"), ("najnižji", "tmin", "low")))
    return f'''{vrh}
<div class="tr-g">{leta}{dez}</div>
<h2 id="grafi">Vse meritve po dnevih</h2>
<p>Interaktivni grafi meritev postaje <strong>IREICA1</strong> od novembra 2019. Izberite obdobje ali povlecite drsnik pod grafom; vsi grafi kažejo isto obdobje.</p>
<div class="tr-gumbi" role="group" aria-label="Časovno obdobje" id="tr-obdobje">
  <button type="button" class="range-btn" data-days="30" aria-pressed="false">30 dni</button>
  <button type="button" class="range-btn" data-days="90" aria-pressed="false">90 dni</button>
  <button type="button" class="range-btn" data-days="365" aria-pressed="false">1 leto</button>
  <button type="button" class="range-btn" data-days="0" aria-pressed="true">Vse</button>
</div>
<p class="tr-stanje" id="loading" role="status">Nalagam podatke …</p>
<div class="tr-g" id="charts">
{grafi}
</div>
<section id="mtr-accuracy">
<h2>Točnost napovedi MTR skozi čas</h2>
<p>Kako natančen je naš poskusni model <strong>MTR</strong> v primerjavi s surovim Open-Meteo: dan za dnem, proti meritvam postaje IREICA1. <a href="/tocnost-napovedi/">Lestvica vseh virov za jutri (tudi ARSO in ECMWF AIFS)</a></p>
<p class="tr-stanje" id="mtr-acc-loading" role="status">Nalagam podatke …</p>
<div id="mtr-acc-body" hidden>
<div class="tr-gumbi" role="group" aria-label="Za koliko dni naprej" id="mtr-acc-leadbtns">
  <button type="button" class="range-btn" data-lead="1" aria-pressed="true">Za jutri (D+1)</button>
  <button type="button" class="range-btn" data-lead="2" aria-pressed="false">Za pojutrišnjem (D+2)</button>
</div>
<div id="mtr-acc-badge"></div>
<div class="tr-g" style="margin-top:.55rem">{mae}</div>
<div class="tr-g"><div id="mtr-acc-seasons"></div><div id="mtr-acc-situations"></div></div>
<div id="mtr-reliability"></div>
</div>
</section>'''


def main():
    with open(os.path.join(seo.ROOT, "history.json"), encoding="utf-8") as f:
        p = izracun(json.load(f))
    shema = "\n".join([seo.webpage_schema(URL, NASLOV, OPIS, date_modified=p["zadnji"]), seo.crumbs_schema([("Meteorec", "/"), ("Trendi", None)]), CSS])
    skripte = f'\n<script src="{ECHARTS}" defer></script>\n<script src="/trendi/trendi.js?v={ver("trendi/trendi.js")}" defer></script>'
    seo.write_page("trendi/index.html", seo.page_shell(NASLOV, OPIS, URL, shema, telo(p) + skripte, okvir="data"), force=True)
    print("  → trendi/index.html")


if __name__ == "__main__":
    main()
