# Charger watch – Diplomvej 381

Tells you when a parking space may be free at the DTU Science Park EV chargers
(Diplomvej 381, Kongens Lyngby), so you know whether it's worth going.

The site has **4 plugs** (2 Norlys + 2 Clever) but only **2 parking spaces**.

**Live status page:** <https://jinglinzhao.github.io/charger-watch/>
(add it to your phone's home screen for a one-tap status icon)

<img src="docs/status-page.png" alt="Status page showing 'Full': both spaces taken by cars on the Clever chargers, Clever plugs 0 of 2 free" width="520">

## What it does

| Part | What you get | Where it runs |
|---|---|---|
| Status page (`index.html`) | Tap the home-screen icon → **Full**, **Maybe 1 space** or **Likely free**, plus the live Clever count. Refreshes every minute. | GitHub Pages (free, always on) |
| Watcher (`charger_watch.py` + `run_on_mac.sh`) | Push message on your phone (ntfy) **and** a macOS pop-up when a Clever car leaves, and again when the spaces fill up. Weekdays 07:00–17:00. | Your Mac, while the Terminal window is open |

### What it can see
- **Clever:** live data from Clever's public web map (`clever.dk/ladekort`).
  This is not an official API, so it can change without warning.
- **Norlys:** not available. These plugs belong to DTU Science Park and aren't in
  Monta's open data, and Monta's API refuses access to them (tested 17 Dec 2026).
  Check the Monta or Norlys app for these.

So it reasons from the Clever side:

| Cars on Clever plugs | Status page | Message |
|---|---|---|
| 2 | **Full**: both spaces taken | "Parking full again" (when it changes to this) |
| 1 | **Maybe 1 space**: free unless a car is on a Norlys plug | "Parking may be free" (when it changes from Full) |
| 0 | **Likely free** | (no new message) |

A car parked on a Norlys plug, or parked without charging, can't be seen.
Always check that a Norlys plug says **Available** in Monta before you drive over.

## Setup

### 1. Phone notifications (ntfy)
Install **ntfy** from the Play Store and subscribe to your private topic name.
Keep the topic name private: anyone who knows it can read or send messages.

### 2. Status icon on the phone
1. GitHub repo → **Settings → Pages** → Branch: **main**, **/ (root)** → **Save**.
2. On the phone, open <https://jinglinzhao.github.io/charger-watch/> in Chrome →
   **⋮ → Add to home screen**.

### 3. Run the watcher on your Mac
1. Put your ntfy topic name in a file called `ntfy_topic.txt` in this folder
   (one line). It's listed in `.gitignore`, so it never goes to GitHub.
2. In Terminal:
   ```bash
   cd ~/Library/Mobile\ Documents/com~apple~CloudDocs/app/charger-watch
   bash run_on_mac.sh
   ```
3. Leave the window open. It checks every 5 minutes and keeps the Mac awake
   (not when the lid is closed). Press **Ctrl+C** to stop.

The first time, macOS may ask to allow notifications from "Script Editor":
allow it, so the pop-ups show.

To check the status once without notifications: `python charger_watch.py status`.

## Settings

Change them at the top of `run_on_mac.sh`:

| Setting | Current | Meaning |
|---|---|---|
| `ACTIVE_HOURS` | `7-17` | Hours to send messages (Copenhagen time), 07:00–16:59 |
| `WEEKDAYS_ONLY` | `1` | `1` = quiet on Sat/Sun, `0` = every day |
| `NOTIFY_WHEN_GONE` | `1` | `1` = also message when both spaces are taken again |

Stop the watcher with Ctrl+C and start it again for a change to take effect.
Changes outside the active hours are kept and sent when the hours start, so the
first message of the morning tells you where things stand.

## GitHub Actions (not recommended)

`.github/workflows/charger-watch.yml` can run the same check on GitHub every
5 minutes, using a repository secret `NTFY_TOPIC`. In practice GitHub's
scheduler didn't start any scheduled runs for this repo, and GitHub says
scheduled runs can be delayed or dropped when it's busy. The Mac watcher is
more reliable. To avoid double messages, disable the workflow: **Actions →
charger-watch → ⋯ → Disable workflow**.

## Other commands

| Command | What it does |
|---|---|
| `python charger_watch.py status` | Print the current status once |
| `python charger_watch.py check` | One check + notify on change (what the loop runs) |
| `python charger_watch.py mine` | List Monta charge points your account can see |
| `python charger_watch.py find` | Search Monta's open data near Diplomvej 381 |

## If Norlys data becomes available later
If DTU Science Park adds you to its Monta team, or publishes the chargers,
`python charger_watch.py mine` will list them. Then set `MONTA_CLIENT_ID`,
`MONTA_CLIENT_SECRET` and `NORLYS_EVSE_IDS`, and the watcher switches to exact
"Norlys plug free + parking free" alerts.
