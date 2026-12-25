#!/usr/bin/env bash
# Glasba za /prvo-sonce/: E. Grieg, Jutro (Peer Gynt), Musopen Symphony Orchestra, javna last
# (https://commons.wikimedia.org/wiki/File:Musopen_-_Morning.ogg; izvirnika ni v repozitoriju).
# Raba: tools/prvo_sonce_glasba.sh izvirnik.ogg [nemi-video.mp4 izhod.mp4]
#   en argument:  prvo-sonce/glasba.mp3 (začetek skladbe do konca fraze, 98,5 s, v zanki)
#   trije:        video dobi zvok: tema 0-10 s, nato skok na 39,7 s; vstop orkestra (49,9 s) je pri 20,5 s videa,
#                 ko sonce ob 8.05 doseže Ljubljano (glej O v prvo_sonce_video.html), zadnji akord pri 39,3 s
set -euo pipefail
cd "$(dirname "$0")/.."
VIR="$1"
OZN=(-metadata title="Jutro (Peer Gynt)" -metadata artist="Musopen Symphony Orchestra" -metadata composer="Edvard Grieg" -metadata copyright="Javna last")
if [ $# -eq 1 ]; then
  # tihi uvod je na telefonu neslišen: +6 dB do 38 s, nato pojenja do vstopa orkestra
  ffmpeg -v error -y -i "$VIR" -af "atrim=0:98.5,volume='if(lt(t,38),2,if(lt(t,48),2-(t-38)/10,1))':eval=frame,alimiter=limit=.89:level=0,afade=t=out:st=95.3:d=3.2" -map_metadata -1 "${OZN[@]}" -b:a 112k prvo-sonce/glasba.mp3
else
  L=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$2")
  ffmpeg -v error -y -i "$2" -i "$VIR" -filter_complex "[1:a]asplit[p][q];[p]atrim=0:10.15,asetpts=PTS-STARTPTS[a];[q]atrim=39.55:75,asetpts=PTS-STARTPTS[b];[a][b]acrossfade=d=0.3:c1=qsin:c2=qsin,adelay=300:all=1,volume='if(lt(t,9),2.1,if(lt(t,19),2.1-1.0*(t-9)/10,1.1))':eval=frame,alimiter=limit=.89:level=0,afade=t=out:st=39.7:d=1.8,atrim=0:$L[z]" -map 0:v -map '[z]' -c:v copy -c:a aac -b:a 192k -movflags +faststart "$3"
fi
