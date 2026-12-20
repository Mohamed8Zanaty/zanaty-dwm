#!/bin/sh

ROOT="$HOME/Projects/zanaty-dwm"

WALL=$(find "$ROOT/wallpapers" -maxdepth 1 -type f \
    \( -iname '*.png' -o -iname '*.jpg' \
    -o -iname '*.jpeg' -o -iname '*.webp' \) \
    -print -quit)

if [ -n "$WALL" ]; then
    feh --no-fehbg --bg-fill "$WALL"
fi

picom --config "$ROOT/config/picom/picom.conf" &
PICOM_PID=$!

"$ROOT/scripts/status.sh" &
STATUS_PID=$!

trap 'kill "$STATUS_PID" "$PICOM_PID" 2>/dev/null || true' EXIT

"$ROOT/dwm/dwm"
