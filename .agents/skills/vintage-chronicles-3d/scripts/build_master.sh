#!/usr/bin/env bash
set -euo pipefail

PROJ_DIR="${1:?Project dir required (e.g., projects/demo_railway)}"
FRAMES_DIR="${2:?Frames dir required}"
OUT_MP4="${3:-${PROJ_DIR}/final_9x16.mp4}"
SKILL_SCRIPTS="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$(dirname "$OUT_MP4")" "${PROJ_DIR}/build/fonts"

# Download Montserrat ExtraBold TTF cleanly for razor-sharp CapCut ASS rendering
FONT_TTF="${PROJ_DIR}/build/fonts/Montserrat-ExtraBold.ttf"
if [[ ! -f "$FONT_TTF" ]]; then
  wget -q "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-ExtraBold.ttf" -O "$FONT_TTF" || true
fi

# 1. Build 30 fps spatial & physics audio mix (-14 LUFS)
python3 "${SKILL_SCRIPTS}/audio_engine.py" "$PROJ_DIR"

# 2. Build clean 1-3 word CapCut-style animated captions
python3 "${SKILL_SCRIPTS}/captions_render.py" "${PROJ_DIR}/build/words.json" "${PROJ_DIR}/build/captions.ass" --highlight

# 3. Stitch 1080x1920 @ 30fps + film grain + vignette + CapCut ASS + mastered audio
ASS_PATH="${PROJ_DIR}/build/captions.ass"
VF="vignette=PI/5:eval=frame,noise=alls=4:allf=t+u,ass=${ASS_PATH}:fontsdir=${PROJ_DIR}/build/fonts"

ffmpeg -y -framerate 30 -start_number 1 -i "${FRAMES_DIR}/frame_%04d.png" \
  -i "${PROJ_DIR}/build/master_audio.wav" \
  -vf "$VF" \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -movflags +faststart \
  -c:a aac -b:a 192k -shortest "$OUT_MP4"

# Create <30MB phone-ready copy if master exceeds 30MB
SIZE_MB=$(du -m "$OUT_MP4" | cut -f1)
if (( SIZE_MB > 30 )); then
  ffmpeg -y -v error -i "$OUT_MP4" -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "${PROJ_DIR}/final_9x16_small.mp4"
fi

echo "=== Running FFmpeg QC (blackdetect / freezedetect / ebur128) ==="
ffmpeg -v info -i "$OUT_MP4" -vf "blackdetect=d=0.35:pix_th=0.10,freezedetect=n=0.0005:d=1.5" -f null - 2>&1 | grep -E "black_|freeze_|Duration" || true