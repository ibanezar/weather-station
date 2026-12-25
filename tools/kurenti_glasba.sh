#!/usr/bin/env bash
# Glasba za /kurenti/: E. Grieg, V dvorani gorskega kralja (Peer Gynt), Musopen Symphony Orchestra, javna last
# (https://archive.org/details/MusopenCollectionAsFlac; izvirnika ni v repozitoriju).
# Raba: tools/kurenti_glasba.sh izvirnik.flac [nemi-video.mp4 izhod.mp4]
#   en argument:  kurenti/glasba.mp3 (cela skladba, tihi začetek okrepljen)
#   trije:        video dobi zvok: 0-5,5 s, skok na 90,1 s (vstop orkestra je pri 15,5 s videa = T2 v kurenti_video.html), skok s 106,7 na 128,1 s, zadnji akord pri 43,8 s
set -euo pipefail
cd "$(dirname "$0")/.."
VIR="$1"
OZN=(-metadata title="V dvorani gorskega kralja (Peer Gynt)" -metadata artist="Musopen Symphony Orchestra" -metadata composer="Edvard Grieg" -metadata copyright="Javna last")
if [ $# -eq 1 ]; then
  ffmpeg -v error -y -i "$VIR" -af "volume='if(lt(t,70),3.6,if(lt(t,100),3.6-2.6*(t-70)/30,1))':eval=frame,alimiter=limit=.89:level=0,atrim=0:152.5" -map_metadata -1 "${OZN[@]}" -ar 44100 -b:a 96k kurenti/glasba.mp3
else
  L=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$2")
  ffmpeg -v error -y -i "$2" -i "$VIR" -filter_complex "[1:a]asplit=3[p][q][r];[p]atrim=0:5.57,asetpts=PTS-STARTPTS,volume=5.5[a];[q]atrim=89.97:106.75,asetpts=PTS-STARTPTS,volume='if(lt(t,10),2.6-1.6*t/10,1)':eval=frame[b];[r]atrim=128.09:152.5,asetpts=PTS-STARTPTS[c];[a][b]acrossfade=d=0.2:c1=qsin:c2=qsin[d];[d][c]acrossfade=d=0.1:c1=qsin:c2=qsin,alimiter=limit=.89:level=0,atrim=0:$L,afade=t=out:st=$(python3 -c "print($L-0.35)"):d=0.35[z]" -map 0:v -map '[z]' -c:v copy -c:a aac -b:a 192k -movflags +faststart "$3"
fi
