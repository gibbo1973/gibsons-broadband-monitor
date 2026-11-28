#!/usr/bin/env python3
"""Run the actual dashboard against an isolated, clearly labelled sample database.

Never reads an installed monitor's history or runs network tests.
Usage: python scripts/run-demo.py --data-dir /tmp/gbm-demo --port 8876
"""
import argparse
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import random
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--data-dir", required=True, type=Path)
parser.add_argument("--port", type=int, default=8876)
args = parser.parse_args()
folder = args.data_dir.resolve()
if (folder / "monitor.sqlite3").exists():
    parser.error("Refusing to overwrite an existing database. Choose a fresh demo directory.")
os.environ.update(DATA_DIR=str(folder), DISABLE_SCHEDULER="1", DASHBOARD_PASSWORD="", ALERT_NTFY_URL="")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app as monitor  # noqa: E402

monitor.app.config["DEMO_DATA"] = True
rng = random.Random(73)
now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
start = now - timedelta(days=7)
incidents = [(now - timedelta(days=4, hours=2), 18*60), (now - timedelta(days=1, hours=5), 4*60)]

def iso(dt):
    return dt.isoformat(timespec="seconds")

with monitor.db() as con:
    for hour in range(169):
        dt = start + timedelta(hours=hour)
        down = 482 + rng.uniform(-24, 22)
        if 18 <= dt.hour <= 22:
            down -= 135 + rng.uniform(0, 55)
        if hour == 46:
            con.execute("INSERT INTO speed_tests(ts,status,error) VALUES(?,'failed','Demonstration: test server unavailable')", (iso(dt),))
        else:
            con.execute("INSERT INTO speed_tests(ts,download,upload,ping,jitter,server,status) VALUES(?,?,?,?,?,?,'ok')",
                        (iso(dt), round(down, 2), round(72+rng.uniform(-6, 5), 2), round(8+rng.uniform(-2, 5), 2), round(rng.uniform(.3, 2.2), 2), "Demonstration test server"))
    for step in range(7*24*120+1):
        dt = start + timedelta(seconds=step*30)
        online = not any(began <= dt < began+timedelta(seconds=seconds) for began,seconds in incidents)
        con.execute("INSERT INTO probes(ts,online,latency) VALUES(?,?,?)", (iso(dt), int(online), 24 if online else None))
    for began, seconds in incidents:
        con.execute("INSERT INTO outages(started,ended,duration_seconds) VALUES(?,?,?)", (iso(began), iso(began+timedelta(seconds=seconds)), seconds))

@monitor.app.before_request
def read_only_demo():
    from flask import request, jsonify
    if request.method != "GET" and request.path != "/report":
        return jsonify({"error": "This sample-data demonstration does not run tests or change settings."}), 403

print(f"Sample-data demo: http://127.0.0.1:{args.port} (no real network tests)", flush=True)
monitor.app.run(host="127.0.0.1", port=args.port, debug=False)
