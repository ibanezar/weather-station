#!/usr/bin/env python3
"""tools/test_dispatch_force.py — workerjev dispatch workflowov s časovnimi vrati mora poslati `force: "false"` (19. 11. 2026).

Pri `workflow_dispatch` je privzeti `force` »true«, kar OBIDE okno v `tools/*_gate.py`: workflow bi sestavil/objavil ob vsakem klicu
(npr. dnevna zgodba štirikrat na dan). Zato mora vsak workflow, ki ga `_cronDispatchScheduledWorkflows()` v `worker.js` sproži in ima vrata
(`tools/<ime>_gate.py check`), dobiti `{ force: "false" }`. Test razčleni worker.js in workflowe; dodan ob sprožitvi `padalci-forecast.yml` (issue #1517).
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
worker = open(os.path.join(ROOT, "worker.js"), encoding="utf-8").read()
FAILS = []


def check(ok, name, detail=""):
    if not ok:
        FAILS.append(name)
        print(f"  ✗ {name} {detail}")


# samo klici v telesu _cronDispatchScheduledWorkflows (komentarji z zakomentiranimi klici se preskočijo)
start = worker.index("async function _cronDispatchScheduledWorkflows")
body = worker[start:worker.index("\n}\n", start)]
calls = []
for line in body.split("\n"):
    if line.strip().startswith("//"):
        continue
    m = re.search(r'_cronDispatchGithubWorkflow\(env,\s*"([^"]+\.yml)"(?:,\s*(\{[^}]*\}))?\)', line)
    if m:
        calls.append((m.group(1), m.group(2) or ""))

check(len(calls) >= 3, "razčlenjeni klici dispatcha", str(calls))
names = {c[0] for c in calls}
check({"daily-story.yml", "vodostaj-forecast.yml", "padalci-forecast.yml"} <= names, "pričakovani workflowi so v dispatchu", str(names))

for wf, opts in calls:
    path = os.path.join(ROOT, ".github", "workflows", wf)
    check(os.path.exists(path), f"workflow obstaja: {wf}")
    if not os.path.exists(path):
        continue
    text = open(path, encoding="utf-8").read()
    gated = bool(re.search(r"tools/\w+_gate\.py\s+check", text))
    has_force_input = "force:" in text and "workflow_dispatch" in text
    if gated:
        check(re.search(r'force:\s*"false"', opts) is not None, f"{wf} ima vrata: dispatch mora poslati force \"false\"", opts or "(brez opcij)")
    check(not (re.search(r'force:\s*"true"', opts)), f"{wf}: force \"true\" bi obšel vrata")
    if has_force_input is False and opts:
        check(False, f"{wf} nima vhoda force, a dispatch ga pošilja", opts)

# Urniki in urna osvežitev naslovnice (29. 12. 2026): urnik brez svoje veje v scheduled() bi pognal vsa petminutna opravila.
toml = open(os.path.join(ROOT, "wrangler.toml"), encoding="utf-8").read()
crons = re.findall(r'"([^"]+)"', re.search(r"^crons = \[(.*)\]", toml, re.M).group(1))
s0 = worker.index("async scheduled(event, env, ctx) {")
sched = worker[s0:worker.index("async fetch(request, env, ctx)", s0)]
branches = dict(re.findall(r'if \(event\.cron === "([^"]+)"\) \{(.*?)\n    \}', sched, re.S))
expected = set(branches) | {"*/5 * * * *"}
check(set(crons) == expected, "vsak urnik v wrangler.toml ima vejo v scheduled() in obratno", str(set(crons) ^ expected))
for c, b in branches.items():
    check(b.rstrip().endswith("return;"), f"veja »{c}« se mora končati z return")
hourly = [c for c, b in branches.items() if '"prerender-current.yml"' in b]
check(len(hourly) == 1 and re.fullmatch(r"\d+ \* \* \* \*", hourly[0]) is not None, "prerender-current.yml se sproži vsako uro", str(hourly))
m = re.search(r"dispatch_prerender: (\d+)", worker)
check(m is not None and 60 < int(m.group(1)) <= 180, "dispatch_prerender je v CRON_JOBS (/health)")
# Časovni zdrs kamere: samo ponoči (UTC 0–4: včerajšnji ljubljanski dan je zaključen), ne vsako uro.
veja = branches.get(hourly[0], "") if hourly else ""
m = re.search(r'if \(\[([\d, ]+)\]\.includes\(new Date\(event\.scheduledTime\)\.getUTCHours\(\)\)\) \{\s*'
              r'ctx\.waitUntil\(_cronBeat\(env, "dispatch_zdrs", \(\) => _cronDispatchGithubWorkflow\(env, "cam-timelapse\.yml"\)\)\);', veja)
ure = [int(x) for x in m.group(1).split(",")] if m else []
check(1 <= len(ure) <= 3 and all(0 <= u <= 4 for u in ure), "časovni zdrs se sproži ponoči, ne vsako uro", str(ure))
check(re.search(r"dispatch_zdrs: 30 \* 60\b", worker) is not None, "dispatch_zdrs je v CRON_JOBS (/health)")
inject = open(os.path.join(ROOT, "tools", "inject_current_weather.py"), encoding="utf-8").read()
velja = int(re.search(r"^PASICA_VELJA_MIN = (\d+)", inject, re.M).group(1))
check(velja >= 130, "prostor za pasico mora preživeti en izpadel urni tek", str(velja))

print(f"{len(calls)} dispatchev in {len(crons)} urnikov preverjenih, {len(FAILS)} napak")
sys.exit(1 if FAILS else 0)
