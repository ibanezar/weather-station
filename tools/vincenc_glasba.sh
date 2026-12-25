#!/usr/bin/env bash
# Glasba za /vincenc/: G. Verdi, Napitnica (Libiamo) iz Traviate; Singing Sergeants in Concert Band, United States Air Force Band, javna last
# (https://commons.wikimedia.org/wiki/File:"Brindisi"_from_La_Traviata_-_Singing_Sergeants_-_United_States_Air_Force_Band.mp3; izvirnika ni v repozitoriju).
# Raba: tools/vincenc_glasba.sh izvirnik.mp3 [nemi-video.mp4 izhod.mp4]; brez videa naredi vincenc/glasba.mp3
set -euo pipefail
cd "$(dirname "$0")/.."
F="silenceremove=start_periods=1:start_threshold=-48dB,loudnorm=I=-18:TP=-1.5:LRA=11"
OZN=(-metadata title="Napitnica (La traviata)" -metadata artist="United States Air Force Band" -metadata composer="Giuseppe Verdi" -metadata copyright="javna last")
if [ $# -eq 1 ]; then
  ffmpeg -v error -y -i "$1" -af "$F" -ar 44100 -map_metadata -1 "${OZN[@]}" -b:a 112k vincenc/glasba.mp3
else
  ffmpeg -v error -y -i "$2" -i "$1" -filter_complex "[1:a]$F,aresample=44100,afade=t=out:st=37.4:d=2.6,atrim=0:40[z]" -map 0:v -map '[z]' -c:v copy -c:a aac -b:a 192k -metadata comment="Glasba: G. Verdi, Napitnica; United States Air Force Band, javna last. Video: Meteorec" -movflags +faststart "$3"
fi
