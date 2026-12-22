#!/usr/bin/env python3
"""
tools/test_trgovina.py — /trgovina/ je skrita, dokler je Filip ne odpre (22. 12. 2026).

Preveri: stran ima noindex; ni je v sitemapih, llms*.txt, robots.txt (Disallow bi pot razkril in iskalniku
preprečil, da noindex sploh prebere), v CORE ali na kateri koli drugi strani; IndexNow je ne prijavi.
Ob odprtju trgovine: odstrani noindex, dodaj v CORE (tools/seo_audit.py), odstrani iz indexnow-bot.yml in ta test.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POT = re.compile(r"(?:meteorec\.si|[\"'(\s=>])/?trgovina/")


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8", errors="replace") as f:
        return f.read()


def main():
    nap = []
    m = re.search(r'<meta name="robots" content="([^"]*)"', read("trgovina/index.html"))
    if not m or "noindex" not in m.group(1):
        nap.append("trgovina/index.html nima noindex")
    files = subprocess.run(["git", "ls-files", "*.html", "*.xml", "*.txt", "blog.json", "novosti.json", "app.js", "manifest.json"],
                           cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    for f in files:
        if not f.startswith(("trgovina/", "tools/")) and os.path.exists(os.path.join(ROOT, f)) and POT.search(read(f)):
            nap.append(f"{f} omenja /trgovina/")
    if POT.search(read("tools/seo_audit.py")):
        nap.append("tools/seo_audit.py (CORE) vsebuje trgovina/")
    if '"trgovina/"' not in read(".github/workflows/indexnow-bot.yml"):
        nap.append("indexnow-bot.yml ne preskoči trgovina/")
    if "not skrita(path)" not in read(".github/workflows/indexnow.yml"):
        nap.append("indexnow.yml ne preskoči strani z noindex")
    for n in nap:
        print("✗", n)
    print(f"{len(files)} datotek, {len(nap)} napak")
    return 1 if nap else 0


if __name__ == "__main__":
    sys.exit(main())
