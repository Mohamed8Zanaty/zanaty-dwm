#!/bin/bash
set -e
export LC_ALL=C

sink="@DEFAULT_AUDIO_SINK@"
mic="@DEFAULT_AUDIO_SOURCE@"
device="intel_backlight"

notify_bar() {
    return 0
}

case "$1" in
    vol-up)
        wpctl set-volume "$sink" 5%+ -l 1.0
        ;;
    vol-down)
        wpctl set-volume "$sink" 5%-
        ;;
    mute)
        wpctl set-mute "$sink" toggle
        ;;
    mic)
        wpctl set-mute "$mic" toggle
        if wpctl get-volume "$mic" | grep -q MUTED; then
            notify_bar "  Microphone Muted" 0
        else
            notify_bar "  Microphone On" 100
        fi
        exit 0
        ;;
    bright-up|bright-down)
        if [ "$1" = "bright-up" ]; then
            brightnessctl -d "$device" -q set +5%
        else
            brightnessctl -d "$device" --min-value=6000 -q set 5%-
        fi

        current=$(brightnessctl -d "$device" get)
        max=$(brightnessctl -d "$device" max)
        value=$((current * 100 / max))

        notify_bar "󰃠  Brightness  $value%" "$value"
        exit 0
        ;;
    *)
        exit 1
        ;;
esac

status=$(wpctl get-volume "$sink")
volume=$(awk '{printf "%.0f", $2*100}' <<< "$status")

if [[ "$status" == *MUTED* ]]; then
    notify_bar "󰖁  Muted" 0
else
    notify_bar "  Volume  $volume%" "$volume"
fi
