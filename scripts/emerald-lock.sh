#!/bin/sh
# Emerald Z / X11
set -eu
case "$1" in
  manual) set -- ;;
  foreground) set -- --nofork ;;
  *) exit 2 ;;
esac
export LC_TIME=C
locker=$(command -v i3lock-color || command -v i3lock)
exec "$locker" "$@" -e -c 080d0c \
  --clock --force-clock --indicator \
  --greeter-text='< Z />' --greeter-font='JetBrainsMono Nerd Font' \
  --greeter-color=00dfa2ff --greeter-size=38 --greeter-pos='x+w/2:y+h/2-124' \
  --time-str='%H:%M' --time-size=92 --time-color=edfffaff \
  --time-font='JetBrainsMono Nerd Font' --time-pos='x+w/2:y+h/2-4' \
  --date-str='%A  ·  %d %B %Y' --date-size=20 --date-color=90bbafff \
  --date-font='JetBrainsMono Nerd Font' --date-pos='x+w/2:y+h/2+48' \
  --ind-pos='x+w/2:y+h/2+158' --radius=55 --ring-width=3 \
  --line-color=00000000 --inside-color=0d1d19ff --ring-color=1f6552ff \
  --keyhl-color=00dfa2ff --bshl-color=ffcb6bff \
  --insidever-color=10362cff --ringver-color=00dfa2ff --verif-color=d8fff2ff \
  --insidewrong-color=381820ff --ringwrong-color=ff5370ff --wrong-color=ffd6ddff \
  --verif-text='Checking' --wrong-text='Retry' --verif-size=16 --wrong-size=16
