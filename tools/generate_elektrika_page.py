#!/usr/bin/env python3
"""
tools/generate_elektrika_page.py — /elektrika/ »Kdaj je elektrika najcenejša« (2. 1. 2027)

Ovoj za elektrika/elektrika.js (ROČNO pisan). Cene za dan vnaprej bere s https://api.meteorec.si/elektrika (worker.js, blok »Elektrika«; vir Energy-Charts,
objava samo ob licenci CC BY 4.0), časovni bloki omrežnine so v kodi. Tabela blokov na strani nastane iz iste konstante (node), zato se ne more raziti.
Ob novem letu: EL_POSTAVKE in po potrebi EL_BLOKI v elektrika.js IN worker.js (isti blok <elektrika-jedro>), LETO tu, nato ta generator. Test: tools/test_elektrika.mjs.
"""
import hashlib
import html as _html
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_seo_pages as seo  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS_PATH = os.path.join(ROOT, "elektrika", "elektrika.js")
URL = "/elektrika/"
LETO = "2027"

FAQ = [
    ("Za koga veljajo te cene?", "Za gospodinjstva z dinamično pogodbo, pri kateri dobavitelj ceno energije veže na borzo. Če imate običajno pogodbo s stalno ceno, se vam cena energije čez dan ne spreminja po borzi; za vas so pomembni časovni bloki omrežnine in morebitna višja in manjša tarifa iz pogodbe."),
    ("Kaj je v prikazani ceni?", "Cena na borzi za dan vnaprej in omrežnina za prevzeto energijo v tistem časovnem bloku. Brez DDV, pribitka dobavitelja, omrežnine za moč, prispevkov in trošarine. Za izbiro ure to večinoma zadošča, za znesek na računu pa ne."),
    ("Kdaj so znane cene za jutri?", "Dražba za naslednji dan je opoldne, cene so običajno objavljene zgodaj popoldne. Stran jih pokaže, ko jih objavi vir."),
    ("Kakšna obvestila lahko dobim?", "Izbirate med dvema: med 18. in 22. uro, kdaj bo jutri najceneje, in približno 20 minut pred začetkom najcenejšega okna. Izberete tudi dolžino okna (od 1 do 4 ure) in ali štejejo nočne ure."),
    ("Zakaj je lahko cena negativna?", "Ob veliko sonca ali vetra in majhni porabi je ponudbe na borzi več kot povpraševanja. Negativna cena na borzi še ne pomeni, da za porabo dobite denar: omrežnina, dajatve in pribitek ostanejo."),
]


def tabela():
    d = json.loads(subprocess.check_output(["node", "-e", "const m=require(process.argv[1]);console.log(JSON.stringify([m.EL_BLOKI,m.EL_POSTAVKE]))", JS_PATH]))
    od, vrste = 0, ""
    for do, dv, dn, pv, pn in d[0]:
        vrste += f"<tr><th>{od}–{do} h</th><td>{dv}</td><td>{dn}</td><td>{pv}</td><td>{pn}</td></tr>"
        od = do
    cene = "; ".join(f"blok {i}: {str(c).replace('.', ',')}" for i, c in enumerate(d[1][LETO]) if i)
    return (f'''<table class="stats el-t"><thead><tr><th>Ure</th><th>Delavnik, nov.–feb.</th><th>Delavnik, mar.–okt.</th><th>Dela prost dan, nov.–feb.</th><th>Dela prost dan, mar.–okt.</th></tr></thead>
  <tbody>{vrste}</tbody></table>
  <p class="vs-note">Omrežnina za energijo v letu {LETO} (c/kWh, brez DDV): {cene}.</p>''')


SLOG = """.el-big{font-size:1.7rem;font-weight:700;margin:.3rem 0;line-height:1.25}.el-par{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(16rem,100%),1fr));gap:.8rem;margin:.8rem 0}
.el-vrsta{display:flex;flex-wrap:wrap;gap:.6rem 1.2rem;align-items:center;margin:.6rem 0}.el-vrsta label,.el-kl{display:flex;gap:.6rem;align-items:center;min-height:44px}.el-vrsta select{font:inherit;min-height:44px;padding:0 .6rem;border-radius:8px;border:1px solid var(--border);background:var(--polje);color:var(--text)}
.el-kl input,.el-vrsta input{width:1.1rem;height:1.1rem;flex:none}.el-g{min-height:44px;padding:.5rem 1rem;border-radius:8px;border:1px solid var(--proga);background:transparent;color:inherit;font:inherit;cursor:pointer}.el-g:disabled{opacity:.5;cursor:not-allowed}.el-g[aria-pressed=true],.el-g.gl{background:#2F6B4F;border-color:#2F6B4F;color:#fff;font-weight:700}
#el-graf{min-height:200px}#el-graf svg{display:block}#el-graf text{font-size:12px;fill:var(--muted)}#el-graf .mr{stroke:var(--mreza)}#el-graf .os{stroke:var(--muted)}#el-graf path{fill:color-mix(in srgb,var(--muted) 42%,transparent)}#el-graf .naj path{fill:var(--c-accent)}#el-graf .mimo{opacity:.45}#el-graf g:hover path{opacity:.75}#el-opis{min-height:3.2em;margin:.4rem 0}
#el-bloki{list-style:none;padding:0;margin:.6rem 0;display:flex;flex-wrap:wrap;gap:.5rem}#el-bloki li{display:grid;padding:.45rem .8rem;border:1px solid var(--border);border-radius:8px}#el-bloki li.on{border:2px solid var(--c-accent)}.okvir .stats.el-t thead th{white-space:normal!important;vertical-align:bottom;min-width:0!important}.okvir .stats.el-t tbody th{white-space:nowrap!important;min-width:0!important}"""


def main():
    with open(JS_PATH, "rb") as f:
        js_ver = hashlib.md5(f.read()).hexdigest()[:8]
    title = "Kdaj je elektrika najcenejša: danes in jutri"
    desc = "Najcenejše ure elektrike danes in jutri po ceni na borzi in časovnih blokih omrežnine 2027. Brezplačno obvestilo na telefon pred najcenejšim oknom."
    assert len(title) <= 60 and len(desc) <= 160, (len(title), len(desc))
    faq_html = '  <h2>Pogosta vprašanja</h2>\n  <div class="faq">\n' + "\n".join(
        f'    <details><summary>{_html.escape(q)}</summary><p>{_html.escape(a)}</p></details>' for q, a in FAQ) + "\n  </div>"
    body = f'''{seo.crumbs_html([("Meteorec", "/"), ("Elektrika", None)])}
  <h1 class="page-title">Kdaj je elektrika najcenejša</h1>
  <p class="archive-intro">Najcenejše ure danes in jutri po ceni na borzi in omrežnini, z obvestilom na telefon.</p>
  <style>{SLOG}</style>
  <h2>Najcenejše okno</h2>
  <p id="el-stanje" aria-live="polite">Nalagam cene …</p>
  <div id="el-cene" hidden>
    <div class="el-vrsta"><label>Potrebujem <select id="el-ur"><option value="1">1 uro</option><option value="2">2 uri</option><option value="3">3 ure</option><option value="4">4 ure</option></select></label>
    <label><input type="checkbox" id="el-noc"> Tudi ponoči (od 22. do 6. ure)</label></div>
    <div class="el-par"><div class="card" id="el-danes"></div><div class="card" id="el-jutri"></div></div>
    <div class="el-vrsta"><button type="button" class="el-g" id="el-dan-d">Danes</button><button type="button" class="el-g" id="el-dan-j">Jutri</button><span>Cena po urah, c/kWh</span></div>
    <div id="el-graf"></div>
    <p class="vs-note" id="el-opis" aria-live="polite"></p>
    <details><summary>Vse ure v tabeli</summary><table class="stats"><thead><tr><th>Ura</th><th>Borza</th><th>Z omrežnino</th><th>Blok</th></tr></thead><tbody id="el-tab"></tbody></table></details>
    <p class="vs-note">Brez DDV, pribitka dobavitelja in dajatev. Velja za dinamične pogodbe. Vir cen: <a href="https://www.energy-charts.info/">Energy-Charts.info</a> (Fraunhofer ISE), izvorno Bundesnetzagentur | SMARD.de, <a href="https://creativecommons.org/licenses/by/4.0/deed.sl">CC BY 4.0</a>; urna povprečja in izbor okna so naš izračun.</p>
  </div>
  <div class="card" id="el-alarm" hidden>
    <div class="clabel">Obvestilo na telefon</div>
    <p>Upošteva dolžino okna in nočne ure, ki ste jih izbrali zgoraj.</p>
    <label class="el-kl"><input type="checkbox" id="el-a-jutri"> Zvečer: kdaj bo najceneje jutri</label>
    <label class="el-kl"><input type="checkbox" id="el-a-zacetek"> Približno 20 minut pred najcenejšim oknom</label>
    <div class="el-vrsta"><button type="button" class="el-g gl" id="el-on">Vklopi obvestila</button><button type="button" class="el-g" id="el-off" hidden>Izklopi</button></div>
    <p class="vs-note" id="el-ios" hidden>Na iPhonu obvestila delujejo samo v aplikaciji na začetnem zaslonu: izberite Deli, nato Dodaj na začetni zaslon, in jo odprite od tam.</p>
    <p class="vs-note" id="el-msg" aria-live="polite"></p>
    <p class="vs-note">Strežnik shrani samo naslovnico naročnine in vaše izbire; izklop jih izbriše. Več v <a href="/zasebnost.html">politiki zasebnosti</a>.</p>
  </div>
  <h2>Časovni bloki omrežnine</h2>
  <p>Omrežnina velja za vse, tudi pri stalni ceni energije. Blok 1 je najdražji. Dela prosti dnevi so sobote, nedelje in prazniki.</p>
  <p id="el-zdaj"></p>
  <ul id="el-bloki" aria-label="Današnji časovni bloki"></ul>
  {tabela()}
  <p class="vs-note">Omrežnina ima tudi del za moč, ki se plača za dogovorjeno moč v vsakem bloku. Zato v blokih 1 in 2 velikih porabnikov ne vklapljajte hkrati. Vir: <a href="https://www.uro.si/">Agencija za energijo</a>.</p>
  <noscript><p>Cene in obvestila potrebujejo JavaScript.</p></noscript>
{faq_html}
  <a class="back-link" href="/">← Vreme na Rečici</a>
<script src="{URL}elektrika.js?v={js_ver}" defer></script>'''
    schema = "\n".join([seo.webpage_schema(URL, title, desc, date_published="2027-01-02"),
                        seo.crumbs_schema([("Meteorec", "/"), ("Elektrika", None)]), seo.faq_schema(FAQ)])
    # Svoj manifest: stran, dodana na začetni zaslon, se odpre kot samostojna aplikacija »Elektrika«.
    schema += '\n<link rel="manifest" href="/elektrika/manifest.json">'
    seo.write_page("elektrika/index.html", seo.page_shell(title, desc, URL, schema, body), force=True)
    print("  → elektrika/index.html")


if __name__ == "__main__":
    main()
