#!/usr/bin/env python3
"""404.html: odrezan naslov članka najde pravi članek; preusmeritve /trend/, /koledar/, /baza-vrst/ kažejo na obstoječe strani."""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = 0


def check(ok, name):
    global fails
    print(("✓ " if ok else "✗ ") + name)
    fails += not ok


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


fn = re.search(r"function najdiClanke.*?\n}\n", read("404.html"), re.S).group(0)
posts = [{"slug": "gobe-pod-snegom-1207"}, {"slug": "poslabsanje-a-0907"}, {"slug": "poslabsanje-b-0723"}]
paths = ["/blog/gobe-pod-", "/blog/poslabsanje-", "/blog/", "/blog/abc", "/blog/ni-takega-clanka", "/blog/tema/gobe/", "/100"]
js = fn + f"console.log(JSON.stringify({json.dumps(paths)}.map(p => najdiClanke(p, {json.dumps(posts)}).length)))"
got = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
check(got == [1, 2, 0, 0, 0, 0, 0], f"odrezani naslovi: {got}")
check(all(p["url"].startswith("/blog/") and p["slug"] and p["title"] for p in json.loads(read("blog.json"))),
      "blog.json ima slug, url in naslov za vsak članek")
for s in ("trend", "koledar", "baza-vrst"):
    target = re.search(r'url=https://meteorec\.si/([^"]+)"', read(f"{s}/index.html")).group(1)
    check(os.path.exists(os.path.join(ROOT, target, "index.html")), f"/{s}/ → /{target}")
sys.exit(1 if fails else 0)
