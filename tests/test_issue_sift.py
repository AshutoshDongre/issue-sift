import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from issue_sift import _date, render


class DateParsingTests(unittest.TestCase):
    def test_parses_utc_and_naive_timestamps(self):
        self.assertEqual(
            _date("2026-01-02T03:04:05Z"),
            dt.datetime(2026, 1, 2, 3, 4, 5, tzinfo=dt.timezone.utc),
        )
        self.assertEqual(
            _date("2026-01-02T03:04:05"),
            dt.datetime(2026, 1, 2, 3, 4, 5, tzinfo=dt.timezone.utc),
        )

    def test_invalid_timestamp_is_ignored(self):
        self.assertIsNone(_date("not-a-date"))


class RenderTests(unittest.TestCase):
    def test_filters_pull_requests_and_closed_issues_by_default(self):
        output = render([
            {"number": 1, "title": "Open", "state": "open"},
            {"number": 2, "title": "Closed", "state": "closed"},
            {"number": 3, "title": "PR", "state": "open", "pull_request": {}},
        ])
        self.assertIn("[#1]", output)
        self.assertNotIn("[#2]", output)
        self.assertNotIn("[#3]", output)

    def test_can_include_closed_issues(self):
        output = render([{"number": 2, "title": "Closed", "state": "closed"}], include_closed=True)
        self.assertIn("[#2]", output)

    def test_sorts_by_score_and_escapes_markdown_cells(self):
        output = render([
            {"number": 1, "title": "Quiet", "comments": 0},
            {"number": 2, "title": "Hot | issue", "comments": 2,
             "reactions": {"total_count": 1}, "labels": [{"name": "bug|urgent"}]},
        ])
        self.assertLess(output.index("[#2]"), output.index("[#1]"))
        self.assertIn(r"Hot \| issue", output)
        self.assertIn(r"bug\|urgent", output)

    def test_bad_counters_do_not_crash(self):
        output = render([{
            "number": 4,
            "title": "Malformed counters",
            "comments": "unknown",
            "reactions": {"total_count": None},
        }])
        self.assertIn("[#4]", output)
        self.assertIn("| 0 | 0 | 0 |", output)

    def test_empty_queue_is_explicit(self):
        self.assertIn("No matching issues", render([]))


class CliTests(unittest.TestCase):
    def test_json_file_and_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "issues.json"
            source.write_text(json.dumps([
                {"number": 1, "title": "One"},
                {"number": 2, "title": "Two"},
            ]), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "issue_sift", str(source), "--limit", "1"],
                check=False, capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.count("[#"), 1)

    def test_zero_limit_keeps_headers_without_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "issues.json"
            source.write_text('[{"number": 1, "title": "One"}]', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "issue_sift", str(source), "--limit", "0"],
                check=False, capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, 0)
        self.assertIn("| Score |", result.stdout)
        self.assertNotIn("[#1]", result.stdout)

    def test_rejects_invalid_document_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "issues.json"
            source.write_text('{"issues": "not a list"}', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "issue_sift", str(source)],
                check=False, capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("expected a JSON array", result.stderr)


if __name__ == "__main__":
    unittest.main()
