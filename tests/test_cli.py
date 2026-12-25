import json
import tempfile
import unittest
from pathlib import Path

from a11ycheck.cli import main, scan
from a11ycheck.report import render

ROOT = Path(__file__).resolve().parent.parent


class CliTest(unittest.TestCase):
    def test_bad_page_fails_the_run(self):
        self.assertEqual(main([str(ROOT / "examples" / "bad.html")]), 1)

    def test_good_page_passes(self):
        self.assertEqual(main([str(ROOT / "examples" / "good.html")]), 0)

    def test_no_fail_flag_always_exits_zero(self):
        self.assertEqual(main([str(ROOT / "examples" / "bad.html"), "--no-fail"]), 0)

    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.json"
            import contextlib
            import io
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                main([str(ROOT / "examples" / "bad.html"), "--format", "json"])
            payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["errors"], 5)
        self.assertEqual(payload["warnings"], 5)
        self.assertEqual(len(payload["findings"]), 10)
        self.assertIn("wcag", payload["findings"][0])

    def test_html_report_is_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "report.html"
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                code = main([str(ROOT / "examples"), "--format", "html", "--out", str(out)])
            self.assertEqual(code, 1)
            page = out.read_text()
        self.assertIn("Accessibility report", page)
        self.assertIn("img-alt", page)
        self.assertIn("How to fix", page)

    def test_directory_scan_finds_both_pages(self):
        results = scan([str(ROOT / "examples")])
        self.assertEqual(len(results), 2)

    def test_missing_path_is_reported(self):
        with self.assertRaises(SystemExit):
            scan([str(ROOT / "nope")])


class ReportTest(unittest.TestCase):
    def test_clean_report_says_so(self):
        results = scan([str(ROOT / "examples" / "good.html")])
        page = render(results)
        self.assertIn("Nothing to fix", page)


if __name__ == "__main__":
    unittest.main()
