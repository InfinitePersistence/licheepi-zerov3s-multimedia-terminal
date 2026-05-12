#!/usr/bin/env bash
set -u
shopt -s nullglob nocaseglob

SIZE="${1:-240}"
SRC_DIR="${2:-.}"
OUT_DIR="${3:-ready}"

if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "error: ffmpeg not found" >&2
    exit 1
fi

mkdir -p "$OUT_DIR"

count=0
failed=0

for input in \
    "$SRC_DIR"/*.jpg \
    "$SRC_DIR"/*.jpeg \
    "$SRC_DIR"/*.png \
    "$SRC_DIR"/*.bmp \
    "$SRC_DIR"/*.webp
do
    [ -f "$input" ] || continue

    name=$(basename -- "$input")
    stem=${name%.*}
    output="$OUT_DIR/$stem.jpg"

    echo "cover: $input -> $output"
    if ffmpeg -hide_banner -loglevel error -y \
        -i "$input" \
        -vf "scale=${SIZE}:${SIZE}:force_original_aspect_ratio=increase,crop=${SIZE}:${SIZE},format=yuvj420p" \
        -frames:v 1 \
        "$output"; then
        count=$((count + 1))
    else
        echo "warn: failed to convert: $input" >&2
        failed=$((failed + 1))
    fi
done

echo "done. converted: $count, failed: $failed, output directory: $OUT_DIR"

if [ "$failed" -ne 0 ]; then
    exit 1
fi
