# Is there an EV charging spot free at Diplomvej 381?

A quick way to check whether it's worth walking or driving over to the EV
chargers at **DTU Science Park, Diplomvej 381 (Kongens Lyngby)**, without
opening several apps.

**👉 Live status: <https://jinglinzhao.github.io/charger-watch/>**

<img src="docs/status-page.png" alt="Status page showing 'Full': both spaces taken by cars on the Clever chargers, Clever plugs 0 of 2 free" width="520">

## Why this exists

There are **4 chargers** here (2 Clever and 2 Norlys) but only **2 parking
spaces**. So even when the Norlys app says a plug is available, both spaces may
already be taken by cars charging on the Clever chargers. This page tells you
how many cars are on the Clever chargers, and therefore whether a space can be free.

## How to read it

| Status | What it means | What to do |
|---|---|---|
| 🔴 **Full** (0 Clever plugs free) | Both spaces are taken by Clever cars. | Don't go. |
| 🟡 **Maybe 1 space** (1 free) | One space is free, unless a car is on a Norlys plug. | Check the Monta/Norlys app, then go. |
| 🟢 **Likely free** (2 free) | No cars on the Clever chargers. | Check a Norlys plug says *Available*, then go. |

**Good to know**
- It can only see the **Clever** chargers. The Norlys chargers' live status isn't
  publicly available, so always glance at the Monta or Norlys app before going.
- A car parked **without charging** can't be seen.
- The data comes from Clever's public charging map. This is an unofficial
  hobby project, not a Clever, Norlys, Monta or DTU service, and it may stop
  working if they change their website.

## Ways to use it

Pick whichever you like. They're independent, so you can use one or several.

### On any phone: add the status page to your home screen
1. Open <https://jinglinzhao.github.io/charger-watch/> on your phone.
2. **Android (Chrome):** tap **⋮ → Add to home screen**.
   **iPhone (Safari):** tap **Share → Add to Home Screen**.
3. Tap the yellow lightning icon whenever you want to check. The page refreshes
   every minute while it's open.

### On Android: an always-visible widget
A small tile on your home screen that shows the number of free Clever plugs,
coloured red, yellow or green, without opening anything.

<img src="docs/widget-states.png" alt="Three widget tiles: red 0 (full), yellow 1 (maybe a space), green 2 (free)" width="430">

<sub>The 1 tile is the real widget ([screenshot](docs/widget.png)); 0 and 2 are rendered with the same colours and layout.</sub>

**Quick way: import the ready-made widget** (needs **KWGT Pro**, the paid unlock;
the free version can't import presets)
1. On your phone, download [`kwgt/charger_watch.kwgt`](kwgt/charger_watch.kwgt)
   (tap **⋯ → Download** / the download icon on that GitHub page).
2. Long-press your home screen → **Widgets** → **KWGT 1x1** → place it → tap it.
3. Tap **☰ → Import** (or the folder icon) and pick `charger_watch.kwgt` from
   **Downloads**.
4. Tap **save**. Done.

**Free way: build it yourself** (about 10 minutes, free KWGT)

1. Install **KWGT** (Kustom Widget Maker) from the Play Store.
2. Long-press your home screen → **Widgets** → **KWGT 1x1** → place it → tap it
   to open the editor and pick an empty preset.
3. **Store the number:** **GLOBALS** tab → **+** (top right) → Title `free`,
   Type **Text** → OK → tap the value and paste:
   ```
   $wg("https://clever.dk/api/v2/chargers/location/9c4cca79-5cbf-ea11-a812-000d3ad97943?t=" + df(hhmm), json, ".plugs[0].available")$
   ```
4. **Coloured background:** **BACKGROUND** tab → Type **Solid color** → tick
   the square on the right of **Color** → tap the **calculator** icon in the top
   bar → tap the value and paste:
   ```
   $if(gv(free)="", "#808A8F98", gv(free)=0, "#80E5484D", gv(free)=1, "#80F5B400", "#802FBF71")$
   ```
5. **The number:** **ITEMS** → **+** → **Text** → tap the text value and paste
   `$gv(free)$` → Size about 60, colour white, centred.
6. **Lightning bolt behind it (optional):** **ITEMS** → **+** → **Font Icon** →
   pick a lightning/bolt icon → Size about 110 → colour `#59FFFFFF` (faint white)
   → centred. In the ITEMS list, drag the icon's **⋮⋮** handle **above** the
   Text row so it sits behind the number.
7. Tap **save** (floppy icon).

It updates by itself whenever your screen is on. If a number seems stale, lock
and unlock the phone. If it still lags, open the KWGT app → **Settings → Advanced
options → Update mode: Fast** (uses more battery).

### Get a notification when a space frees up
Push alerts ("Parking may be free" / "Parking full again") need a small script
running on a computer. See [Push alerts](#push-alerts-run-it-yourself) in the
technical section below.

---

# Technical details

*For running the alerts yourself or working on the code.*

## How it works

- **Clever data:** `https://clever.dk/api/v2/chargers/location/9c4cca79-5cbf-ea11-a812-000d3ad97943`
  is the public JSON behind Clever's web map (`clever.dk/ladekort`). `plugs[].available`
  / `plugs[].total` give the free count. It allows cross-origin requests, so the
  status page fetches it straight from the browser. Not an official API.
- **Norlys data: not available.** These plugs (Monta charge points 6063408 and
  6063410) belong to DTU Science Park. They aren't in Monta's AFIR open-data
  feed, and Monta's Public API returns 403 for them (tested 17 Dec 2026).
- **Logic:** 2 parking spaces. Cars on Clever = `total − available`. If that's
  2, parking is full; otherwise a space may be free.

## Files

| File | What it is |
|---|---|
| `index.html` | The status page (served by GitHub Pages from `main`, root) |
| `charger_watch.py` | Checker + notifier (Python standard library only) |
| `run_on_mac.sh` | Runs the checker every 5 minutes on a Mac |
| `.github/workflows/charger-watch.yml` | Same checker on GitHub Actions (not recommended, see below) |
| `kwgt/charger_watch.kwgt` | The Android widget as a KWGT preset (import needs KWGT Pro) |
| `ntfy_topic.txt` | Your private ntfy topic (git-ignored, never committed) |
| `docs/` | Screenshots for this README |

## Push alerts: run it yourself

You get a message on your phone (via [ntfy](https://ntfy.sh)) **and** a macOS
pop-up when a Clever car leaves ("Parking may be free") and when both spaces
are taken again ("Parking full again").

### Option 1: on your Mac (recommended)
Runs only while the Mac is on with the Terminal window open.

1. Install **ntfy** on your phone and subscribe to a hard-to-guess topic name.
   Keep it private: anyone who knows it can read or send messages.
2. Put the same topic name in `ntfy_topic.txt` in this folder (one line).
3. In Terminal:
   ```bash
   cd path/to/charger-watch
   bash run_on_mac.sh
   ```
4. Leave the window open. It checks every 5 minutes and keeps the Mac awake
   (not when the lid is closed). **Ctrl+C** stops it.

The first time, macOS may ask to allow notifications from "Script Editor":
allow it, so the pop-ups show.

**Settings** (top of `run_on_mac.sh`):

| Setting | Current | Meaning |
|---|---|---|
| `ACTIVE_HOURS` | `7-17` | Hours to send messages (Copenhagen time), 07:00–16:59 |
| `WEEKDAYS_ONLY` | `1` | `1` = quiet on Sat/Sun, `0` = every day |
| `NOTIFY_WHEN_GONE` | `1` | `1` = also message when both spaces are taken again |

Restart the script after a change. Changes outside the active hours are kept and
sent when the hours start, so the first message of the morning tells you where
things stand.

### Option 2: on GitHub Actions (not recommended)
`.github/workflows/charger-watch.yml` runs the same check on GitHub every
5 minutes, so it works even when your Mac is off. Add a repository secret
`NTFY_TOPIC` (**Settings → Secrets and variables → Actions**) and enable the
workflow under **Actions**. Its settings are in the workflow file under
`- name: Check charger` → `env:`.

In practice GitHub's scheduler didn't start any scheduled runs for this repo,
and GitHub says scheduled runs can be delayed or dropped when it's busy. Use
**Option 1 or 2, not both**, or every alert arrives twice. To turn this off:
**Actions → charger-watch → ⋯ → Disable workflow**.

## Commands

| Command | What it does |
|---|---|
| `python charger_watch.py status` | Print the current status once |
| `python charger_watch.py check` | One check + notify on change (what the loop runs) |
| `python charger_watch.py mine` | List Monta charge points your account can see |
| `python charger_watch.py find` | Search Monta's open data near Diplomvej 381 |
| `python charger_watch.py probe` | Try reading Monta charge points 6063408/6063410 |

## If Norlys data becomes available later
If DTU Science Park adds you to its Monta team, or publishes the chargers,
`python charger_watch.py mine` will list them. Then set `MONTA_CLIENT_ID`,
`MONTA_CLIENT_SECRET` and `NORLYS_EVSE_IDS`, and the checker switches to exact
"Norlys plug free + parking free" alerts.
