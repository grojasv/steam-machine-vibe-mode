#!/bin/bash
# Removes Vibe Mode. Asks before deleting your projects.
set -uo pipefail
NAME=${VIBE_NAME:-vibe-mode}; ROOT="$HOME/$NAME"
[ -f "$ROOT/config.json" ] || { echo "Vibe Mode isn't installed in $ROOT."; exit 1; }
UBUNTU_HOME=$(jq -r --arg d "$ROOT/home" '.home // $d' "$ROOT/config.json")
yes_() { local a=; [ -n "${VIBE_YES:-}" ] && return 0; read -rp "$1 [y/N] " a </dev/tty; [[ $a =~ ^[Yy] ]]; }

if [ -z "${VIBE_SKIP_STEAM:-}" ] && pgrep -x steam >/dev/null; then echo "Close Steam first (Desktop Mode: Steam > Exit), then run this again."; exit 1; fi
yes_ "Remove Vibe Mode, its Ubuntu space and the Steam shortcut?" || exit 0
systemctl --user disable --now "$NAME-panel" 2>/dev/null
systemctl --user stop "$NAME" 2>/dev/null
[ -n "${VIBE_SKIP_STEAM:-}" ] || python3 "$ROOT/app/steam_shortcut.py" remove
podman rm -f "$NAME" >/dev/null
rm -f "$HOME/.config/systemd/user/$NAME.service" "$HOME/.config/systemd/user/$NAME-panel.service"
systemctl --user daemon-reload; systemctl --user reset-failed "$NAME" 2>/dev/null
[ "$(jq -r .linger_before "$ROOT/config.json")" = yes ] || loginctl disable-linger
rm -rf "$HOME/.var/app/com.google.Chrome/data/$NAME-screen"

echo; echo "Your projects, chats and sign-ins are still in $UBUNTU_HOME."
if yes_ "Delete them too? Anything you didn't push to GitHub is lost."; then podman unshare rm -rf "$UBUNTU_HOME" "$ROOT"; echo "Everything is gone."
else echo "Kept. Installing again will use them."; fi
echo "Still there: Google Chrome (you may use it), the downloaded Ubuntu image, and Steam's sleep setting."
