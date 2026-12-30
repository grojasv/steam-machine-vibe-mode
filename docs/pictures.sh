#!/bin/bash
# Rebuilds the Steam artwork and README pictures (Mac with Google Chrome).
cd "$(dirname "$0")"; T=$(mktemp -d)
shot() { perl -e 'alarm 30; exec @ARGV' "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --force-prefers-reduced-motion --user-data-dir="$T" --allow-file-access-from-files --hide-scrollbars --timeout=4000 --window-size="$1" --screenshot="$2" "$3" >/dev/null 2>&1; echo "$2"; }
shot 600,900   ../app/art/portrait.png  "file://$PWD/art.html#p"
shot 920,430   ../app/art/landscape.png "file://$PWD/art.html#g"
shot 1920,620  ../app/art/hero.png      "file://$PWD/art.html#h"
shot 256,256   ../app/art/icon.png      "file://$PWD/art.html#i"
for phase in on off sched; do
  python3 fake.py $phase 47990 & F=$!; sleep 1; shot 1600,900 "screen-$phase.png" "http://127.0.0.1:47990/"; kill $F; wait $F 2>/dev/null
done; rm -rf "$T"
