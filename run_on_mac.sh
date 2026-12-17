#!/bin/bash
# Runs the charger check every 5 minutes on this Mac while this Terminal window is open.
# Start:  bash run_on_mac.sh      Stop: press Ctrl+C (or close the window)

cd "$(dirname "$0")"

export NTFY_TOPIC="charger-dtu-c84676fd0e0059ed"
export ACTIVE_HOURS="7-17"      # only send messages 07:00-16:59
export WEEKDAYS_ONLY="1"        # quiet on Sat/Sun
export NOTIFY_WHEN_GONE="1"     # also tell me when parking is full again

echo "Charger watch running - checking every 5 minutes. Press Ctrl+C to stop."
# caffeinate keeps the Mac from going to sleep while this runs (not when the lid is closed).
exec caffeinate -i bash -c '
  while true; do
    python charger_watch.py check
    sleep 300
  done'
