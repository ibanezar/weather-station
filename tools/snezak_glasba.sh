#!/usr/bin/env bash
# Glasba za /snezak/: E. Satie, Gymnopédie št. 1; klavir Robin Alciatore, Musopen, javna last
# (https://commons.wikimedia.org/wiki/File:Erik_Satie_-_gymnopedies_-_la_1_ere._lent_et_douloureux.ogg; izvirnika ni v repozitoriju).
# Raba: tools/snezak_glasba.sh izvirnik.ogg [nemi-video.mp4 izhod.mp4]; brez videa naredi snezak/glasba.mp3
set -euo pipefail
cd "$(dirname "$0")/.."
F="silenceremove=start_periods=1:start_threshold=-48dB,loudnorm=I=-18:TP=-1.5:LRA=11"
OZN=(-metadata title="Gymnopédie št. 1" -metadata artist="Robin Alciatore (Musopen)" -metadata composer="Erik Satie" -metadata copyright="javna last")
if [ $# -eq 1 ]; then
  ffmpeg -v error -y -i "$1" -af "$F" -ar 44100 -map_metadata -1 "${OZN[@]}" -b:a 112k snezak/glasba.mp3
else
  ffmpeg -v error -y -i "$2" -i "$1" -filter_complex "[1:a]$F,aresample=44100,afade=t=out:st=35.4:d=2.6,atrim=0:38[z]" -map 0:v -map '[z]' -c:v copy -c:a aac -b:a 192k -metadata comment="Glasba: E. Satie, Gymnopédie št. 1; Robin Alciatore, Musopen, javna last. Video: Meteorec" -movflags +faststart "$3"
fi
