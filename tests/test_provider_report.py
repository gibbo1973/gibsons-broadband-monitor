"""Report boundary, aggregation, privacy and PDF download regression tests."""
from datetime import datetime, timezone
import os
import re
import unittest
from unittest.mock import patch

os.environ["DISABLE_SCHEDULER"] = "1"
from app import app as monitor
from app import report


class ProviderReportTests(unittest.TestCase):
    def setUp(self):
        self.client = monitor.app.test_client()
        self.now = datetime(2026, 11, 28, 16, tzinfo=timezone.utc)
        with monitor.db() as con:
            for table in ("speed_tests", "probes", "outages"):
                con.execute(f"DELETE FROM {table}")

    def collect(self, period="custom", start="2026-11-27", end="2026-11-27"):
        with monitor.db() as con:
            con.execute("BEGIN")
            return report.collect(con, period, start, end, self.now)

    def test_half_open_custom_window_success_failure_and_missing_metrics(self):
        with monitor.db() as con:
            for ts, download, ping in [("2026-11-26T23:59:59+00:00", 900, 1),
                                       ("2026-11-27T00:00:00+00:00", 100, None),
                                       ("2026-11-27T23:59:59+00:00", 300, 10),
                                       ("2026-11-28T00:00:00+00:00", 800, 1)]:
                con.execute("INSERT INTO speed_tests(ts,download,upload,ping,status) VALUES(?,?,20,?,'ok')", (ts, download, ping))
            con.execute("INSERT INTO speed_tests(ts,status) VALUES('2026-11-27T12:00:00+00:00','failed')")
            for online in [1, 1, 0]:
                con.execute("INSERT INTO probes(ts,online) VALUES('2026-11-27T12:00:00+00:00',?)", (online,))
        data = self.collect()
        self.assertEqual(data["summary"]["attempts"], 3)
        self.assertEqual(data["summary"]["failed"], 1)
        self.assertEqual(data["metrics"]["download"]["average"], 200)
        self.assertEqual(data["metrics"]["ping"]["samples"], 1)
        self.assertIsNone(data["metrics"]["jitter"]["average"])
        self.assertAlmostEqual(data["probes"]["availability"], 200/3)

    def test_outages_are_clipped_exclude_touching_and_future(self):
        with monitor.db() as con:
            for began, ended in [
                ("2026-11-26T23:50:00+00:00", "2026-11-27T00:10:00+00:00"),
                ("2026-11-27T23:50:00+00:00", None),
                ("2026-11-26T00:00:00+00:00", "2026-11-27T00:00:00+00:00"),
                ("2026-11-28T00:00:00+00:00", None),
            ]:
                con.execute("INSERT INTO outages(started,ended) VALUES(?,?)", (began, ended))
        data = self.collect()
        self.assertEqual(data["outage_count"], 2)
        self.assertEqual(data["outage_seconds"], 1200)
        self.assertIsNone(data["outages"][0]["ended"])

    def test_all_history_and_detail_cap_do_not_cap_aggregates(self):
        with monitor.db() as con:
            con.executemany("INSERT INTO speed_tests(ts,download,upload,status) VALUES(?,100,20,'ok')",
                            [("2020-01-01T00:00:00+00:00",)]*110)
        data = self.collect("all")
        self.assertIsNone(data["start"])
        self.assertEqual(data["summary"]["successful"], 110)
        self.assertEqual(len(data["results"]), 100)
        self.assertEqual(data["metrics"]["download"]["samples"], 110)

    def test_empty_history_is_unknown_not_perfect_availability(self):
        data = self.collect()
        self.assertIsNone(data["probes"]["availability"])
        self.assertIsNone(data["summary"]["first_test"])
        content = report.pdf(data, provider='<Provider & Co>', notes='A < B & C\nSecond line', version=monitor.VERSION)
        self.assertTrue(content.startswith(b"%PDF-"))

    def test_invalid_windows_and_future_end_capped_at_generation(self):
        for args in [("bad", "", ""), ("custom", "", ""),
                     ("custom", "2026-11-28", "2026-11-26"),
                     ("custom", "2026-02-30", "2026-03-01"),
                     ("custom", "2030-01-01", "2030-01-02")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                report.window(*args, now=self.now)
        _, end, _ = report.window("custom", "2026-11-28", "2026-12-01", now=self.now)
        self.assertEqual(end, "2026-11-28T16:00:00+00:00")

    def test_authentication_csrf_and_download_headers(self):
        with patch.object(monitor, "PASSWORD", "secret"):
            self.assertEqual(self.client.get('/report').status_code, 302)
            self.assertEqual(self.client.post('/report').status_code, 302)
            self.client.post('/login', data={"password": "secret"})
            form = self.client.get('/report')
            self.assertEqual(form.status_code, 200)
            self.assertEqual(form.headers['Cache-Control'], 'no-store')
            self.assertEqual(self.client.post('/report', data={"token":"bad"}).status_code, 403)
            self.assertEqual(self.client.post('/report', data={"token":"無効"}).status_code, 403)
            self.assertEqual(self.client.post('/report', data={"notes":"x"*20000}).status_code, 413)
            token = re.search(rb'name="token" value="([a-f0-9]+)"', form.data).group(1).decode()
            response = self.client.post('/report', data={"token":token, "period":"7d", "provider":"Private name"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.mimetype, 'application/pdf')
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
            self.assertTrue(response.data.startswith(b'%PDF-'))
            with monitor.db() as con:
                self.assertIsNone(con.execute("SELECT value FROM settings WHERE value='Private name'").fetchone())
            invalid = self.client.post('/report', data={"token":token, "period":"custom", "start":"bad"})
            self.assertEqual(invalid.status_code, 400)
            self.assertIn(b'Choose valid start and end dates.', invalid.data)

    def test_form_escapes_user_text_on_validation_error(self):
        with patch.object(monitor, "PASSWORD", ""):
            form = self.client.get('/report')
            token = re.search(rb'name="token" value="([a-f0-9]+)"', form.data).group(1).decode()
            response = self.client.post('/report', data={"token":token,"period":"bad", "notes":"<script>alert(1)</script>"})
            self.assertNotIn(b'<script>alert(1)</script>', response.data)
            self.assertIn(b'&lt;script&gt;', response.data)


if __name__ == "__main__":
    unittest.main()
