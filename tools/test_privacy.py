#!/usr/bin/env python3
"""tools/test_privacy.py — notranje meritve iz hiše NIKOLI ne smejo ven.

CLAUDE.md (prvi razdelek): postaja meri tudi notranjo temperaturo in vlago, to je
Filipova zasebna stvar. Pravilo je »zarezano« na več mestih, a nič ni preverjalo,
da zarezi res držita — ob novem odjemalcu je pravilo lahko tiho pozabljeno (30. 7.
2026 je dnevni članek objavil notranjo temperaturo). Ta test preverja VEDENJE:

1. worker.js: PRAVI worker se požene z lažnim Ecowittom/Varpoljem, ki vrneta blok
   `indoor`; javne točke (/ecowitt-current, /varpolje-current, /current) ne smejo
   vsebovati ne ključa ne vrednosti.
2. Python odjemalci (dnevni članek, kartica za zgodbe, zmrzal, korenska kopija):
   fetch_current() ob odgovoru z `indoor` ne sme vrniti ničesar od tega.
3. Vsak NOV odjemalec /ecowitt-current mora biti v seznamu in vsebovati zarezo.
4. Javne datoteke (stran, JSON, zgodovina) ne vsebujejo `indoor`.
5. V nobeni sledeni datoteki ni ključev Ecowitt/WU: z njimi se notranje meritve preberejo mimo vseh zarez.

Zaženi:  python3 tools/test_privacy.py
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

FAILS = []
CHECKS = 0
MARKERS = ["23.47", "47.3", "24.11", "11.23"]  # vrednosti notranjih senzorjev v lažnem odgovoru
# Žig »…T09:39:47.300Z« vsebuje »47.3« (lažni padec 2. 1. 2027), zato se pred iskanjem VREDNOSTI izloči.
# Izloči se samo cel datum z uro; ključ `indoor` se išče v nespremenjenem besedilu.
ISO_TIME = re.compile(r"\b\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:?\d\d)?")
CLOCK_TRAP = "2027-01-02T09:39:47.300Z"  # ura, ob kateri je test lažno padel


def check(ok, name, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append((name, detail))
        print(f"  ✗ {name}  {detail}"[:500])


def leaks(text):
    low = text.lower()
    found = ["ključ `indoor`"] if "indoor" in low else []
    values = ISO_TIME.sub("<čas>", text)
    found += [f"vrednost {m}" for m in MARKERS if m in values]
    return found


def section(title):
    print(f"\n{title}")


def test_leaks():
    section("leaks() — čas ni meritev, meritev ob času pa je")
    for m in MARKERS:
        sec = m.ljust(6, "0")  # 47.3 → 47.300
        for stamp in (f"2027-01-02T09:39:{sec}Z", f"2027-01-02T09:39:{sec}000+01:00", f"2027-01-02 09:39:{sec}"):
            check(m in stamp and not leaks(f'{{"t":"{stamp}"}}'), f"čas {stamp} ni meritev {m}")
            check(leaks(f'{{"t":"{stamp}","x":{m}}}') == [f"vrednost {m}"], f"meritev {m} ob času {stamp} je ujeta")
        for body in (f'{{"humidity":{m}}}', f'{{"value":"{m}"}}', f"2027-01-02 {m}", f"09:39 {m} %"):
            check(leaks(body) == [f"vrednost {m}"], f"meritev je ujeta: {body}")
    check(bool(leaks('{"indoor":{}}')), "ključ `indoor` je ujet tudi brez vrednosti")


def test_worker():
    run_worker(None)
    run_worker(CLOCK_TRAP)


def run_worker(now):
    section("worker.js — javne končne točke z lažnim Ecowittom in Varpoljem" + (f" (ura {now})" if now else ""))
    env = {k: v for k, v in os.environ.items() if k != "PRIVACY_NOW"}
    if now:
        env["PRIVACY_NOW"] = now
    p = subprocess.run(["node", os.path.join(HERE, "_privacy_worker.mjs")], capture_output=True, text=True,
                       cwd=ROOT, timeout=120, env=env)
    try:
        out = json.loads(p.stdout)
    except ValueError:
        check(False, "worker se ne zažene", (p.stdout + p.stderr)[:400])
        return
    reqs = out.pop("__ecowitt_requests", [])
    check(len(reqs) >= 3, "worker je poklical Ecowitt (history, real_time)", f"{len(reqs)} zahtev")
    check(not any("indoor" in u.lower() for u in reqs), "worker ne zahteva notranjih podatkov od Ecowitta",
          next((u for u in reqs if "indoor" in u.lower()), ""))
    for path, r in out.items():
        check(r["status"] == 200, f"worker {path}: odgovor", f"status={r['status']} {r['body'][:120]}")
        check(not leaks(r["body"]), f"worker {path}: notranje meritve", ", ".join(leaks(r["body"])))
    if now:  # brez tega žiga v odgovoru preizkus z uro ne bi dokazal ničesar
        check(now in out["/current"]["body"], "worker /current: ponarejena ura je v odgovoru", out["/current"]["body"][:200])
    # lažni odgovor mora res vsebovati zunanje podatke, sicer test nič ne dokazuje
    check('"12.3"' in out["/ecowitt-current"]["body"], "worker /ecowitt-current: zunanja temperatura je prisotna")
    check("tempHigh" in out["/ecowitt-history?start=2026-10-01&end=2026-10-02"]["body"], "worker /ecowitt-history: zunanja temperatura je prisotna")
    check("11.9" in out["/varpolje-current"]["body"], "worker /varpolje-current: zunanja temperatura je prisotna")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FAKE = {"code": 0, "data": {
    "outdoor": {"temperature": {"value": "12.3"}, "humidity": {"value": "80"}},
    "indoor": {"temperature": {"value": "23.47"}, "humidity": {"value": "47.3"},
               "feels_like": {"value": "24.11"}, "dew_point": {"value": "11.23"}},
    "wind": {"wind_speed": {"value": "2"}}}}


def test_python_clients():
    section("Python odjemalci — fetch_current() ob odgovoru z blokom `indoor`")
    clients = [("tools/generate_daily_post.py", "daily_tools"), ("generate_daily_post.py", "daily_root"),
               ("tools/generate_story_card.py", "story"), ("tools/calculate_frost_risk.py", "frost")]
    for path, name in clients:
        try:
            mod = _load(path, name)
        except Exception as e:  # noqa: BLE001
            check(False, f"{path}: uvoz", repr(e))
            continue
        mod.fetch_json = lambda *a, **k: json.loads(json.dumps(FAKE))
        try:
            res = mod.fetch_current()
        except Exception as e:  # noqa: BLE001
            check(False, f"{path}: fetch_current()", repr(e))
            continue
        text = json.dumps(res, ensure_ascii=False)
        check(not leaks(text), f"{path}: fetch_current() ne vrne notranjih meritev", ", ".join(leaks(text)))
        check("12.3" in text, f"{path}: zunanja temperatura je ostala", text[:120])


# Odjemalci /ecowitt-current. Vsak NOV mora biti tu in imeti zarezo (ali brati samo zunanje).
KNOWN_CLIENTS = {
    "worker.js": "vir (zareže delete ewData.data.indoor)",
    "generate_daily_post.py": "zareza",
    "tools/generate_daily_post.py": "zareza",
    "tools/generate_story_card.py": "zareza",
    "tools/calculate_frost_risk.py": "zareza",
    "tools/log_valley_duel.py": "bere samo outdoor.temperature",
    "tools/generate_juzni_veter_post.py": "zareza (cur.pop('indoor')) in bere samo izbrana zunanja polja",
    "tools/generate_nebo_nevihta_post.py": "zareza (cur.pop('indoor')) in bere samo izbrana zunanja polja",
}


def test_new_clients():
    section("Novi odjemalci /ecowitt-current")
    files = subprocess.run(["git", "ls-files", "*.py", "*.js", "*.mjs", "*.yml", "*.sh"], capture_output=True,
                           text=True, cwd=ROOT).stdout.split()
    found = []
    for f in files:
        if f.endswith(".min.js") or f.startswith(("node_modules/", "tools/test_")) or "/_privacy" in f or f in (".github/workflows/privacy.yml", "tools/mutation_check.py"):  # orodji testa, ne odjemalca
            continue
        try:
            with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
                if "ecowitt-current" in fh.read():
                    found.append(f)
        except OSError:
            continue
    for f in found:
        check(f in KNOWN_CLIENTS, f"nov odjemalec /ecowitt-current: {f}",
              "zareži blok `indoor` (data.pop('indoor', None)) in ga dodaj v KNOWN_CLIENTS v tools/test_privacy.py "
              "ter v test_python_clients(), če ima fetch_current()")
    for f in KNOWN_CLIENTS:
        check(f in found, f"KNOWN_CLIENTS: {f} ne kliče več /ecowitt-current", "odstrani iz seznama")


PUBLIC_EXT = (".html", ".json", ".js", ".css", ".xml", ".txt", ".csv", ".svg")
# Mesta, ki indoor smejo omeniti (koda, ki ga režejo, navodila, testi): ne javne strani.
PUBLIC_SKIP = ("tools/", "docs/", ".github/", "node_modules/", "wrf/", ".claude/")
PUBLIC_SKIP_FILES = ("worker.js", "CLAUDE.md")
# Surovi ključi in besedilo, ki objavi MERITEV iz hiše (nasvet »notranja temperatura naj bo 24 °C« ni meritev).
LEAK_PATTERNS = [
    re.compile(r"indoor", re.I),
    re.compile(r"tempinf|humidityin|temp_in\b", re.I),
    re.compile(r"notranj\w*\s+(senzor|merilnik|termometer)\w*", re.I),
    re.compile(r"(znotraj|v hiši|v stanovanju|v prostorih|v dnevni sobi)\b[^.<>]{0,50}\d+[,.]?\d*\s?°C", re.I),
]


def test_public_files():
    section("Vse javne datoteke ne omenjajo notranjih meritev (ključi in besedilo)")
    files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, cwd=ROOT).stdout.split()
    scanned = 0
    for f in files:
        if (not f.endswith(PUBLIC_EXT) or f.startswith(PUBLIC_SKIP) or f in PUBLIC_SKIP_FILES or f.endswith(".min.js")):
            continue
        try:
            with open(os.path.join(ROOT, f), encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        scanned += 1
        for pat in LEAK_PATTERNS:
            m = pat.search(text)
            check(m is None, f"{f}: brez notranjih meritev ({pat.pattern[:30]})",
                  text[max(0, m.start() - 60):m.end() + 60].replace("\n", " ") if m else "")
    check(scanned > 500, f"pregledanih javnih datotek je dovolj ({scanned})")


# Vrednost, zapisana ob imenu ključa ali v naslovu API-ja, ter MAC naslov. Vrednosti se ne izpišejo.
_VAL = r"(?:[0-9A-Fa-f]{32}|[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12})"
SECRET_PATTERNS = [
    re.compile(r"(?:EW_\w+|ECOWITT\w*|WU_\w*KEY\w*|api_?key|application_key)\b[^\n]{0,40}?[\"'`=]" + _VAL + r"\b", re.I),
    re.compile(r"\b(?:[0-9A-F]{2}:){5}[0-9A-F]{2}\b"),
]


def test_no_station_keys():
    section("Ključi postaje (Ecowitt, WU, MAC) niso zapisani v repozitoriju")
    files = subprocess.run(["git", "ls-files", "*.py", "*.js", "*.mjs", "*.yml", "*.yaml", "*.toml", "*.sh", "*.md",
                            "*.html", "*.json", "*.txt"], capture_output=True, text=True, cwd=ROOT).stdout.splitlines()
    for f in files:
        try:
            with open(os.path.join(ROOT, f), encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        for pat in SECRET_PATTERNS:
            m = pat.search(text)
            check(m is None, f"{f}: zapisan ključ ali MAC postaje", f"vrstica {text.count(chr(10), 0, m.start()) + 1}" if m else "")


def main():
    for t in (test_leaks, test_worker, test_python_clients, test_new_clients, test_public_files, test_no_station_keys):
        try:
            t()
        except Exception as e:  # noqa: BLE001
            FAILS.append((t.__name__, repr(e)))
            print(f"  ✗ izjema: {e!r}")
    print(f"\n{CHECKS} preverjanj, {len(FAILS)} kršitev")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
