#!/usr/bin/env bash
# Glasba za /brez-sonca/: A. Vivaldi, Zima (RV 297), 2. stavek Largo; John Harrison, Wichita State University Chamber Players, CC BY-SA 4.0
# (https://commons.wikimedia.org/wiki/File:11_-_Vivaldi_Winter_mvt_2_Largo_-_John_Harrison_violin.ogg; izvirnika ni v repozitoriju).
# Raba: tools/brez_sonca_glasba.sh izvirnik.ogg [nemi-video.mp4 izhod.mp4]; brez videa naredi brez-sonca/glasba.mp3
set -euo pipefail
cd "$(dirname "$0")/.."
OZN=(-metadata title="Zima, 2. stavek (Largo)" -metadata artist="John Harrison, Wichita State University Chamber Players" -metadata composer="Antonio Vivaldi" -metadata copyright="CC BY-SA 4.0")
if [ $# -eq 1 ]; then
  ffmpeg -v error -y -i "$1" -af "atrim=0.4:129.6,asetpts=PTS-STARTPTS,volume=2.1,alimiter=limit=.89:level=0" -map_metadata -1 "${OZN[@]}" -b:a 112k brez-sonca/glasba.mp3
else
  ffmpeg -v error -y -i "$2" -i "$1" -filter_complex "[1:a]atrim=0.6:42,asetpts=PTS-STARTPTS,volume=2.3,alimiter=limit=.89:level=0,afade=t=in:d=0.25,afade=t=out:st=37.8:d=2.2,atrim=0:40[z]" -map 0:v -map '[z]' -c:v copy -c:a aac -b:a 192k -metadata comment="Glasba: A. Vivaldi, Zima, Largo; John Harrison, Wichita State University Chamber Players; CC BY-SA 4.0. Video: Meteorec, CC BY-SA 4.0" -movflags +faststart "$3"
fi
