#!/bin/bash
# composite plates → grade + letterbox → mux the song → before/after
set -e
cd "$(dirname "$0")"
python3 plates.py render > /tmp/v4_plates.log
SS=$(python3 -c "print((1260-1)/24)"); DUR=$(python3 -c "print((1789-1260+1)/24)")
ffmpeg -loglevel error -y -framerate 24 -start_number 1260 -i render/f_%04d.jpg -ss $SS -t $DUR -i ../media/ninety-nine-miles.mp3 \
  -vf "$(cat grade.vf)" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 256k -shortest -movflags +faststart out/new.mp4
ffmpeg -loglevel error -y -ss $SS -t $DUR -i /tmp/ninety-nine-miles_full.mp4 -c:v libx264 -crf 20 -an out/old.mp4
ffmpeg -loglevel error -y -i out/old.mp4 -i out/new.mp4 -i out/lab_before.png -i out/lab_after.png -filter_complex \
 "[0:v]scale=1280:720[a0];[a0][2:v]overlay=20:20[a];[1:v]scale=1280:720[b0];[b0][3:v]overlay=20:20[b];[a][b]vstack" \
 -map 1:a -c:v libx264 -crf 21 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart out/before_after.mp4
ls -la out
