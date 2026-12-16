#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src=output/ARGUS_5min.mp4
audio=(-an)
if [[ -n "$(ffprobe -v error -select_streams a:0 -show_entries stream=index -of csv=p=0 "$src")" ]]; then
  audio=(-map 0:a:0 -af 'atrim=start=195:end=285,asetpts=PTS-STARTPTS' -c:a aac -b:a 256k)
fi
ffmpeg -hide_banner -loglevel error -y -i "$src" -map 0:v:0 \
  -vf 'trim=start_frame=5850:end_frame=8550,setpts=N/(30*TB),fps=30:round=up' \
  -r 30 -fps_mode cfr -c:v libx264 -preset veryfast -crf 0 "${audio[@]}" -movflags +faststart output/ARGUS_90sec.mp4
