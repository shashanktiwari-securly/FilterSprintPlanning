#!/usr/bin/env python3
"""Create the 2027 EXT/DNS sprints on Jira boards 2052 (EXT) and 2051 (DNS).

Dry run by default. Credentials come from the environment only:
  JIRA_EMAIL, JIRA_API_TOKEN   (https://id.atlassian.com/manage-profile/security/api-tokens)
Optional: JIRA_BASE_URL (default https://securly.atlassian.net), SPRINT_TZ_OFFSET (default +05:30)

Usage:
  python3 create_sprints_2027.py            # print plan, create nothing
  python3 create_sprints_2027.py --apply    # create sprints (skips ones that already exist by name)
"""
import argparse, base64, json, os, sys, urllib.error, urllib.request
from datetime import date, timedelta

NAMES = ["Ana", "Bill", "Claudette", "Danny", "Elsa", "Fred", "Grace", "Henri", "Imani",
         "Julian", "Kate", "Larry", "Mindy", "Nicholas", "Odette", "Peter", "Quartzine",
         "Rose", "Sam", "Teresa", "Uma", "Victorine", "Wanda", "Xyla", "Yonah"]  # Zeta excluded
TRACKS = {
    "EXT": {"board": 2052, "version_prefix": "FAOR-PKG"},
    "DNS": {"board": 2051, "version_prefix": "SPROX-PKG"},
}
FIRST_START = date(2027, 1, 5)
SPRINT_DAYS = 14
FIRST_PKG = 59


def plan(tz):
    rows = []
    for i, name in enumerate(NAMES):
        start = FIRST_START + timedelta(days=SPRINT_DAYS * i)
        end = start + timedelta(days=SPRINT_DAYS - 1)
        for track, cfg in TRACKS.items():
            fv = f"{cfg['version_prefix']}-{FIRST_PKG + i}"
            rows.append({
                "track": track, "board": cfg["board"], "name": f"sprint-{track}-{name}",
                "startDate": f"{start.isoformat()}T00:00:00.000{tz}",
                "endDate": f"{end.isoformat()}T23:59:00.000{tz}",
                "goal": f"Fix version: {fv}", "fixVersion": fv,
            })
    return rows


def call(method, url, auth, body=None):
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": auth, "Content-Type": "application/json",
                                          "Accept": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read() or b"{}")


def existing_names(base, auth, board):
    names, start = set(), 0
    while True:
        d = call("GET", f"{base}/rest/agile/1.0/board/{board}/sprint?startAt={start}&maxResults=50", auth)
        names |= {s["name"] for s in d.get("values", [])}
        if d.get("isLast", True):
            return names
        start += 50


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    tz = os.environ.get("SPRINT_TZ_OFFSET", "+05:30")
    rows = plan(tz)
    if not args.apply:
        for r in rows:
            print(f"board {r['board']}  {r['name']:<24} {r['startDate'][:10]} -> {r['endDate'][:10]}  goal: {r['goal']}")
        print(f"\n{len(rows)} sprints (dry run). Re-run with --apply to create.")
        return
    email, token = os.environ.get("JIRA_EMAIL"), os.environ.get("JIRA_API_TOKEN")
    if not email or not token:
        sys.exit("Set JIRA_EMAIL and JIRA_API_TOKEN")
    base = os.environ.get("JIRA_BASE_URL", "https://securly.atlassian.net").rstrip("/")
    auth = "Basic " + base64.b64encode(f"{email}:{token}".encode()).decode()
    have = {b: existing_names(base, auth, b) for b in {r["board"] for r in rows}}
    for r in rows:
        if r["name"] in have[r["board"]]:
            print(f"SKIP  {r['name']} (exists on board {r['board']})")
            continue
        try:
            s = call("POST", f"{base}/rest/agile/1.0/sprint", auth, {
                "name": r["name"], "originBoardId": r["board"], "startDate": r["startDate"],
                "endDate": r["endDate"], "goal": r["goal"]})
            print(f"OK    {r['name']} -> sprint id {s.get('id')}")
        except urllib.error.HTTPError as e:
            print(f"FAIL  {r['name']}: {e.code} {e.read().decode()[:200]}")


if __name__ == "__main__":
    main()
