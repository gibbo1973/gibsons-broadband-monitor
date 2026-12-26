import datetime as dt
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("growth", Path(__file__).resolve().parents[1] / "scripts/collect_growth_stats.py")
growth = importlib.util.module_from_spec(spec)
spec.loader.exec_module(growth)


class GrowthStatsTest(unittest.TestCase):
    def test_exact_counts(self):
        for raw, expected in [(0, 0), (764, 764), ("1600", 1600)]:
            self.assertEqual(growth.count(raw), expected)
        for raw in [True, -1, 1.5, "1.6k", "", None, "1,600"]:
            with self.assertRaises(ValueError):
                growth.count(raw)

    def test_success_and_caching(self):
        hits = []
        def get(url):
            hits.append(url)
            return {"pull_count": 764, "star_count": 0, "downloadCount": "1600", "stargazers_count": 1, "forks_count": 0}
        now = dt.datetime(2026, 12, 26, tzinfo=dt.timezone.utc)
        snapshot = growth.collect(get, now)
        self.assertEqual(len(hits), 3)
        self.assertEqual(snapshot["observed_at_utc"], now.isoformat())
        self.assertEqual(snapshot["metrics"]["docker_hub_pulls"]["value"], 764)
        self.assertEqual(snapshot["metrics"]["ghcr_pulls_third_party"]["value"], 1600)
        self.assertEqual(snapshot["metrics"]["github_forks"]["value"], 0)

    def test_partial_failure(self):
        def get(url):
            if "hub.docker" in url:
                raise OSError("network unavailable")
            if "ghcr-badge" in url:
                return {"downloadCount": "1.6k"}
            return {"stargazers_count": 1}
        metrics = growth.collect(get)["metrics"]
        for key in ["docker_hub_pulls", "docker_hub_stars", "ghcr_pulls_third_party", "github_forks"]:
            self.assertIsNone(metrics[key]["value"])
            self.assertEqual(metrics[key]["status"], "unavailable")
        self.assertEqual(metrics["github_stars"]["value"], 1)


if __name__ == "__main__":
    unittest.main()
