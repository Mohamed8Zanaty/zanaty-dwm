#!/bin/bash
# Emerald OSD v1
dir="$HOME/Projects/zanaty-dwm/scripts"
case "${1:-}" in
  vol-up|vol-down|mute|mic|bright-up|bright-down) ;;
  *) exec "$dir/media-before-osd.sh" "$@" ;;
esac
"$dir/media-before-osd.sh" "$@" || exit $?
if [[ ${XDG_CURRENT_DESKTOP:-dwm} == dwm && -n ${DISPLAY:-} ]]; then
    python3 "$dir/emerald-osd.py" --show "$1" </dev/null >/dev/null 2>>"${XDG_RUNTIME_DIR:-$HOME}/emerald-osd.log" &
fi
exit 0
