# How it works

```
Phone or computer ── T3 Connect ──▶ T3 Code server + agents   (Ubuntu, in a Distrobox container)
                                          ▲ starts and stops
TV: Steam shortcut ──▶ Chrome, full screen ──▶ controller     (SteamOS, 127.0.0.1 only)
```

| What | Where |
|---|---|
| The app | `~/vibe-mode/app` |
| Ubuntu's home: projects, chats, sign-ins | `~/vibe-mode/home`, or the folder you give the installer in `VIBE_HOME` |
| Agents and T3 Code | `vibe-mode.service` (systemd, your user). Only the app starts it |
| Controller: TV screen, timer, sleep | `vibe-mode-panel.service`, always on, very small. `app/panel.py`, no dependencies |
| Steam shortcut and artwork | `app/steam_shortcut.py`. It saves a copy of Steam's `shortcuts.vdf` before changing it |

## What it changes in SteamOS
- Two systemd user services, and "linger", so agents survive the switch between Desktop and Gaming Mode.
- One Steam shortcut with artwork.
- Google Chrome from Flathub, if you don't have it. It only draws the TV screen.

Nothing is written to the read-only system, so SteamOS updates should leave it alone.

## When it sleeps
Only after a timer ends. Not if a game or another Steam shortcut is open, not in the 30 minutes after someone woke the machine, and never when you turn it off by hand. Those rules are in `sleep_machine()` and tested in `test/test_panel.py`.

A sleeping machine can't be reached from your phone. Wake it at the machine first.

## Good to know
- **The controller** is read directly from Linux (`app/gamepad.py`) and passed to the screen, because Chrome in its sandbox doesn't find Steam's controller. It only opens devices with an A button, never your keyboard, and ignores them unless Vibe Mode is in front.
- **The window list** comes from T3 Code's own database, because T3 has no command that lists projects. If a T3 update changes it, the screen shows the git folders in `~/vibe-mode/home/projects` instead.
- **GitHub's sign-in is saved in a file** in Ubuntu's home, readable only by your user. The desktop's password wallet is locked in Gaming Mode.
- **Open a terminal in Ubuntu:** `distrobox enter vibe-mode`, in Desktop Mode.
- **Logs:** `journalctl --user -u vibe-mode -u vibe-mode-panel`
- **If agents need a web browser,** in the Ubuntu terminal:
  ```bash
  sudo env "PATH=$PATH" ~/.local/bin/t3 browser setup --base-dir ~/.t3
  curl -fsSLo /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb && sudo apt-get install -y /tmp/chrome.deb
  ```

## Work on it
You don't need a Steam Machine for the TV screen:

```bash
python3 docs/fake.py on    # or off, bye, sched, time, empty, many, failed. Then open http://127.0.0.1:47990
python3 test/test_shortcut.py
python3 test/test_projects.py
python3 test/test_panel.py # Linux only, like test_gamepad.py
docs/pictures.sh           # rebuilds the artwork and README pictures (Mac with Chrome)
```

To try the installer next to a real setup, give it another name and ports:

```bash
VIBE_NAME=vibe-mode-test VIBE_PORT=47801 VIBE_T3_PORT=3774 VIBE_SKIP_STEAM=1 ./install.sh
VIBE_NAME=vibe-mode-test VIBE_SKIP_STEAM=1 ./uninstall.sh
```
