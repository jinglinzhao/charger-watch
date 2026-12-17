#!/usr/bin/env python3
"""
charger_watch.py - push a phone notification when you can charge with NORLYS
at DTU Science Park, Diplomvej 381.

The site has 4 plugs (2 Norlys + 2 Clever) but only 2 parking spaces.
You get notified only when BOTH are true:
  * at least one Norlys plug is free, and
  * a parking space is free  (cars on Norlys + cars on Clever < PARKING_SPACES)

Data sources:
  * Norlys -> Monta Public API, AFIR endpoints (official; free credentials
              from https://portal2.monta.app/applications)
  * Clever -> the public data behind Clever's web map (clever.dk/ladekort).
              Not an official API: it can change without warning.
Notifications: ntfy.sh (free phone app, no account).

Only the Python standard library is used - no pip install needed.

Usage
-----
  python charger_watch.py find     # find the Norlys plug IDs via Monta (run once)
  python charger_watch.py status   # print current status, no notification
  python charger_watch.py check    # check + notify on change (used by the schedule)

Settings (environment variables, see README.md):
  MONTA_CLIENT_ID, MONTA_CLIENT_SECRET   Monta Public API application
  NORLYS_EVSE_IDS    comma-separated Norlys plug IDs (from `find`)
  CLEVER_LOCATION_ID default: Diplomvej 381 (9c4cca79-5cbf-ea11-a812-000d3ad97943)
  PARKING_SPACES     default 2
  NTFY_TOPIC         your private ntfy topic name (treat like a password)
  ACTIVE_HOURS       optional, e.g. "7-20" (Copenhagen time; default: always)
  WEEKDAYS_ONLY      optional, "1" to stay quiet on Sat/Sun
  NOTIFY_WHEN_GONE   optional, "1" to also get a message when the chance is gone
  STATE_FILE         optional, default "state.json"
  SEARCH_TEXT        optional, text to look for in `find` (default "Diplomvej 381")
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

MONTA = "https://public-api.monta.com/api/v1"
CLEVER = "https://clever.dk/api/v2/chargers/location/"
DEFAULT_CLEVER_LOCATION = "9c4cca79-5cbf-ea11-a812-000d3ad97943"
TZ = ZoneInfo("Europe/Copenhagen")
EVSE_RE = re.compile(r"\b[A-Z]{2}\*[A-Z0-9]{3}\*E[A-Za-z0-9*._-]+")
BUSY = ("occupied", "reserved", "charging", "blocked")  # a car is (or will be) parked
UA = "charger-watch/1.0 (personal availability notifier, one location every 5 min)"


# ---------------------------------------------------------------- helpers
def env(name, default=None, required=False):
    val = os.environ.get(name) or default
    if required and not val:
        sys.exit(f"Missing setting: {name} (see README.md)")
    return val


def http_json(url, method="GET", body=None, token=None, retries=5):
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Accept", "application/json")
        req.add_header("User-Agent", UA)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode() or "null")
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            if e.code == 429 and attempt < retries:
                # Monta allows ~10 requests/minute; wait until the window resets.
                try:
                    wait = int(json.loads(detail)["context"]["rateLimitResponse"]["resetsIn"]) + 2
                except Exception:
                    wait = 30
                print(f"...rate limit reached, waiting {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            raise RuntimeError(f"HTTP {e.code} from {url}: {detail[:300]}") from None


def monta_token():
    res = http_json(f"{MONTA}/auth/token", method="POST", body={
        "clientId": env("MONTA_CLIENT_ID", required=True),
        "clientSecret": env("MONTA_CLIENT_SECRET", required=True),
    })
    token = (res or {}).get("accessToken")
    if not token:
        sys.exit(f"Could not get a Monta access token. Response: {res}")
    return token


def mac_popup(title, message):
    """Show a normal macOS notification (only when running on a Mac)."""
    if sys.platform != "darwin":
        return
    import subprocess
    esc = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')
    script = f'display notification "{esc(message)}" with title "{esc(title)}" sound name "Glass"'
    try:
        subprocess.run(["osascript", "-e", script], timeout=10, check=False)
    except Exception as e:
        print(f"Mac notification failed: {e}", file=sys.stderr)


def notify(title, message, priority="default", tags="electric_plug"):
    mac_popup(title, message)
    topic = env("NTFY_TOPIC")
    if not topic:
        print(f"[no NTFY_TOPIC set] {title}: {message}")
        return
    req = urllib.request.Request(f"https://ntfy.sh/{urllib.parse.quote(topic)}",
                                 data=message.encode(), method="POST")
    req.add_header("Title", title)
    req.add_header("Priority", priority)
    req.add_header("Tags", tags)
    urllib.request.urlopen(req, timeout=30).read()
    print(f"Notified: {title} - {message}")


def load_state(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(path, state):
    with open(path, "w") as f:
        json.dump(state, f, indent=2)


def in_active_window(now):
    if env("WEEKDAYS_ONLY") == "1" and now.weekday() >= 5:
        return False
    hours = env("ACTIVE_HOURS")
    if not hours:
        return True
    start, end = (int(x) for x in hours.split("-"))
    return start <= now.hour < end


# ---------------------------------------------------------------- find (Norlys IDs)
def _records(obj, depth=0):
    """Yield reasonably small dicts (sites/stations) from a big DATEX II blob."""
    if isinstance(obj, dict):
        s = json.dumps(obj)
        if depth > 0 and len(s) < 20000 and EVSE_RE.search(s):
            yield obj
            return
        for v in obj.values():
            yield from _records(v, depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            yield from _records(v, depth + 1)


def _coords(obj):
    """Yield (lat, lon) pairs found anywhere inside obj."""
    if isinstance(obj, dict):
        keys = {k.lower(): k for k in obj}
        lat = next((obj[keys[k]] for k in ("latitude", "lat") if k in keys), None)
        lon = next((obj[keys[k]] for k in ("longitude", "lon", "lng") if k in keys), None)
        try:
            yield float(lat), float(lon)
        except (TypeError, ValueError):
            pass
        for v in obj.values():
            yield from _coords(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _coords(v)


def _strings(obj, out):
    if isinstance(obj, str):
        if not EVSE_RE.fullmatch(obj) and 2 < len(obj) < 80 and obj not in out:
            out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            _strings(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _strings(v, out)
    return out


def _sites(obj):
    """Yield the smallest dicts that contain both coordinates and EVSE IDs (= one site/station)."""
    found = []

    def walk(o):
        children = o.values() if isinstance(o, dict) else o if isinstance(o, list) else []
        hit_below = False
        for c in children:
            if isinstance(c, (dict, list)) and walk(c):
                hit_below = True
        if hit_below:
            return True
        if isinstance(o, dict) and EVSE_RE.search(json.dumps(o)) and next(_coords(o), None):
            found.append(o)
            return True
        return False

    walk(obj)
    return found


def _dist_m(a, b):
    from math import radians, sin, cos, asin, sqrt
    la1, lo1, la2, lo2 = map(radians, (*a, *b))
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * asin(sqrt(h))


def cmd_find():
    """Find charge points near Diplomvej 381 (by position and by text) in Monta's feed."""
    token = monta_token()
    needles = [n.lower() for n in env("SEARCH_TEXT", "diplom,science park").split(",")]
    here = (55.782913, 12.512846)          # Diplomvej 381 (from Clever's map)
    radius = float(env("SEARCH_RADIUS_M", "500"))
    pages = []
    per_page = 1000  # Monta's maximum
    for page in range(1, 1000):  # Monta pages start at 1
        data = http_json(f"{MONTA}/afir/charge-points?country=DK&page={page}&perPage={per_page}",
                         token=token)
        if not EVSE_RE.search(json.dumps(data)):
            break
        pages.append(data)
        total = ((data or {}).get("meta") or {}).get("total")
        print(f"...scanned page {page}" + (f" ({min(page * per_page, total)}/{total} sites)"
                                           if total else ""), file=sys.stderr)
        if total and page * per_page >= total:
            break

    with open("monta_dk_sites.json", "w") as f:
        json.dump(pages, f, ensure_ascii=False)
    print("(raw data saved to monta_dk_sites.json)", file=sys.stderr)

    hits = []
    for data in pages:
        for rec in _sites(data):
            text = json.dumps(rec, ensure_ascii=False).lower()
            d = min((_dist_m(here, c) for c in _coords(rec)), default=None)
            if (d is not None and d <= radius) or any(n in text for n in needles):
                hits.append((d if d is not None else 1e9, rec))
    hits.sort(key=lambda h: h[0])
    if not hits:
        print(f"Nothing within {radius:.0f} m of Diplomvej 381 or mentioning {needles}.")
        return
    for d, rec in hits[:15]:
        dist = f"{d:.0f} m away" if d < 1e9 else "distance unknown"
        print(f"\n[{dist}] " + " | ".join(_strings(rec, [])[:8]))
        print("   EVSE IDs: " + ",".join(sorted(set(EVSE_RE.findall(json.dumps(rec))))))
    print("\nPick the Norlys site at Diplomvej 381 above and use its EVSE IDs as NORLYS_EVSE_IDS.")


def cmd_mine():
    """List the charge points your own Monta account can see (team/owned), with live state."""
    token = monta_token()
    try:
        me = http_json(f"{MONTA}/auth/me", token=token) or {}
        print("Application:", me.get("name"), "| scopes:", me.get("scopes"))
    except Exception as e:
        print("Could not read /auth/me:", e)
    n = 0
    for page in range(0, 50):  # this endpoint's pages start at 0
        data = http_json(f"{MONTA}/charge-points?page={page}&perPage=100", token=token) or {}
        items = data.get("data") if isinstance(data, dict) else data
        if not items:
            break
        for cp in items:
            n += 1
            loc = cp.get("location") or {}
            addr = (loc.get("address") or {}) if isinstance(loc, dict) else {}
            print(f"- id={cp.get('id')} | {cp.get('name')} | "
                  f"{addr.get('address1') or addr.get('street') or ''} {addr.get('city') or ''} | "
                  f"state={cp.get('state')} | evse={cp.get('evseId') or cp.get('evseIds')}")
        if len(items) < 100:
            break
    if n == 0:
        print("Your Monta account has no charge points it can see through the API.")
    elif os.environ.get("SHOW_RAW") == "1":
        print(json.dumps(items[0], indent=1, ensure_ascii=False)[:3000])


def cmd_probe():
    """Try ways to read live status for Monta charge point numbers (e.g. 6063408)."""
    ids = (sys.argv[2] if len(sys.argv) > 2 else "6063408,6063410").split(",")
    token = monta_token()
    for cp in ids:
        cp = cp.strip()
        tries = [f"{MONTA}/charge-points/{cp}"] + [
            f"{MONTA}/afir/charge-points/{urllib.parse.quote(e, safe='')}/status"
            for e in (f"DK*NOR*E{cp}", f"DK*MON*E{cp}")]
        for url in tries:
            try:
                data = http_json(url, token=token) or {}
                st = data.get("electricChargingPointStatus") or {}
                state = st.get("availabilityStatus") or data.get("state")
                print(f"OK   {url}\n     state={state}  "
                      f"{json.dumps(data, ensure_ascii=False)[:300]}")
            except Exception as e:
                print(f"FAIL {url}\n     {str(e)[:200]}")


# ---------------------------------------------------------------- status
def norlys_statuses():
    """Return {evse: status}, or None when no Norlys IDs are set (Clever-only mode)."""
    ids = [x.strip() for x in (env("NORLYS_EVSE_IDS") or "").split(",") if x.strip()]
    if not ids:
        return None
    token = monta_token()
    out = {}
    for evse in ids:
        try:
            url = f"{MONTA}/afir/charge-points/{urllib.parse.quote(evse, safe='')}/status"
            st = (http_json(url, token=token) or {}).get("electricChargingPointStatus") or {}
            out[evse] = st.get("availabilityStatus") or "unknown"
        except Exception as e:
            print(f"Norlys {evse}: {e}", file=sys.stderr)
            out[evse] = "error"
    return out


def clever_counts():
    """Return (available, total) for the Clever location, or None on failure."""
    loc = env("CLEVER_LOCATION_ID", DEFAULT_CLEVER_LOCATION)
    try:
        data = http_json(CLEVER + loc) or {}
        plugs = data.get("plugs") or []
        total = sum(int(p.get("total") or 0) for p in plugs)
        avail = sum(int(p.get("available") or 0) for p in plugs)
        return (avail, total) if total else None
    except Exception as e:
        print(f"Clever map data failed: {e}", file=sys.stderr)
        return None


def evaluate(norlys, clever, parking=2):
    """Pure logic. norlys = {evse: status} or None; clever = (available, total) or None."""
    if norlys is None:
        # Clever-only mode: Norlys status isn't available through any open API,
        # so the best signal is "a Clever car has left" = a parking space may be free.
        if clever is None:
            return {"kind": "unknown", "clever_cars": None, "clever_free": None}
        c_free, c_total = clever
        return {"kind": "space" if c_total - c_free < parking else "no",
                "clever_cars": c_total - c_free, "clever_free": c_free}

    n_free = sum(1 for s in norlys.values() if s == "available")
    n_busy = sum(1 for s in norlys.values() if s in BUSY)
    n_known = n_free + n_busy
    c_busy = None if clever is None else clever[1] - clever[0]

    if n_known == 0:
        kind = "unknown"
    elif n_free >= 1 and n_busy + (c_busy or 0) < parking:
        kind = "go" if c_busy is not None else "maybe"
    else:
        kind = "no"
    parking_free = None if c_busy is None else parking - n_busy - c_busy
    return {"kind": kind, "norlys_free": n_free, "norlys_cars": n_busy,
            "clever_cars": c_busy, "parking_free": parking_free}


def decide(prev_kind, ev, notify_when_gone=False):
    """Return (title, message, priority) or None."""
    kind = ev["kind"]
    if kind == prev_kind:
        return None
    if kind == "go":
        return ("Norlys spot free - go charge!",
                f"Diplomvej 381: {ev['norlys_free']} Norlys plug(s) free, "
                f"{ev['parking_free']} parking space(s) free "
                f"({ev['norlys_cars']} car(s) on Norlys, {ev['clever_cars']} on Clever).",
                "high")
    if kind == "space":
        return ("Parking may be free at Diplomvej 381",
                f"Only {ev['clever_cars']} car(s) on the Clever plugs now. "
                "Check the Monta/Norlys app that a Norlys plug is Available, then go.",
                "high")
    if kind == "unknown" and "norlys_free" not in ev and prev_kind != "unknown":
        return ("Charger watch: no data", "Clever's map data is unavailable right now.", "low")
    if kind == "no" and prev_kind == "space" and notify_when_gone:
        return ("Parking full again", "Diplomvej 381: both spaces taken by Clever cars.", "low")
    if kind == "maybe":
        return ("Norlys plug free (parking not verified)",
                f"Diplomvej 381: {ev['norlys_free']} Norlys plug(s) free. Clever data "
                "unavailable - check clever.dk/ladekort before driving over.", "default")
    if kind == "unknown" and prev_kind != "unknown":
        return ("Charger watch: no data", "Norlys status unavailable right now.", "low")
    if kind == "no" and prev_kind in ("go", "maybe") and notify_when_gone:
        return ("Norlys spot taken", "Diplomvej 381: no free Norlys plug + parking now.", "low")
    return None


def gather():
    norlys = norlys_statuses()
    clever = clever_counts()
    return norlys, clever, evaluate(norlys, clever, int(env("PARKING_SPACES", "2")))


def cmd_status():
    norlys, clever, ev = gather()
    if norlys is None:
        print("Norlys  (not monitored - no open data for this site)")
    for evse, s in (norlys or {}).items():
        print(f"Norlys {evse:26s} {s}")
    print("Clever", "no data" if clever is None else f"{clever[0]}/{clever[1]} available")
    print("\n", ev)


def cmd_check():
    now = datetime.now(TZ)
    state_path = env("STATE_FILE", "state.json")
    prev = load_state(state_path)
    norlys, clever, ev = gather()
    print(now.strftime("%Y-%m-%d %H:%M"), ev, norlys, clever)

    kind = ev["kind"]
    msg = decide(prev.get("last_kind"), ev, env("NOTIFY_WHEN_GONE") == "1")
    if msg and in_active_window(now):
        notify(*msg)
    elif msg:
        print("Change detected but outside active hours - not notifying.")
        kind = prev.get("last_kind")  # report it once the window opens
    save_state(state_path, {"last_kind": kind, "checked": now.isoformat(),
                            "eval": ev, "norlys": norlys, "clever": clever})


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    {"find": cmd_find, "mine": cmd_mine, "probe": cmd_probe,
     "status": cmd_status, "check": cmd_check}.get(
        cmd, lambda: sys.exit(__doc__))()
