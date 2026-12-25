#!/usr/bin/env bash
# Glasba za /vincenc/: A. Vivaldi, Jesen (Štirje letni časi), 1. stavek o trgatvi in vinu; priredba za godala Gregor Quendel, CC BY 4.0 (navedba obvezna)
# (https://opengameart.org/content/vivaldi-the-four-seasons-arranged-for-strings, datoteka ..._autumn_...rv._293.mp3; izvirnika ni v repozitoriju).
# Sprememba: skrajšano, tihi in glasni deli so zbližani (na telefonu bi bili odmevi sicer neslišni).
# Raba: tools/vincenc_glasba.sh izvirnik.mp3 [nemi-video.mp4 izhod.mp4]; brez videa naredi vincenc/glasba.mp3
set -euo pipefail
cd "$(dirname "$0")/.."
F="atrim=0:82.6,silenceremove=start_periods=1:start_threshold=-50dB,acompressor=threshold=-36dB:ratio=2.4:attack=30:release=500:knee=6,loudnorm=I=-18:TP=-1.5:LRA=7"
AVT="Glasba: Antonio Vivaldi, Jesen, priredba Gregor Quendel, CC BY 4.0"
if [ $# -eq 1 ]; then
  ffmpeg -v error -y -i "$1" -af "$F,aresample=44100,afade=t=out:st=79:d=2.8" -map_metadata -1 -map_chapters -1 -metadata title="Jesen, 1. stavek (odlomek)" -metadata artist="Gregor Quendel" -metadata composer="Antonio Vivaldi" -metadata copyright="CC BY 4.0" -b:a 112k vincenc/glasba.mp3
else
  ffmpeg -v error -y -i "$2" -i "$1" -filter_complex "[1:a]$F,aresample=44100,atrim=0:40,afade=t=out:st=37.4:d=2.6[z]" -map 0:v -map '[z]' -c:v copy -map_chapters -1 -c:a aac -b:a 192k -metadata comment="$AVT. Video: Meteorec" -movflags +faststart "$3"
fi
