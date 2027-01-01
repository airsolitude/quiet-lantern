"""
Punctual scheduler for the pipelines.

GitHub's own cron is best-effort: on this repository the hourly map run fired about every
6 to 10 hours instead of hourly. This job stays running (about 5h40m), dispatches each run at
its minute through the workflow_dispatch API, then starts its own successor. A backstop cron
on scheduler.yml restarts the chain if it ever stops. Only one scheduler is active: an older
run exits as soon as it sees a newer one.

Schedule (UTC):
  :17 every hour     Hourly Map Update, page refresh with AI digest (no Telegram)
  04:30 daily        Situation Brief, daily brief (Telegram)
  04:32 daily        Hourly Map Update, daily map post (Telegram)
  :07 :22 :37 :52    Situation Brief, alert check; posts only on a sharp change (see news_brief.py)
  :02 :32 :47        Hourly Map Update, page refresh without the AI digest, only while the published page shows
                     attacks reported now (data/attack_state.json), so the page refreshes every 15 minutes then

04:30 UTC is 08:00 Tehran, 06:30 Israel, 23:30 Washington (EST): the post follows the US working
day and evening statements and the Israeli evening security cabinet, and reaches Iran in the morning.

Env: GH_TOKEN, REPO (owner/name), RUN_ID, REF (branch), DRY_RUN ("true" dispatches dry runs only),
     MINUTES (how long to run before handing over, default 340).
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.github.com"
TOKEN = os.environ["GH_TOKEN"]
REPO = os.environ["REPO"]
ME = int(os.environ.get("RUN_ID") or 0)
REF = os.environ.get("REF") or "main"
DRY = os.environ.get("DRY_RUN", "false").lower() == "true"
MINUTES = int(os.environ.get("MINUTES") or 340)


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
                                          "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def dispatch(workflow, inputs):
    if DRY:
        inputs = dict(inputs, dry_run=True)
    inputs = {k: (str(v).lower() if isinstance(v, bool) else v) for k, v in inputs.items()}  # the API takes strings
    for attempt in range(3):
        try:
            call("POST", f"/repos/{REPO}/actions/workflows/{workflow}/dispatches", {"ref": REF, "inputs": inputs})
            print(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}Z dispatched {workflow} {inputs}", flush=True)
            return
        except Exception as e:
            print(f"dispatch {workflow} failed ({e}), retrying", flush=True)
            time.sleep(20)


STATE_URL = "https://airsolitude.github.io/quiet-lantern/data/attack_state.json"


def attacks_now():
    """True while the published page is in the attacks-reported-now state. If it cannot be read, refresh anyway."""
    try:
        with urllib.request.urlopen(urllib.request.Request(STATE_URL + f"?t={int(time.time())}",
                                                           headers={"Cache-Control": "no-cache"}), timeout=20) as r:
            return bool(json.loads(r.read()).get("active"))
    except Exception as e:
        print(f"attack state unreadable ({type(e).__name__}); refreshing anyway", flush=True)
        return True


def newer_scheduler():
    try:
        runs = []
        for st in ("in_progress", "queued"):
            runs += call("GET", f"/repos/{REPO}/actions/workflows/scheduler.yml/runs?status={st}&per_page=20").get("workflow_runs", [])
        return any(r["id"] > ME for r in runs)
    except Exception:
        return False


def events(after):
    """Upcoming (time, workflow, inputs) within the next 26 hours."""
    out = []
    base = after.replace(minute=0, second=0, microsecond=0)
    for h in range(0, 27):
        t = base + timedelta(hours=h)
        out.append((t.replace(minute=17), "broadcast.yml", {"mode": "full"}))
        for m in (2, 32, 47):
            out.append((t.replace(minute=m), "broadcast.yml", {"mode": "page", "_if_attack": True}))
        for m in (7, 22, 37, 52):
            out.append((t.replace(minute=m), "news-brief.yml", {"mode": "check", "dry_run": False}))
        if t.hour == 4:
            out.append((t.replace(minute=30), "news-brief.yml", {"mode": "daily", "dry_run": False}))
            out.append((t.replace(minute=32), "broadcast.yml", {"mode": "post"}))
    return sorted((e for e in out if e[0] > after), key=lambda e: (e[0], e[1]))


def main():
    start = datetime.now(timezone.utc)
    stop = start + timedelta(minutes=MINUTES)
    print(f"scheduler {ME} on {REF}, dry_run={DRY}, until {stop:%H:%M}Z", flush=True)
    while True:
        now = datetime.now(timezone.utc)
        if newer_scheduler():
            print("a newer scheduler is running; exiting", flush=True)
            return
        nxt = events(now)[0]
        if nxt[0] > stop:
            break
        wait = (nxt[0] - now).total_seconds()
        if wait > 300:
            time.sleep(300)
            continue
        time.sleep(max(0, wait))
        if newer_scheduler():  # a newer scheduler started while this one slept: let it send this run
            print("a newer scheduler is running; exiting", flush=True)
            return
        inputs = dict(nxt[2])
        if inputs.pop("_if_attack", False) and not attacks_now():
            continue
        dispatch(nxt[1], inputs)
        time.sleep(5)
    if DRY:
        print("dry run: not starting a successor", flush=True)
        return
    # Hand over: start the next scheduler, which takes over once it sees it is the newest
    dispatch("scheduler.yml", {})


if __name__ == "__main__":
    sys.exit(main())
