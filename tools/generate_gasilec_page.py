#!/usr/bin/env python3
"""
tools/generate_gasilec_page.py — MeteoGasilec: požarna ogroženost in vreme za
intervencije.

Renders /meteogasilec/ (landing) + tri podstrani. Samostojen generator (isto
načelo kot pri generate_gobe_page.py — generatorji strani si ne delijo
knjižnic): uvaža samo skupne predloge iz generate_seo_pages (`seo`) in svoj
model iz gasilec_model.py (`fm`).

Vsebina:
  * Hero — današnji FWI (kanadska/EFFIS metodologija, isti izračun kot na
    naslovnici, glej gasilec_model.py) + 7-dnevni graf.
  * NASA FIRMS — dejansko zaznane toplotne anomalije v bližini (isti Worker
    endpoint /pozari kot na naslovnici, klican na novo od tu).
  * Sedem podstrani: intervencija/ (hiter operativni pogled — GPS lokacija,
    grafičen veter, detektor obrata vetra, lokalni FWI ko je GPS >2 km od
    Rečice, veter+teren prek Open-Meteo Elevation API, kopiraj briefing;
    klientska logika je v meteogasilec/gasilec.js, deljena med vsemi
    /meteogasilec/* stranmi), karta/ (Leaflet + OSM ploščice —
    hidranti/odvzemna mesta iz meteogasilec/hidranti.json,
    tools/fetch_hydrants.py, + FIRMS požarišča), kalkulator/ (cisterna,
    penilo, statični tlak), vodotoki/ (najbližje ARSO hidro postaje ob
    Savinji, uvožene iz generate_vodostaj_page.py), vreme-intervencije/
    (lokalni veter + nacionalni nevihtni potencial iz že objavljenega
    og/storm-map/latest.json), nasveti/ (kurjenje v naravi, kontakti),
    metodologija/ (razlaga FWI, viri, omejitve).

Usage:
  python3 tools/generate_gasilec_page.py
"""
import datetime as _dt
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo   # noqa: E402 — shared template helpers
import okvir  # noqa: E402
import gasilec_model as fm         # noqa: E402 — FWI model
import generate_vodostaj_page as vod  # noqa: E402 — ARSO hidro postaje (ne podvajaj fetch_arso_stations)
from asset_version import asset_href  # noqa: E402 — ?v=<hash> za gasilec.js
from generate_arso_newsjack_post import fetch_alerts as fetch_arso_alerts  # noqa: E402 — isti Worker klic, ne podvajaj

ROOT = seo.ROOT
TODAY = seo.TODAY
WORKER_BASE = "https://api.meteorec.si"
STORM_MAP_JSON = os.path.join(ROOT, "og", "storm-map", "latest.json")


def _esc(s):
    return str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


PAGE_CSS = """<style>
[hidden]{display:none!important}
.gf-feat{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(15rem,100%),1fr));gap:.6rem;margin-top:.8rem}
.gf-feat-card{display:grid;grid-template-columns:auto 1fr;gap:.1rem .8rem;align-content:start;padding:.85rem .95rem;border:1px solid var(--card-border);
  border-radius:var(--r-md);text-decoration:none!important;color:var(--text)!important}
.gf-feat-card:hover{border-color:currentColor}
.gf-feat-ic{grid-row:1/3;display:grid;place-items:center;width:2.4rem;height:2.4rem;border-radius:50%;background:color-mix(in srgb,var(--fa) 16%,transparent);
  color:var(--fa)}
.gf-feat-ic svg{width:1.35rem;height:1.35rem;display:block}
.gf-feat-title{font-weight:700;line-height:1.3}
.gf-feat-sub{font-size:.8125rem;color:var(--muted);line-height:1.45}
.okvir main .gf-note{font-size:.8125rem;color:var(--muted);line-height:1.55;margin:.6rem 0 0;max-width:44rem}
.gf-tbl{width:100%;border-collapse:collapse;font-size:.875rem;margin:.6rem 0 0;font-variant-numeric:tabular-nums}
.gf-tbl th,.gf-tbl td{padding:.5rem .6rem .5rem 0;border-bottom:1px solid var(--card-border);text-align:left}
.gf-tbl th{font-size:.8125rem;font-weight:600;color:var(--muted)}
.gf-tbl tbody tr:last-child td{border-bottom:0}
.gf-back{display:inline-flex;align-items:center;min-height:24px;margin-top:1.4rem;font-weight:600}
.gf-btn{display:inline-flex;align-items:center;justify-content:center;gap:.45rem;min-height:44px;padding:.5rem 1.15rem;border-radius:var(--r-pill);
  font:600 .9375rem/1.3 'Inter','Inter Fallback',sans-serif;text-decoration:none!important;border:1px solid transparent;cursor:pointer;background:#c81e1e;color:#fff!important}
.gf-btn:hover{background:#a81818}
.gf-btn.secondary{background:none;color:var(--text)!important;border-color:var(--proga)}
.gf-btn.secondary:hover{border-color:currentColor}
.ok-vrh .gf-btn{margin-top:1rem}
.gf-interv-loc{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:.6rem;margin:.2rem 0 .9rem}
.gf-interv-body{display:flex;gap:1.4rem;flex-wrap:wrap;align-items:center}
.gf-compass-wrap{flex:0 1 auto;max-width:100%;text-align:center;color:var(--text);margin:0 auto}
.gf-compass-lbl{max-width:100%;text-wrap:balance;font-size:.8125rem;color:var(--muted);margin-top:.2rem}
.gf-interv-stats{flex:1;min-width:min(220px,100%);display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem .9rem}
.gf-stat{display:flex;flex-direction:column}
.gf-stat b{font-size:1.25rem;line-height:1.25;font-variant-numeric:tabular-nums}
.gf-stat span{font-size:.8125rem;color:var(--muted);line-height:1.35}
.gf-shift-warn{margin-top:1rem;padding:.8rem 1rem;border-radius:var(--r-md);background:color-mix(in srgb,var(--s1) 14%,transparent);
  border:1px solid color-mix(in srgb,var(--s1) 55%,transparent);font-size:.9375rem;line-height:1.5}
.gf-shift-warn b{display:block;margin-bottom:.2rem}
.gf-briefing pre{white-space:pre-wrap;overflow-wrap:anywhere;font:400 .875rem/1.6 'Inter','Inter Fallback',sans-serif;color:var(--text);
  background:color-mix(in srgb,var(--text) 6%,transparent);border-radius:var(--r-md);padding:.8rem 1rem;margin:.6rem 0 .8rem}
.gf-briefing-actions{display:flex;gap:.6rem;flex-wrap:wrap}
.gf-calc-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(9.5rem,100%),1fr));gap:.8rem;margin:.6rem 0}
.gf-calc-row label{display:grid;gap:.3rem;font-size:.8125rem;color:var(--muted);align-content:end}
.gf-calc-row input{width:100%;min-height:44px;padding:.5rem .75rem;border:1px solid var(--proga);border-radius:var(--r-sm);background:var(--polje);color:var(--text);
  font:400 1rem/1.4 'Inter','Inter Fallback',sans-serif}
.gf-calc-result{font-size:1.25rem!important;font-weight:700;margin:.7rem 0 0!important;font-variant-numeric:tabular-nums;color:var(--text)}
.gf-arso-list{display:grid;gap:.5rem}
.gf-arso-item{padding:.7rem .9rem;border-radius:var(--r-md);font-size:.9375rem;line-height:1.5;--s:var(--s1);
  border:1px solid color-mix(in srgb,var(--s) 55%,transparent);background:color-mix(in srgb,var(--s) 12%,transparent)}
.gf-arso-item.gf-arso-orange{--s:var(--s2)}.gf-arso-item.gf-arso-red{--s:var(--s3)}
.gf-arso-item b{font-weight:600}
.gf-tip-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(15rem,100%),1fr));gap:.7rem 1.4rem;margin:.9rem 0 0}
.gf-tip-card,.gf-contact-card{display:flex;gap:.75rem;align-items:flex-start}
.gf-tip-ic,.gf-contact-ic{flex:none;display:grid;place-items:center;width:2.2rem;height:2.2rem;border-radius:50%;background:color-mix(in srgb,var(--fa) 16%,transparent);color:var(--fa)}
.gf-tip-ic svg,.gf-contact-ic svg{width:1.25rem;height:1.25rem;display:block}
.gf-tip-card p{margin:0;font-size:.875rem;line-height:1.5;color:var(--muted)}
.gf-contact-grid{display:grid;margin-top:.4rem}
.gf-contact-card{align-items:center;min-height:56px;padding:.55rem 0;border-bottom:1px solid var(--card-border);text-decoration:none!important;color:var(--text)!important}
.gf-contact-card:last-child{border-bottom:0}.gf-contact-card:hover b{text-decoration:underline}
.gf-contact-card b{display:block}.gf-contact-card span span{display:block;font-size:.8125rem;color:var(--muted)}
.gf-status-chip{display:inline-flex;align-items:center;gap:.4rem;margin-top:.8rem;font-size:.875rem;font-weight:600}
.ok-mr.po3{grid-template-columns:minmax(0,1fr)}
@media (min-width:761px){.ok-mr.po3{grid-template-columns:repeat(3,minmax(0,1fr))}}
.okvir main .ok-oz h2{margin:0;font:inherit;letter-spacing:0;color:inherit}
@media (min-width:1280px){.ok-vrh .gf-btn{margin-top:1.3rem}}
</style>"""


# stopnja FWI → barva okvirja (--s0 … --s3); besedna stopnja je vedno zraven, »Ekstremna« ima isto rdečo kot »Zelo visoka«
FWI_S = {"Nizka": 0, "Zmerna": 1, "Visoka": 2, "Zelo visoka": 3, "Ekstremna": 3}


def dec(v, d=1):
    return f"{v:.{d}f}".replace(".", ",").replace("-", "−")


def ura(iso):
    """»2026-12-29T05:00« → »5.00«."""
    return f"{int(iso[11:13])}.{iso[14:16]}"


def fwi_merilo(v):
    return okvir.merilo([(n, lo) for n, _c, lo, _hi in fm.FWI_LEVELS[1:]], v, dec(v), "", 45, (0, 1, 2, 3, 3))


def build_hero(payload):
    """Kartica z lastno oceno (FWI). Uradna opozorila so v vrhu strani in v kartici pred njo."""
    d = payload["days"]
    dan = [("danes" if x["date"] == payload["date"] else ["pon", "tor", "sre", "čet", "pet", "sob", "ned"][_dt.date.fromisoformat(x["date"]).weekday()]) for x in d]
    i = next((k for k, x in enumerate(d) if x["date"] == payload["date"]), None)
    g = okvir.graf(dan, [x["fwi"] for x in d], "", True, [f"--s{FWI_S[x['level']]}" for x in d], "Indeks FWI po dnevih: " + ", ".join(f"{o} {dec(x['fwi'])}" for o, x in zip(dan, d)),
                   1, i, (2, 1), polno=11.2)
    vrste = "".join(f'<tr><td>{seo.fmtd(x["date"])}</td><td>{dec(x["fwi"])}</td><td>{_esc(x["level"])}</td></tr>' for x in d)
    meje = ", ".join(f"{n.lower()} od {dec(lo)}" for n, _c, lo, _hi in fm.FWI_LEVELS[1:])
    _d = _dt.date.fromisoformat(payload["date"])
    return f'''  <h2>Indeks FWI po dnevih: naš izračun, ne uradna ocena</h2>
{g}
  {okvir.podrobno("Po dnevih v tabeli", f'<table class="gf-tbl"><thead><tr><th>Dan</th><th>FWI</th><th>Stopnja</th></tr></thead><tbody>{vrste}</tbody></table>')}
  <p class="gf-short"><strong>Na kratko:</strong> lokalni indeks požarne ogroženosti FWI za Rečico ob Savinji je
  {_d.day}. {_d.month}. {_d.year} {dec(payload["fwi"])} ({_esc(payload["level"]).lower()} ogroženost). To je izračun modela
  MeteoGasilec iz napovedi Open-Meteo, ne uradna ocena ARSO ali URSZR; uradna opozorila so na tej strani zgoraj.</p>
  <p class="gf-note">Kanadski indeks, ki ga za Evropo uporablja EFFIS. Do danes so vrednosti izračunane iz preteklih dni, naprej iz napovedi. Stopnje:
  nizka do {dec(fm.FWI_LEVELS[1][2])}, {meje}. Ista <a href="/meteogasilec/metodologija/">metodologija</a> kot na naslovnici, tu izračunana na strežniku.</p>
  <p class="gf-note gf-fresh" id="gf-fresh" data-generated="{_esc(payload.get("generated"))}">Posodobljeno {seo.fmtd(TODAY.isoformat())}</p>'''


_FI_OGROZENOST = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M12 3.6c-3.4 0-6 2.8-6 6.6 0 3.2 2 4.6 2 7a4 4 0 0 0 8 0c0-2.4 2-3.8 2-7 0-3.8-2.6-6.6-6-6.6Z" '
    'fill="currentColor" fill-opacity=".2" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
    '<path d="M12 9c-1.4 1.6-1.8 3-.8 4.4 1 1.4-.2 2.2-1 1.6" stroke="currentColor" stroke-width="1.5" '
    'stroke-linecap="round"/></svg>')
_FI_VETER = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M3 8.6h11.5a2.7 2.7 0 1 0-2.6-3.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
    '<path d="M3 13h15a2.9 2.9 0 1 1-2.8 3.7" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
    '<path d="M3 17.4h8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" opacity=".7"/></svg>')
_FI_NASVETI = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<rect x="4" y="2.8" width="16" height="18.4" rx="2.6" fill="currentColor" fill-opacity=".14" '
    'stroke="currentColor" stroke-width="1.6"/>'
    '<path d="m7.4 8 1.5 1.5 2.6-2.8" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
    'stroke-linejoin="round"/>'
    '<path d="M13.6 8.2h3.2M7.4 13.4h9.2M7.4 17.4h9.2" stroke="currentColor" stroke-width="1.5" '
    'stroke-linecap="round" opacity=".7"/></svg>')

_FI_INTERV = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M12 2.6c-3.7 0-6.4 2.9-6.4 6.5 0 4.5 5.1 10.4 6 11.4a.6.6 0 0 0 .8 0c.9-1 6-6.9 6-11.4 '
    '0-3.6-2.7-6.5-6.4-6.5Z" fill="currentColor" fill-opacity=".18" stroke="currentColor" stroke-width="1.6" '
    'stroke-linejoin="round"/><circle cx="12" cy="9.2" r="2.3" fill="currentColor"/></svg>')
_FI_KARTA = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M9 4 4 6v14l5-2 6 2 5-2V4l-5 2-6-2Z" fill="currentColor" fill-opacity=".14" '
    'stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
    '<path d="M9 4v14M15 6v14" stroke="currentColor" stroke-width="1.4" opacity=".6"/>'
    '<circle cx="12" cy="11" r="2.1" fill="currentColor"/></svg>')
_FI_KALK = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<rect x="4.5" y="2.8" width="15" height="18.4" rx="2.4" fill="currentColor" fill-opacity=".14" '
    'stroke="currentColor" stroke-width="1.6"/>'
    '<rect x="7" y="5.4" width="10" height="3.4" rx="0.8" stroke="currentColor" stroke-width="1.4"/>'
    '<circle cx="8" cy="12.6" r="1.05" fill="currentColor"/><circle cx="12" cy="12.6" r="1.05" fill="currentColor"/>'
    '<circle cx="16" cy="12.6" r="1.05" fill="currentColor"/><circle cx="8" cy="16.6" r="1.05" fill="currentColor"/>'
    '<circle cx="12" cy="16.6" r="1.05" fill="currentColor"/><circle cx="16" cy="16.6" r="1.05" fill="currentColor"/>'
    '</svg>')
_FI_VODA = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M12 3.2c2.6 3.6 5.6 7.6 5.6 11a5.6 5.6 0 1 1-11.2 0c0-3.4 3-7.4 5.6-11Z" '
    'fill="currentColor" fill-opacity=".18" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
    '<path d="M8.8 15.4a3.2 3.2 0 0 0 3.2 3.2" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/>'
    '</svg>')

# ── ikone za nasveti/ (kurjenje, kontakti) ───────────────────────────────────
_FI_CIGARETTE = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<rect x="3" y="10.6" width="14" height="4.2" rx="1" fill="currentColor" fill-opacity=".16" '
    'stroke="currentColor" stroke-width="1.5"/>'
    '<rect x="14.4" y="10.6" width="3" height="4.2" fill="currentColor" fill-opacity=".4"/>'
    '<path d="M18 8.6c1 .9 1 2.1 0 3M20.2 7c1.6 1.4 1.6 3.4 0 4.8" stroke="currentColor" stroke-width="1.4" '
    'stroke-linecap="round"/><path d="M4 18.4h16" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" '
    'opacity=".5"/></svg>')
_FI_WATCHFIRE = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M12 3.6c-3.4 0-6 2.8-6 6.6 0 3.2 2 4.6 2 7a4 4 0 0 0 8 0c0-2.4 2-3.8 2-7 0-3.8-2.6-6.6-6-6.6Z" '
    'fill="currentColor" fill-opacity=".18" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
    '<path d="m9.3 12.6 1.8 1.8 3.6-3.9" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
    'stroke-linejoin="round"/></svg>')
_FI_PHONE = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M5.5 4h3l1.5 4-2 1.5a11 11 0 0 0 5.5 5.5l1.5-2 4 1.5v3a1.5 1.5 0 0 1-1.6 1.5A15.5 15.5 0 0 1 4 5.6 1.5 1.5 0 0 1 5.5 4Z" '
    'fill="currentColor" fill-opacity=".18" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>')
_FI_SHIELD = ('<svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M12 3.4 19 6v5.4c0 4.6-3 7.8-7 9.2-4-1.4-7-4.6-7-9.2V6l7-2.6Z" fill="currentColor" fill-opacity=".16" '
    'stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/>'
    '<path d="m9 12 2 2 4-4.4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg>')

FEATURES = [
    ("/meteogasilec/intervencija/", _FI_INTERV, "--red", "Intervencija zdaj",
     "Tvoja lokacija (GPS): veter, obrat vetra, FWI in kopiraj briefing."),
    ("/meteogasilec/karta/", _FI_KARTA, "--blue", "Operativna karta in hidranti",
     "Hidranti, odvzemna mesta in zaznana požarišča (FIRMS) na eni interaktivni karti."),
    ("/meteogasilec/metodologija/", _FI_OGROZENOST, "--amber", "Kako se izračuna FWI",
     "Sestavine kanadskega indeksa (FFMC/DMC/DC/ISI/BUI) in kaj indeks ni."),
    ("/nevihte/", _FI_OGROZENOST, "--amber", "Aktivna opozorila ARSO",
     "Vključno s kategorijo »požarna ogroženost«, sproti vsakih 15 minut."),
    ("/meteogasilec/vreme-intervencije/", _FI_VETER, "--cyan", "Vreme za intervencije",
     "Veter, sunki in nacionalni nevihtni potencial za danes."),
    ("/meteogasilec/kalkulator/", _FI_KALK, "--purple", "Gasilski kalkulator",
     "Praznjenje cisterne, penilo in statični tlak iz višinske razlike."),
    ("/meteogasilec/vodotoki/", _FI_VODA, "--cyan", "Vodotoki",
     "Najbližje merilne postaje ARSO ob Savinji — vodostaj in pretok."),
    ("/meteogasilec/nasveti/", _FI_NASVETI, "--green", "Kurjenje v naravi in kontakti",
     "Kdaj sme in kdaj ne sme, 112, URSZR, Gasilska zveza Slovenije."),
]


def feature_cards_html():
    cards = "\n".join(
        f'    <a class="gf-feat-card" href="{href}" style="--fa:var({accent})"><span class="gf-feat-ic" aria-hidden="true">{icon}</span>'
        f'<span class="gf-feat-title">{_esc(title)}</span><span class="gf-feat-sub">{_esc(sub)}</span></a>'
        for href, icon, accent, title, sub in FEATURES)
    return f'<!--ok:siroko-->  <h2>Orodja za gasilce</h2>\n  <div class="gf-feat">\n{cards}\n  </div>'


def firms_widget_html():
    return f'''<!--ok-->  <div class="gf-firms">
    <h2>Aktivna požarišča (NASA FIRMS)</h2>
    <div id="gf-firms-body" style="min-height:3.2rem">Nalaganje …</div>
    <p class="gf-note">Sateliti (MODIS/VIIRS) zaznavajo toplotne anomalije, med katere sodi tudi kmetijsko sežiganje —
    zaznava sama po sebi ni potrjen gozdni požar.</p>
  </div>
  <script>(function(){{
    var el=document.getElementById('gf-firms-body');
    fetch('{WORKER_BASE}/pozari').then(function(r){{return r.json();}}).then(function(d){{
      if(!d||d.configured===false){{el.innerHTML='<p class="gf-note">Vir trenutno ni na voljo.</p>';return;}}
      if(!d.total){{el.innerHTML='<p style="margin:0">V zadnjih '+d.days+' dneh nad Slovenijo ni zaznanih toplotnih anomalij.</p>';return;}}
      var rows=(d.fires||[]).slice(0,8).map(function(it){{
        var t=(it.time||'').padStart(4,'0');
        return '<tr><td>'+(it.dist!=null?it.dist+' km':'—')+'</td><td>'+(t?+t.slice(0,2)+'.'+t.slice(2)+' UTC':'—')+'</td>'
          +'<td>'+(it.conf||'—')+'</td><td>'+(it.frp!=null?it.frp.toFixed(0):'—')+'</td></tr>';
      }}).join('');
      el.innerHTML='<p style="margin:0 0 .5rem"><b>'+d.total+'</b> zaznav v zadnjih '+d.days+' dneh, '+d.within50+' znotraj 50 km.</p>'
        +'<table class="gf-tbl"><thead><tr><th>Razdalja</th><th>Čas</th><th>Zaupanje</th><th>FRP (MW)</th></tr></thead>'
        +'<tbody>'+rows+'</tbody></table>';
    }}).catch(function(){{el.innerHTML='<p class="gf-note">Vir trenutno ni na voljo.</p>';}});
  }})();</script>'''


_ARSO_S = {"red": 3, "orange": 2, "yellow": 1}


def _pika(s):
    return f'<i class="ok-pika" style="--c:var(--s{s})"></i>'


def arso_stanje(alerts, fetch_ok):
    """Velika beseda v vrhu: (vrednost, enota). Neuspelo preverjanje ni »ni opozoril«. Kopija: renderArsoVrh() v gasilec.js."""
    if not fetch_ok:
        return "Ni podatka", ""
    n = len(alerts)
    k = n % 100
    return (str(n), {1: "opozorilo", 2: "opozorili", 3: "opozorila", 4: "opozorila"}.get(k, "opozoril")) if n else ("Ni opozoril", "")


def _arso_alerts_body_html(alerts, fetch_ok, compact):
    """Isti HTML kot uspešna veja Gasilec.renderArsoWidget() v gasilec.js — tako se ob nalaganju JS ne vidi vizualni
    skok, ko klientski živi podatek povozi ta strežniški posnetek.

    `fetch_ok=False` NIKOLI ne izpiše "ni aktivnih opozoril" — to bi bila
    varnostno nevarna napačno-negativna trditev (nismo preverili, ne da jih
    ni). Namesto tega pove, da preverjanje ni uspelo, in usmeri na uradno
    stran ARSO."""
    if not fetch_ok:
        return ('<p class="gf-note" style="margin:0">⚠ Uradnih opozoril trenutno ni bilo mogoče preveriti. '
                'Poskusi znova čez nekaj minut ali preveri neposredno na '
                '<a href="https://meteo.arso.gov.si/met/sl/warning/" target="_blank" rel="noopener">'
                'strani ARSO</a>.</p>')
    if not alerts:
        msg = "Ni aktivnih uradnih opozoril ARSO." if compact else "Trenutno ni aktivnih uradnih opozoril ARSO za to območje."
        return f'<p class="gf-note" style="margin:0">{_pika(0)} {msg}</p>'
    items = []
    for a in alerts:
        level = a.get("level") if a.get("level") in _ARSO_S else "yellow"
        text = _esc(a.get("text") or a.get("desc") or "Opozorilo")
        items.append(f'<div class="gf-arso-item gf-arso-{level}">{_pika(_ARSO_S[level])} <b>{text}</b></div>')
    return f'<div class="gf-arso-list">{"".join(items)}</div>'


def arso_widget_html(alerts, fetch_ok, checked_at, compact=False):
    """Uradna opozorila ARSO — isti Worker endpoint kot
    generate_arso_newsjack_post.py/fetch_alerts() in /nevihte/ WX-ARSO.

    Za razliko od prejšnje različice (samo "Preverjam …", brez vsebine dokler
    JS ne odgovori) je zdaj strežniško izrisan zadnji znan posnetek — MeteoGasilec
    je varnostno-kritično orodje in nalagajoč se placeholder ne sme delovati kot
    odgovor, če je JS počasen ali ne steče. Klientski Gasilec.renderArsoWidget()
    ta posnetek na nalaganju osveži z živimi podatki (opozorilo je stanje, ne
    novica — enkrat-dnevni posnetek bi v urah zastaral, glej CLAUDE.md); če
    osvežitev spodleti, gasilec.js pusti ta posnetek namesto da ga izbriše."""
    body_id = "gf-arso-compact" if compact else "gf-arso-body"
    body = _arso_alerts_body_html(alerts, fetch_ok, compact)
    if compact:
        return f'''<!--ok-->  <h2>Uradna opozorila ARSO</h2>
  <div id="{body_id}">{body}</div>
  <p class="gf-note">Preverjeno {_esc(checked_at)}, v brskalniku se osveži. <a href="https://meteo.arso.gov.si/met/sl/warning/" target="_blank" rel="noopener">Vsa
  opozorila ARSO</a>.</p>'''
    return f'''  <h2 id="opozorila">Uradna opozorila ARSO</h2>
  <div id="{body_id}">{body}</div>
  <p class="gf-note">Vir: Agencija RS za okolje. Uradna vremenska opozorila so ločena od lastnih ocen MeteoGasilca (FWI, obrat vetra).
  Preverjeno {_esc(checked_at)}, v brskalniku se osvežijo sproti. Vsa opozorila za Slovenijo:
  <a href="https://meteo.arso.gov.si/met/sl/warning/" target="_blank" rel="noopener">stran ARSO</a>.</p>'''


def subpage_shell(slug, title, desc, inner_html, extra_head="", **vrh):
    """`vrh` so argumenti okvir.prenovi() (velika, cipi, odgovor, merilo, kaj, levo, ploscice)."""
    url = f"/meteogasilec/{slug}/"
    crumbs = [("Meteorec", "/"), ("MeteoGasilec", "/meteogasilec/"), (title, None)]
    schema = "\n".join([seo.webpage_schema(url, title, desc), seo.crumbs_schema(crumbs)])
    head_extras = schema + "\n" + PAGE_CSS + ("\n" + extra_head if extra_head else "")
    body = f'''{seo.crumbs_html(crumbs)}
  <h1 class="page-title">{title}</h1>
{inner_html}'''
    body = okvir.prenovi(body, **vrh) + '\n  <a class="gf-back" href="/meteogasilec/">← Nazaj na MeteoGasilec</a>'
    html = seo.page_shell(f"{title} — MeteoGasilec", desc, url, head_extras, body, okvir="okolje", znamka="gasilec")
    seo.write_page(f"meteogasilec/{slug}/index.html", html, force=True)
    return url


# ── veter za intervencije ────────────────────────────────────────────────────

def fetch_wind_hourly():
    params = urllib.parse.urlencode({
        "latitude": fm.LAT, "longitude": fm.LON,
        "hourly": "wind_speed_10m,wind_gusts_10m,wind_direction_10m",
        "forecast_days": 2, "timezone": "Europe/Ljubljana",
    })
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


_DIRS = ["S", "SSV", "SV", "VSV", "V", "VJV", "JV", "JJV", "J", "JJZ", "JZ", "ZJZ", "Z", "ZSZ", "SZ", "SSZ"]


def _dir_label(deg):
    return _DIRS[round(deg / 22.5) % 16]


def load_storm_map():
    try:
        with open(STORM_MAP_JSON, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def build_vreme_intervencije_page():
    rows_html, graf, vrh = "<tr><td colspan='4'>Vetrovna napoved trenutno ni na voljo.</td></tr>", "", {}
    try:
        data = fetch_wind_hourly()
        h = data.get("hourly") or {}
        times = h.get("time") or []
        spd = h.get("wind_speed_10m") or []
        gust = h.get("wind_gusts_10m") or []
        wdir = h.get("wind_direction_10m") or []
        now_iso = okvir.zdaj_lj().strftime("%Y-%m-%dT%H:00")
        start = next((i for i, t in enumerate(times) if t >= now_iso), 0)
        ure = [ura(t).split(".")[0] + "h" for t in times[start:start + 24]]
        g24 = gust[start:start + 24]
        if ure and len(g24) == len(ure) and None not in g24:
            mx = max(g24)
            kdaj = times[start + g24.index(mx)]
            graf = okvir.graf(ure, g24, "", True, "--blue", f"Napovedani sunki vetra naslednjih 24 ur, največ {mx:.0f} km/h", 0, None, (4, 2), polno=30) + '<p class="gf-note">Napovedani sunki po urah, km/h.</p>'
            vrh = {"velika": (f"{mx:.0f}", "km/h"), "kaj": "Najmočnejši napovedani sunki, naslednjih 24 ur",
                   "cipi": [("Napoved Open-Meteo, ne meritev", None), (f"Veter zdaj {spd[start]:.0f} km/h, {_dir_label(wdir[start])}", None)],
                   "odgovor": f'Najmočnejši sunki so napovedani {"danes" if kdaj[:10] == okvir.zdaj_lj().date().isoformat() else "jutri"} okoli {ura(kdaj)}, veter bo takrat pihal iz smeri {_dir_label(wdir[start + g24.index(mx)])}.'}
        rows = []
        for i in range(start, min(start + 24, len(times)), 3):
            t = times[i]
            hh = ura(t)
            day = "danes" if t[:10] == okvir.zdaj_lj().date().isoformat() else "jutri"
            rows.append(
                f"<tr><td>{day} {hh}</td><td>{spd[i]:.0f} km/h</td>"
                f"<td>{gust[i]:.0f} km/h</td><td>{_dir_label(wdir[i])}</td></tr>"
            )
        rows_html = "\n".join(rows)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, IndexError, TypeError) as e:
        print(f"  ⚠ veter: {e}", file=sys.stderr)

    storm = load_storm_map()
    storm_html = ""
    # Karta se mora nanašati na DANES: brez te preveritve je stran en mesec (od 31. 8.,
    # ko je nevihtna karta nehala nastajati) kot »danes« kazala EKSTREMNO iz avgusta —
    # na strani, ki jo gasilci berejo med intervencijo (revizija 1. 10. 2026).
    if storm and storm.get("date") != TODAY.isoformat():
        storm_html = f'''  <h2>Nacionalni nevihtni potencial danes</h2>
  <p>Današnja nevihtna karta še ni izdana (zadnja je z dne {seo.fmtd(storm["date"]) if storm.get("date") else "–"}).
  <a href="/nevihte/">Stanje in razlaga na strani Nevihte →</a></p>'''
        storm = None
    if storm:
        storm_html = f'''  <h2>Nacionalni nevihtni potencial danes</h2>
  <p>Najvišja pričakovana ocena danes v Sloveniji: <b>{storm.get("national_score")} ({storm.get("national_level")})</b>,
  okoli {_esc(str(storm.get("national_hour")).replace(":", "."))} pri kraju {_esc(storm.get("national_place"))}.
  Ocena je izpeljana iz CAPE, striženja vetra in indeksov nestabilnosti — <a href="/nevihte/">celotna karta in razlaga →</a></p>'''

    inner = f'''  <p class="post-meta">Veter, sunki in nevihtni potencial za naslednjih 24 ur — dopolnilo k požarnemu
  indeksu za presojo širjenja ognja in varnosti med intervencijo.</p>
  <h2>Veter: Rečica ob Savinji</h2>
{graf}
  <table class="gf-tbl">
    <thead><tr><th>Čas</th><th>Hitrost</th><th>Sunki</th><th>Smer</th></tr></thead>
    <tbody>
{rows_html}
    </tbody>
  </table>
{storm_html}
  <h2>Strele in radar v živo</h2>
  <p>Trenutne strele (Blitzortung) in radarska slika sta na voljo na <a href="/#tab-storm">naslovnici</a> (zavihek »Lovec na nevihte«).</p>'''
    return subpage_shell("vreme-intervencije", "Vreme za intervencije",
                          "Veter, sunki vetra in nacionalni nevihtni potencial za Rečico ob Savinji — "
                          "podatki v pomoč gasilskim intervencijam.", inner, **vrh)


# ── intervencija zdaj (GPS) ──────────────────────────────────────────────────

def fetch_current_hourly(lat=None, lon=None):
    """Urni temp/vlaga/padavine/veter za naslednja 2 dni — vhod za rezervni
    (brez-JS) prikaz na /intervencija/. Isti Open-Meteo forecast endpoint kot
    JS na tej strani kliče v brskalniku (glej Gasilec bootstrap spodaj),
    samo za privzeto lokacijo (Rečica ob Savinji)."""
    params = urllib.parse.urlencode({
        "latitude": lat or fm.LAT, "longitude": lon or fm.LON,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,"
                  "wind_speed_10m,wind_gusts_10m,wind_direction_10m",
        "forecast_days": 2, "timezone": "Europe/Ljubljana",
    })
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def _compass_svg_py(dir_from_deg, size=128):
    """Strežniška kopija windCompassSvg() iz gasilec.js — glej opombo na vrhu
    te datoteke (JS in Python namerno računata/rišeta isto stvar ločeno, isto
    načelo kot SLO_POLY/buildSloGrid med app.js in generate_storm_map.py)."""
    to_deg = (dir_from_deg + 180) % 360
    cx = cy = size / 2
    r = size / 2 - 16
    labels = [("S", cx, 15), ("V", size - 9, cy + 4), ("J", cx, size - 6), ("Z", 9, cy + 4)]
    labels_html = "".join(
        f'<text x="{x}" y="{y}" text-anchor="middle" font-size="11" font-weight="700" '
        f'fill="currentColor" opacity=".55">{t}</text>' for t, x, y in labels)
    return (f'<svg viewBox="0 0 {size} {size}" width="{size}" height="{size}" class="gf-compass" '
            f'aria-hidden="true"><circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="currentColor" '
            f'stroke-opacity=".18" stroke-width="1.5"/>{labels_html}'
            f'<g transform="rotate({to_deg} {cx} {cy})">'
            f'<line x1="{cx}" y1="{cy}" x2="{cx}" y2="{cy - r + 6}" stroke="currentColor" stroke-width="3" '
            f'stroke-linecap="round"/><path d="M {cx - 7} {cy - r + 18} L {cx} {cy - r + 4} L {cx + 7} '
            f'{cy - r + 18} Z" fill="currentColor"/></g></svg>')


def _angle_diff_py(a, b):
    return abs(((b - a + 540) % 360) - 180)


def _detect_wind_shift_py(times, spd, gust, wdir, start, horizon=12):
    """Strežniška kopija detectWindShift() iz gasilec.js, za rezervni prikaz
    brez JS. Isti pragova (45°, 15 km/h) — glej opombo v gasilec.js."""
    n = min(len(times) - start, horizon)
    for di in range(max(0, n - 1)):
        i = start + di
        for dj in range(di + 1, n):
            j = start + dj
            diff = _angle_diff_py(wdir[i], wdir[j])
            if diff < 45:
                continue
            if max(spd[i] or 0, gust[i] or 0) >= 15 or max(spd[j] or 0, gust[j] or 0) >= 15:
                return {"i": i, "j": j, "degrees": round(diff)}
    return None


def build_intervencija_page(payload, arso_alerts, arso_ok, arso_checked_at):
    today_fwi = payload["fwi"]
    today_level = payload["level"]
    today_isi = next((d["isi"] for d in payload["days"] if d["date"] == payload["date"]), None)

    body_html = '<p class="gf-note">Trenutni podatki za Rečico ob Savinji trenutno niso na voljo.</p>'
    shift_html = ""
    try:
        data = fetch_current_hourly()
        h = data.get("hourly") or {}
        times = h.get("time") or []
        temp = h.get("temperature_2m") or []
        rh = h.get("relative_humidity_2m") or []
        precip = h.get("precipitation") or []
        spd = h.get("wind_speed_10m") or []
        gust = h.get("wind_gusts_10m") or []
        wdir = h.get("wind_direction_10m") or []
        now_iso = okvir.zdaj_lj().strftime("%Y-%m-%dT%H:00")
        i = next((k for k, t in enumerate(times) if t >= now_iso), 0)
        precip3 = sum(v or 0 for v in precip[i:i + 3])
        body_html = f'''  <div class="gf-interv-body">
      <div class="gf-compass-wrap" id="gf-interv-compass">
        {_compass_svg_py(wdir[i])}
        <div class="gf-compass-lbl">{_dir_label(wdir[i])} → {_dir_label((wdir[i] + 180) % 360)} · {spd[i]:.0f} km/h</div>
      </div>
      <div class="gf-interv-stats" id="gf-interv-stats">
        <div class="gf-stat"><b>{dec(temp[i])} °C</b><span>Temperatura</span></div>
        <div class="gf-stat"><b>{rh[i]:.0f} %</b><span>Vlaga</span></div>
        <div class="gf-stat"><b>{gust[i]:.0f} km/h</b><span>Sunki vetra</span></div>
        <div class="gf-stat"><b>{dec(precip3)} mm</b><span>Padavine 3 h</span></div>
        <div class="gf-stat"><b>{dec(today_fwi)}</b><span>FWI danes ({_esc(today_level)})</span></div>
        <div class="gf-stat"><b>{dec(today_isi)}</b><span>ISI danes</span></div>
      </div>
    </div>'''
        shift = _detect_wind_shift_py(times, spd, gust, wdir, i)
        if shift:
            shift_html = f'''  <div class="gf-shift-warn" id="gf-interv-shift">
      <b>MeteoGasilec kriterij: možen obrat vetra</b>
      Ob {ura(times[shift["j"]])} je pričakovan obrat smeri za +{shift["degrees"]}°
      ({_dir_label(wdir[shift["i"]])} → {_dir_label(wdir[shift["j"]])}),
      sunki {gust[shift["i"]]:.0f} → {gust[shift["j"]]:.0f} km/h.
      Ni uradno opozorilo ARSO.
    </div>'''
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, IndexError) as e:
        print(f"  ⚠ intervencija SSR: {e}", file=sys.stderr)

    fwi_json = json.dumps({"fwi": today_fwi, "level": today_level, "isi": today_isi})
    # Za začetno stanje briefinga (preden živi klic morda spodleti) — glej opombo
    # ob lastArsoAlerts spodaj in ob arso_widget_html() zakaj se posnetek ne sme
    # tiho izgubiti.
    arso_reserve_json = json.dumps([
        {"level": a.get("level") or "yellow", "text": a.get("text") or a.get("desc") or "Opozorilo"}
        for a in (arso_alerts if arso_ok else [])
    ])
    inner = f'''  <p class="post-meta">Hiter operativni pogled: dovoli lokacijo (GPS) in v nekaj sekundah dobiš veter,
  morebiten obrat vetra in besedilo za briefing.</p>
{arso_widget_html(arso_alerts, arso_ok, arso_checked_at, compact=True)}
<!--ok-->  <h2>Vreme na mestu intervencije</h2>
  <div class="gf-interv-loc">
    <b id="gf-interv-loc">Rečica ob Savinji (privzeto)</b>
    <button class="gf-btn" id="btn-gps" type="button">📍 Uporabi mojo lokacijo</button>
  </div>
  <div id="gf-interv-body">
{body_html}
  </div>
  <div id="gf-interv-shift-wrap">
{shift_html}
  </div>
  <p class="gf-note" id="gf-interv-note" role="status"></p>
  <p class="gf-note">Napoved Open-Meteo za to uro, ne meritev. <span id="gf-fwi-note">Indeksa FWI in ISI sta izračunana za Rečico ob Savinji.</span>
  Glej <a href="/meteogasilec/metodologija/">metodologijo</a>. <a id="gf-interv-map" href="/meteogasilec/karta/" target="_blank" rel="noopener">Odpri operativno karto (hidranti, požarišča)</a></p>
<!--ok-->  <h2>Veter in teren</h2>
  <div id="gf-interv-terrain" style="min-height:8.5rem"><p class="gf-note" style="margin:0 0 .5rem">Nalaganje terena …</p></div>
<!--ok--><div class="gf-briefing"><h2>Briefing</h2>
  <pre id="gf-briefing-pre">Nalaganje …</pre>
  <div class="gf-briefing-actions">
    <button class="gf-btn secondary" id="btn-copy" type="button">Kopiraj briefing</button>
    <button class="gf-btn secondary" id="btn-share" type="button" hidden>Deli</button>
  </div></div>
  <script src="{asset_href("meteogasilec/gasilec.js")}"></script>
  <script>(function(){{
    var DEFAULT_LAT={fm.LAT!r}, DEFAULT_LON={fm.LON!r};
    var FWI_TODAY={fwi_json};
    var currentFWI={{fwi:FWI_TODAY.fwi,level:FWI_TODAY.level,isi:FWI_TODAY.isi,isLocal:false}};
    var lastData=null;
    var lastArsoAlerts={arso_reserve_json};
    function fmtHM(t){{return t?Gasilec.hm(t):'—';}}
    var num=Gasilec.num;
    function refreshBriefingArso(){{
      if(lastData){{
        lastData.arsoAlerts=lastArsoAlerts;
        document.getElementById('gf-briefing-pre').textContent=Gasilec.buildBriefing(lastData);
      }}
    }}
    Gasilec.renderArsoWidget(document.getElementById('gf-arso-compact'),{{compact:true}}).then(function(res){{
      if(res){{lastArsoAlerts=res.alerts||[];refreshBriefingArso();}}
    }});
    function updateFwiDisplay(){{
      var fwiVal=document.getElementById('gf-fwi-val'),fwiLvl=document.getElementById('gf-fwi-lvl'),
          isiVal=document.getElementById('gf-isi-val'),note=document.getElementById('gf-fwi-note');
      if(fwiVal)fwiVal.textContent=num(currentFWI.fwi,1);
      if(fwiLvl)fwiLvl.textContent='FWI danes ('+currentFWI.level+')'+(currentFWI.isLocal?' · tvoja lokacija':'');
      if(isiVal)isiVal.textContent=num(currentFWI.isi,1);
      if(note)note.textContent=currentFWI.isLocal
        ?'Indeksa FWI in ISI sta izračunana za tvojo GPS lokacijo.'
        :'Indeksa FWI in ISI sta izračunana za Rečico ob Savinji.';
      if(lastData){{
        lastData.fwi=currentFWI.fwi;lastData.isi=currentFWI.isi;lastData.fwiLevel=currentFWI.level;
        document.getElementById('gf-briefing-pre').textContent=Gasilec.buildBriefing(lastData);
      }}
    }}
    function fetchLocalFwi(lat,lon){{
      var url='https://api.open-meteo.com/v1/forecast?latitude='+lat+'&longitude='+lon
        +'&daily=temperature_2m_max,relative_humidity_2m_min,windspeed_10m_max,precipitation_sum'
        +'&past_days=7&forecast_days=1&timezone=Europe%2FLjubljana';
      fetch(url).then(function(r){{return r.json();}}).then(function(j){{
        var series=Gasilec.fwiSeriesFromDaily(j.daily||{{}});
        if(!series.length)return;
        var today=series[series.length-1];
        currentFWI={{fwi:today.fwi,level:today.level,isi:today.isi,isLocal:true}};
        updateFwiDisplay();
      }}).catch(function(e){{console.warn('lokalni FWI:',e);}});
    }}
    function render(json,label,lat,lon){{
      var h=json.hourly||{{}};
      // odgovor z napako (429 ipd.) je tudi JSON: brez ur naj ostane strežniški izpis, ne »NaN km/h«
      if(!h.time||!h.time.length||!h.wind_speed_10m||!h.wind_direction_10m)throw new Error('odgovor brez napovedi');
      var times=h.time||[],temp=h.temperature_2m||[],rh=h.relative_humidity_2m||[],
          precip=h.precipitation||[],spd=h.wind_speed_10m||[],gust=h.wind_gusts_10m||[],wdir=h.wind_direction_10m||[];
      // ure iz Open-Meteo so ljubljanske; toISOString() bi bil UTC, torej uro ali dve prezgodaj
      var nowIso=new Date().toLocaleString('sv-SE',{{timeZone:'Europe/Ljubljana'}}).slice(0,13).replace(' ','T')+':00';
      var i=0;for(var k=0;k<times.length;k++){{if(times[k]>=nowIso){{i=k;break;}}}}
      var precip3=0;for(var p=i;p<Math.min(i+3,precip.length);p++){{precip3+=precip[p]||0;}}
      document.getElementById('gf-interv-loc').textContent=label;
      document.getElementById('gf-interv-compass').innerHTML=
        Gasilec.windCompassSvg(wdir[i])+'<div class="gf-compass-lbl">'+Gasilec.dirLabel(wdir[i])+' → '+
        Gasilec.dirLabel((wdir[i]+180)%360)+' · '+Math.round(spd[i])+' km/h</div>';
      document.getElementById('gf-interv-stats').innerHTML=
        '<div class="gf-stat"><b>'+num(temp[i],1)+'\u00a0°C</b><span>Temperatura</span></div>'
        +'<div class="gf-stat"><b>'+Math.round(rh[i])+'\u00a0%</b><span>Vlaga</span></div>'
        +'<div class="gf-stat"><b>'+Math.round(gust[i])+'\u00a0km/h</b><span>Sunki vetra</span></div>'
        +'<div class="gf-stat"><b>'+num(precip3,1)+'\u00a0mm</b><span>Padavine 3 h</span></div>'
        +'<div class="gf-stat"><b id="gf-fwi-val">'+num(currentFWI.fwi,1)+'</b><span id="gf-fwi-lvl">FWI danes ('+currentFWI.level+')</span></div>'
        +'<div class="gf-stat"><b id="gf-isi-val">'+num(currentFWI.isi,1)+'</b><span>ISI danes</span></div>';
      var shift=Gasilec.detectWindShift(times.slice(i),spd.slice(i),gust.slice(i),wdir.slice(i),{{horizonHours:12}});
      var shiftWrap=document.getElementById('gf-interv-shift-wrap');
      if(shift.detected){{
        shiftWrap.innerHTML='<div class="gf-shift-warn"><b>MeteoGasilec kriterij: možen obrat vetra</b>'
          +'Ob '+fmtHM(shift.toTime)+' je pričakovan obrat smeri za +'+shift.degrees+'° ('
          +Gasilec.dirLabel(shift.fromDir)+' → '+Gasilec.dirLabel(shift.toDir)+'), sunki '
          +Math.round(shift.gustBefore)+' → '+Math.round(shift.gustAfter)+' km/h. Ni uradno opozorilo ARSO.</div>';
      }}else{{
        shiftWrap.innerHTML='';
      }}
      lastData={{
        timeLabel:fmtHM(new Date().toLocaleString('sv-SE',{{timeZone:'Europe/Ljubljana'}})),
        placeLabel:label, temp:temp[i], rh:rh[i], windSpeed:spd[i], windGust:gust[i],
        windFromDeg:wdir[i], precip3h:precip3, fwi:currentFWI.fwi, fwiLevel:currentFWI.level,
        isi:currentFWI.isi, shift:shift.detected?shift:null, arsoAlerts:lastArsoAlerts,
      }};
      document.getElementById('gf-briefing-pre').textContent=Gasilec.buildBriefing(lastData);
      if(lat!=null&&lon!=null){{
        var windToDeg=(wdir[i]+180)%360;
        Gasilec.fetchElevationGrid(parseFloat(lat),parseFloat(lon)).then(function(grid){{
          var sa=Gasilec.computeSlopeAspect(grid);
          Gasilec.renderTerrainWind(document.getElementById('gf-interv-terrain'),sa.aspectDeg,windToDeg,sa.slopeDeg);
        }}).catch(function(e){{
          console.warn('teren:',e);
          var tn=document.getElementById('gf-interv-terrain');
          if(tn)tn.innerHTML='<p class="gf-note" style="margin:0 0 .5rem">Terena ni bilo mogoče izračunati (višinski podatki niso dosegljivi).</p>';
        }});
      }}
    }}
    function load(lat,lon,label){{
      var url='https://api.open-meteo.com/v1/forecast?latitude='+lat+'&longitude='+lon
        +'&hourly=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_gusts_10m,wind_direction_10m'
        +'&forecast_days=2&timezone=Europe%2FLjubljana';
      fetch(url).then(function(r){{return r.json();}}).then(function(j){{render(j,label,lat,lon);}}).catch(function(e){{
        console.warn('intervencija:',e);
        // Ob izpadu vira ne sme ostati »Nalaganje…«: pove naj, da vremena ni, in naj ne trdi nič o razmerah.
        var pre=document.getElementById('gf-briefing-pre');
        if(pre&&!lastData)pre.textContent='Vremenskih podatkov ni bilo mogoče naložiti (Open-Meteo). Preverite povezavo in poskusite znova; brez podatkov ne sklepajte o vetru in vremenu.';
        var tn=document.getElementById('gf-interv-terrain');
        if(tn&&!lastData)tn.innerHTML='<p class="gf-note" style="margin:0 0 .5rem">Teren ni prikazan, ker vremenskih podatkov ni bilo mogoče naložiti.</p>';
      }});
    }}
    document.getElementById('btn-gps').addEventListener('click',function(){{
      var note=document.getElementById('gf-interv-note');
      if(!navigator.geolocation){{note.textContent='GPS ni podprt v tem brskalniku — prikazani ostajajo podatki za Rečico ob Savinji.';return;}}
      note.textContent='Pridobivam lokacijo …';
      navigator.geolocation.getCurrentPosition(function(pos){{
        note.textContent='';
        var lat=pos.coords.latitude.toFixed(4),lon=pos.coords.longitude.toFixed(4);
        document.getElementById('gf-interv-map').href='/meteogasilec/karta/?lat='+lat+'&lon='+lon;
        currentFWI={{fwi:FWI_TODAY.fwi,level:FWI_TODAY.level,isi:FWI_TODAY.isi,isLocal:false}};
        load(lat,lon,'Tvoja lokacija ('+lat+', '+lon+')');
        if(Gasilec.distanceKm(parseFloat(lat),parseFloat(lon),DEFAULT_LAT,DEFAULT_LON)>2){{
          fetchLocalFwi(lat,lon);
        }}
      }},function(err){{
        note.textContent='Lokacija ni na voljo (zavrnjeno ali napaka) — prikazani ostajajo podatki za Rečico ob Savinji.';
      }},{{enableHighAccuracy:true,timeout:10000}});
    }});
    Gasilec.wireBriefingButtons(document.getElementById('btn-copy'),document.getElementById('btn-share'),function(){{
      return lastData?Gasilec.buildBriefing(lastData):null;
    }});
    load(DEFAULT_LAT,DEFAULT_LON,'Rečica ob Savinji (privzeto)');
  }})();</script>'''
    return subpage_shell("intervencija", "Intervencija zdaj",
                          "Hiter operativni pogled za gasilske intervencije: veter po GPS lokaciji, samodejni "
                          "detektor obrata vetra in gumb za kopiranje briefinga.", inner, levo=(0, 1))


# ── operativna karta (hidranti + FIRMS) ─────────────────────────────────────

HIDRANTI_JSON = os.path.join(ROOT, "meteogasilec", "hidranti.json")
_STATUS_DOT = {"verified": "🟢", "osm": "🟡", "broken": "🔴"}
_STATUS_LABEL = {"verified": "preverjeno", "osm": "samo OSM", "broken": "nedelujoče"}


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def load_hydrants():
    try:
        with open(HIDRANTI_JSON, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def build_karta_page():
    hdata = load_hydrants()
    items = list((hdata or {}).get("items") or [])
    for it in items:
        it["_dist"] = _haversine_km(fm.LAT, fm.LON, it["lat"], it["lon"])
    items.sort(key=lambda it: it["_dist"])
    nearest = items[:10]

    if nearest:
        rows = "\n".join(
            f'<tr><td>{dec(it["_dist"])} km</td><td>{_esc(it["label"])}</td>'
            f'<td>{_STATUS_DOT.get(it["status"], "🟡")} {_esc(_STATUS_LABEL.get(it["status"], "samo OSM"))}</td></tr>'
            for it in nearest
        )
        table_html = f'''  <table class="gf-tbl">
    <thead><tr><th>Razdalja od Rečice</th><th>Tip</th><th>Status</th></tr></thead>
    <tbody>
{rows}
    </tbody>
  </table>'''
    else:
        table_html = '<p class="gf-note">Seznam hidrantov trenutno ni na voljo.</p>'

    # _dist je bil samo za SSR razvrščanje — ne pošiljamo ga v klientski JSON.
    hydrants_json = json.dumps([{k: v for k, v in it.items() if k != "_dist"} for it in items], ensure_ascii=False)

    inner = f'''  <p class="post-meta">Hidranti in odvzemna mesta (OpenStreetMap, Zgornja Savinjska dolina) ter zaznana
  požarišča (NASA FIRMS) na eni interaktivni karti. Prikaz je informativen — za dostop z vozilom vedno preveri stanje
  na terenu.</p>
<!--ok:siroko-->  <h2>Karta</h2>
  <div class="gf-map-layers">
    <label><input type="checkbox" id="gf-layer-hydrants" checked> Hidranti in odvzemna mesta</label>
    <label><input type="checkbox" id="gf-layer-firms"> Požarišča (FIRMS)</label>
    <button class="gf-btn" id="btn-gps" type="button">📍 Uporabi mojo lokacijo</button>
  </div>
  <div id="gf-map"></div>
  <p class="gf-note" id="gf-map-note"></p>
  <h2>Najbližji hidranti (od Rečice ob Savinji)</h2>
{table_html}
  <p class="gf-note">Vir: prispevki <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>,
  osveženo dnevno. Status 🟡 »samo OSM« pomeni, da podatka ni potrdilo lokalno gasilsko društvo — pred zanašanjem nanj
  preveri stanje na terenu.</p>
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
    integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
  <script>(function(){{
    if(typeof L==='undefined'){{
      document.getElementById('gf-map').style.display='none';
      document.getElementById('gf-map-note').textContent='Interaktivna karta trenutno ni na voljo, glej seznam spodaj.';
      return;
    }}
    var HYDRANTS={hydrants_json};
    var DEFAULT_LAT={fm.LAT!r}, DEFAULT_LON={fm.LON!r};
    var params=new URLSearchParams(location.search);
    var qLat=parseFloat(params.get('lat')), qLon=parseFloat(params.get('lon'));
    var startLat=isFinite(qLat)?qLat:DEFAULT_LAT, startLon=isFinite(qLon)?qLon:DEFAULT_LON;
    var STATUS_COLOR={{verified:'#22c55e',osm:'#f59e0b',broken:'#ef4444'}};
    var STATUS_LABEL={{verified:'preverjeno',osm:'samo OSM',broken:'nedelujoče'}};
    var TYPE_LABEL={{fire_hydrant:'Hidrant',suction_point:'Sesalno mesto',water_tank:'Požarni rezervoar'}};

    var map=L.map('gf-map').setView([startLat,startLon],13);
    L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{
      maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }}).addTo(map);

    var userMarker=L.marker([startLat,startLon],{{title:'Lokacija'}}).addTo(map)
      .bindPopup(isFinite(qLat)?'Izbrana lokacija':'Rečica ob Savinji (privzeto)');

    var hydrantLayer=L.layerGroup().addTo(map);
    HYDRANTS.forEach(function(it){{
      var col=STATUS_COLOR[it.status]||'#f59e0b';
      var m=L.circleMarker([it.lat,it.lon],{{radius:7,color:'#fff',weight:1.5,fillColor:col,fillOpacity:.9}});
      var tagsHtml='';
      if(it.tags){{
        if(it.tags.diameter)tagsHtml+='Premer: '+it.tags.diameter+' mm<br>';
        if(it.tags.pressure)tagsHtml+='Tlak: '+it.tags.pressure+' bar<br>';
        if(it.tags.flow_rate)tagsHtml+='Pretok: '+it.tags.flow_rate+' l/min<br>';
      }}
      m.bindPopup('<b>'+(TYPE_LABEL[it.type]||it.type)+'</b><br>'+tagsHtml
        +(STATUS_LABEL[it.status]||'samo OSM')+'<br><a href="https://www.openstreetmap.org/?mlat='+it.lat+'&mlon='+it.lon
        +'#map=18/'+it.lat+'/'+it.lon+'" target="_blank" rel="noopener">Navigacija →</a>');
      hydrantLayer.addLayer(m);
    }});

    var firmsLayer=L.layerGroup();
    fetch('{WORKER_BASE}/pozari').then(function(r){{return r.json();}}).then(function(d){{
      if(!d||!d.fires)return;
      d.fires.forEach(function(it){{
        if(it.lat==null||it.lon==null)return;
        var m=L.circleMarker([it.lat,it.lon],{{radius:6,color:'#fff',weight:1.5,fillColor:'#dc2626',fillOpacity:.85}});
        m.bindPopup('<b>Satelitska toplotna anomalija</b><br>'+(it.date||'')+' '+(it.time||'')+' UTC<br>Zaupanje: '+(it.conf||'—'));
        firmsLayer.addLayer(m);
      }});
    }}).catch(function(){{}});

    document.getElementById('gf-layer-hydrants').addEventListener('change',function(e){{
      if(e.target.checked)map.addLayer(hydrantLayer);else map.removeLayer(hydrantLayer);
    }});
    document.getElementById('gf-layer-firms').addEventListener('change',function(e){{
      if(e.target.checked)map.addLayer(firmsLayer);else map.removeLayer(firmsLayer);
    }});

    document.getElementById('btn-gps').addEventListener('click',function(){{
      var note=document.getElementById('gf-map-note');
      if(!navigator.geolocation){{note.textContent='GPS ni podprt v tem brskalniku.';return;}}
      note.textContent='Pridobivam lokacijo …';
      navigator.geolocation.getCurrentPosition(function(pos){{
        note.textContent='';
        var lat=pos.coords.latitude,lon=pos.coords.longitude;
        map.setView([lat,lon],14);
        userMarker.setLatLng([lat,lon]).bindPopup('Tvoja lokacija').openPopup();
      }},function(){{
        note.textContent='Lokacija ni na voljo (zavrnjeno ali napaka).';
      }},{{enableHighAccuracy:true,timeout:10000}});
    }});
  }})();</script>'''
    leaflet_css = ('<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" '
                   'integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="">'
                   '<style>#gf-map{height:min(66vh,560px);min-height:340px;border-radius:var(--r-md);overflow:hidden;margin:.8rem 0 0;'
                   'border:1px solid var(--card-border)}.gf-map-layers{display:flex;flex-wrap:wrap;gap:.8rem 1.2rem;'
                   'align-items:center;font-size:.9375rem;margin:.6rem 0}.gf-map-layers label{display:flex;'
                   'align-items:center;gap:.5rem;min-height:32px;cursor:pointer}.gf-map-layers input{width:20px;height:20px;accent-color:var(--blue)}'
                   '.gf-map-layers .gf-btn{margin-left:auto}</style>')
    return subpage_shell("karta", "Operativna karta",
                          "Hidranti, odvzemna mesta in zaznana požarišča (NASA FIRMS) na eni interaktivni karti za "
                          "Zgornjo Savinjsko dolino.", inner, extra_head=leaflet_css)


# ── gasilski kalkulator ──────────────────────────────────────────────────────

KALKULATOR_HTML = '''  <p class="post-meta">Trije neodvisni hitri izračuni. Vpiši vrednosti — rezultat se izračuna sproti,
  brez gumba. Uporabljaj skupaj s preverjenimi parametri svoje opreme, ne kot edini vir za odločanje.</p>
<!--ok--><div><h2>Čas praznjenja cisterne</h2>
    <div class="gf-calc-row">
      <label>Voda v cisterni (L) <input type="number" id="c-vol" value="5000" min="0"></label>
      <label>Skupni pretok (L/min) <input type="number" id="c-flow" value="400" min="1"></label>
    </div>
    <p class="gf-calc-result" id="c-time-out" role="status">—</p>
  </div>
<!--ok--><div><h2>Penilo</h2>
    <div class="gf-calc-row">
      <label>Voda (L) <input type="number" id="f-vol" value="4000" min="0"></label>
      <label>Koncentracija (%) <input type="number" id="f-conc" value="3" min="0" max="100" step="0.5"></label>
    </div>
    <p class="gf-calc-result" id="f-out" role="status">—</p>
  </div>
<!--ok--><div><h2>Statični tlak (višinska razlika)</h2>
    <div class="gf-calc-row">
      <label>Črpalka (m n.v.) <input type="number" id="h-pump" value="460"></label>
      <label>Ročnik (m n.v.) <input type="number" id="h-nozzle" value="530"></label>
    </div>
    <p class="gf-calc-result" id="h-out" role="status">—</p>
    <p class="gf-note">Približen izračun (0,0981 bar na vsak meter višinske razlike) — brez upoštevanja izgub v cevovodu.</p>
  </div>
  <script>(function(){
    function num(id){var v=parseFloat(document.getElementById(id).value);return isFinite(v)?v:0;}
    function fmtTime(min){
      if(min<=0)return '—';
      var h=Math.floor(min/60),m=Math.round(min%60);
      return (h>0?h+' h ':'')+m+' min';
    }
    function calcCisterna(){
      var vol=num('c-vol'),flow=num('c-flow');
      document.getElementById('c-time-out').textContent=(flow>0?fmtTime(vol/flow):'—');
    }
    function calcPenilo(){
      var vol=num('f-vol'),conc=num('f-conc');
      var foam=vol*conc/100;
      document.getElementById('f-out').textContent=foam.toFixed(0)+' L penila (na '+vol.toFixed(0)+' L vode)';
    }
    function calcVisina(){
      var pump=num('h-pump'),nozzle=num('h-nozzle');
      var dh=nozzle-pump;
      var bar=Math.abs(dh)*0.0981;
      var smer=dh>0?'izguba, ročnik višje':dh<0?'pridobitev, ročnik nižje':'brez razlike';
      document.getElementById('h-out').textContent='Δh = '+dh.toFixed(0).replace('-','−')+' m → '+bar.toFixed(2).replace('.',',')+' bar ('+smer+')';
    }
    ['c-vol','c-flow'].forEach(function(id){document.getElementById(id).addEventListener('input',calcCisterna);});
    ['f-vol','f-conc'].forEach(function(id){document.getElementById(id).addEventListener('input',calcPenilo);});
    ['h-pump','h-nozzle'].forEach(function(id){document.getElementById(id).addEventListener('input',calcVisina);});
    calcCisterna();calcPenilo();calcVisina();
  })();</script>'''


def build_kalkulator_page():
    return subpage_shell("kalkulator", "Gasilski kalkulator",
                          "Čas praznjenja cisterne, potrebno penilo in statični tlak iz višinske razlike — trije "
                          "hitri izračuni za gasilske intervencije.", KALKULATOR_HTML, levo=2)


# ── vodotoki (ARSO hidro postaje) ────────────────────────────────────────────
# Ponovna uporaba fetch_arso_stations()/station_status() iz
# generate_vodostaj_page.py (uvožen kot `vod` na vrhu datoteke) — ne
# podvajaj branja ARSO hidro XML-ja. Polna slika (GloFAS napoved, zgodovina
# poplav) ostaja na /vodostaj-savinje/, ta stran je samo strnjen prikaz v
# MeteoGasilec kontekstu.

def build_vodotoki_page():
    try:
        stations = vod.fetch_arso_stations()[:3]
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ET.ParseError) as e:
        print(f"  ⚠ vodotoki: {e}", file=sys.stderr)
        stations = []

    plos = ""
    if stations:
        cards = []
        for s in stations:
            lvl = vod.station_level(s["pretok"], s)
            cards.append(okvir.ploscica("waves", "--blue", f'<h2>{_esc(s["name"].replace(" - ", " – "))}</h2>', seo.num(s["pretok"], 1) if s["pretok"] is not None else "—", "m³/s",
                                        f'Vodostaj {seo.num(s["vodostaj"], 0) if s["vodostaj"] is not None else "—"} cm<br>'
                                        f'<span class="gf-status-chip"><i class="ok-pika" style="--c:var({"--muted" if lvl is None else f"--s{lvl}"})"></i>{_esc(vod.station_status(s["pretok"], s))}</span>'))
        plos = okvir.kartice(*cards, razred="po3")
        table_html = "<p>Pretok in vodostaj zgoraj sta zadnji meritvi ARSO.</p>"
    else:
        table_html = '<p class="gf-note">Postaje ARSO trenutno niso dosegljive.</p>'

    inner = f'''  <p class="post-meta">Najbližje merilne postaje ARSO ob Savinji — orientacija pri presoji vodnih virov
  med intervencijo.</p>
<!--ok-->{table_html}
  <p><b>Vodostaj postaje ne pove, ali je vodotok dostopen z vozilom</b> — pove le, koliko vode teče
  mimo merilne točke. Za dejanski dostop (breg, globina, pretok na odjemnem mestu) vedno preveri stanje na terenu.
  »Povečano«, »Opozorilo« in »Alarm« so orientacijski pragovi (postaja Letuš), ne uradna klasifikacija ARSO/URSZR.</p>
  <p class="gf-note">Vir meritev: Agencija Republike Slovenije za okolje (<a href="https://www.arso.gov.si/vode/podatki/" target="_blank" rel="noopener">ARSO</a>).</p>
  <p class="gf-note">Polna slika — 7-dnevna napoved pretoka (GloFAS) in zgodovina poplav Savinje — je na
  <a href="/vodostaj-savinje/">strani Vodostaj Savinje</a>.</p>'''
    return subpage_shell("vodotoki", "Vodotoki",
                          "Najbližje merilne postaje ARSO ob Savinji — vodostaj, pretok in orientacijska ocena "
                          "stanja za gasilske intervencije v Zgornji Savinjski dolini.", inner, ploscice=plos)


# level -> (stavek,). Isti FWI_LEVELS imena kot povsod drugod
# na strani (gasilec_model.FWI_LEVELS) — ne nov razred stopenj.
_NASVETI_STATUS = {
    "Nizka": ("Danes ni posebnih omejitev za kurjenje v naravi.",),
    "Zmerna": ("Danes ni posebnih omejitev za kurjenje v naravi — bodi previden.",),
    "Visoka": ("Kurjenje danes odsvetovano — preveri morebitne lokalne odloke.",),
    "Zelo visoka": ("Kurjenje danes močno odsvetovano — možna prepoved z odlokom občine/URSZR.",),
    "Ekstremna": ("Kurjenje danes močno odsvetovano — možna prepoved z odlokom občine/URSZR.",),
}

_NASVETI_TIPS = [
    (_FI_CIGARETTE, "--amber", "Ne odmetavaj ogorkov", "Cigaretni ogorki v suhi travi ali stelji so pogost vzrok vžiga — vedno v pepelnik ali vodo."),
    (_FI_WATCHFIRE, "--red", "Nadzoruj in pogasi", "Kres oz. ogenj v naravi vedno nadzoruj in ga po končanem kurjenju temeljito pogasi, tudi žerjavico."),
    (_FI_VETER, "--cyan", "Pazi na veter", 'Ob sunkih vetra (glej <a href="/meteogasilec/vreme-intervencije/">vreme za intervencije</a>) se ogenj širi bistveno hitreje in nepredvidljivo.'),
]

_NASVETI_CONTACTS = [
    (_FI_PHONE, "--red", "tel:112", "112", "Enotna evropska številka za klic v sili"),
    (_FI_SHIELD, "--green", "https://gasilec.net/", "Gasilska zveza Slovenije", "gasilec.net"),
    (_FI_SHIELD, "--blue", "https://www.gov.si/drzavni-organi/organi-v-sestavi/uprava-za-zascito-in-resevanje/",
     "URSZR", "Uprava RS za zaščito in reševanje"),
    (_FI_OGROZENOST, "--amber", "https://meteo.arso.gov.si/met/sl/agromet/", "ARSO",
     "Uradni indeks požarne ogroženosti"),
]


def build_nasveti_page(payload):
    today_level = payload["level"]
    (msg,) = _NASVETI_STATUS.get(today_level, ("Preveri trenutno požarno ogroženost na MeteoGasilcu.",))

    tips_html = "\n".join(
        f'    <div class="gf-tip-card" style="--fa:var({accent})">'
        f'<span class="gf-tip-ic">{icon}</span><div><b>{_esc(title)}</b><p>{text}</p></div></div>'
        for icon, accent, title, text in _NASVETI_TIPS
    )

    contacts_html = "\n".join(
        f'    <a class="gf-contact-card" href="{href}" style="--fa:var({accent})" '
        + ('target="_blank" rel="noopener nofollow"' if href.startswith("http") else "")
        + f'><span class="gf-contact-ic">{icon}</span><span><b>{_esc(label)}</b><span>{_esc(sub)}</span></span></a>'
        for icon, accent, href, label, sub in _NASVETI_CONTACTS
    )

    inner = f'''  <p class="post-meta">Kratek povzetek pravil in kontaktov — ne nadomešča uradnih navodil URSZR ali
  lokalnega gasilskega poveljstva.</p>
  <h2>Kurjenje v naravi</h2>
  <p>Kurjenje v naravnem okolju je ob visoki in zelo visoki požarni ogroženosti (današnja je na vrhu strani) močno
  odsvetovano, ob razglašeni povečani požarni ogroženosti pa je ponekod prepovedano z odlokom občine ali uprave za
  zaščito in reševanje. Pred kurjenjem vedno preveri trenutno stanje in morebitne lokalne omejitve.</p>
  <div class="gf-tip-grid">
{tips_html}
  </div>
  <h2>Kontakti</h2>
  <div class="gf-contact-grid">
{contacts_html}
  </div>'''
    return subpage_shell("nasveti", "Nasveti in kontakti",
                          "Kurjenje v naravi, kdaj je odsvetovano ali prepovedano, in kontakti ob požaru v naravi.",
                          inner, velika=(today_level, ""), kaj="Požarna ogroženost danes, naš izračun",
                          cipi=[(f'FWI {dec(payload["fwi"])}', f"--s{FWI_S[today_level]}"), ("Ni uradna ocena", None)], odgovor=_esc(msg), merilo=fwi_merilo(payload["fwi"]))


# (oznaka, ključ v payload["days"] vnosu, kratek opis) — vrstni red je vrstni
# red gradnje kanadskega sistema (trije vlažnostni indeksi → ISI/BUI → FWI).
_METODOLOGIJA_COMPONENTS = [
    ("FFMC", "ffmc", "Vlažnost tanke stelje"),
    ("DMC", "dmc", "Srednje globoka plast"),
    ("DC", "dc", "Globlja, sušna plast"),
    ("ISI", "isi", "Hitrost širjenja"),
    ("BUI", "bui", "Razpoložljivo gorivo"),
    ("FWI", "fwi", "Skupna ocena"),
]


def build_metodologija_page(payload):
    today = next((d for d in payload["days"] if d["date"] == payload["date"]), {}) or {}
    cards_html = "\n".join(
        f'<tr><th>{label}</th><td>{str(today[key]).replace(".", ",")}</td><td>{sub}</td></tr>'
        for label, key, sub in _METODOLOGIJA_COMPONENTS if today.get(key) is not None
    )
    components_html = f'''  <h2>Današnje vrednosti (Rečica ob Savinji)</h2>
  <table class="gf-tbl"><tbody>
{cards_html}
  </tbody></table>''' if cards_html else ""

    # 27. 10. 2026 (GEO): »kako izračunam FWI« je bilo vprašanje, na katerega AI asistenti navajajo samo
    # NRCan. Primer je izračunan z isto funkcijo kot stran (calc_one_day_fwi), ne vtipkan.
    faq_qa = [
        ("Kaj pomeni kratica FWI?",
         "Fire Weather Index (kanadski indeks požarnega vremena). Iz temperature, vlažnosti, vetra in padavin pove, kako ugodni so pogoji za širjenje požara."),
        ("Koliko podatkov potrebujem za izračun FWI?",
         "Za en dan štiri vrednosti (temperatura, relativna vlažnost, veter, padavine v 24 urah) in tri kode iz prejšnjega dne. Pri zagonu sredi sezone uporabite začetne vrednosti 85, 6 in 15 ter počakajte nekaj dni."),
        ("Katere stopnje ima FWI?",
         "Pri tej izvedbi: nizka do 5,2, zmerna do 11,2, visoka do 21,3, zelo visoka do 38 in ekstremna nad 38. Razmejitve so konvencija, ne uradna opozorila."),
    ]
    faq_vis = "\n".join(f'  <details><summary>{q}</summary><p>{a}</p></details>' for q, a in faq_qa)
    ex_prev = {"ffmc": 88.0, "dmc": 40.0, "dc": 250.0}
    ex_in = dict(T=28.0, H=35.0, W=18.0, r=0.0)
    ex = fm.calc_one_day_fwi(ex_prev, ex_in["T"], ex_in["H"], ex_in["W"], ex_in["r"], 6)
    ex_label, _ex_color = fm.fwi_class(ex["fwi"])
    steps_html = f'''  <h2 id="kako-izracunam-fwi">Kako izračunam FWI: postopek in primer</h2>
  <p class="archive-intro"><b>Na kratko:</b> FWI se izračuna vsak dan v šestih korakih iz štirih vhodnih podatkov
  (temperatura, relativna vlažnost, hitrost vetra in padavine v 24 urah) ter treh kod iz prejšnjega dne (FFMC, DMC, DC).
  Vrstni red je: FFMC → DMC → DC → ISI → BUI → FWI. Brez kod iz prejšnjega dne ni mogoče začeti sredi sezone, zato se zaženejo
  s standardnimi začetnimi vrednostmi 85, 6 in 15 in se »ogrejejo« nekaj dni.</p>
  <ol>
    <li><b>FFMC</b>: iz včerajšnje vrednosti se izračuna vlažnost tanke stelje; dež kodo zmanjša (stelja je bolj vlažna), nato se glede na temperaturo, vlažnost zraka in veter približa ravnovesni vlažnosti.</li>
    <li><b>DMC</b>: padavine nad 1,5 mm zmanjšajo kodo, sušenje je sorazmerno s temperaturo, primanjkljajem vlage in dolžino dneva za mesec.</li>
    <li><b>DC</b>: padavine nad 2,8 mm jo zmanjšajo, sicer raste s temperaturo in faktorjem sušenja za mesec.</li>
    <li><b>ISI</b> = 0,208 × f(veter) × f(FFMC): vpliv vetra in tanke stelje na začetno širjenje.</li>
    <li><b>BUI</b>: iz DMC in DC, razpoložljivo gorivo.</li>
    <li><b>FWI</b> iz ISI in BUI; razvrstitev na stopnje: nizka (do 5,2), zmerna (do 11,2), visoka (do 21,3), zelo visoka (do 38), ekstremna.</li>
  </ol>
  <h3>Izračunan primer (izmišljen vroč, suh dan v juliju, ne meritev)</h3>
  <p>Vhod: včerajšnje kode FFMC {ex_prev["ffmc"]:.0f}, DMC {ex_prev["dmc"]:.0f}, DC {ex_prev["dc"]:.0f}; danes
  {ex_in["T"]:.0f} °C, najnižja relativna vlažnost {ex_in["H"]:.0f} %, veter {ex_in["W"]:.0f} km/h, padavine {ex_in["r"]:.0f} mm, mesec julij.</p>
  <div class="table-scroll" tabindex="0" role="region" aria-label="Izračunan primer FWI"><table class="data-table">
    <thead><tr><th>FFMC</th><th>DMC</th><th>DC</th><th>ISI</th><th>BUI</th><th>FWI</th><th>Stopnja</th></tr></thead>
    <tbody><tr><td>{dec(ex["ffmc"])}</td><td>{dec(ex["dmc"])}</td><td>{dec(ex["dc"])}</td><td>{dec(ex["isi"])}</td><td>{dec(ex["bui"])}</td><td>{dec(ex["fwi"])}</td><td>{ex_label}</td></tr></tbody>
  </table></div>
  <p class="muted-note">Naša izvedba uporablja dnevni najvišji veter in najnižjo relativno vlažnost iz napovedi Open-Meteo, standardni
  kanadski postopek pa opoldanska opazovanja; vrednosti zato niso neposredno primerljive z uradnimi indeksi. Enaka koda v Pythonu in JavaScriptu
  je odprta v repozitoriju (tools/gasilec_model.py).
  Izvirna metoda: Van Wagner 1987 (Canadian Forest Fire Weather Index System), <a href="https://cwfis.cfs.nrcan.gc.ca/background/summary/fwi" target="_blank" rel="noopener">Natural Resources Canada</a>.</p>'''

    inner = f'''  <p class="post-meta">MeteoGasilec ni uradna napoved ARSO ali URSZR. Je dodatna, samostojno izračunana
  ocena, namenjena orientaciji — pri odločanju vedno velja uradna ocena in odlok pristojnega organa.</p>
  <h2>Kanadski Fire Weather Index (FWI)</h2>
  <p>FWI je mednarodno uveljavljena metodologija (Van Wagner, kanadski gozdarski sistem), ki jo za Evropo uporablja
  tudi EFFIS/GWIS (evropski/globalni sistem za spremljanje požarov). Sestavljajo ga trije vlažnostni indeksi in trije
  izpeljani indeksi, ki se dan za dnem gradijo drug na drugem:</p>
  <ul>
    <li><b>FFMC</b> — vlažnost tanke stelje na površini (odziv na uro/dan).</li>
    <li><b>DMC</b> — vlažnost srednje globoke organske plasti (odziv na teden).</li>
    <li><b>DC</b> — sušnost globlje plasti (odziv na mesece — »spomin« na sušno obdobje).</li>
    <li><b>ISI</b> — pričakovana hitrost širjenja ognja glede na veter in FFMC.</li>
    <li><b>BUI</b> — razpoložljivo gorivo za zgorevanje (iz DMC in DC).</li>
    <li><b>FWI</b> — skupna ocena intenzivnosti požara, iz ISI in BUI.</li>
  </ul>
{components_html}
  <p>Izračun poganja dnevna napoved Open-Meteo (temperatura, najnižja relativna vlažnost, veter, padavine) za
  Rečico ob Savinji, 7 dni nazaj (za pravilen zagon vlažnostnih kod) in 7 dni naprej. Ista formula teče strežniško
  (ta stran, tools/gasilec_model.py) in v brskalniku (naslovnica, app.js) — vrednosti za isti dan se ujemata.</p>
  <h2>Kaj indeks ni</h2>
  <ul>
    <li>Ni napoved dejanskega požara — pove le, kako ugodni so pogoji, če bi do vžiga prišlo.</li>
    <li>Ni nadomestilo za uradni <a href="https://meteo.arso.gov.si/met/sl/agromet/" target="_blank" rel="noopener nofollow">ARSO indeks požarne ogroženosti</a>
    ali odloke lokalnih oblasti.</li>
    <li>Velja za eno točko (Rečica ob Savinji) — v drugih delih Slovenije se razmere lahko razlikujejo.</li>
  </ul>
{steps_html}
  <h2>Pogosta vprašanja</h2>
  <div class="faq">
{faq_vis}
  </div>'''
    return subpage_shell("metodologija", "Metodologija",
                          "Kako izračunam FWI: postopek v šestih korakih z izračunanim primerom in kaj indeks ni.",
                          inner, extra_head=seo.faq_schema(faq_qa))


def main():
    print(f"[{TODAY}] Gradim MeteoGasilec …")
    try:
        data = fm.fetch_daily()
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        print(f"✗ Open-Meteo: {e}", file=sys.stderr)
        sys.exit(1)
    days = fm.fwi_series(data.get("daily") or {})
    if not days:
        print("✗ Open-Meteo ni vrnil dnevnih podatkov", file=sys.stderr)
        sys.exit(1)
    payload = fm.free_payload(days)

    os.makedirs(os.path.join(ROOT, "meteogasilec"), exist_ok=True)
    with open(os.path.join(ROOT, "meteogasilec", "index.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    # En sam zajem uradnih opozoril ARSO za vso stran (naslovnica + kompakten
    # blok na /intervencija/) — glej arso_widget_html() zakaj se nikoli ne sme
    # tiho izpisati "ni aktivnih", če preverjanje sploh ni uspelo.
    try:
        arso_alerts, _arso_issued = fetch_arso_alerts()
        arso_ok = True
    except Exception as e:  # Worker je lahko nedosegljiv iz katerega koli razloga
        print(f"  ⚠ ARSO opozorila: {e}", file=sys.stderr)
        arso_alerts, arso_ok = [], False
    arso_checked_at = f"{okvir.zdaj_lj():%-d. %-m. %Y ob %-H.%M}"

    build_intervencija_page(payload, arso_alerts, arso_ok, arso_checked_at)
    build_karta_page()
    build_kalkulator_page()
    build_vodotoki_page()
    build_vreme_intervencije_page()
    build_nasveti_page(payload)
    build_metodologija_page(payload)

    # En sam seznam za vidni FAQ in za FAQPage shemo — ločena kopija bi (in je)
    # z besedilom počasi razšla (glej geo_audit.py: shema mora obljubljati
    # samo vprašanja/odgovore, ki so res prikazani).
    qa = [
        ("Je MeteoGasilec uradna napoved?",
         "Ne. Je samostojen izračun iz javnih podatkov Open-Meteo, po kanadski FWI metodologiji, ki jo za "
         "Evropo uporablja EFFIS/GWIS. Uradno oceno objavlja ARSO."),
        ("Zakaj se FWI tu in na naslovnici lahko za trenutek razlikujeta?",
         "Oba računata isto formulo iz iste Open-Meteo napovedi, a naslovnica jo osveži v brskalniku ob "
         "vsakem obisku, ta stran pa enkrat dnevno — v urah po novi napovedi je lahko majhna razlika."),
        ("Kaj pomenijo pike na karti NASA FIRMS?",
         "Satelitsko zaznane toplotne anomalije zadnjih dni, ne nujno potrjeni gozdni požari — glej opombo "
         "ob karti zgoraj."),
    ]
    faq_html = '  <div class="faq">\n' + "\n".join(f"    <details><summary>{q}</summary><p>{a}</p></details>" for q, a in qa) + "\n  </div>"

    d7 = [x for x in payload["days"] if x["date"] > payload["date"]]
    mx = max(d7, key=lambda x: x["fwi"]) if d7 else None
    danes = next(x for x in payload["days"] if x["date"] == payload["date"])
    plos = okvir.kartice(
        okvir.ploscica("flame", "--red", "Indeks FWI danes", dec(payload["fwi"]), "", f'{_esc(payload["level"])} ogroženost, naš izračun'),
        okvir.ploscica("trending-up", "--amber", "Najvišji FWI, naslednji dnevi", dec(mx["fwi"]) if mx else "—", "", f'{seo.fmtd(mx["date"])}: {_esc(mx["level"]).lower()}' if mx else ""),
        okvir.ploscica("wind", "--cyan", "Hitrost širjenja (ISI)", dec(danes["isi"]), "", "danes, iz vetra in vlage stelje"),
        okvir.ploscica("leaf", "--green", "Razpoložljivo gorivo (BUI)", dec(danes["bui"], 0), "", "danes, iz globljih plasti stelje"))
    v, enota = arso_stanje(arso_alerts, arso_ok)
    levo = ('<p class="ok-kaj">Uradna opozorila ARSO, severovzhodna Slovenija</p>'
            f'<div class="ok-velika{"" if enota else " b"}" id="gf-arso-velika">{v}{f"<small>{enota}</small>" if enota else ""}</div>'
            f'<div class="ok-cipi"><span class="ok-cip"><span id="gf-arso-cas">{"Preverjeno " + arso_checked_at if arso_ok else "Vir ARSO ni dosegljiv"}</span></span></div>')
    desno = (f'<p class="ok-odg">Požarni indeks FWI je danes <b>{dec(payload["fwi"])}</b>, {_esc(payload["level"]).lower()} ogroženost. To je naš izračun, ne uradna ocena.</p>'
             + fwi_merilo(payload["fwi"]) + '<a class="gf-btn" href="/meteogasilec/intervencija/">' + okvir.ikona("map-pin") + 'Intervencija zdaj</a>')
    drob = seo.crumbs_html([("Meteorec", "/"), ("MeteoGasilec", None)])
    vsebina = f'''{arso_widget_html(arso_alerts, arso_ok, arso_checked_at)}
{firms_widget_html()}
{build_hero(payload)}
{feature_cards_html()}
  <h2 id="faq">Pogosta vprašanja</h2>
{faq_html}
  <p class="muted-note">Uradna opozorila ARSO in lokalni indeks FWI za Rečico ob Savinji · osvežuje se dnevno · {seo.fmtd(TODAY.isoformat())}</p>'''
    body = okvir.brez_emoji(okvir.vrh_dela(drob, "MeteoGasilec — požarna ogroženost, Rečica ob Savinji", levo, desno) + "\n" + plos + "\n" + okvir.razdelki(vsebina, levo=(0, 1))) + f'''
  <script src="{asset_href("meteogasilec/gasilec.js")}"></script>
  <script>(function(){{
    if(!window.Gasilec)return;
    var el=document.getElementById('gf-fresh');
    if(el)Gasilec.renderFreshness(el,el.dataset.generated,{{greenH:26,yellowH:50}});
    Gasilec.renderArsoWidget(document.getElementById('gf-arso-body'));
  }})();</script>'''

    url = "/meteogasilec/"
    title = "MeteoGasilec — požarna ogroženost, Rečica ob Savinji"
    desc = (f"Indeks požarne ogroženosti FWI danes: {dec(payload['fwi'])} ({payload['level']}). Veter za intervencije, "
            f"aktivna opozorila ARSO in zaznana požarišča NASA FIRMS za Rečico ob Savinji.")
    schema = "\n".join([
        seo.webpage_schema(url, title, desc),
        seo.crumbs_schema([("Meteorec", "/"), ("MeteoGasilec", None)]),
        seo.faq_schema(qa),
    ])
    head_extras = schema + "\n" + PAGE_CSS
    html = seo.page_shell(title, desc, url, head_extras, body, okvir="okolje", znamka="gasilec")
    seo.write_page("meteogasilec/index.html", html, force=True)
    print(f"  → meteogasilec/index.html (FWI {payload['fwi']}, {payload['level']}) + 7 podstrani")


if __name__ == "__main__":
    main()
