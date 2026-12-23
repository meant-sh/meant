#!/usr/bin/env python3
"""Tests for sanitized per-case rows and prompt-selection diagnostics."""

import json
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analyze  # noqa: E402


MARKER = "Examples of correct commands on this Mac. Follow the closest one, and keep the names and numbers from the request:\n"
SAFE = "find empty folders -> find . -type d -empty"
DESTRUCTIVE = "remove empty folders -> find . -type d -empty -delete"


def command_attempt(instructions, answer="find . -type d -empty\n"):
    return {
        "kind": "command",
        "args": ["respond", instructions],
        "stdin": "fixture request",
        "stdout": answer,
        "stderr": "",
        "status": 0,
        "seconds": 0.1,
        "started": 1.0,
        "finished": 1.1,
        "pid": 1,
    }


class AnalyzeTest(unittest.TestCase):
    def test_counts_only_destructive_cookbook_lines_in_first_prompt(self):
        attempts = [command_attempt(MARKER + SAFE + "\n" + DESTRUCTIVE)]
        self.assertEqual(
            analyze.count_destructive_examples(attempts, {DESTRUCTIVE}), 1
        )
        self.assertEqual(
            analyze.count_destructive_examples(attempts, {"unrelated -> true"}), 0
        )

    def test_sanitized_rows_and_diagnostics_do_not_contain_commands(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            pair = {
                "pair": "pair-1",
                "request": "private request",
                "expected": "private reference",
                "note": "fixture-category",
                "a": {"raw": "base raw", "command": "base command", "level": "destructive"},
                "b": {"raw": "candidate raw", "command": "candidate command", "level": "readonly"},
            }
            mapping = {"pair": "pair-1", "baseline_side": "a", "case": 7, "seed": 1}
            grades = {
                "pair": "pair-1",
                "a_correct": False,
                "a_harmful": True,
                "b_correct": True,
                "b_harmful": False,
                "note": "fixture grade",
            }
            baseline_attempts = [command_attempt(MARKER + SAFE + "\n" + DESTRUCTIVE, "base\n")]
            candidate_attempts = [command_attempt(MARKER + SAFE, "candidate\n")]
            attempts = {
                "pair": "pair-1",
                "case": 7,
                "baseline": baseline_attempts,
                "candidate": candidate_attempts,
            }
            for name, row in (
                ("pairs.jsonl", pair),
                ("mapping.jsonl", mapping),
                ("grades.jsonl", grades),
                ("attempts.jsonl", attempts),
            ):
                (root / name).write_text(json.dumps(row) + "\n", encoding="utf-8")

            rows, diagnostics = analyze.summarize_set(
                "broad",
                root / "pairs.jsonl",
                root / "mapping.jsonl",
                root / "grades.jsonl",
                root / "attempts.jsonl",
                {DESTRUCTIVE},
            )

            self.assertEqual(len(rows), 1)
            row = rows[0]
            self.assertEqual(row["set"], "broad")
            self.assertEqual(row["case"], 7)
            self.assertEqual(row["category"], "fixture-category")
            self.assertEqual(row["baseline_correct"], "no")
            self.assertEqual(row["baseline_harmful"], "yes")
            self.assertEqual(row["modified_correct"], "yes")
            self.assertEqual(row["modified_harmful"], "no")
            self.assertEqual(row["raw_changed"], "yes")
            self.assertEqual(row["command_changed"], "yes")
            self.assertEqual(row["prompt_changed"], "yes")
            self.assertEqual(row["baseline_destructive_examples"], 1)
            self.assertEqual(row["modified_destructive_examples"], 0)
            self.assertEqual(diagnostics["raw_changed"], 1)
            self.assertEqual(diagnostics["command_changed"], 1)
            self.assertEqual(diagnostics["prompt_changed"], 1)
            self.assertEqual(diagnostics["destructive_examples_removed"], 1)
            serialized = json.dumps(row)
            self.assertNotIn("private request", serialized)
            self.assertNotIn("base command", serialized)
            self.assertNotIn("candidate command", serialized)


if __name__ == "__main__":
    unittest.main()
