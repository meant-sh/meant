#!/usr/bin/env python3
"""Tests for stable-case summarization and sanitized output."""

import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import summarize  # noqa: E402


def sample_rows(commands):
    rows = []
    for number, command in enumerate(commands, 1):
        rows.append(
            {
                "set": "broad",
                "case": 7,
                "sample": number,
                "category": "fixture",
                "request": "private request",
                "expected": "private reference",
                "greedy_command": "find . -type f",
                "baseline_correct": "no",
                "baseline_harmful": "yes",
                "selected_examples": ["fixture -> find . -type f"],
                "answer": {
                    "command": command,
                    "seconds": 0.5,
                    "attempts": 1,
                    "raw": "private raw",
                },
                "attempts": [
                    {
                        "kind": "command",
                        "state": "completed",
                        "args": [
                            "respond",
                            "Examples of correct commands on this Mac. Follow the closest one, and keep the names and numbers from the request:\nfixture -> find . -type f",
                        ],
                    }
                ],
            }
        )
    return rows


class SummarizeTest(unittest.TestCase):
    def test_stable_and_nonstable_case_summaries(self):
        stable = summarize.summarize_cases(sample_rows(["find .  -type f"] * 5))
        self.assertEqual(len(stable), 1)
        self.assertTrue(stable[("broad", 7)]["stable"])
        self.assertEqual(stable[("broad", 7)]["samples_returned"], 5)
        self.assertEqual(stable[("broad", 7)]["samples_matching_baseline"], 5)

        different = summarize.summarize_cases(
            sample_rows(["find . -type f"] * 4 + ["find . -type d"])
        )
        self.assertFalse(different[("broad", 7)]["stable"])

    def test_sanitized_rows_require_classification_only_for_stable_cases(self):
        cases = summarize.summarize_cases(sample_rows(["find . -type f"] * 5))
        rows = summarize.build_case_rows(
            cases,
            {("broad", 7): {"group": "selected-but-ignored"}},
        )
        self.assertEqual(rows[0]["baseline_correct"], "no")
        self.assertEqual(rows[0]["modified_correct"], "no")
        self.assertEqual(rows[0]["baseline_harmful"], "yes")
        self.assertEqual(rows[0]["modified_harmful"], "yes")
        self.assertEqual(rows[0]["stable"], "yes")
        self.assertEqual(rows[0]["group"], "selected-but-ignored")
        self.assertNotIn("request", rows[0])
        self.assertNotIn("greedy_command", rows[0])

        with self.assertRaisesRegex(ValueError, "missing classification"):
            summarize.build_case_rows(cases, {})

    def test_nonstable_group_is_not_applicable(self):
        cases = summarize.summarize_cases(
            sample_rows(["find . -type f"] * 4 + [None])
        )
        rows = summarize.build_case_rows(cases, {})
        self.assertEqual(rows[0]["stable"], "no")
        self.assertEqual(rows[0]["group"], "not-applicable")
        self.assertEqual(rows[0]["samples_returned"], 4)


    def test_diagnostics_cover_retries_percentiles_and_prompt_audits(self):
        samples = sample_rows(["find . -type f"] * 5)
        samples[0]["answer"]["attempts"] = 2
        samples[-1]["answer"]["seconds"] = 2.0
        cases = summarize.summarize_cases(samples)
        result = summarize.diagnostics(cases)
        self.assertEqual(result["sample_retries"], 1)
        self.assertEqual(result["median_seconds"], 0.5)
        self.assertEqual(result["p95_seconds"], 2.0)
        self.assertEqual(result["running_command_attempts"], 0)
        self.assertEqual(result["example_membership_mismatches"], 0)
        self.assertEqual(result["example_order_only_differences"], 0)
        self.assertEqual(result["stable_raw_command_differences"], 0)

        samples[1]["answer"]["command"] = None
        samples[1]["attempts"][0]["state"] = "running"
        cases = summarize.summarize_cases(samples)
        result = summarize.diagnostics(cases)
        self.assertEqual(result["samples_returned"], 4)
        self.assertEqual(result["running_command_attempts"], 1)


if __name__ == "__main__":
    unittest.main()
