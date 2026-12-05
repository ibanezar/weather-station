#!/usr/bin/env python3
"""tools/test_live_event.py — panel »Vremenski dogodek v teku« na naslovnici (evaluateLiveEvent v app.js).

Pozimi (december-februar) je 0 °C vsakdanje jutro, zato zmrzal sproži dogodek šele pri ≤ -10 °C (Filip, 5. 12. 2026);
ostale mesece pri ≤ 0 °C. Test požene PRAVO kodo iz app.js (izrez s _parity_js.mjs) z lažnimi globalnimi pomočniki.
Zaženi:  python3 tools/test_live_event.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_parity import js  # noqa: E402

CHECKS, FAILS = 0, []


def check(ok, name, detail=""):
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILS.append(name)
        print(f"  ✗ {name} {detail}")


# Lažni pomočniki: samo tisto, kar evaluateLiveEvent kliče. Mesec se nastavi z Date.prototype.getMonth.
PRELUDE = """
var _meteoalarmAlerts=[], _liveEventState={active:false}, _liveTimelineEntries=[], _liveTimelineDismissed=false;
function pushLiveEntry(i,t){_liveTimelineEntries.push(t);}
function renderLiveTimeline(){}
function _saveLiveTimeline(){}
function _fmtN(v,d){return Number(v).toFixed(d).replace('.',',');}
function precipKind(t){return t>2.5?'rain':'snow';}
function run(month,temp){
  Date.prototype.getMonth=function(){return month;};
  _liveEventState={active:false}; _liveTimelineEntries=[];
  evaluateLiveEvent({metric:{temp:temp,windSpeed:3,windGust:5,precipRate:0,precipTotal:0}});
  return {active:_liveEventState.active, entries:_liveTimelineEntries.slice()};
}
"""
NAMES = ["liveFrostLimit", "_liveEventSummary", "evaluateLiveEvent"]

print("meja zmrzali po mesecih")
lim = js("app.js", ["liveFrostLimit"], [{"fn": "liveFrostLimit", "args": [m]} for m in range(12)])
check(lim == [-10, -10, 0, 0, 0, 0, 0, 0, 0, 0, 0, -10], "december-februar -10 °C, ostalo 0 °C", str(lim))

print("dogodek v živo")
cases = [  # (mesec 0-11, temperatura, ali je dogodek)
    (11, -1, False), (0, -9.9, False), (1, -5, False),   # zimsko jutro pod ničlo ni dogodek
    (11, -10, True), (0, -12.4, True),                   # močan mraz je
    (10, 0, True), (2, -0.5, True), (3, 0, True),        # zmrzal novembra, marca, aprila je
    (10, 0.1, False), (5, 20, False),
]
res = js("app.js", NAMES, [{"expr": f"run({m},{t})"} for m, t, _ in cases], prelude=PRELUDE)
for (m, t, want), r in zip(cases, res):
    check(r["active"] is want, f"mesec {m + 1}, {t} °C → dogodek {want}", str(r))
winter = res[3]["entries"]
check(any("močan mraz" in e for e in winter) and not any("zmrzal." in e for e in winter),
      "pozimi vnos pravi »močan mraz«", str(winter))
autumn = res[5]["entries"]
check(any("zmrzal." in e for e in autumn), "izven zime vnos pravi »zmrzal«", str(autumn))

print(f"\n{CHECKS} preverjanj, {len(FAILS)} napak")
sys.exit(1 if FAILS else 0)
