# Charger watch – Diplomvej 381

Sends a push notification to your phone when a parking space may have opened up
at the DTU Science Park chargers, Diplomvej 381.

The site has 4 plugs (2 Norlys + 2 Clever) but only **2 parking spaces**.

## What it can see
- **Clever:** live data from Clever's public web map, `clever.dk/ladekort`. This
  is not an official API, so it can change without warning.
- **Norlys:** not available. These plugs belong to DTU Science Park and aren't
  in Monta's open data, and Monta's API refuses access to them. Tested
  17 Dec 2026.

So it watches the Clever side and messages you when a **Clever car leaves**,
which means one fewer car takes up the 2 spaces:

| Clever plugs in use | Message |
|---|---|
| 2 → 1 or 0 | "Parking may be free at Diplomvej 381" |
| stays below 2 | nothing more (no spam) |
| back to 2 | nothing, unless `NOTIFY_WHEN_GONE` is `1` |

When you get the message, open the Monta or Norlys app and check that a Norlys
plug says **Available** before you drive over. A car parked on a Norlys plug
can't be seen.

It checks every 5 minutes on weekdays from 07:00 to 20:00.

## Setup (about 10 minutes, one time)

### 1. ntfy on your phone
Install **ntfy** from the App Store and subscribe to your private topic name.

### 2. Test on your Mac
```bash
python charger_watch.py status
```
It should print something like `Clever 0/2 available`.

### 3. Let GitHub run it every 5 minutes (free)
1. Create a **public** repo at github.com/new, e.g. `charger-watch`. Public repos
   get unlimited free Actions minutes. Your topic name stays hidden as a secret.
2. Upload `charger_watch.py` and `.github/workflows/charger-watch.yml`, keeping
   the folder path.
3. Go to **Settings → Secrets and variables → Actions → New repository secret**:
   name `NTFY_TOPIC`, value = your ntfy topic name.
4. Go to the **Actions** tab → charger-watch → **Run workflow** to test.
   The log shows the current status.

## Settings (in the workflow file)
| Setting | Default | Meaning |
|---|---|---|
| `ACTIVE_HOURS` | `7-20` | Hours to notify, Copenhagen time |
| `WEEKDAYS_ONLY` | `1` | Quiet on weekends |
| `NOTIFY_WHEN_GONE` | `0` | `1` = also notify when both spaces are taken again |

**How to change a setting**

They're in `.github/workflows/charger-watch.yml`, under the step
`- name: Check charger` → `env:`. Each line looks like this:

```yaml
          ACTIVE_HOURS: "7-20"
          WEEKDAYS_ONLY: "1"
          NOTIFY_WHEN_GONE: "0"
```

To change one, either:
- **On GitHub:** open the repo → **Code** → `.github/workflows/charger-watch.yml`
  → pencil icon (Edit) → change the value between the quotes → **Commit changes**.
- **On your Mac:** edit the file in a text editor, then
  `git commit -am "Change settings" && git push`.

The new value takes effect from the next run.

Examples:
- Only notify 8:00–17:00: `ACTIVE_HOURS: "8-17"`
- Get a message when the spaces fill up again: `NOTIFY_WHEN_GONE: "1"`
- Include weekends: set `WEEKDAYS_ONLY: "0"` **and** change the `cron` line's
  ending `1-5` to `*`. The cron line decides when checks run, and
  `WEEKDAYS_ONLY` decides when messages are sent.

**When checks run (the `cron` line)**

`- cron: "*/5 6-18 * * 1-5"` means every 5 minutes, hours 6–18 **UTC**,
Monday–Friday. UTC is 1 hour behind Copenhagen in winter and 2 hours behind in
summer, so `6-18` is about 07:00–20:00 in winter. To check every 10 minutes,
use `*/10`. GitHub can delay scheduled runs by a few minutes when it's busy.

## If Norlys data becomes available later
If DTU Science Park adds you to its Monta team, or publishes the chargers, the
script can use them. Set `MONTA_CLIENT_ID` and `MONTA_CLIENT_SECRET` as secrets
and `NORLYS_EVSE_IDS` as a variable, and it switches to exact
"Norlys plug + parking free" alerts. `python charger_watch.py mine` shows
whether your Monta account can see them yet.
# charger-watch
