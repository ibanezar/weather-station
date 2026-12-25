#!/usr/bin/env bash
# Glasba za /zimske-pocitnice/: F. Mendelssohn, Simfonija št. 4 »Italijanska«, 1. stavek, Musopen Symphony Orchestra, javna last
# (https://archive.org/details/MusopenCollectionAsFlac; izvirnika ni v repozitoriju).
# Raba: tools/pocitnice_glasba.sh izvirnik.flac [nemi-video.mp4 izhod.mp4]
#   en argument:  zimske-pocitnice/glasba.mp3 (začetek do sklepnega akorda pri 153 s)
#   trije:        video dobi zvok: 0-13,25 s, skok na 35,71 s (vstop orkestra je pri 13,2 s videa = T2 v pocitnice_video.html), skok z 51,77 na 61,63 s, sklepni akord pri 43,6 s
set -euo pipefail
cd "$(dirname "$0")/.."
VIR="$1"
OZN=(-metadata title="Italijanska simfonija, 1. stavek" -metadata artist="Musopen Symphony Orchestra" -metadata composer="Felix Mendelssohn" -metadata copyright="Javna last")
if [ $# -eq 1 ]; then
  ffmpeg -v error -y -i "$VIR" -af "volume='if(lt(t,34),1.9,if(lt(t,36),1.9-.9*(t-34)/2,1))':eval=frame,alimiter=limit=.89:level=0,atrim=0:153.3,afade=t=out:st=152.9:d=0.4" -map_metadata -1 "${OZN[@]}" -ar 44100 -b:a 96k zimske-pocitnice/glasba.mp3
else
  L=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$2")
  ffmpeg -v error -y -i "$2" -i "$VIR" -filter_complex "[1:a]asplit=3[p][q][r];[p]atrim=0:13.30,asetpts=PTS-STARTPTS,volume=1.8[a];[q]atrim=35.66:51.82,asetpts=PTS-STARTPTS[b];[r]atrim=61.58:78,asetpts=PTS-STARTPTS[c];[a][b]acrossfade=d=0.1:c1=qsin:c2=qsin[d];[d][c]acrossfade=d=0.1:c1=qsin:c2=qsin,alimiter=limit=.89:level=0,atrim=0:$L,afade=t=out:st=$(python3 -c "print($L-0.6)"):d=0.6[z]" -map 0:v -map '[z]' -c:v copy -c:a aac -b:a 192k -movflags +faststart "$3"
fi
