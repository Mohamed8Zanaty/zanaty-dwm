#!/bin/sh
set -e

cd "$HOME/Projects/zanaty-dwm/dwm"

make

exec xinit /usr/bin/env \
    -u WAYLAND_DISPLAY \
    XDG_SESSION_TYPE=x11 \
    "$PWD/../scripts/preview-session.sh" \
    -- /usr/bin/Xephyr :99 \
    -screen 1440x810 \
    -br \
    -noreset \
    -nolisten tcp \
    -title "ZANATY | dwm Preview"
