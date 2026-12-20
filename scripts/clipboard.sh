#!/bin/sh

exec copyq eval -- '
var theme = str(env("HOME")) +
    "/Projects/zanaty-dwm/config/rofi/emerald.rasi";

var items = [];
var lines = [];
var count = Math.min(size(), 50);

for (var i = 0; i < count; i++) {
    var item = getItem(i);
    var text = "";
    var icon = "";

    if ("text/plain" in item) {
        text = str(item["text/plain"]);

        if (/^https?:\/\//i.test(text))
            icon = "";
        else if (text.indexOf("\n") !== -1)
            icon = "";

        text = text.replace(/\s+/g, " ").trim();

        if (text.length > 120)
            text = text.substring(0, 120) + "…";
    } else {
        for (var format in item) {
            if (/^image\//.test(format)) {
                text = "Image";
                icon = "";
                break;
            }
        }
    }

    if (!text)
        continue;

    items.push(item);
    lines.push("  " + icon + "   " + text.replace(/\x00/g, ""));
}

if (lines.length === 0) {
    execute("notify-send", "Clipboard", "History is empty");
} else {
    var result = execute(
        "rofi",
        "-dmenu",
        "-i",
        "-no-custom",
        "-format", "i",
        "-p", "  Clipboard",
        "-theme", theme,
        "-theme-str", "listview { lines: 8; columns: 1; }",
        null,
        lines.join("\n") + "\n"
    );

    if (result && result.exit_code === 0) {
        var index = parseInt(str(result.stdout), 10);
        if (index >= 0 && index < items.length)
            copy(items[index]);
    }
}
'
