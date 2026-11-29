"""Report boundary, aggregation, privacy and PDF download regression tests."""
from datetime import datetime, timezone
import ast
import copy
from pathlib import Path
from string import Formatter
import os
import re
import unittest
from unittest.mock import patch

os.environ["DISABLE_SCHEDULER"] = "1"
from app import app as monitor
from app import report
from app.report_i18n import LANGUAGES, TRANSLATIONS, translate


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

    def test_translations_cover_pdf_form_and_placeholders(self):
        from jinja2 import nodes
        sources = set()
        tree = ast.parse(Path(report.__file__).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "tr" and node.args:
                if isinstance(node.args[0], ast.Constant):
                    sources.add(node.args[0].value)
        template = monitor.app.jinja_env.parse(monitor.app.jinja_loader.get_source(monitor.app.jinja_env, "report.html")[0])
        for node in template.find_all(nodes.Call):
            if isinstance(node.node, nodes.Name) and node.node.name == "_" and isinstance(node.args[0], nodes.Const):
                sources.add(node.args[0].value)
        placeholders = lambda text: {name for _, name, _, _ in Formatter().parse(text) if name}
        for code, strings in TRANSLATIONS.items():
            with self.subTest(language=code):
                self.assertFalse(sources - strings.keys())
                self.assertEqual(set(strings), set(TRANSLATIONS['fr']))
                for source, target in strings.items():
                    self.assertTrue(target.strip())
                    self.assertEqual(placeholders(source), placeholders(target), (code, source))

    def test_form_language_selection_validation_and_preview_preserve_fields(self):
        with patch.object(monitor, "PASSWORD", ""):
            for code in LANGUAGES:
                form = self.client.get('/report?lang=' + code)
                self.assertIn(('lang="' + code + '"').encode(), form.data)
                self.assertIn(translate('Report language', code).encode(), form.data)
                self.assertEqual(form.headers['Content-Language'], code)
            detected = self.client.get('/report', headers={'Accept-Language': 'de-DE,de;q=0.9,en;q=0.8'})
            self.assertEqual(detected.headers['Content-Language'], 'de')
            form = self.client.get('/report?lang=fr')
            token = re.search(rb'name="token" value="([a-f0-9]+)"', form.data).group(1).decode()
            values = dict(token=token, language='es', action='preview', period='custom',
                          start='2026-11-01', end='2026-11-27', provider='Müller & Fils', notes='<notes> café')
            response = self.client.post('/report', data=values)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.mimetype, 'text/html')
            self.assertEqual(response.headers['Content-Language'], 'es')
            self.assertIn('Müller &amp; Fils'.encode(), response.data)
            self.assertIn(b'&lt;notes&gt;', response.data)
            self.assertIn(b'value="2026-11-01"', response.data)
            invalid = self.client.post('/report', data={**values, 'language':'../../bad', 'action':'download'})
            self.assertEqual(invalid.status_code, 400)
            self.assertNotIn('Content-Disposition', invalid.headers)
            invalid_date = self.client.post('/report', data={**values, 'action':'download', 'start':'bad'})
            self.assertEqual(invalid_date.status_code, 400)
            self.assertIn(translate('Choose valid start and end dates.', 'es').encode(), invalid_date.data)

    def test_every_language_downloads_local_pdf_and_leaves_history_unchanged(self):
        with patch.object(monitor, "PASSWORD", ""):
            form = self.client.get('/report')
            token = re.search(rb'name="token" value="([a-f0-9]+)"', form.data).group(1).decode()
            for code in LANGUAGES:
                with self.subTest(language=code), patch.object(report, 'pdf', wraps=report.pdf) as generate:
                    response = self.client.post('/report', data={'token':token,'language':code,'period':'7d','provider':'Private café'})
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.headers['Content-Language'], code)
                    self.assertEqual(response.headers['Cache-Control'], 'no-store')
                    self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
                    self.assertTrue(response.data.startswith(b'%PDF-'))
                    suffix = '' if code == 'en' else '-' + code
                    self.assertIn('provider-report' + suffix + '.pdf', response.headers['Content-Disposition'])
                    self.assertEqual(generate.call_args.kwargs['language'], code)
            with monitor.db() as con:
                self.assertEqual(con.execute('SELECT COUNT(*) FROM speed_tests').fetchone()[0], 0)
                self.assertIsNone(con.execute("SELECT value FROM settings WHERE value='Private café'").fetchone())

    def test_pdf_translates_empty_failed_and_open_outage_without_changing_data(self):
        with monitor.db() as con:
            con.execute("INSERT INTO speed_tests(ts,download,upload,status,server) VALUES('2026-11-27T12:00:00+00:00',1234.5,20,'ok','Serveur privé')")
            con.execute("INSERT INTO speed_tests(ts,status) VALUES('2026-11-27T13:00:00+00:00','failed')")
            con.execute("INSERT INTO outages(started,ended) VALUES('2026-11-27T12:00:00+00:00',NULL)")
        data = self.collect()
        original = copy.deepcopy(data)
        for code in LANGUAGES:
            with self.subTest(language=code), patch.object(report, 'Paragraph', wraps=report.Paragraph) as paragraph:
                content = report.pdf(data, language=code, provider='Müller & Fils', notes='Recorded observations\nCafé, cœur, Straße, conexión <safe>')
                self.assertTrue(content.startswith(b'%PDF-'))
                text = '\n'.join(str(call.args[0]) for call in paragraph.call_args_list)
                self.assertIn(translate('Broadband provider report', code), text)
                self.assertIn(translate('Failed', code), text)
                self.assertIn(translate('No recovery recorded', code), text)
                self.assertIn(translate('No data', code), text)
                self.assertIn('Recorded observations<br/>Café, cœur, Straße, conexión &lt;safe&gt;', text)
                self.assertIn('Müller &amp; Fils', text)
                self.assertIn(report.number(1234.5, language=code), text)
                self.assertEqual(data, original)
        self.assertEqual(report.number(1234.5, language='fr'), '1 234,50')
        self.assertEqual(report.number(1234.5, language='de'), '1.234,50')
        self.assertEqual(report.number(1234.5, language='es'), '1.234,50')
        with self.assertRaises(ValueError):
            report.pdf(data, language='bad')


if __name__ == "__main__":
    unittest.main()
