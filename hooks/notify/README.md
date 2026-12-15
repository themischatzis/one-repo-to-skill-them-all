# notify

A small town crier for Copilot CLI. When the agent finishes, a subagent
finishes, or Copilot needs you, macOS taps you on the shoulder, wearing a
wizard's face. Clicking the popup carries you back to the exact iTerm tab.

## What you get

| Event | Popup subtitle |
|---|---|
| `agentStop` | Task done |
| `subagentStop` | Subagent finished |
| `notification` (questions, permission prompts) | Copilot needs information |

- The popup title (bold, with the subtitle) is the iTerm tab name without the "- GitHub Copilot" tail (the repo folder in other terminals), so parallel sessions and repos are easy to tell apart. The subtitle is the status above, and the body is "Click to return". Popups stack in Notification Center instead of replacing each other.
- Every popup also plays `horn-notification.wav` through `afplay`. `tin-whistle.wav` is the previous sound; to use it, or your own, change `SOUND` in `notify.py` and rerun the installer.
- No popup of any kind while you are looking at that session: the iTerm tab
  that started Copilot, or the front terminal app elsewhere. The first check asks macOS to let the
  hook control System Events; allow it, or the hook just notifies as before.
- Clicking focuses the exact iTerm window and tab that started Copilot. Other
  terminals only come to the front.
- It lives in `~/.copilot/hooks/`, so it covers every repo and agent.

## Requirements

- macOS (tested on 15) and Copilot CLI.
- [Homebrew](https://brew.sh) and `brew install terminal-notifier`.
- iTerm2 for exact-tab focus (optional).

## Install

1. From the repo root, pick an icon and install:

   ```sh
   python3 scripts/install-hooks.py                  # gandalf_the_grey (default)
   python3 scripts/install-hooks.py gandalf_the_white
   ```

   The name is any PNG in this folder, without `.png`. The installer copies the
   script and builds `Copilot Notifier.app` from the Homebrew
   terminal-notifier bundle, with your icon, a new bundle id and an ad-hoc
   signature. It does not turn notifications on. macOS takes notification icons
   from the app, so no flag can change them.

2. First time only, launch the app once and click **Allow** when macOS asks:

   ```sh
   open -n ~/.copilot/hooks/"Copilot Notifier.app" --args -title Copilot -message "Allow notifications"
   ```

3. Enable it. Nothing notifies until you do:

   ```sh
   python3 scripts/install-hooks.py --enable    # --disable turns it off again
   ```

   This drops `notify.json` into `~/.copilot/hooks/`; Copilot loads every
   `*.json` there, so the file is the switch.

4. Restart Copilot CLI and run `/env`. You should see `agentStop`,
   `subagentStop` and `notification` from `notify.json`. Hooks load at session
   start, so a session that was already open will not notify.

## Use your own icon

Add a square PNG (1024 px or more) here, then run
`python3 scripts/install-hooks.py <name>`. Rebuilding the app may ask for
permission again; rerun step 2 if popups stop.

## Troubleshooting

| Symptom | Try |
|---|---|
| No popup | `~/.copilot/hooks/"Copilot Notifier.app"/Contents/MacOS/terminal-notifier -diagnose`, then allow it in System Settings > Notifications. Turn off Focus modes. |
| "Notifications are not allowed" | You skipped step 2. |
| Popups twice | Turn off the built-in `/settings notifications`. |
| Click opens the wrong tab | Only iTerm2 is supported for exact focus. |
| Nothing after install | You must run `--enable`, then restart Copilot CLI and check `/env`. |

Turn it off with `python3 scripts/install-hooks.py --disable`. To remove it
completely, delete `notify.json`, `notify.py`, the `*.applescript` files and
`Copilot Notifier.app` from `~/.copilot/hooks/`.

Check the code with `python3 scripts/test_notify.py`.
