#!/usr/bin/env python3
"""
tools/build_meteorec_cover.py — ROČNO: naslovna slika FB strani Meteorec (»Tu spodaj je drugače.«).

Relief je resničen: Copernicus GLO-30 DEM, pogled z 9 km jugovzhodno od postaje proti severozahodu (azimut 300°),
višine poudarjene 1,5-krat. Vrhovi se podpišejo samo, če je v DEM-u ob koordinati vrh prave višine (±60 m) in je viden.
Napisi so v sredinskih 1109 px (mobilni izrez 16:9).

Usage:
  pip install numpy tifffile imagecodecs
  python3 tools/build_horizons.py --download DIR     # ali ročno prenesi N46_E014.tif in N46_E015.tif
  python3 tools/build_meteorec_cover.py --dem-dir DIR [--out meteorec-brand]
Rabi Node s Playwrightom in pisavo Inter (nameščeno v sistemu).
"""
import argparse
import json
import math
import os
import subprocess
import tempfile

import numpy as np
import tifffile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAT, LON, ELEV = 46.325779, 14.921137, 366
W, HGT, CX = 1640, 624, 820
BACK, CAM_H, FOCAL, VE, HORIZON = 9000, 2100, 1500, 1.5, 222
MY = 111200
PEAKS = [("Ojstrica", 46.3617, 14.6353, 2350), ("Raduha", 46.4097, 14.7378, 2062)]


class Pogled:
    """Kamera: točka, čez katero gledamo, in azimut pogleda. Privzeto Rečica (slika za Facebook in /zivi-relief/)."""

    def __init__(self, lat=LAT, lon=LON, elev=ELEV, az_deg=300):
        self.lat, self.lon, self.elev, self.az = lat, lon, elev, az_deg
        a = math.radians(az_deg)
        self.fwd, self.right = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        self.mx = 111320 * math.cos(math.radians(lat))


RECICA = Pogled()


def load(d):
    return np.hstack([tifffile.imread(os.path.join(d, f"N46_E{e}.tif")) for e in ("014", "015")]).astype("f4")


def sample(A, e, n, v=RECICA):
    y, x = (47 - (v.lat + n / MY)) * 3600, (v.lon + e / v.mx - 14) * 3600
    ok = (x >= 0) & (x < 7198) & (y >= 0) & (y < 3598)
    x, y = np.clip(x, 0, 7198), np.clip(y, 0, 3598)
    i, j = y.astype(int), x.astype(int)
    a, b = y - i, x - j
    z = (A[i, j] * (1 - b) + A[i, j + 1] * b) * (1 - a) + (A[i + 1, j] * (1 - b) + A[i + 1, j + 1] * b) * a
    return np.where(ok, z, v.elev)


def proj_y(d, z, elev=ELEV):
    return HORIZON + FOCAL * (CAM_H - (z - elev) * VE) / d


def build_lines(A, step=1.0175, v=RECICA):
    xs = np.arange(-20, W + 21, 2.0)
    out, d = [], 7000.0
    while d < 42000:
        s, g = (xs - CX) * d / FOCAL, d - BACK
        z = sample(A, g * v.fwd[0] + s * v.right[0], g * v.fwd[1] + s * v.right[1], v)
        z = np.convolve(np.pad(z, 2, "edge"), np.ones(5) / 5, "valid")
        out.append({"d": round(d), "y": [round(float(q), 1) for q in proj_y(d, z, v.elev)], "z": [int(q) for q in z]})
        d *= step
    return out


def find_peaks(A, lines, v=RECICA, peaks=PEAKS, tol=60):
    res = []
    for name, la, lo, h in peaks:
        i, j, r = int((47 - la) * 3600), int((lo - 14) * 3600), 14
        win = A[i - r:i + r + 1, j - r:j + r + 1]
        k = np.unravel_index(win.argmax(), win.shape)
        top = float(win.max())
        n, e = (47 - (i - r + k[0]) / 3600 - v.lat) * MY, ((j - r + k[1]) / 3600 + 14 - v.lon) * v.mx
        d, s = BACK + e * v.fwd[0] + n * v.fwd[1], e * v.right[0] + n * v.right[1]
        if d < 7000:
            continue
        x, y = CX + s * FOCAL / d, proj_y(d, top, v.elev)
        c = round((x + 20) / 2)
        front = min((l["y"][c] for l in lines if l["d"] < d * .97), default=999) if 0 <= c < 840 else -1
        ridge = min((min(l["y"][max(0, c - 5):c + 6]) for l in lines), default=0) if 0 <= c < 840 else 0
        ok = abs(top - h) <= tol and front > y - 2
        print(f"{name}: DEM {top:.0f} m (uradno {h}), x={x:.0f} y={y:.0f}, ospredje y={front:.0f}, {'viden' if ok else 'IZPUŠČEN'}")
        if ok:
            res.append({"name": name, "h": h, "x": round(x), "y": round(ridge)})
    return res


JS = r"""
const mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
const ramp=(S,t)=>{for(let i=1;i<S.length;i++)if(t<=S[i][0]){const p=S[i-1],q=S[i];return mix(p[1],q[1],Math.max(0,(t-p[0])/(q[0]-p[0])))}return S.at(-1)[1]};
const css=(c,a=1)=>`rgba(${c.map(Math.round)},${a})`;
const x=cv.getContext('2d');x.scale(2,2);
const E=[[330,[34,211,238]],[600,[56,150,248]],[1050,[124,108,250]],[1600,[244,140,190]],[2050,[255,196,140]],[2400,[255,240,205]]];
const path=l=>{x.beginPath();l.y.forEach((y,i)=>i?x.lineTo(-20+i*2,y):x.moveTo(-20,y))};
const sx=820,sy=D.sy;
for(const l of D.lines.slice().reverse()){
  const far=Math.min(1,Math.max(.62,1.3-l.d/45000));
  path(l);x.lineTo(1700,900);x.lineTo(-40,900);x.closePath();x.fillStyle='#050c18';x.fill();
  const g=x.createLinearGradient(-20,0,1660,0),n=l.z.length-1;
  for(let i=0;i<=n;i+=8)g.addColorStop(i/n,css(ramp(E,l.z[i]),far));
  path(l);x.strokeStyle=g;x.lineWidth=l.d<9500?1.9:l.d<14000?1.55:1.2;x.stroke();
  // svetloba postaje na bližnjih črtah
  if(l.d<13000){const q=x.createRadialGradient(sx,sy,0,sx,sy,190);q.addColorStop(0,'rgba(255,214,110,1)');q.addColorStop(.35,'rgba(255,190,80,.6)');q.addColorStop(1,'rgba(255,190,80,0)');path(l);x.strokeStyle=q;x.lineWidth=2;x.stroke();}
}
let g=x.createRadialGradient(sx,sy,0,sx,sy,60);g.addColorStop(0,'rgba(255,205,90,.75)');g.addColorStop(.35,'rgba(251,180,50,.22)');g.addColorStop(1,'rgba(251,170,40,0)');
x.fillStyle=g;x.fillRect(sx-60,sy-60,120,120);x.fillStyle='#fff8e1';x.beginPath();x.arc(sx,sy,6.5,0,7);x.fill();
"""


def html(data):
    logo = open(os.path.join(ROOT, "logo.svg"), encoding="utf-8").read().replace("<svg ", '<svg width="58" height="58" ', 1)
    peaks = "".join(f'<div class="pk" style="left:{p["x"]}px;top:{p["y"] - 38}px"><b>{p["name"]}</b> {p["h"]} m<i></i></div>'
                    for p in data["peaks"])
    return f"""<!doctype html><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0}}body{{background:#000}}
.c{{position:relative;width:{W}px;height:{HGT}px;overflow:hidden;color:#fff;font-family:"Inter Display",Inter;
background:radial-gradient(760px 190px at 24% 205px,rgba(255,84,140,.36),transparent 100%),radial-gradient(900px 170px at 74% 215px,rgba(190,110,230,.30),transparent 100%),linear-gradient(180deg,#081428,#101c3d 34%,#050c18 60%)}}
.c>*{{position:absolute}}canvas{{left:0;top:0;width:{W}px;height:{HGT}px}}
.lk{{left:288px;top:36px;display:flex;align-items:center;gap:13px;font-weight:700;font-size:40px;letter-spacing:-.02em}}.lk b{{color:#22d3ee;font-weight:700}}
h1{{right:288px;top:29px;font-weight:800;font-size:70px;letter-spacing:-.035em;line-height:1;white-space:nowrap}}
.pk{{transform:translateX(-50%);font:500 15px Inter;color:#e3d3e6;white-space:nowrap}}.pk b{{font-weight:700;color:#fff}}
.pk i{{position:absolute;left:50%;top:21px;width:1.5px;height:12px;background:#ffffffa0}}
.st{{left:842px;top:{data["sy"] - 17:.0f}px;font:700 21px/34px Inter;color:#ffeab5;background:#050c18e6;border-radius:17px;padding:0 14px;white-space:nowrap}}
.st span{{font-weight:500;color:#d9c48f}}
</style><div class="c"><canvas id="cv" width="{W * 2}" height="{HGT * 2}"></canvas>
<div class="lk">{logo}<span>Meteo<b>rec</b></span></div><h1>Tu spodaj je drugače.</h1>{peaks}
<div class="st">Rečica ob Savinji <span>366 m</span></div></div>
<script>const D={json.dumps(data)};{JS}</script>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dem-dir", required=True)
    ap.add_argument("--out", default=os.path.join(ROOT, "meteorec-brand"))
    a = ap.parse_args()
    A = load(a.dem_dir)
    lines = build_lines(A)
    data = {"lines": lines, "sy": proj_y(BACK, ELEV), "peaks": find_peaks(A, lines)}
    os.makedirs(a.out, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        src = os.path.join(t, "c.html")
        open(src, "w", encoding="utf-8").write(html(data))
        js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
              "const p=await b.newPage({viewport:{width:1640,height:624},deviceScaleFactor:2});"
              "p.on('pageerror',e=>{console.error(e);process.exitCode=1});"
              f"await p.goto({json.dumps('file://' + src)});await p.evaluate(()=>document.fonts.ready);"
              f"await p.screenshot({{path:{json.dumps(os.path.abspath(os.path.join(a.out, 'fb-cover.png')))}}});await b.close()}})()")
        subprocess.run(["node", "-e", js], check=True)


if __name__ == "__main__":
    main()
