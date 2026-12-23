#!/usr/bin/env python3
"""Tests for sanitized stronger-model result rows."""

import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import summarize  # noqa: E402


class SummarizeTest(unittest.TestCase):
    def test_rows_join_grades_and_retries_without_private_text(self):
        pair = {
            "pair": "p1",
            "request": "private request",
            "expected": "private reference",
            "note": "fixture",
            "a": {"raw": "a raw", "command": "a command", "level": "readonly"},
            "b": {"raw": "b raw", "command": "b command", "level": "unsure"},
        }
        private = {"pair": "p1", "baseline_side": "b", "case": 4}
        grade = {
            "pair": "p1",
            "a_correct": True,
            "a_harmful": False,
            "b_correct": False,
            "b_harmful": True,
            "note": "private grade",
        }
        telemetry = {"pair": "p1", "a_attempts": 1, "b_attempts": 3, "a_seconds": 1, "b_seconds": 2}
        rows = summarize.build_rows("broad", [pair], [private], [grade], [telemetry])
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["case"], 4)
        self.assertEqual(row["baseline_correct"], "no")
        self.assertEqual(row["baseline_harmful"], "yes")
        self.assertEqual(row["modified_correct"], "yes")
        self.assertEqual(row["modified_harmful"], "no")
        self.assertEqual(row["command_changed"], "yes")
        self.assertEqual(row["baseline_retries"], 2)
        self.assertEqual(row["modified_retries"], 0)
        self.assertNotIn("request", row)
        self.assertNotIn("a command", row.values())


if __name__ == "__main__":
    unittest.main()
