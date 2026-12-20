#!/bin/sh

ROOT="$HOME/Projects/zanaty-dwm"

export XDG_CURRENT_DESKTOP=dwm
export XDG_SESSION_DESKTOP=dwm
export XDG_SESSION_TYPE=x11

# Emerald Midnight toolkit settings
export XDG_DATA_DIRS="$ROOT/config/emerald-midnight/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
export QT_QPA_PLATFORMTHEME=qt5ct
export QT_STYLE_OVERRIDE=Fusion
export GTK_THEME=EmeraldMidnight
export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"
# Emerald Dolphin
export PATH="$ROOT/config/emerald-midnight/bin:$PATH"


if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
    exec dbus-run-session -- "$0"
fi

# Keyboard
setxkbmap -layout us,eg -option '' \
    -option grp:alt_shift_toggle

# Audio
PW_PID=""
if ! wpctl status >/dev/null 2>&1; then
    pipewire &
    PW_PID=$!
fi

# Wallpaper
WALL=$(find "$ROOT/wallpapers" -maxdepth 1 -type f \
    \( -iname '*.png' -o -iname '*.jpg' \
    -o -iname '*.jpeg' -o -iname '*.webp' \) \
    -print -quit)

if [ -n "$WALL" ]; then
    "$ROOT/scripts/emerald-wallpaper.py" --apply || feh --no-fehbg --bg-fill "$WALL"
fi

# Compositor
picom --config "$ROOT/config/picom/picom.conf" &
PICOM_PID=$!

# Clipboard Manager
copyq &

# Notifications
dunst -config "$ROOT/config/dunst/dunstrc" &
DUNST_PID=$!

# Status bar
"$ROOT/scripts/status.sh" &
STATUS_PID=$!

# Cleanup
cleanup() {
    if [ -n "${LID_PID:-}" ]; then kill "$LID_PID" 2>/dev/null || :; fi
    kill "$DUNST_PID" 2>/dev/null
    kill "$STATUS_PID" "$PICOM_PID" 2>/dev/null
    if [ -n "$PW_PID" ]; then
        kill "$PW_PID" 2>/dev/null
    fi
}

trap cleanup EXIT

cd "$HOME"

# Emerald Z lid + suspend lock
"$ROOT/scripts/lid-lock.sh" >> "$XDG_RUNTIME_DIR/zanaty-lid.log" 2>&1 &
LID_PID=$!

# Window manager

# Emerald touchpad only
(
    tp='DELL0949:00 04F3:30CB Touchpad'
    prop() { name="$1"; shift; xinput set-prop "$tp" "libinput $name" "$@"; }
    prop "Tapping Enabled" 1
    prop "Tapping Button Mapping Enabled" 1 0
    prop "Tapping Drag Enabled" 1
    prop "Disable While Typing Enabled" 1
    prop "Scroll Method Enabled" 1 0 0
    prop "Accel Speed" 0.25
    prop "Natural Scrolling Enabled" 1
) 2>>"${XDG_RUNTIME_DIR:-$HOME}/emerald-touchpad.log" || :

"$ROOT/dwm/dwm"
