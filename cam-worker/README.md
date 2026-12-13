# Vremenska kamera za meteorec.si

Star Android telefon (Termux) vsakih 5 minut posname sliko neba in pokrajine ter jo pošlje v Cloudflare R2
prek workerja `cam-upload`. Stran meteorec.si (GitHub Pages) prikazuje zadnjo sliko. Ločenega Pi-ja ali PC-ja ni.

```
telefon (cam.sh) ──POST /upload──▶ worker cam-upload ──▶ R2 meteorec-cam
                                        │                 ├─ latest.jpg
meteorec.si (cam/cam.js) ◀──GET latest.json, latest.jpg   ├─ archive/YYYY/MM/DD/HHMM.jpg (30 dni)
                                                          └─ timelapse/YYYY-MM-DD.mp4 (dnevni posnetek, 30 dni)
GitHub Actions (cam-timelapse.yml) ──GET /admin/day, /admin/archive, PUT /admin/timelapse──▶ worker
```

| Mapa / datoteka | Kaj je |
| --- | --- |
| `cam-worker/worker.js`, `wrangler.toml` | worker (JS, brez odvisnosti) |
| `cam-worker/termux/cam.sh`, `start-cam.sh` | skripta za telefon in zagon ob bootu |
| `cam/cam.js`, `cam/cam.css` | komponenta za stran (vstavljena na naslovnico, glej razdelek 3) |
| `tools/build_cam_timelapse.py`, `.github/workflows/cam-timelapse.yml` | dnevni časovni zdrs (razdelek 6) |
| `tools/test_cam_worker.mjs`, `test_cam_timelapse.py`, `test_cam_sh.py`, `test_cam_night.py` | testi (v `parity.yml`) |
| `tools/test_cam_ui.mjs` | test komponente v brskalniku (ročno, Playwright) |

## 1. Cloudflare (enkrat, iz te mape)

```bash
cd cam-worker
npx wrangler login                      # ali: export CLOUDFLARE_API_TOKEN=… CLOUDFLARE_ACCOUNT_ID=…

# R2 bucket in samodejno brisanje arhiva po 30 dneh (samo pod archive/, latest.jpg ostane)
npx wrangler r2 bucket create meteorec-cam
npx wrangler r2 bucket lifecycle add meteorec-cam archive-30d archive/ --expire-days 30
npx wrangler r2 bucket lifecycle list meteorec-cam      # preveri pravilo

# worker (izpiše naslov https://cam-upload.<račun>.workers.dev)
npx wrangler deploy

# žeton: dolg, naključen; shrani ga v upravljalnik gesel, NE v repozitorij
openssl rand -hex 32
npx wrangler secret put CAM_TOKEN       # prilepi žeton
```

Dokler `CAM_TOKEN` ni nastavljen, `POST /upload` vrne 503 (zaprto, ne odprto).
Če je naslov workerja drugačen od `https://cam-upload.filip-eremita.workers.dev`, ga popravi v `termux/cam.sh`
(`CAM_URL`) in v `cam/cam.js` (`DEFAULT_BASE`), ali ga podaj v `~/.cam.conf` oziroma `data-base`.

Preizkus z računalnika (`$T` je žeton, `slika.jpg` katera koli JPEG slika do 2 MB):

```bash
U=https://cam-upload.<račun>.workers.dev
curl -i -X POST -H "X-Cam-Token: $T" -H "Content-Type: image/jpeg" --data-binary @slika.jpg $U/upload   # 200
curl -i -X POST -H "X-Cam-Token: napacen" -H "Content-Type: image/jpeg" --data-binary @slika.jpg $U/upload  # 401
curl -s -H "Origin: https://meteorec.si" $U/latest.json       # {"updated":"…","size":…,"age_s":…}
curl -sI $U/latest.jpg                                        # 200, Cache-Control: public, max-age=60, ETag
```

Končne točke: `POST /upload` (glava `X-Cam-Token`, telo `image/jpeg` do 2 MB), `GET /latest.jpg`, `GET /latest.json`.
CORS je dovoljen samo za izvore v `ALLOWED_ORIGINS` (`wrangler.toml`, privzeto `https://meteorec.si`); slika v `<img>` CORS ne potrebuje.

**Menjava žetona:** `npx wrangler secret put CAM_TOKEN` z novim, nato novega zapiši v `~/.cam_token` na telefonu.
Do tedaj telefon dobiva 401 (vidno v `~/cam.log`).

## 2. Telefon (Termux)

1. Namesti **Termux**, **Termux:API** in **Termux:Boot** iz **F-Droid** (vse tri iz istega vira, sicer se podpisi ne ujemajo; različica iz Google Play je zastarela).
2. Android → Nastavitve → Aplikacije → **Termux:API** → Dovoljenja → **Kamera: dovoli**.
   Isti zaslon za **Termux**, **Termux:API** in **Termux:Boot**: Baterija → **Neomejeno** (izklop optimizacije baterije).
   **Termux:Boot** po namestitvi enkrat ročno odpri, sicer ob zagonu telefona ne dobi dovoljenja.
3. V Termuxu:

   ```bash
   pkg update && pkg install termux-api curl imagemagick
   ```

   `imagemagick` je nujen: surov posnetek starega telefona (8 do 13 Mpx) je pogosto več kot 2 MB, worker pa take zavrne (413).
   Skripta sliko pred pošiljanjem zmanjša (daljša stranica 1600 px, kakovost 80), jo zasuka po EXIF in **izbriše EXIF (telefon vanj lahko zapiše GPS lokacijo)**.
   Paketa `tzdata` v Termuxu ni; nočni premor zato uro izračuna sam (pravila EU za Europe/Ljubljana, preizkušeno proti `zoneinfo` na 2860 točkah).

4. Skripti (po združitvi v `main`, sicer prenesi z veje ali prepiši ročno):

   ```bash
   B=https://raw.githubusercontent.com/ibanezar/weather-station/main/cam-worker/termux
   curl -fsSLo ~/cam.sh "$B/cam.sh" && chmod +x ~/cam.sh
   mkdir -p ~/.termux/boot
   curl -fsSLo ~/.termux/boot/start-cam.sh "$B/start-cam.sh" && chmod +x ~/.termux/boot/start-cam.sh
   printf '%s\n' 'TUKAJ-ŽETON' > ~/.cam_token && chmod 600 ~/.cam_token
   ```

5. Preizkus po korakih:

   ```bash
   termux-camera-photo -c 0 ~/test.jpg && ls -l ~/test.jpg   # ali nastane slika? (-c 1 = sprednja kamera)
   ~/cam.sh --once; tail -n 5 ~/cam.log                       # pričakuj »OK … kB«
   ```

   Preveri še z **ugasnjenim zaslonom** (počakaj, da se telefon zaklene, nato poglej `~/cam.log`): nekateri telefoni (Android 10 in novejši)
   kamere iz ozadja ne dajo. Če slike takrat odpovejo, poskusi v Možnostih za razvijalce »Stay awake« (zaslon ostane prižgan ob polnjenju) in zmanjšaj svetlost.

6. Zagon: `~/.termux/boot/start-cam.sh` požene `termux-wake-lock` in po 30 s `cam.sh`. Poženeš ga lahko tudi ročno: `nohup ~/cam.sh >/dev/null 2>&1 &`.
   Ustavitev: `kill $(cat ~/.cam.pid)`.

Nastavitve (neobvezno, `~/.cam.conf`, navadna lupinska datoteka):

```bash
INTERVAL=300          # dan: sekunde med posnetki
NIGHT_FROM=22 NIGHT_TO=5   # nočno obdobje (ura po Europe/Ljubljana)
NIGHT_INTERVAL=1200   # ponoči redkeje (20 min); 0 = ponoči sploh ne snema
WARMUP=0              # 1 = prvi posnetek zavrže (če so slike temne, ker se kamera še ne prilagodi svetlobi)
AUTO_BRIGHT=0          # ciljna povprečna svetlost 1–254 (npr. 110): vsaka slika se posvetli/potemni proti njej (gamma 0,8–2,5); nadomesti GAMMA
SOURCE_URL=           # npr. http://127.0.0.1:8080/shot.jpg: sliko prebere iz aplikacije, ki ima kamero ves čas odprto (IP Webcam); namesto termux-camera-photo
GAMMA=1               # posvetlitev slike po preverjanju temnih slik: 1 = brez, 1.3–1.6 za pretemne posnetke (dovoljeno 0.5–3)
AUTO_LEVEL=0          # 1 = raztegni kontrast (ImageMagick -auto-level)
FOCUS_SHOTS=1         # koliko slik posname za vsak posnetek; pošlje najostrejšo (npr. 3; potrebuje ImageMagick; 1 = brez izbire)
FOCUS_WAIT=2          # sekund med ogrevalnim in pravim posnetkom ter med zaporednimi slikami
ROTATE=0              # zasuk slike v stopinjah v smeri urnega kazalca: -90 = 90° v levo, 90 = v desno, 180 = na glavo (potrebuje ImageMagick)
DARK_MIN=12           # povprečna svetlost (0-255) pod to mejo = temna slika; 0 = preverjanje izklopljeno
DARK_RETRIES=2        # tolikokrat poskusi znova, preden temno sliko opustiš
DARK_WAIT=15          # sekund med ponovnimi poskusi
CAM_ID=0              # 0 = zadnja kamera
```

**Temne slike (črn kvadrat na strani):** `cam.sh` po posnetku izmeri povprečno svetlost (ImageMagick, `pkg install imagemagick`). Če je pod `DARK_MIN`, posnetek zavrže in
ga do `DARK_RETRIES`-krat ponovi (ponovni poskus vedno zavrže prvi kader, ker kamera iz ozadja ob prvem kadru nima osvetlitve). Če je slika še vedno temna, je **ne pošlje**: stran
ostane na zadnji svetli sliki (po 30 min pokaže »ni na voljo«), v dnevniku piše `TEMNA slika (svetlost …)`, workerju pa gre klic z glavo `X-Cam-Dark` (brez slike), da ve, da je telefon živ.
Brez ImageMagicka se svetlost ne more izmeriti, slika gre ven kot prej (v dnevniku je opozorilo). Ob zori in mraku je meja `12/255` nastavljena nizko, da prava (a temnejša) slika še gre ven.
**Po posodobitvi `cam.sh` na telefonu** ponovno zaženi zanko (`kill $(cat ~/.cam.pid); sleep 3; nohup ~/cam.sh >/dev/null 2>&1 &`), **worker pa objavi znova** (`npx wrangler deploy`),
sicer ta ne pozna glave `X-Cam-Dark` in jo zavrne (415 »unsupported_media_type«), skripta pa to zapiše v dnevnik kot `NAPAKA (temen signal)`.

**Varuh svežine:** `tools/check_freshness.py` (`freshness-watch.yml`, 06:40 in 18:40 UTC) bere `latest.json` in odpre GitHub issue, če (1) telefon več kot 3 h ne javi ničesar
(ne slike ne temnega signala: baterija, wifi, Termux uspavan) ali (2) več kot 30 h ni bilo nobene svetle slike (leča zakrita, kamera brez osvetlitve).

**Nočni premor in stran:** stran pokaže »Kamera trenutno ni na voljo«, ko je slika starejša od 30 min. Privzeti nočni korak 20 min je zato pod tem pragom
in stran ponoči ne utripa. Z `NIGHT_INTERVAL=0` bo stran vsako noč pokazala »ni na voljo«.

Dnevnik: `~/cam.log` (en vnos na posnetek, se sam skrči, ko preseže 256 kB). Napake ne zrušijo zanke: brez wifija curl 3× ponovi
(10 s razmika), nato skripta počaka do naslednjega koraka.

**Baterija:** telefon, ki je stalno na polnilcu, je lahko nevaren (napihnjena baterija). Če je mogoče, omeji polnjenje (80 %) ali telefon napajaj brez baterije,
stran od vročine (v škatli na soncu poleti).

## 3. Stran meteorec.si

Komponenta je v `cam/` in je **vstavljena na naslovnico** (`index.html`, v hero kartici tik nad »Pokaži vse meritve«; v preprostem pogledu je skrita in ne naredi nobene zahteve; **ponoči je skrita tudi sicer**: zjutraj, ko je sonce pod −3°, in zvečer, ko je pod −12° (ob mraku še vidna, 12. 12. do ~17:30), `cam.js` kartico skrije in ne kliče workerja, ob zori se spet pokaže). Za vstavitev drugam:

```html
<!-- v <head> ali ob kartici -->
<link rel="stylesheet" href="/cam/cam.css">

<div class="card chart-card wxcam" data-wxcam style="margin-bottom:1rem">
  <div class="chart-hdr">
    <span class="clabel" style="margin:0"><svg class="ic" aria-hidden="true"><use href="#i-camera"/></svg> Kamera</span>
    <span class="chart-range" data-wxcam-time></span>
  </div>
  <div data-wxcam-frame></div>
</div>

<script src="/cam/cam.js" defer></script>
```

- Okvir ima stalno razmerje stranic (privzeto 4/3, `style="--wxcam-ar:16/9"` ga spremeni): ni premika postavitve (CLS 0 v preizkusu).
- Nič se ne prenese, dokler kartica ni blizu zaslona in zavihek viden; v preprostem pogledu (kartica skrita) ni nobene zahteve.
- `latest.json` najpogosteje vsakih 5 min; ob napaki 30 s, 60 s … do 5 min. Naslov slike nosi `?t=<čas posnetka>`, zato brskalnik prenese samo novo sliko.
- Starost se šteje po uri strežnika (`age_s`), ne po uri obiskovalčevega telefona. Starejša od 30 min ali nedosegljiv vir: »Kamera trenutno ni na voljo«.
- `?v=<hash>` na `cam.js` in `cam.css` vzdržuje `tools/update_asset_versions.py` (`asset-versions.yml`); odstavek o kameri je v `zasebnost.html`.

## 4. Stroški in omejitve

- Vsako nalaganje = 2 zapisa v R2 (`latest.jpg` + arhiv). Ob 5 min podnevi in 20 min ponoči je to okoli 450 zapisov na dan (≈ 14.000 na mesec; brezplačnih je 1 milijon).
  Branje (R2 razred B, 10 milijonov na mesec brezplačno) in prenos iz R2 sta brezplačna ali zanemarljiva.
- Prostor: slika 1600 px je okoli 0,2 do 0,4 MB; 30 dni arhiva je nekaj GB (ocena; brezplačnih je 10 GB). Izmeri po prvem tednu: `npx wrangler r2 bucket info meteorec-cam`.
- Ob prehodu na zimski čas se ena lokalna ura (02:xx) ponovi, zato druga slika prepiše prvo z istim imenom v arhivu. Za arhiv ni pomembno.

## 5. Zasebnost

- Slika je **javna** (`/latest.jpg` brez prijave), arhiv se hrani 30 dni; dnevni časovni zdrs (`/timelapse/*.mp4`) je prav tako javen in iz istih slik. Kamero usmeri tako, da ni prepoznavnih oseb, registrskih tablic ali tujih zasebnih prostorov.
- EXIF (lokacija) se izbriše na telefonu, ne v workerju: če kdaj nalagaš sliko drugače kot s `cam.sh`, jo najprej počisti (`convert in.jpg -strip out.jpg`).
- Kamera naj ne gleda v notranjost hiše (zasebno, kot notranje meritve postaje) ali na sosedovo dvorišče.

## 6. Časovni zdrs (dnevni posnetek)

Vsak dan ~02:20 UTC (`cam-timelapse.yml`; GitHubov cron zamuja ure, zato poskusi zadnje tri zaključene dneve) skript
`tools/build_cam_timelapse.py` iz arhiva sestavi MP4 zaključenega dne in ga naloži nazaj (`timelapse/YYYY-MM-DD.mp4`):
slike prebere prek `GET /admin/day` in `/admin/archive`, temne (svetlost < 12/255) zavrže, doda uro in datum, ffmpeg
(H.264, `yuv420p`, `faststart`: predvaja tudi iPhone) pa sestavi posnetek (~12 kadrov/s; pričakuj nekaj MB). Dan z manj kot
12 svetlimi slikami se preskoči. Stran (`cam/cam.js`) prebere javni `/timelapse.json` in pokaže gumb »Časovni zdrs«;
`<video>` se ustvari šele po kliku.

**Nastavitev (enkrat), ločen žeton od telefonskega** (kdor ukrade telefon, ne more brati arhiva ali pisati posnetkov):

```bash
# 1. nov žeton (Windows brez openssl: node ukaz); shrani ga v upravljalnik gesel, ne v klepet in ne v repozitorij
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"

# 2. na worker (iz mape cam-worker), nato ponovno objavi worker
npx wrangler secret put CAM_ADMIN_TOKEN
npx wrangler deploy

# 3. brisanje posnetkov po 30 dneh (arhiv slik že ima svoje pravilo)
npx wrangler r2 bucket lifecycle add meteorec-cam timelapse-30d timelapse/ --expire-days 30
npx wrangler r2 bucket lifecycle list meteorec-cam
```

4. GitHub → Settings → Secrets and variables → Actions → **New repository secret**: ime `CAM_ADMIN_TOKEN`, isti niz kot na workerju.
5. Actions → »Časovni zdrs kamere« → Run workflow (prazen `datum` = manjkajoči dnevi; `datum` = določen dan, `force` = znova).

Brez secreta na GitHubu tek pade (rdeč), brez secreta na workerju so admin poti zaprte (503). Poti `/admin/*` odpre samo
`CAM_ADMIN_TOKEN` (žeton telefona ne); `/admin/archive` sprejme samo ključe `archive/LLLL/MM/DD/HHMM.jpg`.
Posnetek `GET /timelapse/YYYY-MM-DD.mp4` je javen, s podporo Range (206/416).

Lokalni preizkus brez nalaganja (ffmpeg in Pillow na računalniku):

```bash
CAM_ADMIN_TOKEN=… python3 tools/build_cam_timelapse.py --datum 2026-12-12 --no-upload --out ./zdrs
```

Varuh svežine (`freshness-watch.yml`) doda vrstico »Kamera: časovni zdrs«, ko je v `/timelapse.json` vsaj en dan: opozori,
če od konca najnovejšega dneva mine > 72 h. **Ni preizkušeno v živo:** pravi R2 (`list`, `range`), pravi tek v GitHub Actions
in ffmpeg na njihovem strežniku (preizkušeno je z lažnim R2, lokalnim ffmpeg in Chromiumom).
