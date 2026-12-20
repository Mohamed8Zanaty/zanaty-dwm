#!/bin/bash
# Emerald Z / dwm only
set -u
[[ ${XDG_SESSION_TYPE:-} == x11 && ${XDG_CURRENT_DESKTOP:-} == dwm ]] || exit 1
dir="$HOME/Projects/zanaty-dwm/scripts"
exec 9>"${XDG_RUNTIME_DIR:?}/zanaty-lock-${DISPLAY//\//_}.pid"
flock -n 9 || exit 0
elogind-inhibit --what=handle-lid-switch --who=Zanaty-DWM --why=Lock-only --mode=block tail --pid=$$ -f /dev/null 9>&- &
# Session-only. Avoid adding an idle timeout to this lid-lock setup.
xset s off
xss-lock --transfer-sleep-lock -- "$dir/emerald-lock.sh" foreground 9>&- &
child=$!
trap 'kill "$child" 2>/dev/null || true' EXIT
trap 'exit' HUP INT TERM
shopt -s nullglob
lids=(/proc/acpi/button/lid/*/state)
if (( ${#lids[@]} )); then
    prev=open
    while kill -0 "$child" 2>/dev/null; do
        state=open
        for lid in "${lids[@]}"; do
            if read -r _ value < "$lid" && [[ $value == closed ]]; then state=closed; fi
        done
        if [[ $state == closed && $prev == open ]]; then
            xset s activate 9>&-
        fi
        prev=$state
        sleep 1 9>&-
    done
else
    echo "No readable ACPI lid file. Only elogind sleep/lock events are available." >&2
fi
wait "$child"
notify-send -u critical "Zanaty lock" "Automatic lock stopped. Check zanaty-lid.log in your runtime directory." 9>&- || :
