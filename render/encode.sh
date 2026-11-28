#!/usr/bin/env bash
# Encode all 10 rendered shot PNG sequences + subtle Inter HUD/slow-motion labels
# + black Inter-font End Card + synced 48 kHz -16 LUFS stereo soundtrack into ONE H.264 MP4.
set -euo pipefail

PROFILE="${1:-final}"
OUT_MP4="${2:-out/dark_factory_smartphone_line_4k60.mp4}"
AUDIO_WAV="${3:-out/soundtrack.wav}"
TARGET_W="${4:-3840}"
TARGET_H="${5:-2160}"
TARGET_FPS="${6:-60}"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
mkdir -p "$(dirname "$OUT_MP4")" tmp/clips

FONT_REG="/usr/share/fonts/opentype/inter/Inter-Regular.otf"
FONT_SEMI="/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
if [[ ! -f "$FONT_SEMI" ]]; then
  FONT_SEMI="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
  FONT_REG="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
fi

# Per-shot metadata: shot_id | input_fps | hud_title | slowmo_label_filter
SHOT_SPECS=(
  "01|30|LINE 06 · LIGHTS-OUT HALL|"
  "02|30|STAGE 01 · SOLDER PASTE & 3D SPI|"
  "03|60|STAGE 01 · 96,000 CPH PLACEMENT|drawtext=fontfile=${FONT_SEMI}:text='8x SLOW MOTION':x=w-tw-64:y=64:fontsize=h/28:fontcolor=white@0.88:enable='gte(t,2.5)'"
  "04|60|STAGE 01 · SAC305 REFLOW & AOI|drawtext=fontfile=${FONT_SEMI}:text='4x SLOW MOTION':x=w-tw-64:y=64:fontsize=h/28:fontcolor=white@0.88"
  "05|30|STAGE 02 · 40-SLOT BOARD TEST|"
  "06|60|STAGE 04 · HERO ROBOTIC ASSEMBLY|drawtext=fontfile=${FONT_SEMI}:text='4x SLOW MOTION · ≤10 N FORCE CTRL':x=w-tw-64:y=64:fontsize=h/28:fontcolor=white@0.88:enable='between(t,1.8,4.2)'"
  "07|30|STAGE 05 · IP68 LEAK & DOME AOI|"
  "08|30|STAGE 06 · 49-STATION FINAL TEST|"
  "09|30|STAGE 07 · 2,460-UNIT AGING CHAMBER|"
  "10|30|STAGE 07 · PACKAGING & 6.0 s LINE EXIT|"
)

CONCAT_LIST="tmp/clips/concat.txt"
: > "$CONCAT_LIST"

for entry in "${SHOT_SPECS[@]}"; do
  IFS='|' read -r sid default_fps title extra_dt <<< "$entry"
  sdir="frames/${PROFILE}/shot_${sid}"
  if [[ ! -d "$sdir" ]]; then
    echo "ERROR: missing frame directory $sdir" >&2
    exit 1
  fi
  n_png=$(ls -1 "$sdir"/frame_*.png 2>/dev/null | wc -l)
  if [[ "$n_png" -eq 0 ]]; then
    echo "ERROR: no PNG frames found in $sdir" >&2
    exit 1
  fi

  # Detect actual shot fps from frame count / spec duration
  # Exact-integer cadence to TARGET_FPS (zero optical-flow morphing/warping),
  # exact shot_dur via tpad clone guard so total runtime matches audio to 0.000 s,
  # crisp Lanczos 4K upscale + subtle vignette + subtle 1-unit film grain + Inter HUD
  shot_dur=$(python3 -c "from spec.loader import get_shot; print(get_shot(int('$sid'))['duration_s'])")
  in_fps=$(python3 -c "print(f'{$n_png / float($shot_dur):.6f}')")
  vf="fps=${TARGET_FPS},tpad=stop_mode=clone:stop_duration=0.5,scale=${TARGET_W}:${TARGET_H}:flags=lanczos"
  vf="${vf},vignette=angle=PI/7,noise=alls=1:allf=t+u"
  vf="${vf},drawtext=fontfile=${FONT_SEMI}:text='${title}':x=64:y=h-th-54:fontsize=h/40:fontcolor=white@0.72"
  vf="${vf},drawtext=fontfile=${FONT_REG}:text='TAKT 6.0 s':x=w-tw-64:y=h-th-54:fontsize=h/42:fontcolor=0x7ad8f5@0.72"
  if [[ -n "$extra_dt" ]]; then
    vf="${vf},${extra_dt}"
  fi
  # Subtle fade-in on Shot 01, fade-out on Shot 10
  if [[ "$sid" == "01" ]]; then
    vf="${vf},fade=t=in:st=0:d=0.45"
  fi
  if [[ "$sid" == "10" ]]; then
    fade_st=$(python3 -c "print(max(0.0, float($shot_dur) - 0.55))")
    vf="${vf},fade=t=out:st=${fade_st}:d=0.55"
  fi

  clip="tmp/clips/shot_${sid}.mp4"
  if [[ -f "$clip" ]] && ffprobe -v error "$clip" >/dev/null 2>&1; then
    echo "file '${REPO_ROOT}/${clip}'" >> "$CONCAT_LIST"
    echo "[encode] shot ${sid} already encoded — skipped"
    continue
  fi
  ffmpeg -y -hide_banner -loglevel error \
    -framerate "${in_fps}" -i "${sdir}/frame_%05d.png" \
    -vf "${vf}" -t "${shot_dur}" -r "${TARGET_FPS}" \
    -c:v libx264 -preset fast -crf 17 -pix_fmt yuv420p -video_track_timescale 60000 \
    "${clip}.part.mp4" && mv "${clip}.part.mp4" "$clip"
  actual_dur=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$clip")
  echo "file '${REPO_ROOT}/${clip}'" >> "$CONCAT_LIST"
  echo "[encode] shot ${sid} (${n_png} frames @ ${in_fps} fps -> ${TARGET_W}x${TARGET_H}@${TARGET_FPS}fps, dur=${actual_dur}s) OK"
done

# Generate 2.0 s End Card: black background, clean Inter white text, large numbers + small labels, gentle fade in & out, ZERO logos
END_CLIP="tmp/clips/end_card.mp4"
ffmpeg -y -hide_banner -loglevel error \
  -f lavfi -i "color=c=black:s=${TARGET_W}x${TARGET_H}:r=${TARGET_FPS}:d=2.0" \
  -vf "\
drawtext=fontfile=${FONT_SEMI}:text='310 m':x=(w*0.24)-tw/2:y=(h*0.44)-th/2:fontsize=h/11:fontcolor=white,\
drawtext=fontfile=${FONT_REG}:text='PRODUCTION LINE':x=(w*0.24)-tw/2:y=(h*0.54)-th/2:fontsize=h/42:fontcolor=white@0.68,\
drawtext=fontfile=${FONT_SEMI}:text='600 / h':x=(w*0.50)-tw/2:y=(h*0.44)-th/2:fontsize=h/11:fontcolor=white,\
drawtext=fontfile=${FONT_REG}:text='PHONES PER HOUR':x=(w*0.50)-tw/2:y=(h*0.54)-th/2:fontsize=h/42:fontcolor=white@0.68,\
drawtext=fontfile=${FONT_SEMI}:text='6.0 s':x=(w*0.76)-tw/2:y=(h*0.44)-th/2:fontsize=h/11:fontcolor=white,\
drawtext=fontfile=${FONT_REG}:text='ONE PHONE EVERY 6 SECONDS':x=(w*0.76)-tw/2:y=(h*0.54)-th/2:fontsize=h/42:fontcolor=white@0.68,\
fade=t=in:st=0:d=0.45,fade=t=out:st=1.45:d=0.55" \
  -r "${TARGET_FPS}" -c:v libx264 -preset fast -crf 17 -pix_fmt yuv420p -video_track_timescale 60000 \
  "$END_CLIP"
echo "file '${REPO_ROOT}/${END_CLIP}'" >> "$CONCAT_LIST"

# Single-generation lossless video concat & mux with 48 kHz stereo -16 LUFS procedural soundtrack
ffmpeg -y -hide_banner -loglevel error \
  -f concat -safe 0 -i "$CONCAT_LIST" \
  -i "$AUDIO_WAV" \
  -map 0:v:0 -map 1:a:0 \
  -c:v copy -movflags +faststart \
  -c:a aac -b:a 256k -ar 48000 -ac 2 \
  -shortest \
  "$OUT_MP4"

echo "[encode] FINAL VIDEO READY -> $OUT_MP4"
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,sample_rate,channels -of default=noprint_wrappers=1 "$OUT_MP4"
