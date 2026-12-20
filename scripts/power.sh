#!/usr/bin/env bash
# Zanaty dwm power menu v1
set -u
root="$HOME/Projects/zanaty-dwm"
theme="$root/config/rofi/emerald.rasi"
mode=${1:-menu}
case "$mode" in menu|lock|--preview) ;; *) exit 2 ;; esac

fail() {
    echo "$1" >&2
    notify-send -u critical "Zanaty · Power" "$1" 2>/dev/null || :
    exit 1
}
if [[ "$mode" != --preview ]]; then
    [[ ${XDG_CURRENT_DESKTOP:-} == dwm && ${XDG_SESSION_TYPE:-} == x11 ]] ||
        fail "Open this menu from the Zanaty dwm X11 session."
fi
lock_screen() {
    "$root/scripts/emerald-lock.sh" manual || fail "Lock failed. Sleep cancelled."
}
if [[ "$mode" == lock ]]; then lock_screen; exit 0; fi

choose() {
    local title="$1"
    shift
    printf '%s\n' "$@" | rofi -dmenu -i -no-custom -no-auto-select -format s \
        -p "$title" -theme "$theme" -theme-str "window { width: 410px; } listview { lines: $#; } entry { placeholder: \"Choose…\"; }"
}
heading='Z  /  POWER'
[[ "$mode" != --preview ]] || heading='Z  /  PREVIEW'
item=$(choose "$heading" '   Lock' '   Sleep' '   Log out' '   Restart' '   Shut down') || exit 0
case "$item" in
    *'   Lock') action=lock ;;
    *'   Sleep') action=suspend ;;
    *'   Log out') action=logout ;;
    *'   Restart') action=reboot ;;
    *'   Shut down') action=poweroff ;;
    *) exit 0 ;;
esac
if [[ "$action" != lock ]]; then
    confirm="Confirm · $item"
    answer=$(choose 'Z  /  CONFIRM' 'Cancel' "$confirm") || exit 0
    [[ "$answer" == "$confirm" ]] || exit 0
fi
if [[ "$mode" == --preview ]]; then echo "Preview only: $action"; exit 0; fi
case "$action" in
    lock) lock_screen ;;
    suspend) lock_screen && loginctl suspend || fail "Suspend failed. Check elogind permissions." ;;
    logout) xdotool key --clearmodifiers super+shift+q || fail "Could not send the dwm quit shortcut." ;;
    reboot|poweroff) loginctl "$action" || fail "Power action failed. Check elogind and polkit." ;;
esac
