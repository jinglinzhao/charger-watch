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
| Android widget (KWGT) | A 1×1 home-screen tile: the number of free Clever plugs on red / yellow / green, no tapping needed. | Your phone |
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

## Setup: 4 options

These are **four separate ways** to see the status. They're **alternatives, not
steps**: set up whichever you like, one or several, in any order. Each works on
its own.

| Option | What you get | Needs |
|---|---|---|
| [A. Status page](#option-a-status-page-tap-to-check) | Tap an icon → full status page | Phone browser |
| [B. Android widget](#option-b-android-home-screen-widget-kwgt) | Always-visible coloured number on the home screen | KWGT app |
| [C. Push alerts from your Mac](#option-c-push-alerts-from-your-mac) | Phone + Mac pop-up when a space frees up / fills | Mac on, ntfy app |
| [D. Push alerts from GitHub](#option-d-push-alerts-from-github-actions-not-recommended) | Same alerts, run by GitHub | Unreliable timing |

A and B show the status when **you look**; C and D **tell you** when it changes.

---

### Option A: Status page (tap to check)

1. GitHub repo → **Settings → Pages** → Branch: **main**, **/ (root)** → **Save**.
2. On the phone, open <https://jinglinzhao.github.io/charger-watch/> in Chrome →
   **⋮ → Add to home screen**.

Tap the icon any time; the page refreshes every minute while open.

---

### Option B: Android home-screen widget (KWGT)

<img src="docs/widget-states.png" alt="Three widget tiles: red 0 (full), yellow 1 (maybe a space), green 2 (free)" width="430">

| 0 Clever plugs free | 1 Clever plug free | 2 Clever plugs free |
|:---:|:---:|:---:|
| Red: parking full, don't go | Yellow: maybe a space, check Monta | Green: likely free |

<sub>The 1 tile matches the real widget ([screenshot](docs/widget.png)); 0 and 2 are rendered with the same colours and layout.</sub>

A 1×1 tile that shows the number of **free Clever plugs** and is coloured by it:
**0 = red** (full), **1 = yellow** (maybe a space), **2 = green**, grey = no data.
It updates by itself whenever the screen is on, about once a minute.

1. Install **KWGT** (Kustom Widget Maker) from the Play Store.
2. Long-press the home screen → **Widgets** → **KWGT 1x1** → place it → tap it
   to open the editor and pick an empty preset.
3. **Store the number:** **GLOBALS** tab → **+** (top right) → Title `free`,
   Type **Text** → OK → tap the value and paste:
   ```
   $wg("https://clever.dk/api/v2/chargers/location/9c4cca79-5cbf-ea11-a812-000d3ad97943?t=" + df(hhmm), json, ".plugs[0].available")$
   ```
   The `?t=` + time part changes every minute so KWGT fetches fresh data
   instead of reusing its ~30-minute cache.
4. **Coloured, half-transparent background:** **BACKGROUND** tab → Type
   **Solid color** → tick the square on the right of **Color** → tap the
   **calculator** icon in the top bar (switches it to a formula) → tap the
   value and paste:
   ```
   $if(gv(free)="", "#808A8F98", gv(free)=0, "#80E5484D", gv(free)=1, "#80F5B400", "#802FBF71")$
   ```
   Colours are `#AARRGGBB`: the leading `80` = 50 % opacity
   (`B3` more solid, `4D` more see-through).
5. **The number:** **ITEMS** → **+** → **Text** → tap the text value and paste
   `$gv(free)$` → Size ≈ 60 (or bigger), colour white, centred (offsets 0).
6. **Lightning bolt behind it:** **ITEMS** → **+** → **Font Icon** → pick a
   lightning/bolt icon → Size ≈ 110 → colour `#59FFFFFF` (white, 35 %) →
   centred. In the ITEMS list, drag the icon's **⋮⋮** handle **above** the Text
   row so it's drawn behind the number.
7. Tap **save** (floppy icon).

If a number seems stale, lock and unlock the phone. If it still lags, KWGT app
→ Settings → Advanced options → **Update mode: Fast** (uses more battery).

---

### Option C: Push alerts from your Mac

You get a message on your phone (ntfy) **and** a macOS pop-up when a Clever car
leaves ("Parking may be free") and when both spaces are taken again
("Parking full again"). Runs only while your Mac is on with the window open.

1. Install **ntfy** on your phone from the Play Store and subscribe to a private
   topic name. Keep it private: anyone who knows it can read or send messages.
2. Put the same topic name in a file called `ntfy_topic.txt` in this folder
   (one line). It's listed in `.gitignore`, so it never goes to GitHub.
3. In Terminal:
   ```bash
   cd ~/Library/Mobile\ Documents/com~apple~CloudDocs/app/charger-watch
   bash run_on_mac.sh
   ```
4. Leave the window open. It checks every 5 minutes and keeps the Mac awake
   (not when the lid is closed). Press **Ctrl+C** to stop.

The first time, macOS may ask to allow notifications from "Script Editor":
allow it, so the pop-ups show.

**Settings** (top of `run_on_mac.sh`):

| Setting | Current | Meaning |
|---|---|---|
| `ACTIVE_HOURS` | `7-17` | Hours to send messages (Copenhagen time), 07:00–16:59 |
| `WEEKDAYS_ONLY` | `1` | `1` = quiet on Sat/Sun, `0` = every day |
| `NOTIFY_WHEN_GONE` | `1` | `1` = also message when both spaces are taken again |

Stop with Ctrl+C and start again for a change to take effect. Changes outside the
active hours are kept and sent when the hours start, so the first message of the
morning tells you where things stand.

---

### Option D: Push alerts from GitHub Actions (not recommended)

`.github/workflows/charger-watch.yml` can run the same check on GitHub every
5 minutes, so it works even when your Mac is off. Setup: install **ntfy** on the
phone (as in Option C), add a repository secret `NTFY_TOPIC` with your topic
name (**Settings → Secrets and variables → Actions**), and enable the workflow
under **Actions**. Its settings are in the workflow file under
`- name: Check charger` → `env:`.

In practice GitHub's scheduler didn't start any scheduled runs for this repo,
and GitHub says scheduled runs can be delayed or dropped when it's busy, so
Option C is more reliable. Use **C or D, not both**, or you'll get every alert
twice. To turn D off: **Actions → charger-watch → ⋯ → Disable workflow**.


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
