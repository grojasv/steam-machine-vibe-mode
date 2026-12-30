#!/bin/bash
# Vibe Mode installer for SteamOS. Run it in Desktop Mode, in Konsole, as your normal user:
#   curl -fsSL https://raw.githubusercontent.com/grojasv/steam-machine-vibe-mode/main/install.sh | bash
# Safe to run again: it updates the app and skips what is already there. Undo everything with uninstall.sh.
set -euo pipefail

REPO=grojasv/steam-machine-vibe-mode
NAME=${VIBE_NAME:-vibe-mode}               # also the name of the container and the services
PORT=${VIBE_PORT:-47800} T3_PORT=${VIBE_T3_PORT:-3773}
ROOT="$HOME/$NAME"
CONFIG="$ROOT/config.json"
# Ubuntu's home. VIBE_HOME=/some/folder uses one you already have, and is remembered.
UBUNTU_HOME=${VIBE_HOME:-$(jq -r '.home // empty' "$CONFIG" 2>/dev/null || true)}; UBUNTU_HOME=${UBUNTU_HOME:-$ROOT/home}
UNITS="$HOME/.config/systemd/user"
export DBX_CONTAINER_MANAGER=podman

say()  { printf '\n\033[1;33m▸ %s\033[0m\n' "$*"; }
note() { printf '  %s\n' "$*"; }
die()  { printf '\n\033[1;31m✗ %s\033[0m\n' "$*" >&2; exit 1; }
# Questions read from the terminal, because with "curl | bash" stdin is this script. VIBE_YES=1 accepts every default.
ask()  { local a=; [ -n "${VIBE_YES:-}" ] || read -rp "  $1 [Y/n] " a </dev/tty; [[ ! $a =~ ^[Nn] ]]; }
ubuntu() { distrobox enter "$NAME" -- bash -c "export PATH=\"\$HOME/.local/bin:\$PATH\"; cd; $1"; }
ubuntu_tty() { ubuntu "$1" </dev/tty; }

check() {
  [ "$(id -u)" != 0 ] || die "Run this as your normal user, without sudo."
  grep -q '^ID=steamos' /etc/os-release || die "This is made for SteamOS."
  for c in distrobox podman flatpak jq curl python3; do command -v $c >/dev/null || die "$c is missing. Update SteamOS and try again."; done
  [ -n "${VIBE_YES:-}" ] || { : </dev/tty; } 2>/dev/null || die "Run this in a terminal (Konsole, in Desktop Mode)."
  [ "$(df --output=avail -BG "$HOME" | tail -1 | tr -dc 0-9)" -ge 10 ] || die "You need at least 10 GB free."
}

copy_app() {
  say "Copying Vibe Mode to $ROOT"
  local here src tmp
  here=$(cd "$(dirname "${BASH_SOURCE[0]:-/nowhere}")" 2>/dev/null && pwd || true)
  if [ -f "$here/app/panel.py" ]; then src=$here
  else
    tmp=$(mktemp -d); curl -fsSL "${VIBE_TARBALL:-https://github.com/$REPO/archive/refs/heads/main.tar.gz}" | tar -xz -C "$tmp" --strip-components=1; src=$tmp
  fi
  mkdir -p "$ROOT" "$UBUNTU_HOME/projects"
  if [ "$src" != "$ROOT" ]; then rm -rf "$ROOT/app"; cp -r "$src/app" "$src/uninstall.sh" "$ROOT/"; fi
  chmod +x "$ROOT"/app/*.sh "$ROOT/uninstall.sh"
  [ -z "${tmp:-}" ] || rm -rf "$tmp"
  local linger; linger=$(jq -r '.linger_before // empty' "$CONFIG" 2>/dev/null || true)
  [ -n "$linger" ] || linger=$(loginctl show-user "$USER" -p Linger --value 2>/dev/null || echo no)
  jq -n --arg n "$NAME" --argjson p "$PORT" --argjson t "$T3_PORT" --arg l "$linger" --arg h "$UBUNTU_HOME" '{name:$n,port:$p,t3_port:$t,home:$h,linger_before:$l}' > "$CONFIG"
}

install_chrome() {   # only draws the TV screen
  flatpak info com.google.Chrome >/dev/null 2>&1 && return
  say "Installing Google Chrome, which shows the TV screen"
  flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
  flatpak install --user -y flathub com.google.Chrome
}

make_ubuntu() {
  if ! podman container exists "$NAME"; then
    say "Creating the Ubuntu space where the agents live (a few minutes)"
    distrobox create --yes --no-entry --name "$NAME" --image docker.io/library/ubuntu:24.04 --home "$UBUNTU_HOME"
  fi
  say "Installing T3 Code and tools in Ubuntu"
  ubuntu 'set -e
    export DEBIAN_FRONTEND=noninteractive
    sudo apt-get update -qq
    sudo -E apt-get install -y -qq ca-certificates curl git gh unzip xz-utils build-essential python3 python3-venv jq >/dev/null
    command -v t3 >/dev/null || curl -fsSL https://t3.codes/install.sh | sh
    if ! command -v node >/dev/null; then
      v=$(curl -fsSL https://nodejs.org/dist/index.json | jq -r "[.[]|select(.lts)][0].version"); f=node-$v-linux-x64.tar.xz; t=$(mktemp -d)
      curl -fsSL -o "$t/$f" "https://nodejs.org/dist/$v/$f"
      (cd "$t" && curl -fsSL "https://nodejs.org/dist/$v/SHASUMS256.txt" | grep " $f\$" | sha256sum -c --quiet -)
      mkdir -p ~/.local/node ~/.local/bin; tar -xJf "$t/$f" -C ~/.local/node --strip-components=1; rm -rf "$t"
      ln -sf ../node/bin/node ../node/bin/npm ../node/bin/npx ~/.local/bin/
      npm config set prefix ~/.local
    fi
    printf "  %s, node %s\n" "$(t3 --version)" "$(node -v)"' </dev/null
}

install_agents() {
  say "Which agents do you want?"
  if ask "Claude Code?"; then
    ubuntu 'command -v claude >/dev/null || curl -fsSL https://claude.ai/install.sh | bash' </dev/null; CLAUDE=1; fi
  if ask "Codex?"; then
    ubuntu 'command -v codex >/dev/null || npm install -g --silent @openai/codex' </dev/null; CODEX=1; fi
}

make_services() {
  say "Adding the on/off switch"
  mkdir -p "$UNITS"
  cat > "$UNITS/$NAME.service" <<EOF
[Unit]
Description=Vibe Mode: T3 Code and your agents, in Ubuntu

[Service]
Environment=DBX_CONTAINER_MANAGER=podman PATH=/usr/local/bin:/usr/bin:/bin
ExecStart=/usr/bin/distrobox enter -T $NAME -- $ROOT/app/serve.sh $T3_PORT
ExecStop=/usr/bin/podman stop -t 3 $NAME
TimeoutStopSec=20
SuccessExitStatus=1 137 143 255
Restart=on-failure
RestartSec=5
EOF
  cat > "$UNITS/$NAME-panel.service" <<EOF
[Unit]
Description=Vibe Mode controller (TV screen and schedule)

[Service]
ExecStart=/usr/bin/python3 -I $ROOT/app/panel.py
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
EOF
  loginctl enable-linger          # keeps agents running when you switch between Desktop and Gaming Mode
  systemctl --user daemon-reload
  systemctl --user enable -q "$NAME-panel"
  systemctl --user restart "$NAME-panel"
}

sign_in() {
  [ -z "${VIBE_YES:-}" ] || { note "Skipped signing in (VIBE_YES)."; return; }
  say "Signing in. Each step shows a link you can open here or on your phone."
  if ubuntu 't3 connect status --json 2>/dev/null | jq -e .linked >/dev/null' </dev/null; then note "T3 Connect: already set up"
  elif ask "Sign in to T3 Connect? It lets your phone and computer reach this machine."; then
    note "Say yes if it asks to download the relay client."
    ubuntu_tty 't3 connect link --headless' || note "That didn't work. You can run the installer again later."; fi
  if [ -n "${CLAUDE:-}" ]; then
    if ubuntu 'claude auth status >/dev/null 2>&1' </dev/null; then note "Claude: already signed in"
    else ubuntu_tty 'claude auth login' || note "Claude isn't signed in yet. Run the installer again to retry."; fi; fi
  if [ -n "${CODEX:-}" ]; then
    if ubuntu 'codex login status >/dev/null 2>&1' </dev/null; then note "Codex: already signed in"
    else ubuntu_tty 'codex login --device-auth' || note "Codex isn't signed in yet. Run the installer again to retry."; fi; fi
  if ubuntu 'gh auth status >/dev/null 2>&1' </dev/null; then note "GitHub: already signed in"
  elif ask "Sign in to GitHub, so agents can get and push your projects?"; then
    # Saved in a file: the desktop's password wallet is locked in Gaming Mode.
    ubuntu_tty 'gh auth login --hostname github.com --web --git-protocol https --insecure-storage && gh auth setup-git' || note "GitHub isn't signed in yet. Run the installer again to retry."; fi
}

add_to_steam() {
  [ -z "${VIBE_SKIP_STEAM:-}" ] || return 0
  say "Adding Vibe Mode to your Steam library"
  pgrep -x gamescope-wl >/dev/null && die "Switch to Desktop Mode (Steam button > Power) and run this again."
  local was=
  if pgrep -x steam >/dev/null; then
    ask "Steam has to close for a moment. OK?" || { note "Skipped. Run the installer again when you're ready."; return; }
    was=1; steam -shutdown >/dev/null 2>&1 || true
    for _ in $(seq 30); do pgrep -x steam >/dev/null || break; sleep 1; done
    ! pgrep -x steam >/dev/null || die "Steam didn't close. Close it yourself and run this again."
  fi
  python3 "$ROOT/app/steam_shortcut.py" add
  [ -z "$was" ] || (setsid steam >/dev/null 2>&1 &)
}

main() {
  check; copy_app; install_chrome
  local on; on=$(systemctl --user is-active "$NAME" 2>/dev/null || true)
  make_ubuntu; install_agents; make_services; sign_in
  [ "$on" = active ] || podman stop -t 3 "$NAME" >/dev/null    # nothing runs until you turn it on
  add_to_steam
  say "Done."
  note "1. In Steam: Settings > Power, set sleep to Never, or Steam puts your agents to sleep."
  note "2. Go back to Gaming Mode and open Vibe Mode in your library (Non-Steam)."
  note "3. Turn it on, then open T3 Code on your phone or computer."
}
main "$@"
