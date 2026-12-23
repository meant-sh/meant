#!/usr/bin/env python3
"""Tests for saved-command candidate/baseline comparison."""

import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import dry_run  # noqa: E402


class DryRunTest(unittest.TestCase):
    def test_reports_command_and_problem_differences_by_case(self):
        originals = [
            {"set": "broad", "case": 1, "original": "a"},
            {"set": "focused", "case": 2, "original": "b"},
        ]
        baseline = [
            {"command": "a", "problems": []},
            {"command": "b", "problems": []},
        ]
        candidate = [
            {"command": "a", "problems": []},
            {"command": "c", "problems": ["problem"]},
        ]
        self.assertEqual(
            dry_run.find_differences(originals, baseline, candidate),
            [("focused", 2)],
        )


if __name__ == "__main__":
    unittest.main()
