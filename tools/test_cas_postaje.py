#!/usr/bin/env python3
"""tools/test_cas_postaje.py — naslovnica v tujem časovnem pasu računa po ljubljanskem času (29. 12. 2026).

Pravo funkcijo _casPostaje() iz app.js požene v Nodu z različnimi TZ in primerja VSE izide Date (branje, pisanje, razčlenitev, izpis) z
izvirnim Date v procesu s TZ=Europe/Ljubljana. V Sloveniji in v pasovih z istimi pravili mora Date ostati nedotaknjen.
Zaženi:  python3 tools/test_cas_postaje.py
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
start = src.index("function _casPostaje(g){")
func = src[start:src.index("\n}\n", start) + 3]
CHECKS, FAILS = 0, []


def check(ok, name, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append(name)
        print(f"  ✗ {name} {detail}")


JS = func + """
const N=Date,patched=_casPostaje(globalThis),out={};
const z=Date.UTC(2026,11,29,10),T=[z,Date.UTC(2026,5,15,21,59,59,999)];
for(const y of [1984,1995,2020,2024,2026,2027])for(const m of [2,8,9])for(let d=24;d<=31;d++)for(let h=0;h<4;h++)T.push(Date.UTC(y,m,d,h,30));
for(let i=0;i<60;i++)T.push(Date.UTC(2026,0,1)+i*6.13*864e5);
const G=['getFullYear','getMonth','getDate','getDay','getHours','getMinutes','getSeconds','getMilliseconds','getTimezoneOffset','toDateString'];
out.beri=T.map(t=>{const d=new Date(t);return G.map(k=>d[k]()).join('|')+'|'+d.toString().slice(0,33);});
out.lokal=T.slice(0,40).map(t=>{const d=new Date(t);return [d.toLocaleString('sl-SI'),d.toLocaleDateString('sl-SI',{weekday:'short',day:'numeric'}),d.toLocaleTimeString('sl-SI',{hour:'2-digit',minute:'2-digit'}),d.toLocaleTimeString('sl-SI',{timeZone:'UTC'})].join('|');});
out.pisi=T.map(t=>['setHours:0,0,0,0','setHours:2','setHours:26,5','setDate:1','setDate:35','setMonth:2','setMonth:9,25','setFullYear:2025','setMinutes:75','setSeconds:-1','setMilliseconds:5'].map(x=>{const [k,a]=x.split(':'),d=new Date(t);const r=d[k](...a.split(',').map(Number));return r===d.getTime()?r:'?';}).join('|'));
out.nov=[[2026,11,29],[2026,2,29,2,30],[2026,9,25,2,30],[2026,9,25,3],[2024,1,30],[99,0],[2026,5,1,12,30,15,7]].map(a=>new Date(...a).getTime());
out.niz=['2026-12-29 10:58:27','2026-12-29T10:58','2026-07-01T00:00','2026-07-01T00:00:00.25','2026-12-29','2026-12','2026-12-29T10:58:27Z','2026-12-29T10:58:27.552Z','2026-12-29T10:58:27+05:00','2026-13-01T00:00','2026-03-29T02:30','2026-10-25T02:30','Dec 29, 2026 10:58','Tue, 29 Dec 2026 10:58:27 GMT','','bla'].map(s=>[new Date(s).getTime(),Date.parse(s)]);
const d=new Date(z);out.razno=[d instanceof Date,new N(z) instanceof Date,d.constructor===Date,new Date(d).getTime()===z,new Date(null).getTime(),isNaN(new Date(undefined)),isNaN(new Date(NaN).getHours()),String(new Date(NaN)),typeof Date(),JSON.stringify(d),d.toISOString(),Math.abs(Date.now()-new Date())<50,d-1===z-1,Object.prototype.toString.call(d)];
console.log(JSON.stringify({patched,out}));
"""


def run(tz):
    r = subprocess.run(["node", "-e", JS], env={**os.environ, "TZ": tz}, capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise SystemExit(f"node ({tz}): {r.stderr[-800:]}")
    return json.loads(r.stdout)


ref = run("Europe/Ljubljana")
check(ref["patched"] is False, "v Sloveniji ostane izvirni Date")
for tz in ("Europe/Berlin", "Europe/Paris"):
    check(run(tz)["patched"] is False, f"{tz}: ista pravila, izvirni Date")
for tz in ("America/New_York", "Asia/Tokyo", "Europe/London", "UTC", "Africa/Algiers", "Asia/Kolkata", "Pacific/Auckland", "Europe/Helsinki"):
    got = run(tz)
    check(got["patched"] is True, f"{tz}: Date je prestavljen")
    for k, want in ref["out"].items():
        diff = [(w, g) for w, g in zip(want, got["out"][k]) if w != g]
        check(not diff and len(want) == len(got["out"][k]), f"{tz}: {k} kot v Ljubljani", str(diff[:2]))
check(src.index("_casPostaje(window);") < src.index("const PROXY   ="), "prestavi se pred vso ostalo kodo")

print(f"{CHECKS} preverjanj, {len(FAILS)} napak")
sys.exit(1 if FAILS else 0)
