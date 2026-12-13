#!/usr/bin/env python3
"""tools/test_cam_timelapse.py — sestavljanje dnevnega časovnega zdrsa kamere (tools/build_cam_timelapse.py).

Preizkusi:
  - izbor dni (zaključeni dnevi, manjkajoči, --force), razčlenitev ključev slik, vrstni red, podvojene minute,
  - slika: mere (široka 960, sode), napis na pasu, temne slike se zavržejo,
  - pravi ffmpeg: H.264, yuv420p, faststart (moov pred mdat), število kadrov = število svetlih slik, MP4 se začne z ftyp
    (to preverja tudi worker pri nalaganju),
  - premalo (svetlih) slik: dan se preskoči, ne ustvari posnetka,
  - en slab dan ne ustavi ostalih; napaka se šteje,
  - odjemalec proti lokalnemu HTTP strežniku: žeton gre v glavo X-Cam-Admin-Token samo na admin poti, vedno tudi User-Agent,
    ključ je zakodiran, 4xx ni ponovitev, 5xx je, žeton se nikoli ne pojavi v sporočilu napake,
  - main(): brez žetona izhod 2, današnji dan ni dovoljen, žetona ni v izpisu.
Zaženi:  python3 tools/test_cam_timelapse.py
"""
import contextlib
import datetime as dt
import http.server
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_cam_timelapse as tl  # noqa: E402
from PIL import Image  # noqa: E402

fails = 0


def check(cond, msg):
    global fails
    if cond:
        print("✓ " + msg)
    else:
        fails += 1
        print("✗ " + msg)


def jpg(color=(120, 160, 200), size=(1600, 1200)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "JPEG", quality=85)
    return buf.getvalue()


def key_for(datum, hhmm):
    y, m, d = datum.split("-")
    return f"archive/{y}/{m}/{d}/{hhmm}.jpg"


# ── izbor dni ──
today = dt.date(2026, 12, 13)
check(tl.candidate_days(today) == ["2026-12-10", "2026-12-11", "2026-12-12"], "kandidati: trije zaključeni dnevi, najstarejši prvi, brez današnjega")
check(tl.candidate_days(dt.date(2027, 1, 2)) == ["2026-12-30", "2026-12-31", "2027-01-01"], "kandidati čez mejo leta")
check(tl.missing_days(["a", "b", "c"], ["b"]) == ["a", "c"], "manjkajoči dnevi: že narejeni se preskočijo")
check(tl.missing_days(["a", "b", "c"], ["b"], force=True) == ["a", "b", "c"], "--force: vsi")
check(tl.missing_days(["a"], []) == ["a"] and tl.missing_days(["a"], ["a"]) == [], "manjka / ni nič manjkajočega")
check(tl.today_ljubljana(dt.datetime(2026, 12, 12, 23, 30, tzinfo=dt.timezone.utc)) == dt.date(2026, 12, 13), "ljubljanski dan: 23:30 UTC je že naslednji dan")
check(tl.today_ljubljana(dt.datetime(2026, 7, 12, 21, 59, tzinfo=dt.timezone.utc)) == dt.date(2026, 7, 12), "ljubljanski dan poleti: 21:59 UTC je še isti dan")

# ── ključi slik ──
check(tl.frame_time("archive/2026/12/12/0905.jpg") == dt.datetime(2026, 12, 12, 9, 5), "frame_time razčleni ključ")
for bad in ["latest.jpg", "archive/2026/12/12/0905.png", "archive/2026/13/12/0905.jpg", "archive/2026/12/12/2561.jpg", "archive/2026/12/12/skrito.txt", "", None,
            "timelapse/2026-12-12.mp4", "archive/2026/12/12/0905.jpg/x"]:
    check(tl.frame_time(bad) is None, f"frame_time zavrne »{bad}«")
sel = tl.select_frames([{"key": k} for k in [key_for("2026-12-12", "1215"), key_for("2026-12-12", "0800"), key_for("2026-12-11", "2355"),
                                             key_for("2026-12-12", "0800"), "archive/2026/12/12/x.jpg", key_for("2026-12-13", "0000")]], "2026-12-12")
check([t.strftime("%H%M") for t, _ in sel] == ["0800", "1215"], "select_frames: samo ta dan, po času, brez podvojenih minut")
check(tl.select_frames([key_for("2026-12-12", "0800")], "2026-12-12")[0][1] == key_for("2026-12-12", "0800"), "select_frames sprejme tudi goli niz ključa")
check(len(tl.select_frames([{"key": key_for("2026-12-12", f"{h:02d}{m:02d}")} for h in range(24) for m in range(60)], "2026-12-12")) == 600,
      "select_frames omeji število kadrov na MAX_FRAMES")
check(tl.label_for(dt.datetime(2026, 12, 2, 9, 5)) == ("09:05", "2. 12. 2026"), "napis: ura 09:05, datum 2. 12. 2026")

# ── ffmpeg ukaz ──
cmd = tl.ffmpeg_cmd("/tmp/f", "/tmp/o.mp4")
check("libx264" in cmd and "yuv420p" in cmd and "+faststart" in cmd, "ffmpeg: libx264, yuv420p, faststart")
check(cmd[cmd.index("-framerate") + 1] == str(tl.FPS) and "-an" in cmd, "ffmpeg: hitrost kadrov in brez zvoka")

# ── slika ──
check(tl.target_size(Image.new("RGB", (1600, 1200))) == (960, 720), "mere 1600×1200 → 960×720")
check(tl.target_size(Image.new("RGB", (1600, 1201)))[1] % 2 == 0, "višina je vedno soda (yuv420p)")
check(tl.target_size(Image.new("RGB", (1600, 900))) == (960, 540), "16:9 → 960×540")
src = Image.new("RGB", (1600, 1200), (50, 150, 250))
out = tl.render_frame(src, (960, 720), dt.datetime(2026, 12, 12, 14, 35))
check(out.size == (960, 720) and out.mode == "RGB", "render_frame: ciljne mere")
px_top, px_band = out.getpixel((480, 50)), out.getpixel((300, 715))
check(abs(px_top[0] - 50) < 6 and abs(px_top[2] - 250) < 6, "zgornji del slike je nespremenjen")
check(px_band[2] < px_top[2], "spodnji pas je zatemnjen (berljiv napis)")
band_h = max(24, 720 // 12)
region = out.crop((0, 720 - band_h, 960, 720))
check(len({region.getpixel((x, y)) for x in range(0, 300, 3) for y in range(0, band_h, 3)}) > 3, "v pasu je narisan napis (več kot ena barva)")
check(tl.mean_brightness(Image.new("RGB", (50, 50), (5, 5, 5))) < tl.DARK_MIN <= tl.mean_brightness(Image.new("RGB", (50, 50), (40, 40, 40))), "meja temne slike")
check(tl.render_frame(Image.new("RGB", (800, 1200), (9, 9, 9)), (960, 720), dt.datetime(2026, 1, 1)).size == (960, 720), "slika drugačnega razmerja se obreže na ciljne mere")


# ── lažen odjemalec ──
class FakeClient:
    def __init__(self, days):
        self.days = days           # datum -> [(hhmm, bytes)]
        self.uploaded = {}
        self.fail_dates = set()
        self.fetches = 0

    def frames(self, datum):
        if datum in self.fail_dates:
            raise RuntimeError("worker odpove")
        return [{"key": key_for(datum, h), "size": len(b)} for h, b in self.days.get(datum, [])]

    def frame(self, key):
        self.fetches += 1
        datum = "{}-{}-{}".format(*key.split("/")[1:4])
        h = key.split("/")[-1][:4]
        return dict(self.days[datum])[h]

    def upload(self, datum, mp4):
        self.uploaded[datum] = mp4
        return {"ok": True, "size": len(mp4)}


def full_day(n_bright=40, n_dark=10):
    bright = [(f"{8 + i // 12:02d}{(i % 12) * 5:02d}", jpg((100 + i, 150, 200 - i))) for i in range(n_bright)]
    dark = [(f"{20 + i // 3:02d}{(i % 3) * 20:02d}", jpg((3, 3, 3))) for i in range(n_dark)]
    return bright + dark


HAVE_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
if HAVE_FFMPEG:
    with tempfile.TemporaryDirectory() as tmp:
        c = FakeClient({"2026-12-12": full_day(40, 10)})
        logs = []
        path = tl.build_day(c, "2026-12-12", tmp, log=logs.append)
        check(path and os.path.exists(path), "build_day: posnetek je nastal")
        data = open(path, "rb").read()
        check(data[4:8] == b"ftyp" and len(data) > 1024, "posnetek se začne z ftyp (to zahteva worker)")
        check(data.find(b"moov") != -1 and data.find(b"moov") < data.find(b"mdat"), "faststart: moov pred mdat")
        info = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
             "stream=codec_name,pix_fmt,width,height,nb_read_frames", "-of", "json", path], capture_output=True, text=True).stdout)["streams"][0]
        check(info["codec_name"] == "h264" and info["pix_fmt"] == "yuv420p", "H.264, yuv420p (predvaja tudi iPhone) [ffprobe: %r]" % (info,))
        check((int(info["width"]), int(info["height"])) == (960, 720), "mere 960×720")
        check(int(info["nb_read_frames"]) == 40, f"40 svetlih kadrov v posnetku, 10 temnih zavrženih ({info['nb_read_frames']})")
        check(len(data) < 3 * 1024 * 1024, f"majhen posnetek ({len(data) // 1024} kB)")
        check(any("temnih 10 zavrženih" in l for l in logs), "dnevnik pove, koliko temnih je zavrženih")
        check(c.fetches == 50, f"vsaka slika prenesena enkrat (50, prvi kader brez podvojenega prenosa: {c.fetches})")

        # premalo slik / vse temne
        check(tl.build_day(FakeClient({"2026-12-12": full_day(5, 0)}), "2026-12-12", tmp, log=lambda *_: None) is None, "premalo slik: preskočeno")
        check(tl.build_day(FakeClient({"2026-12-12": full_day(0, 30)}), "2026-12-12", tmp, log=lambda *_: None) is None, "samo temne slike: preskočeno")
        check(tl.build_day(FakeClient({"2026-12-12": full_day(11, 20)}), "2026-12-12", tmp, log=lambda *_: None) is None, "11 svetlih (< MIN_FRAMES): preskočeno")
        check(tl.build_day(FakeClient({"2026-12-12": full_day(12, 0)}), "2026-12-12", tmp, log=lambda *_: None) is not None, "natanko MIN_FRAMES svetlih: posnetek nastane")
        check(tl.build_day(FakeClient({}), "2026-12-12", tmp, log=lambda *_: None) is None, "dan brez slik: preskočeno")

    # run(): en slab dan ne ustavi ostalih
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as out_dir:
        c = FakeClient({"2026-12-10": full_day(20, 0), "2026-12-11": full_day(20, 0), "2026-12-12": full_day(3, 0)})
        c.fail_dates.add("2026-12-11")
        logs = []
        made, failed = tl.run(c, ["2026-12-10", "2026-12-11", "2026-12-12"], tmp, upload=True, out_dir=out_dir, log=logs.append)
        check((made, failed) == (1, 1), f"run: en dan uspe, en odpove, tretji je preskočen (made={made}, failed={failed})")
        check(set(c.uploaded) == {"2026-12-10"} and c.uploaded["2026-12-10"][4:8] == b"ftyp", "naložen samo uspeli dan, kot MP4")
        check(os.path.exists(os.path.join(out_dir, "2026-12-10.mp4")), "--out: lokalna kopija")
        check(any("NAPAKA" in l and "2026-12-11" in l for l in logs), "napaka je v dnevniku z datumom")
        c2 = FakeClient({"2026-12-10": full_day(20, 0)})
        made, failed = tl.run(c2, ["2026-12-10"], tmp, upload=False, log=lambda *_: None)
        check(made == 1 and not c2.uploaded, "--no-upload: ne naloži")
else:
    if os.environ.get("CI"):
        fails += 1
        print("✗ ffmpeg/ffprobe ni nameščen (v CI je obvezen: brez njega se sestavljanje posnetka ne preizkusi)")
    else:
        print("(ffmpeg/ffprobe ni nameščen: preskočen preizkus sestavljanja)")


# ── odjemalec proti lokalnemu HTTP strežniku ──
class Handler(http.server.BaseHTTPRequestHandler):
    log = []
    fail_next_5xx = 0

    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        Handler.log.append(("GET", self.path, dict(self.headers)))
        if self.path.startswith("/timelapse.json"):
            return self._send(200, json.dumps({"days": [{"date": "2026-12-11", "url": "x"}, {"date": "čudno"}, {"nodate": 1}]}).encode())
        if self.headers.get("X-Cam-Admin-Token") != "TAJNI-ZETON":
            return self._send(401, b'{"error":"unauthorized"}')
        if self.path.startswith("/admin/day"):
            if Handler.fail_next_5xx:
                Handler.fail_next_5xx -= 1
                return self._send(502, b"{}")
            return self._send(200, json.dumps({"frames": [{"key": "archive/2026/12/12/0905.jpg", "size": 3}]}).encode())
        if self.path.startswith("/admin/archive"):
            return self._send(200, b"JPEGBYTES", "image/jpeg")
        return self._send(404, b"{}")

    def do_PUT(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        Handler.log.append(("PUT", self.path, dict(self.headers), body))
        if self.headers.get("X-Cam-Admin-Token") != "TAJNI-ZETON":
            return self._send(401)
        self._send(200, json.dumps({"ok": True, "size": len(body)}).encode())


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
with mock.patch.object(tl.time, "sleep", lambda *_: None):
    cl = tl.Client(base, "TAJNI-ZETON", timeout=5)
    check(cl.timelapse_days() == ["2026-12-11"], "timelapse_days: samo veljavni datumi iz javnega seznama")
    pub_headers = {k.lower(): v for k, v in Handler.log[-1][2].items()}
    check("x-cam-admin-token" not in pub_headers, "javni /timelapse.json NE dobi admin žetona")
    check(pub_headers.get("user-agent", "").startswith("Mozilla/5.0 (compatible; meteorec-bot"), "User-Agent je poslan (Cloudflare zavrne privzetega Pythonovega)")
    check(cl.frames("2026-12-12") == [{"key": "archive/2026/12/12/0905.jpg", "size": 3}], "frames: seznam slik")
    h = {k.lower(): v for k, v in Handler.log[-1][2].items()}
    check(h.get("x-cam-admin-token") == "TAJNI-ZETON" and "user-agent" in h, "admin klic: žeton in User-Agent v glavi")
    check(Handler.log[-1][1] == "/admin/day?datum=2026-12-12", "frames: pot z datumom")
    check(cl.frame("archive/2026/12/12/0905.jpg") == b"JPEGBYTES", "frame: bajti slike")
    check(Handler.log[-1][1] == "/admin/archive?key=archive%2F2026%2F12%2F12%2F0905.jpg", "frame: ključ je zakodiran v poizvedbi (" + Handler.log[-1][1] + ")")
    r = cl.upload("2026-12-12", b"\x00\x00\x00\x18ftypisom" + b"x" * 20)
    put = Handler.log[-1]
    check(put[0] == "PUT" and put[1] == "/admin/timelapse?datum=2026-12-12" and put[3].startswith(b"\x00\x00\x00\x18ftyp") and r["ok"], "upload: PUT z MP4 telesom")
    check({k.lower(): v for k, v in put[2].items()}.get("content-type") == "video/mp4", "upload: Content-Type video/mp4")
    n_before = len(Handler.log)
    Handler.fail_next_5xx = 2
    check(len(cl.frames("2026-12-12")) == 1 and len(Handler.log) - n_before == 3, "5xx se ponovi (2 napaki + uspeh = 3 zahteve)")
    Handler.fail_next_5xx = 0
    bad = tl.Client(base, "NAPACEN", timeout=5)
    n_before = len(Handler.log)
    try:
        bad.frames("2026-12-12")
        raised = None
    except RuntimeError as e:
        raised = str(e)
    check(raised and "401" in raised and "NAPACEN" not in raised and "TAJNI" not in raised, "401: napaka brez žetona v sporočilu (" + str(raised) + ")")
    check(len(Handler.log) - n_before == 1, "4xx se NE ponavlja (ena zahteva)")
    try:
        tl.Client(base, "TAJNI-ZETON", timeout=5)._req("GET", "/admin/neznano")
        raised = None
    except RuntimeError as e:
        raised = str(e)
    check(raised and "404" in raised, "404: jasna napaka")
srv.shutdown()

# ── main() ──
def run_main(argv, env):
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.dict(os.environ, env, clear=False), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = tl.main(argv)
    return code, out.getvalue(), err.getvalue()


no_tok = {"CAM_ADMIN_TOKEN": ""}
code, o, e = run_main([], no_tok)
check(code == 2 and "CAM_ADMIN_TOKEN" in e, "brez žetona: izhod 2 z jasnim sporočilom")
code, o, e = run_main(["--datum", "12.12.2026"], {"CAM_ADMIN_TOKEN": "x"})
check(code == 2, "neveljaven --datum: izhod 2")
yesterday_ok = (tl.today_ljubljana() - dt.timedelta(days=1)).isoformat()
code, o, e = run_main(["--datum", tl.today_ljubljana().isoformat()], {"CAM_ADMIN_TOKEN": "x"})
check(code == 2 and "še teče" in e, "današnji dan ni dovoljen (še teče)")
code, o, e = run_main(["--datum", "2099-01-01"], {"CAM_ADMIN_TOKEN": "x"})
check(code == 2, "dan v prihodnosti ni dovoljen")


class MainFake(FakeClient):
    def __init__(self, existing, days):
        super().__init__(days)
        self.existing = existing

    def timelapse_days(self):
        if self.existing is None:
            raise RuntimeError("seznam ni dosegljiv")
        return self.existing


if HAVE_FFMPEG:
    cands = tl.candidate_days(tl.today_ljubljana())
    fake = MainFake([cands[1]], {cands[0]: full_day(15, 0), cands[2]: full_day(15, 0)})
    with mock.patch.object(tl, "Client", lambda base, token, **kw: fake):
        code, o, e = run_main([], {"CAM_ADMIN_TOKEN": "SKRIVNOST-123"})
    check(code == 0 and set(fake.uploaded) == {cands[0], cands[2]}, "main: naredi samo manjkajoče zaključene dneve")
    check("SKRIVNOST-123" not in o + e, "žeton se nikoli ne izpiše")
    fake2 = MainFake(None, {})
    with mock.patch.object(tl, "Client", lambda base, token, **kw: fake2):
        code, o, e = run_main([], {"CAM_ADMIN_TOKEN": "x"})
    check(code == 1 and not fake2.uploaded, "main: seznama ni mogoče prebrati = napaka (ne gradi na slepo)")
    fake3 = MainFake(cands, {})
    with mock.patch.object(tl, "Client", lambda base, token, **kw: fake3):
        code, o, e = run_main([], {"CAM_ADMIN_TOKEN": "x"})
    check(code == 0 and "nobenega" in o, "main: vse sveže = nič za delat, izhod 0")
    fake4 = MainFake(cands, {cands[1]: full_day(15, 0)})
    with mock.patch.object(tl, "Client", lambda base, token, **kw: fake4):
        code, o, e = run_main(["--force"], {"CAM_ADMIN_TOKEN": "x"})
    check(set(fake4.uploaded) == {cands[1]}, "main --force: znova sestavi tudi dan, ki že ima posnetek")
    fake5 = MainFake([], {cands[0]: full_day(15, 0)})
    fake5.fail_dates.add(cands[0])
    with mock.patch.object(tl, "Client", lambda base, token, **kw: fake5):
        code, o, e = run_main([], {"CAM_ADMIN_TOKEN": "x"})
    check(code == 1, "main: napaka pri dnevu = izhod 1 (workflow postane rdeč)")

if fails:
    print(f"\n{fails} napak")
    sys.exit(1)
print("\nvse v redu")
