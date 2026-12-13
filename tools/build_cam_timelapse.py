#!/usr/bin/env python3
"""tools/build_cam_timelapse.py — dnevni časovni zdrs iz arhiva vremenske kamere.

Worker `cam-upload` hrani vsako sliko v `archive/LETO/MESEC/DAN/HHMM.jpg` (ljubljanski čas, 30 dni).
Ta skript za zaključene dneve (včeraj, predvčerajšnjim, pred tremi dnevi), ki še nimajo posnetka:

  1. prebere seznam slik dneva prek `GET /admin/day`,
  2. prenese slike (`GET /admin/archive`) in zavrže temne (skoraj črne; starejši posnetki iz časa, ko telefon
     še ni zaznaval temnih kadrov, ali noč pri 20-minutnem koraku),
  3. vsaki sliki doda uro in datum (Pillow), jo zmanjša na isto velikost,
  4. sestavi MP4 (ffmpeg, H.264, yuv420p, faststart — tako ga predvaja tudi iPhone in začne se brez prenosa vsega),
  5. naloži ga prek `PUT /admin/timelapse` (`timelapse/YYYY-MM-DD.mp4`).

Stran (`cam/cam.js`) bere javni `/timelapse.json` in posnetek predvaja šele po kliku.

Potrebuje secret CAM_ADMIN_TOKEN (ločen od CAM_TOKEN telefona; GitHub Actions secret + `wrangler secret put`).
Žetona ne izpisuje nikoli. Dan z manj kot MIN_FRAMES svetlimi slikami se preskoči (telefon je bil izklopljen
ali je leča zakrita): nič ni boljše od posnetka z dvema kadroma.

Uporaba:
  CAM_ADMIN_TOKEN=… python3 tools/build_cam_timelapse.py                 # manjkajoči zaključeni dnevi
  CAM_ADMIN_TOKEN=… python3 tools/build_cam_timelapse.py --datum 2026-12-12 --force
  python3 tools/build_cam_timelapse.py --datum 2026-12-12 --no-upload --out /tmp/zdrs   # samo lokalno
"""
import argparse
import concurrent.futures
import datetime as dt
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

CAM_BASE = os.environ.get("CAM_BASE", "https://cam-upload.filip-eremita.workers.dev").rstrip("/")
WORKER_UA = "Mozilla/5.0 (compatible; meteorec-bot/1.0; +https://meteorec.si/o-postaji.html)"
TZ = ZoneInfo("Europe/Ljubljana")

LOOKBACK_DAYS = 3      # koliko zaključenih dni nazaj se poskusi (zamujen tek se tako popravi sam)
MIN_FRAMES = 12        # pod tem dan ne dobi posnetka
MAX_FRAMES = 600       # varovalka (5-min korak je ~230 slik na dan)
DARK_MIN = 12          # povprečna svetlost (0-255) pod to je »črna« slika; isti prag kot v cam.sh
WIDTH = 960            # širina posnetka; višina sledi prvi sliki (soda)
FPS = 12
CRF = 28
MAX_BYTES = 24 * 1024 * 1024   # worker sprejme do 25 MB
FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
)
FRAME_KEY_RE = re.compile(r"^archive/(\d{4})/(\d{2})/(\d{2})/(\d{2})(\d{2})\.jpg$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ───────────────────────────── čisti pomočniki (testirani) ─────────────────────────────

def today_ljubljana(now=None):
    return (now or dt.datetime.now(TZ)).astimezone(TZ).date()


def candidate_days(today, n=LOOKBACK_DAYS):
    """Zaključeni dnevi, najstarejši prvi: danes − n … danes − 1. Današnji dan še teče, zato ni na seznamu."""
    return [(today - dt.timedelta(days=k)).isoformat() for k in range(n, 0, -1)]


def missing_days(candidates, existing, force=False):
    return list(candidates) if force else [d for d in candidates if d not in set(existing)]


def frame_time(key):
    """'archive/2026/12/12/0905.jpg' -> (datetime 2026-12-12 09:05, brez pasu: ljubljanski čas) ali None."""
    m = FRAME_KEY_RE.match(key or "")
    if not m:
        return None
    y, mo, d, h, mi = (int(x) for x in m.groups())
    try:
        return dt.datetime(y, mo, d, h, mi)
    except ValueError:
        return None


def select_frames(listing, datum):
    """Ključi slik tistega dne po času, brez podvojenih minut in brez ključev, ki niso z datuma.

    Worker že filtrira po predponi, a skript ne zaupa seznamu slepo: slika drugega dne bi se
    prikazala pod napačno uro."""
    want = dt.date.fromisoformat(datum)
    seen, out = set(), []
    for item in listing:
        key = item["key"] if isinstance(item, dict) else item
        t = frame_time(key)
        if t is None or t.date() != want or t in seen:
            continue
        seen.add(t)
        out.append((t, key))
    out.sort()
    return out[:MAX_FRAMES]


def label_for(t):
    """Napis na sliki: ura in datum (»12. 12. 2026«)."""
    return t.strftime("%H:%M"), f"{t.day}. {t.month}. {t.year}"


def ffmpeg_cmd(frames_dir, out_path, fps=FPS, crf=CRF):
    return [
        "ffmpeg", "-y", "-loglevel", "error",
        "-framerate", str(fps), "-i", os.path.join(frames_dir, "%05d.jpg"),
        # JPEG-i imajo poln razpon (yuvj420p); nekatere različice ffmpeg ga ohranijo in iPhone je do tega občutljiv:
        # izrecno pretvori v običajni razpon (tv) in yuv420p.
        "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-color_range", "tv", "-movflags", "+faststart", "-an", out_path,
    ]


# ───────────────────────────── slika (Pillow) ─────────────────────────────

def _pil():
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageStat  # noqa: PLC0415  (lenobni uvoz: testi čistih funkcij ga ne rabijo)
    return Image, ImageDraw, ImageFont, ImageOps, ImageStat


def mean_brightness(img):
    _, _, _, _, ImageStat = _pil()
    return ImageStat.Stat(img.convert("L")).mean[0]


def load_font(size):
    _, _, ImageFont, _, _ = _pil()
    for p in FONT_PATHS:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default(size)   # Pillow >= 10.1: vgrajena pisava z velikostjo


def target_size(first_img):
    """Širina WIDTH, višina po razmerju prve slike, zaokrožena na sodo (yuv420p zahteva sode mere)."""
    w, h = first_img.size
    th = int(round(WIDTH * h / w))
    th += th % 2
    return WIDTH, max(2, th)


def render_frame(img, size, t):
    """Slika, prilagojena na `size`, s pasom spodaj: ura levo, »meteorec.si« desno."""
    Image, ImageDraw, _, ImageOps, _ = _pil()
    img = ImageOps.exif_transpose(img).convert("RGB")
    img = ImageOps.fit(img, size, method=Image.LANCZOS, centering=(0.5, 0.5))
    w, h = size
    band = max(24, h // 12)
    font = load_font(max(12, band * 5 // 9))
    over = Image.new("RGBA", (w, band), (0, 0, 0, 120))
    base = img.convert("RGBA")
    base.alpha_composite(over, (0, h - band))
    d = ImageDraw.Draw(base)
    clock, date = label_for(t)
    pad = max(8, band // 4)
    ty = h - band + (band - font.size) // 2 - 1
    d.text((pad, ty), f"{clock}   {date}", font=font, fill=(255, 255, 255, 255))
    brand = "meteorec.si"
    d.text((w - d.textlength(brand, font=font) - pad, ty), brand, font=font, fill=(255, 255, 255, 200))
    return base.convert("RGB")


# ───────────────────────────── omrežje ─────────────────────────────

class Client:
    """Tanek odjemalec workerja. Žeton gre samo v glavo in se nikoli ne izpiše."""

    def __init__(self, base, token, timeout=60):
        self.base, self.token, self.timeout = base.rstrip("/"), token, timeout

    def _req(self, method, path, data=None, headers=None, admin=True):
        h = {"User-Agent": WORKER_UA}
        if admin:
            h["X-Cam-Admin-Token"] = self.token
        h.update(headers or {})
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=h)
        last = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code in (400, 401, 403, 404, 413, 415, 503):
                    raise RuntimeError(f"{method} {path.split('?')[0]}: HTTP {e.code}") from None
                last = f"HTTP {e.code}"
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                last = type(e).__name__
            time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"{method} {path.split('?')[0]}: {last}")

    def timelapse_days(self):
        j = json.loads(self._req("GET", "/timelapse.json", admin=False))
        return [d["date"] for d in j.get("days", []) if DATE_RE.match(str(d.get("date", "")))]

    def frames(self, datum):
        j = json.loads(self._req("GET", "/admin/day?datum=" + datum))
        return j.get("frames", [])

    def frame(self, key):
        return self._req("GET", "/admin/archive?key=" + urllib.parse.quote(key, safe=""))

    def upload(self, datum, mp4):
        return json.loads(self._req("PUT", "/admin/timelapse?datum=" + datum, data=mp4, headers={"Content-Type": "video/mp4"}))


# ───────────────────────────── gradnja ─────────────────────────────

def build_day(client, datum, workdir, log=print, fetch_workers=6):
    """Sestavi MP4 za en dan. Vrne pot do datoteke ali None (premalo svetlih slik)."""
    Image, _, _, _, _ = _pil()
    picked = select_frames(client.frames(datum), datum)
    log(f"  {datum}: {len(picked)} slik v arhivu")
    if len(picked) < MIN_FRAMES:
        log(f"  {datum}: premalo slik (< {MIN_FRAMES}), preskočeno")
        return None

    def load(key):
        img = Image.open(io.BytesIO(client.frame(key)))
        img.load()
        return img

    # Mere posnetka določi prva slika (cam.sh vse zmanjša na isto širino). Slike gredo skozi bazen niti
    # in se takoj zmanjšajo v majhen JPEG: 230 dekodiranih 1600 px slik bi zasedlo ~1,3 GB.
    first = load(picked[0][1])
    size = target_size(first)
    cache = {picked[0][1]: first}

    def process(item):
        t, key = item
        img = cache.pop(key, None) or load(key)
        if mean_brightness(img) < DARK_MIN:
            return t, None
        buf = io.BytesIO()
        render_frame(img, size, t).save(buf, "JPEG", quality=88)
        return t, buf.getvalue()

    with concurrent.futures.ThreadPoolExecutor(max_workers=fetch_workers) as ex:
        results = [r for r in ex.map(process, picked)]
    bright = [(t, jpg) for t, jpg in results if jpg is not None]
    log(f"  {datum}: {len(bright)} svetlih od {len(picked)} (temnih {len(picked) - len(bright)} zavrženih)")
    if len(bright) < MIN_FRAMES:
        log(f"  {datum}: premalo svetlih slik (< {MIN_FRAMES}), preskočeno")
        return None

    frames_dir = os.path.join(workdir, f"frames-{datum}")
    os.makedirs(frames_dir, exist_ok=True)
    for i, (_, jpg) in enumerate(bright, 1):
        with open(os.path.join(frames_dir, f"{i:05d}.jpg"), "wb") as f:
            f.write(jpg)
    out = os.path.join(workdir, f"{datum}.mp4")
    res = subprocess.run(ffmpeg_cmd(frames_dir, out), capture_output=True, text=True)
    shutil.rmtree(frames_dir, ignore_errors=True)
    if res.returncode != 0 or not os.path.exists(out):
        raise RuntimeError(f"ffmpeg ni uspel: {res.stderr.strip()[-300:]}")
    size_b = os.path.getsize(out)
    log(f"  {datum}: posnetek {size_b / 1024:.0f} kB, {len(bright)} kadrov, {len(bright) / FPS:.1f} s")
    if size_b > MAX_BYTES:
        raise RuntimeError(f"posnetek je prevelik ({size_b} B > {MAX_BYTES})")
    return out


def run(client, days, workdir, upload=True, out_dir=None, log=print):
    """Vrne (št. naloženih/izdelanih, št. napak)."""
    made = failed = 0
    for datum in days:
        try:
            path = build_day(client, datum, workdir, log=log)
            if not path:
                continue
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
                shutil.copyfile(path, os.path.join(out_dir, f"{datum}.mp4"))
            if upload:
                with open(path, "rb") as f:
                    r = client.upload(datum, f.read())
                log(f"  {datum}: naloženo ({r.get('size')} B)")
            made += 1
        except Exception as e:  # noqa: BLE001  — en slab dan ne sme ustaviti ostalih
            failed += 1
            log(f"  {datum}: NAPAKA {e}")
    return made, failed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--datum", help="samo ta dan (YYYY-MM-DD, ljubljanski dan); sicer manjkajoči zaključeni dnevi")
    ap.add_argument("--force", action="store_true", help="znova sestavi tudi dan, ki že ima posnetek")
    ap.add_argument("--no-upload", action="store_true", help="samo sestavi (z --out shrani lokalno)")
    ap.add_argument("--out", help="mapa za lokalno kopijo posnetkov")
    args = ap.parse_args(argv)

    token = os.environ.get("CAM_ADMIN_TOKEN", "").strip()
    if not token:
        print("Manjka CAM_ADMIN_TOKEN (GitHub secret; na workerju `wrangler secret put CAM_ADMIN_TOKEN`).", file=sys.stderr)
        return 2
    if args.datum and not DATE_RE.match(args.datum):
        print("--datum mora biti YYYY-MM-DD", file=sys.stderr)
        return 2
    if not shutil.which("ffmpeg"):
        print("ffmpeg ni nameščen", file=sys.stderr)
        return 2

    client = Client(CAM_BASE, token)
    today = today_ljubljana()
    if args.datum:
        if dt.date.fromisoformat(args.datum) >= today:
            print("Današnji dan še teče: posnetek se naredi šele za zaključene dneve.", file=sys.stderr)
            return 2
        days = [args.datum]
    else:
        try:
            existing = client.timelapse_days()
        except Exception as e:  # noqa: BLE001
            print(f"Seznama posnetkov ni mogoče prebrati ({e}): ne vem, kateri dnevi manjkajo.", file=sys.stderr)
            return 1
        days = missing_days(candidate_days(today), existing, force=args.force)
    print(f"Dnevi za obdelavo: {', '.join(days) or '(nobenega, vse je sveže)'}")
    with tempfile.TemporaryDirectory() as tmp:
        made, failed = run(client, days, tmp, upload=not args.no_upload, out_dir=args.out)
    print(f"Narejeno: {made}, napak: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
