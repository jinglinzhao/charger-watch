#!/bin/bash
# Runs the charger check every 5 minutes on this Mac while this Terminal window is open.
# Start:  bash run_on_mac.sh      Stop: press Ctrl+C (or close the window)
#
# Your private ntfy topic name lives in ntfy_topic.txt next to this script.
# That file is listed in .gitignore, so it never goes to GitHub.

cd "$(dirname "$0")"

if [ ! -s ntfy_topic.txt ]; then
  echo "Missing ntfy_topic.txt - put your private ntfy topic name in it (one line)."
  exit 1
fi
export NTFY_TOPIC="$(tr -d ' \n\r' < ntfy_topic.txt)"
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
