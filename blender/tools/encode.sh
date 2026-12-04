#!/bin/bash
# encode.sh <slug> : rendered frames + song → graded H.264 → HLS segments + poster. Each video gets its own look.
set -e
SLUG="$1"; ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; R=$ROOT/renders/$SLUG; OUT=$ROOT/site/video/$SLUG; A=$ROOT/media/$SLUG.mp3
mkdir -p "$OUT"; rm -f "$OUT"/*
IN=(-framerate 24 -i "$R/f_%04d.jpg")
case "$SLUG" in
  lights-on)            VF="noise=alls=3:allf=t,vignette=PI/5.5" ;;
  ninety-nine-miles)    VF="format=gbrp,split[a][b];[b]lutrgb=r='if(gt(val,205),val,0)':g='if(gt(val,205),val,0)':b='if(gt(val,205),val,0)',gblur=sigma=16,colorchannelmixer=rr=1:gg=0.5:bb=0.25[h];[a][h]blend=all_mode=screen:all_opacity=0.4,colorbalance=rs=-0.09:gs=0.03:bs=0.04:rm=-0.02:gm=0.02:bm=-0.03:rh=0.1:gh=0.03:bh=-0.1,hue=s=0.92,eq=contrast=1.08:saturation=1.05,noise=alls=6:allf=t,drawbox=y=0:w=iw:h=138:color=black:t=fill,drawbox=y=ih-138:w=iw:h=138:color=black:t=fill" ;;
  louder-than-the-music) python3 "$ROOT/blender/tools/comic.py" "$R" "${R}-comic" >/dev/null
                         IN=(-framerate 12 -pattern_type glob -i "${R}-comic/f_*.jpg"); VF="fps=24" ;;
  last-time)            VF="eq=saturation=1.08,noise=alls=2:allf=t,vignette=PI/7" ;;
  still-think-about-it) IN=(-framerate 12 -pattern_type glob -i "$R/f_*.jpg"); VF="fps=24,eq=saturation=1.22:contrast=1.04,vignette=PI/4.2,noise=alls=3:allf=t" ;;
esac
ffmpeg -y -v error "${IN[@]}" -i "$A" -filter_complex "[0:v]${VF},format=yuv420p[v]" -map "[v]" -map 1:a \
  -c:v libx264 -preset slow -crf 23 -maxrate 7M -bufsize 14M -profile:v high -g 48 -keyint_min 48 -sc_threshold 0 \
  -c:a aac -b:a 160k -shortest -movflags +faststart "/tmp/${SLUG}_full.mp4"
ffmpeg -y -v error -i "/tmp/${SLUG}_full.mp4" -c copy -f hls -hls_time 4 -hls_playlist_type vod -hls_segment_filename "$OUT/s_%03d.ts" "$OUT/index.m3u8"
case "$SLUG" in lights-on) PT=58.8;; ninety-nine-miles) PT=153;; louder-than-the-music) PT=90;; last-time) PT=80;; *) PT=52;; esac
ffmpeg -y -v error -ss $PT -i "/tmp/${SLUG}_full.mp4" -frames:v 1 -vf scale=960:-2 -q:v 3 "$OUT/poster.jpg"
du -sh "$OUT" | cut -f1; ls "$OUT"/*.ts | wc -l
