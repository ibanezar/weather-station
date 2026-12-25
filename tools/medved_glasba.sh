#!/usr/bin/env bash
# Glasba za /medved/: W. A. Mozart, uvertura k operi Figarova svatba, Češki narodni simfonični orkester (Musopen), javna last
# (https://archive.org/details/MusopenCollectionAsFlac; izvirnika ni v repozitoriju).
# Raba: tools/medved_glasba.sh izvirnik.flac [nemi-video.mp4 izhod.mp4]
#   en argument:  medved/glasba.mp3 (cela uvertura, tihi začetek okrepljen)
#   trije:        video dobi zvok; orkester vstopi pri 8,2 s (takrat medved zagleda senco, T1 v medved_video.html), sklep uverture je poravnan s koncem videa
set -euo pipefail
cd "$(dirname "$0")/.."
VIR="$1"
OZN=(-metadata title="Figarova svatba, uvertura" -metadata artist="Češki narodni simfonični orkester (Musopen)" -metadata composer="Wolfgang Amadeus Mozart" -metadata copyright="Javna last")
if [ $# -eq 1 ]; then
  ffmpeg -v error -y -i "$VIR" -af "volume='if(lt(t,8.05),2.4,1)':eval=frame,alimiter=limit=.89:level=0" -map_metadata -1 "${OZN[@]}" -ar 44100 -b:a 96k medved/glasba.mp3
else
  L=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$2")
  K=$(python3 -c "print($L-0.6)")
  ffmpeg -v error -y -i "$2" -i "$VIR" -filter_complex "[1:a]atrim=0:$L,asetpts=PTS-STARTPTS,volume='if(lt(t,8.05),2.6,if(between(t,13.4,21.8),1.9,1))':eval=frame,alimiter=limit=.89:level=0,afade=t=out:st=$K:d=0.6[z]" -map 0:v -map '[z]' -c:v copy -c:a aac -b:a 192k -movflags +faststart "$3"
fi
