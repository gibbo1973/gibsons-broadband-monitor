"""Collect public aggregate project counters. No application telemetry."""
import argparse
import datetime as dt
import json
from pathlib import Path
from urllib.request import Request, urlopen

SOURCES = {
    "docker_hub_pulls": ("https://hub.docker.com/v2/namespaces/gibbo73/repositories/gibsons-broadband-monitor", "pull_count"),
    "docker_hub_stars": ("https://hub.docker.com/v2/namespaces/gibbo73/repositories/gibsons-broadband-monitor", "star_count"),
    "ghcr_pulls_third_party": ("https://ghcr-badge.elias.eu.org/api/gibbo1973/gibsons-broadband-monitor", "downloadCount"),
    "github_stars": ("https://api.github.com/repos/gibbo1973/gibsons-broadband-monitor", "stargazers_count"),
    "github_forks": ("https://api.github.com/repos/gibbo1973/gibsons-broadband-monitor", "forks_count"),
}


def count(value):
    # Reject booleans, negative values, rounded displays (e.g. 1.6k), and floats.
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        return int(value)
    raise ValueError("not an exact nonnegative integer")


def fetch(url):
    req = Request(url, headers={"Accept": "application/json", "User-Agent": "GBM-public-growth-stats/1"})
    with urlopen(req, timeout=15) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError("expected JSON object")
    return payload


def collect(get=fetch, now=None):
    if now is None:
        now = dt.datetime.now(dt.timezone.utc)
    snapshot = {"schema": 1, "observed_at_utc": now.isoformat(), "metrics": {}}
    cache = {}
    for metric, (url, key) in SOURCES.items():
        if url not in cache:
            try:
                cache[url] = (get(url), None)
            except (OSError, ValueError) as exc:
                cache[url] = (None, type(exc).__name__)
        payload, error = cache[url]
        value = None
        if error is None:
            try:
                value = count(payload[key])
            except (KeyError, TypeError, ValueError):
                error = "missing_or_noninteger_counter"
        snapshot["metrics"][metric] = {
            "value": value, "source": url, "status": "unavailable" if error else "ok",
            "error": error,
        }
    return snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    snapshot = collect()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(snapshot, indent=2))
    return 0 if any(m["status"] == "ok" for m in snapshot["metrics"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
