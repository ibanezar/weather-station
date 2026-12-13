#!/data/data/com.termux/files/usr/bin/bash
# cam.sh — vremenska kamera: telefon (Termux + Termux:API) vsakih 5 minut posname sliko in jo pošlje
# v Cloudflare worker cam-upload (R2). Navodila: cam-worker/README.md.
#
#   ~/cam.sh           zanka (privzeto vsakih 300 s)
#   ~/cam.sh --once    en posnetek in izhod (preizkus; nočni premor se ne upošteva)
#
# Nastavitve (neobvezno) v ~/.cam.conf (navadna lupinska datoteka), npr.:
#   CAM_URL="https://cam-upload.<racun>.workers.dev/upload"
#   INTERVAL=300  NIGHT_INTERVAL=1200  WARMUP=1
#   DARK_MIN=12 DARK_RETRIES=2   (temne slike: glej spodaj; DARK_MIN=0 izklopi preverjanje)
#   AUTO_BRIGHT=110              samodejna svetlost: slika se posvetli/potemni proti tej povprečni svetlosti (1–254); nadomesti GAMMA
#   SOURCE_URL=http://127.0.0.1:8080/shot.jpg   slike ne snema Termux, ampak jo prebere s tega naslova (npr. IP Webcam)
#   GAMMA=1.4 AUTO_LEVEL=1       posvetli temne slike: GAMMA > 1 posvetli (0,5–3; 1 = brez), AUTO_LEVEL=1 raztegne kontrast
#   FOCUS_SHOTS=3 FOCUS_WAIT=3   ostrenje: posname 3 slike in pošlje najostrejšo (potrebuje ImageMagick); privzeto 1 slika
#   ROTATE=-90   zasuk slike v stopinjah v smeri urnega kazalca: -90 = 90° v levo, 90 = v desno, 180 = na glavo
#                (dovoljeno: 0, 90, 180, 270 in njihovi negativi; potrebuje ImageMagick)
# Žeton je v ~/.cam_token (ena vrstica), NIKOLI v tej skripti.

set -u

CONF="$HOME/.cam.conf"
# shellcheck disable=SC1090
[ -f "$CONF" ] && . "$CONF"

CAM_URL="${CAM_URL:-https://cam-upload.filip-eremita.workers.dev/upload}"
CAM_ID="${CAM_ID:-0}"                      # 0 = zadnja kamera, 1 = sprednja (termux-camera-info)
INTERVAL="${INTERVAL:-300}"                # dan: sekunde med posnetki
NIGHT_FROM="${NIGHT_FROM:-22}"             # noč se začne ob tej uri (lokalni čas CAM_TZ) ...
NIGHT_TO="${NIGHT_TO:-5}"                  # ... in konča ob tej uri
NIGHT_INTERVAL="${NIGHT_INTERVAL:-1200}"   # ponoči redkeje; 0 = ponoči sploh ne snema
CAM_TZ="${CAM_TZ:-Europe/Ljubljana}"
MAX_SIDE="${MAX_SIDE:-1600}"               # daljša stranica po zmanjšanju (px)
JPEG_QUALITY="${JPEG_QUALITY:-80}"
ROTATE="${ROTATE:-0}"                      # zasuk slike (°, v smeri urnega kazalca; -90 = v levo)
GAMMA="${GAMMA:-1}"                        # posvetlitev slike (1 = brez; 1.3–1.6 za temne posnetke); po preverjanju temnih slik
AUTO_LEVEL="${AUTO_LEVEL:-0}"              # 1 = raztegni kontrast (ImageMagick -auto-level)
AUTO_BRIGHT="${AUTO_BRIGHT:-0}"            # ciljna povprečna svetlost 1–254; 0 = izklopljeno (gamma omejena na 0,8–2,5)
SOURCE_URL="${SOURCE_URL:-}"               # če je nastavljen, slike ne posname termux-camera-photo, ampak jo prenese s tega naslova
FOCUS_SHOTS="${FOCUS_SHOTS:-1}"            # koliko slik posname za vsak posnetek; pošlje najostrejšo (1 = brez izbire)
FOCUS_WAIT="${FOCUS_WAIT:-2}"              # sekund med ogrevalnim in pravim posnetkom ter med zaporednimi slikami
MAX_BYTES="${MAX_BYTES:-1900000}"          # worker sprejme do 2 097 152; rezerva
WARMUP="${WARMUP:-0}"                      # 1 = prvi posnetek zavrži (če so slike temne/prekrite)
DARK_MIN="${DARK_MIN:-12}"                 # povprečna svetlost (0-255) pod to mejo = temna slika; 0 = ne preverjaj
DARK_RETRIES="${DARK_RETRIES:-2}"          # tolikokrat poskusi znova, preden temno sliko opustiš
DARK_WAIT="${DARK_WAIT:-15}"               # sekund med ponovnimi poskusi
TOKEN_FILE="${TOKEN_FILE:-$HOME/.cam_token}"
LOG="${LOG:-$HOME/cam.log}"
PIDFILE="${PIDFILE:-$HOME/.cam.pid}"
SHOT="$HOME/.cam-shot.jpg"
SHOT2="$HOME/.cam-shot2.jpg"
OUT="$HOME/.cam-out.jpg"
RESP="$HOME/.cam-resp.txt"

ONCE=0
[ "${1:-}" = "--once" ] && ONCE=1

log() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >> "$LOG"; }

# Dnevnik ne sme rasti v nedogled (telefon ima malo prostora).
rotate_log() {
  [ -f "$LOG" ] || return 0
  local size
  size=$(stat -c %s "$LOG" 2>/dev/null || echo 0)
  if [ "$size" -gt 262144 ]; then
    tail -n 300 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
  fi
}

# Lokalna ura (0-23) v CAM_TZ. Termux nima paketa tzdata, zato `TZ=Europe/Ljubljana date` pogosto ne
# pozna pasu in tiho vrne UTC. V tem primeru (in samo za Europe/Ljubljana) izračunamo uro iz UTC po
# pravilih EU: poletni čas od zadnje nedelje v marcu do zadnje nedelje v oktobru, oboje ob 01:00 UTC.
# CAM_NOW_UTC (epoha) je samo za preizkus.
local_hour() {
  if TZ="$CAM_TZ" date +%Z 2>/dev/null | grep -q '^CE'; then
    TZ="$CAM_TZ" date +%-H
    return
  fi
  [ "$CAM_TZ" = "Europe/Ljubljana" ] || { TZ="$CAM_TZ" date +%-H; return; }
  local now y wd dm do dst_start dst_end off
  now="${CAM_NOW_UTC:-$(date -u +%s)}"
  y=$(date -u -d "@$now" +%Y)
  wd=$(date -u -d "$y-03-31" +%u); dm=$((31 - wd % 7))   # zadnja nedelja v marcu
  wd=$(date -u -d "$y-10-31" +%u); do=$((31 - wd % 7))   # zadnja nedelja v oktobru
  dst_start=$(date -u -d "$y-03-$dm 01:00:00" +%s)
  dst_end=$(date -u -d "$y-10-$do 01:00:00" +%s)
  off=3600
  if [ "$now" -ge "$dst_start" ] && [ "$now" -lt "$dst_end" ]; then off=7200; fi
  date -u -d "@$((now + off))" +%-H
}

# Ali je zdaj noč po lokalnem času.
in_night() {
  local h
  h=$(local_hour)
  if [ "$NIGHT_FROM" -gt "$NIGHT_TO" ]; then
    [ "$h" -ge "$NIGHT_FROM" ] || [ "$h" -lt "$NIGHT_TO" ]
  else
    [ "$h" -ge "$NIGHT_FROM" ] && [ "$h" -lt "$NIGHT_TO" ]
  fi
}

# Zmanjšaj in počisti sliko: samodejni zasuk, brez EXIF (telefon lahko zapiše GPS lokacijo, slika je javna!),
# daljša stranica MAX_SIDE. Brez ImageMagicka pošljemo izvirnik, a samo če je dovolj majhen.
prepare() {
  local im=""
  if command -v magick >/dev/null 2>&1; then im=magick
  elif command -v convert >/dev/null 2>&1; then im=convert
  fi
  if [ -n "$im" ]; then
    local rot=()
    case "$ROTATE" in
      0|"") ;;
      90|180|270|-90|-180|-270) rot=(-rotate "$ROTATE") ;;
      *) log "OPOZORILO: ROTATE=$ROTATE ni dovoljen (0, ±90, ±180, ±270); slike ne zasukam" ;;
    esac
    "$im" "$SHOT" -auto-orient ${rot[@]+"${rot[@]}"} -strip -resize "${MAX_SIDE}x${MAX_SIDE}>" -quality "$JPEG_QUALITY" "$OUT" 2>>"$LOG" || return 1
    return 0
  fi
  [ "$ROTATE" != "0" ] && [ -n "$ROTATE" ] && log "OPOZORILO: ROTATE=$ROTATE brez ImageMagicka ni mogoč (pkg install imagemagick); slika ni zasukana"
  log "OPOZORILO: ni ImageMagicka (pkg install imagemagick); EXIF z lokacijo ostane v sliki"
  cp "$SHOT" "$OUT"
}

# $1 = 1: prvi posnetek zavrži ne glede na WARMUP (ponovni poskus po temni sliki: kamera iz ozadja
# ob prvem kadru pogosto še nima osvetlitve).
# $1 = izhodna datoteka. Slika pride iz termux-camera-photo ali, če je nastavljen SOURCE_URL, iz aplikacije, ki ima kamero
# ves čas odprto (npr. IP Webcam): tam osvetlitev in ostrenje ostaneta stabilna, ker se kamera ne odpira pri vsakem posnetku.
shoot() {
  if [ -n "$SOURCE_URL" ]; then
    curl -sS -m 30 -o "$1" "$SOURCE_URL" >>"$LOG" 2>&1 || rm -f "$1"
  else
    timeout 40 termux-camera-photo -c "$CAM_ID" "$1" >>"$LOG" 2>&1
  fi
}

take_photo() {
  rm -f "$SHOT" "$SHOT2"
  # Ogrevalni posnetek je smiseln samo pri kameri, ki se odpira ob vsakem posnetku (SOURCE_URL je ves čas odprt).
  if [ -z "$SOURCE_URL" ] && { [ "$WARMUP" = "1" ] || [ "${1:-0}" = "1" ]; }; then
    timeout 40 termux-camera-photo -c "$CAM_ID" "$SHOT" >/dev/null 2>&1
    rm -f "$SHOT"
    sleep "$FOCUS_WAIT"
  fi
  shoot "$SHOT"
  [ -s "$SHOT" ] || return 1
  pick_sharpest
  return 0
}

# Ostrenje: kamera se pri vsakem posnetku odpre znova in ostrenje včasih ne ujame. Zato FOCUS_SHOTS slik zaporedoma,
# obdržimo najostrejšo (varianca Laplaceovega filtra na pomanjšani sivinski sliki; večja = ostreje).
# Brez ImageMagicka se ne da izmeriti: ostane prva slika.
sharpness() {
  local im="" v
  if command -v magick >/dev/null 2>&1; then im=magick
  elif command -v convert >/dev/null 2>&1; then im=convert
  else return 0; fi
  v=$("$im" -define jpeg:size=800x800 "$1" -auto-orient -colorspace Gray -resize '800x800>' \
      -morphology Convolve '3x3: 0,-1,0 -1,4,-1 0,-1,0' -format '%[fx:round(standard_deviation*100000)]' info: 2>/dev/null)
  case "$v" in ''|*[!0-9]*) return 0 ;; esac
  printf '%s' "$v"
}

pick_sharpest() {
  local n=1 best cur all
  case "$FOCUS_SHOTS" in ''|*[!0-9]*) return 0 ;; esac
  [ "$FOCUS_SHOTS" -gt 1 ] || return 0
  best=$(sharpness "$SHOT")
  if [ -z "$best" ]; then log "OPOZORILO: FOCUS_SHOTS=$FOCUS_SHOTS brez ImageMagicka ni mogoč (pkg install imagemagick)"; return 0; fi
  all="$best"
  while [ "$n" -lt "$FOCUS_SHOTS" ]; do
    n=$((n + 1))
    sleep "$FOCUS_WAIT"
    rm -f "$SHOT2"
    shoot "$SHOT2"
    [ -s "$SHOT2" ] || continue
    cur=$(sharpness "$SHOT2")
    [ -n "$cur" ] || continue
    all="$all $cur"
    if [ "$cur" -gt "$best" ]; then mv -f "$SHOT2" "$SHOT"; best="$cur"; fi
  done
  rm -f "$SHOT2"
  log "ostrina: $all (obdržim $best)"
}

# Posvetlitev po preverjanju temnih slik (sicer bi gamma črn šum pretvorila v »svetlo« sliko in temnega signala ne bi bilo).
# Brez ImageMagicka ali pri neveljavnih vrednostih se slika ne spremeni.
enhance() {
  local im="" args=()
  if command -v magick >/dev/null 2>&1; then im=magick
  elif command -v convert >/dev/null 2>&1; then im=convert
  else return 0; fi
  [ "$AUTO_LEVEL" = "1" ] && args+=(-auto-level)
  local g=""
  case "$AUTO_BRIGHT" in
    0|"") ;;
    *[!0-9]*) log "OPOZORILO: AUTO_BRIGHT=$AUTO_BRIGHT ni dovoljen (celo število 1–254); slike ne posvetlim" ;;
    *)
      if [ "$AUTO_BRIGHT" -ge 1 ] && [ "$AUTO_BRIGHT" -le 254 ]; then
        # gamma, pri kateri povprečna svetlost doseže cilj: g = ln(povprečje) / ln(cilj/255), omejena na 0,8–2,5
        g=$("$im" "$OUT" -colorspace Gray -format "%[fx:min(2.5,max(0.8,log(max(mean,0.0001))/log($AUTO_BRIGHT/255)))]" info: 2>/dev/null)
        case "$g" in ''|*[!0-9.]*) g="" ;; esac
        [ -n "$g" ] && args+=(-gamma "$g")
      else
        log "OPOZORILO: AUTO_BRIGHT=$AUTO_BRIGHT ni dovoljen (celo število 1–254); slike ne posvetlim"
      fi ;;
  esac
  [ -n "$g" ] && GAMMA=1
  case "$GAMMA" in
    1|1.0|"") ;;
    *)
      if printf '%s' "$GAMMA" | grep -Eq '^(0[.][5-9][0-9]?|[12]([.][0-9]{1,2})?|3([.]0{1,2})?)$'; then
        args+=(-gamma "$GAMMA")
      else
        log "OPOZORILO: GAMMA=$GAMMA ni dovoljen (0,5–3); slike ne posvetlim"
      fi ;;
  esac
  [ "${#args[@]}" -gt 0 ] || return 0
  "$im" "$OUT" "${args[@]}" -quality "$JPEG_QUALITY" "$OUT.tmp" 2>>"$LOG" && mv -f "$OUT.tmp" "$OUT" || rm -f "$OUT.tmp"
}

upload() {
  local token code rc
  token=$(tr -d '\r\n ' < "$TOKEN_FILE")
  code=$(curl -sS -m 60 --retry 3 --retry-delay 10 \
    -X POST -H "X-Cam-Token: $token" -H "Content-Type: image/jpeg" \
    --data-binary @"$OUT" -o "$RESP" -w '%{http_code}' "$CAM_URL" 2>>"$LOG")
  rc=$?
  if [ "$rc" -eq 0 ] && [ "$code" = "200" ]; then
    log "OK $(( $(stat -c %s "$OUT") / 1024 )) kB"
    return 0
  fi
  log "NAPAKA curl=$rc http=$code $(head -c 200 "$RESP" 2>/dev/null)"
  return 1
}

# Povprečna svetlost pripravljene slike, celo število 0-255 (0 = črna). Prazno, če je ni mogoče izmeriti
# (brez ImageMagicka): tedaj se temna slika ne zazna in gre sliko v vsakem primeru ven.
brightness() {
  local im="" v
  if command -v magick >/dev/null 2>&1; then im=magick
  elif command -v convert >/dev/null 2>&1; then im=convert
  fi
  [ -n "$im" ] || return 0
  v=$("$im" "$OUT" -colorspace Gray -format '%[fx:round(mean*255)]' info: 2>/dev/null)
  case "$v" in ''|*[!0-9]*) return 0 ;; esac
  printf '%s' "$v"
}

# Temne slike ne pošljemo (stran bi pokazala črn kvadrat), a workerju javimo, da je telefon živ in kako temno je:
# glava X-Cam-Dark, brez telesa. Tako varuh svežine loči »telefon ne pošilja« od »slike so temne«.
ping_dark() {
  local token code rc
  token=$(tr -d '\r\n ' < "$TOKEN_FILE")
  code=$(curl -sS -m 30 --retry 2 --retry-delay 10 \
    -X POST -H "X-Cam-Token: $token" -H "X-Cam-Dark: $1" -d '' \
    -o "$RESP" -w '%{http_code}' "$CAM_URL" 2>>"$LOG")
  rc=$?
  if [ "$rc" -eq 0 ] && [ "$code" = "200" ]; then return 0; fi
  log "NAPAKA (temen signal) curl=$rc http=$code $(head -c 200 "$RESP" 2>/dev/null)"
  return 1
}

capture_once() {
  local attempt=0 warm=0 size bright=""
  while :; do
    if ! take_photo "$warm"; then log "NAPAKA: termux-camera-photo ni naredil slike (dovoljenje za kamero? Termux:API nameščen?)"; return 1; fi
    if ! prepare; then log "NAPAKA: obdelava slike ni uspela"; return 1; fi
    bright=""
    [ "$DARK_MIN" -gt 0 ] && bright=$(brightness)
    # Slika je dovolj svetla (ali svetlosti ni mogoče izmeriti): gre ven.
    if [ -z "$bright" ] || [ "$bright" -ge "$DARK_MIN" ]; then break; fi
    if [ "$attempt" -ge "$DARK_RETRIES" ]; then
      log "TEMNA slika (svetlost $bright/255 < $DARK_MIN) tudi po $attempt ponovnih poskusih: ne pošljem, javim samo, da sem živ"
      ping_dark "$bright"
      return 1
    fi
    attempt=$((attempt + 1)); warm=1
    log "temna slika (svetlost $bright/255 < $DARK_MIN), ponovni poskus $attempt/$DARK_RETRIES čez ${DARK_WAIT}s"
    sleep "$DARK_WAIT"
  done
  [ -n "$bright" ] && log "svetlost $bright/255"
  enhance
  size=$(stat -c %s "$OUT")
  if [ "$size" -gt "$MAX_BYTES" ]; then log "NAPAKA: slika ($size B) je večja od $MAX_BYTES B, preskočeno"; return 1; fi
  upload
}

# ── zagon ──
if [ ! -s "$TOKEN_FILE" ]; then
  echo "Manjka žeton: vpiši ga v $TOKEN_FILE (chmod 600). Glej README." >&2
  exit 1
fi
# Pidfile preživi ponovni zagon telefona, številke procesov pa se po zagonu ponovijo: zato ne zadošča
# kill -0, preveriti je treba, da je to res cam.sh.
if [ -f "$PIDFILE" ]; then
  oldpid=$(cat "$PIDFILE" 2>/dev/null)
  if [ -n "$oldpid" ] && kill -0 "$oldpid" 2>/dev/null && tr '\0' ' ' < "/proc/$oldpid/cmdline" 2>/dev/null | grep -q 'cam\.sh'; then
    echo "cam.sh že teče (pid $oldpid)." >&2
    exit 0
  fi
fi
echo $$ > "$PIDFILE"
# TERM/INT/HUP: brez tega bash EXIT trap ob ustavitvi (zaprtje Terminala, kill) ne požene.
trap 'exit 143' TERM INT HUP
trap 'rm -f "$PIDFILE" "$SHOT" "$SHOT2" "$OUT" "$RESP"' EXIT

if ! TZ="$CAM_TZ" date +%Z 2>/dev/null | grep -q '^CE' && [ "$CAM_TZ" != "Europe/Ljubljana" ]; then
  log "OPOZORILO: Termux ne pozna pasu $CAM_TZ, nočni premor bo ob napačni uri (UTC)"
fi
log "zagon: url=$CAM_URL interval=${INTERVAL}s noč=${NIGHT_FROM}-${NIGHT_TO} (${NIGHT_INTERVAL}s) warmup=$WARMUP temno<${DARK_MIN} (${DARK_RETRIES}x)"
if [ "$DARK_MIN" -gt 0 ] && ! command -v magick >/dev/null 2>&1 && ! command -v convert >/dev/null 2>&1; then
  log "OPOZORILO: brez ImageMagicka se temne slike ne zaznajo (pkg install imagemagick)"
fi

if [ "$ONCE" = "1" ]; then
  capture_once
  exit $?
fi

# Brez wake locka Android med čakanjem uspava Termux in zanka zamudi posnetke (ročni zagon ga ni imel;
# postavi ga samo start-cam.sh ob zagonu telefona).
if command -v termux-wake-lock >/dev/null 2>&1; then
  termux-wake-lock 2>/dev/null && log "wake lock postavljen" || log "OPOZORILO: wake lock ni uspel"
fi

while :; do
  rotate_log
  start=$(date +%s)
  iv=$INTERVAL
  if in_night; then
    if [ "$NIGHT_INTERVAL" -eq 0 ]; then
      :   # ponoči brez posnetkov: samo ponovno preverimo uro čez INTERVAL
    else
      iv=$NIGHT_INTERVAL
      capture_once
    fi
  else
    capture_once
  fi
  elapsed=$(( $(date +%s) - start ))
  wait=$(( iv - elapsed ))
  [ "$wait" -lt 5 ] && wait=5
  # sleep v ozadju + wait: signal (TERM) prekine čakanje takoj, ne šele čez 20 minut
  sleep "$wait" &
  wait $!
done
