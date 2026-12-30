#!/bin/bash
# What the Steam shortcut runs: the Vibe Mode screen, full screen.
unset LD_PRELOAD LD_LIBRARY_PATH
ROOT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
NAME=$(jq -r .name "$ROOT/config.json"); URL="http://127.0.0.1:$(jq -r .port "$ROOT/config.json")/"
systemctl --user start "$NAME-panel.service"
for _ in 1 2 3 4 5 6 7 8 9 10; do curl -s -o /dev/null -m1 "$URL" && break; sleep .5; done
exec flatpak run --branch=stable com.google.Chrome --user-data-dir="$HOME/.var/app/com.google.Chrome/data/$NAME-screen" \
  --no-first-run --no-default-browser-check --password-store=basic --kiosk --app="$URL"
