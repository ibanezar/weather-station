#!/usr/bin/env python3
"""Glavni meni naslovnice: spustni meniji v index.html ↔ DD_TABS v app.js, zavihki, povezave in kritični CSS.

Zakaj: zavihek v spustnem meniju brez vnosa v DD_TABS se odpre, a razdelek nad njim ostane nepodčrtan (bralec ne vidi, kje je);
gumb brez zavihka odpre prazno stran. Meni od 1280 px stoji absolutno v glavi: če to pravilo manjka v kritičnem CSS, stran skoči.
"""
import json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
read = lambda f: open(os.path.join(ROOT, f), encoding='utf-8').read()


def dd_tabs(js):
    m = re.search(r"const DD_TABS=(\{.*?\});", js)
    return json.loads(re.sub(r"(\w+):", r'"\1":', m.group(1)).replace("'", '"'))


def nav(html):
    return html[html.index('<div class="tab-nav-wrap"'):html.index('id="ticker-wrap"')]


def check(html, js):
    errs, n, dd = [], nav(html), dd_tabs(js)
    parts = re.split(r'<div class="tab-dropdown" id="tab-dd-', n)
    # gumbi samo za telefon (.tab-mob) so bližnjice do razdelkov izven menija
    menus = {p[:p.index('"')]: re.findall(r"switchTab\('([\w-]+)'\);closeTabDDs", re.sub(r'<button class="tab-mob".*', '', p)) for p in parts[1:]}
    for g, tabs in menus.items():
        if set(tabs) != set(dd.get(g, [])):
            errs.append(f'meni »{g}«: index.html {sorted(tabs)} ≠ DD_TABS {sorted(dd.get(g, []))}')
    for g in set(dd) - set(menus):
        errs.append(f'DD_TABS ima skupino »{g}«, ki je v meniju ni')
    for g in re.findall(r'data-g="([\w-]+)"', n):
        if g not in ('current', 'vse') and g not in dd:
            errs.append(f'kapsula: razdelka »{g}« ni v DD_TABS')
    for g in menus:
        if f'id="tab-dd-{g}">\n      <div class="tab-dd-t">' not in n:
            errs.append(f'meni »{g}« nima naslova za ploščo »Vse« na telefonu')
    for t in re.findall(r"switchTab\('([\w-]+)'\)", n):
        if not re.search(rf'<div[^>]*\bid="tab-{t}"', html):
            errs.append(f'zavihek #tab-{t} ne obstaja')
    for u in re.findall(r'<a href="(/[^"]+/)"', n):
        if not os.path.isfile(os.path.join(ROOT, u.strip('/'), 'index.html')):
            errs.append(f'povezava {u} ne kaže na stran')
    return errs


def main():
    html, js = read('index.html'), read('app.js')
    errs = check(html, js)
    crit = html[html.index('id="critical-css"'):]
    crit = crit[:crit.index('</style>')]
    if not re.search(r'\.tab-nav-wrap\{position:absolute', crit):
        errs.append('kritični CSS nima lege menija v glavi: poženi npm run minify && node tools/critical_css.mjs')
    if '.tab-cap{display:flex' not in crit:
        errs.append('kritični CSS nima kapsule za telefon: poženi npm run minify && node tools/critical_css.mjs')
    # test mora napako tudi najti
    for name, h2, j2 in [('odvzet zavihek', html, js.replace(",'ai'],nevihte", "],nevihte")),
                         ('neobstoječ zavihek', html.replace("switchTab('mtr')\">MTR", "switchTab('mtrx')\">MTR"), js)]:
        if (h2, j2) == (html, js) or not check(h2, j2):
            errs.append(f'mutacija »{name}« ni bila ujeta')
    for e in errs:
        print('✗', e)
    print('glavni meni:', 'NAPAKA' if errs else 'v redu')
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
