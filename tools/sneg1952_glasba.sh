#!/usr/bin/env bash
# Glasba za /sneg-1952/: J. Brahms, 3. simfonija, 3. stavek (Poco allegretto), Češki narodni simfonični orkester (Musopen), javna last
# (https://archive.org/details/MusopenCollectionAsFlac; izvirnika ni v repozitoriju).
# Raba: tools/sneg1952_glasba.sh izvirnik.flac [nemi-video.mp4 izhod.mp4]
#   en argument:  sneg-1952/glasba.mp3 (prvi del stavka, 0–122 s, glasneje, na koncu izzveni)
#   trije:        video dobi zvok od začetka stavka, zadnji dve sekundi izzvenita
set -euo pipefail
cd "$(dirname "$0")/.."
VIR="$1"
OZN=(-metadata title="Simfonija št. 3, Poco allegretto" -metadata artist="Češki narodni simfonični orkester (Musopen)" -metadata composer="Johannes Brahms" -metadata copyright="Javna last")
if [ $# -eq 1 ]; then
  ffmpeg -v error -y -i "$VIR" -af "atrim=0:122,volume=12dB,alimiter=limit=.89:level=0,afade=t=in:d=0.3,afade=t=out:st=117:d=5" -map_metadata -1 "${OZN[@]}" -ar 44100 -b:a 96k sneg-1952/glasba.mp3
else
  L=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$2"); K=$(python3 -c "print($L-2.2)")
  ffmpeg -v error -y -i "$2" -i "$VIR" -filter_complex "[1:a]atrim=0:$L,asetpts=PTS-STARTPTS,volume=13dB,alimiter=limit=.89:level=0,afade=t=in:d=0.3,afade=t=out:st=$K:d=2.2[z]" -map 0:v -map '[z]' -c:v copy -c:a aac -b:a 192k -movflags +faststart "$3"
fi
