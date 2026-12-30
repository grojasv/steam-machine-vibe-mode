<p align="center"><img src="docs/mascot.svg" width="170" alt="Nox, a small cube with a night porter's cap, a lantern and a ring of keys"></p>

<h1 align="center">Vibe Mode</h1>

<p align="center">Gaming Mode. Desktop Mode. <b>Vibe Mode.</b><br>Your Steam Machine runs your coding agents while you're not playing.</p>

<p align="center">
  <a href="#install"><b>▶ Install</b></a>
  &nbsp;·&nbsp; SteamOS
  &nbsp;·&nbsp; Claude Code and Codex, through <a href="https://t3.codes">T3 Code</a>
  &nbsp;·&nbsp; experimental
</p>

<p align="center"><img src="docs/screen-on.png" width="820" alt="The TV screen: a building at night with a window per project. Some people sleep in bed, three work at a laptop, and in the big orange window someone raises a hand with Nox next to them. On the right: radio needs you, a QR code to answer on your phone, and the button to turn it off"></p>

A Steam Machine is a small, quiet computer that is already plugged in next to your TV, and most of the day nobody is playing on it.
Vibe Mode is an app in your Steam library that turns it into a home for your coding agents, and back into a console when you want to play.

You work from your phone or computer. The TV only shows who is awake, and **Nox, the night porter,** looks after the lights.

## What it does

- **One button, on the sofa.** Turn it on with the controller. Hold Ⓐ for a second to turn it off: everything stops at once, and the machine is all yours for the game.
- **Every project is a window.** Someone at a laptop: an agent is working. A raised hand: it needs an answer from you, and Nox goes there. Asleep in bed: all quiet.
- **Work from anywhere.** Open T3 Code on your phone or computer and talk to your agents. They keep going when you close the app on the TV.
- **Good night on time.** Stay on until you say so, for 2 hours, until 23:00 or until 08:00. At that time it gives working agents up to 30 minutes to finish, then puts the machine to sleep. Never in the middle of a game.
- **Tells you what isn't on GitHub yet,** plus memory, temperature and free space.
- **Leaves SteamOS alone.** The agents and their tools are installed in Ubuntu, inside a container. No password, no read-only mode to unlock, and one command removes it.

<p align="center">
  <img src="docs/screen-off.png" width="405" alt="Everything is off: everyone is asleep in bed, and so is Nox, below the Turn on button">
  <img src="docs/screen-sched.png" width="405" alt="Closing soon: waiting for the agents to finish before going to sleep">
</p>

## Install

You need a Steam Machine, 10 GB free, and an account for the agents you want. A keyboard helps.

1. Go to **Desktop Mode** (Steam button → Power → Switch to Desktop) and open **Konsole**.
2. Paste this:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/grojasv/steam-machine-vibe-mode/main/install.sh | bash
   ```

3. Answer its questions. It asks which agents you want, and you sign in to each one yourself, with a link you can also open on your phone.
4. In Steam, open **Settings → Power** and set sleep to **Never**. If you skip this, Steam puts your agents to sleep. From then on, the machine only sleeps when Vibe Mode's timer ends or when you tell it to.
5. Back in **Gaming Mode**, open **Vibe Mode** in your library, under Non-Steam.

Then open [T3 Code](https://app.t3.codes) on your phone or computer, with the same T3 account, and add your first project.

**Update:** paste the same command again. **Remove:** in Desktop Mode, close Steam and run `~/vibe-mode/uninstall.sh`. It asks before it deletes your projects.

## Before you install

- **It keeps things tidy. It is not a security wall.** The container can read and change the files of your SteamOS user, and so can an agent running in it. Only give agents work and permissions you're comfortable with.
- **It's a first version, made for one living room.** This is what has been tried, on one Steam Machine with SteamOS 3.9:

  | Tried on the real machine | Not tried yet |
  |---|---|
  | Installing, updating and removing, next to an existing setup | Installing on a brand new machine, from start to finish |
  | Adding itself to Steam, and opening from the library | The installer's sign-in steps, from start to finish |
  | Turning on and off from the sofa, with a real controller | Other controllers |
  | Playing a game while it is on, in Gaming Mode and in Desktop Mode | A heavy game with many agents working at once |
  | Going to sleep on time, waking up with the controller, and a restart | |
  | Staying on for 75 minutes, and waiting for an agent to finish | |
  | Using it from a phone | |

- **Steam Deck:** it also runs SteamOS, so it may work. Nobody has tried.
- **No support promised,** but [issues](https://github.com/grojasv/steam-machine-vibe-mode/issues) are welcome, above all "it worked on mine" and "it didn't".

## More

[How it works](docs/HOW-IT-WORKS.md) · [Changelog](CHANGELOG.md) · [MIT licence](LICENSE)

<p align="center"><sub>Part of <a href="https://rvlabs.app/">RV Labs</a>: small apps with big mascots.<br>A fan project, not connected to Valve, T3 Tools, Anthropic or OpenAI.</sub></p>
