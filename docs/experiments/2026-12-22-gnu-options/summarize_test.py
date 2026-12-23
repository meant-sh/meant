#!/usr/bin/env python3
"""Tests for GNU-option candidate firing classification."""

import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import summarize  # noqa: E402


def call(stdout, stdin="request"):
    return {"kind": "command", "stdout": stdout, "stdin": stdin}


class SummarizeTest(unittest.TestCase):
    def test_deterministic_sed_correction(self):
        attempts = [call("sed -i 's/a/b/' file\n")]
        self.assertEqual(
            summarize.candidate_firing("sed -i '' 's/a/b/' file", attempts),
            "deterministic",
        )

    def test_short_option_retry(self):
        attempts = [
            call("sed -v\n"),
            call("sed -n\n", "request\nProblem: sed has no option -v"),
        ]
        self.assertEqual(summarize.candidate_firing("sed -n", attempts), "short-retry")

    def test_short_option_retry_with_multiple_problems(self):
        attempts = [
            call("stat -c %s file\n"),
            call(
                "stat -f %z file\n",
                "request\nProblem: stat has no option -c; the command must use file",
            ),
        ]
        self.assertEqual(
            summarize.candidate_firing("stat -f %z file", attempts), "short-retry"
        )

    def test_deterministic_stat_and_cut_corrections(self):
        stat_attempts = [call("stat -c %s file\n")]
        self.assertEqual(
            summarize.candidate_firing("stat -f %z file", stat_attempts),
            "deterministic",
        )
        cut_attempts = [call("cut -d '\\t' -f2 file\n")]
        self.assertEqual(
            summarize.candidate_firing("cut -d $'\\t' -f2 file", cut_attempts),
            "deterministic",
        )

    def test_no_candidate_firing(self):
        attempts = [call("ls -l\n")]
        self.assertEqual(summarize.candidate_firing("ls -l", attempts), "none")


if __name__ == "__main__":
    unittest.main()
