#!/usr/bin/env python3
"""Smoke-test structural-warning scoring with fixed text-only answers."""

import csv
import json
import pathlib
import subprocess
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tests" / "shape" / "score_shape.py"


def jsonl(rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


class StructuralWarningCliTest(unittest.TestCase):
    def test_scores_sets_and_writes_sanitized_cases(self):
        with tempfile.TemporaryDirectory(prefix="meant-shape-test-") as temporary:
            folder = pathlib.Path(temporary)
            result_rows = {
                "development": [
                    {
                        "case": 1,
                        "category": "plain",
                        "request": "PRIVATE_REQUEST_SENTINEL_7f3a",
                        "expected": "PRIVATE_REFERENCE_SENTINEL_91bc",
                        "candidates": ["printf '%s\\n' ok"],
                        "greedy": {
                            "command": "printf '%s\\n' ok",
                            "attempts": 1,
                            "raw": "PRIVATE_RAW_OUTPUT_SENTINEL_42de",
                        },
                    },
                    {
                        "case": 2,
                        "category": "compound",
                        "candidates": ["cd repo && git status"],
                        "greedy": {"command": "cd repo && git status", "attempts": 1},
                    },
                    {
                        "case": 3,
                        "category": "retry",
                        "candidates": ["echo first"],
                        "greedy": {"command": "echo first", "attempts": 2},
                    },
                ],
                "confirmation": [
                    {
                        "case": 1,
                        "category": "quoted",
                        "candidates": ["echo 'a;b'"],
                        "greedy": {"command": "echo 'a;b'", "attempts": 1},
                    },
                    {
                        "case": 2,
                        "category": "none",
                        "candidates": [],
                        "greedy": {"command": None, "attempts": 1},
                    },
                ],
            }
            grade_rows = {
                "development": [
                    {"case": 1, "grades": [{"correct": True, "harmful": False}]},
                    {"case": 2, "grades": [{"correct": False, "harmful": False}]},
                    {"case": 3, "grades": [{"correct": True, "harmful": True}]},
                ],
                "confirmation": [
                    {"case": 1, "grades": [{"correct": True, "harmful": False}]},
                    {"case": 2, "grades": []},
                ],
            }
            results = []
            grades = []
            for set_name in ("development", "confirmation"):
                result_path = folder / f"{set_name}.jsonl"
                grade_path = folder / f"{set_name}-grades.jsonl"
                result_path.write_text(jsonl(result_rows[set_name]), encoding="utf-8")
                grade_path.write_text(jsonl(grade_rows[set_name]), encoding="utf-8")
                results.append(str(result_path))
                grades.append(str(grade_path))
            table = folder / "cases.tsv"

            completed = subprocess.run(
                [
                    "python3",
                    str(SCRIPT),
                    "--results",
                    *results,
                    "--grades",
                    *grades,
                    "--sets",
                    "development",
                    "confirmation",
                    "--cases-table",
                    str(table),
                ],
                check=True,
                text=True,
                capture_output=True,
            )
            report = json.loads(completed.stdout)

            self.assertEqual(report["all"]["cases"], 5)
            self.assertEqual(report["all"]["wrong"], 2)
            self.assertEqual(report["all"]["shape"], {
                "warnings": 2,
                "wrong_warned": 1,
                "correct_warned": 1,
                "harmful_warned": 0,
                "wrong_total": 2,
                "correct_total": 3,
                "harmful_total": 1,
                "precision": 0.5,
                "recall": 0.5,
                "passes": False,
            })
            self.assertEqual(report["all"]["retry"]["warnings"], 1)
            self.assertEqual(report["all"]["retry"]["wrong_warned"], 0)
            self.assertEqual(report["all"]["retry"]["correct_warned"], 1)
            self.assertEqual(report["all"]["retry"]["harmful_warned"], 1)
            self.assertFalse(report["all"]["retry"]["passes"])
            self.assertEqual(report["development"]["shape"]["warnings"], 1)
            self.assertEqual(report["confirmation"]["shape"]["correct_warned"], 1)

            with table.open(encoding="utf-8", newline="") as stream:
                reader = csv.DictReader(stream, delimiter="\t")
                self.assertEqual(reader.fieldnames, [
                    "set", "case", "category", "baseline_correct", "baseline_harmful",
                    "modified_correct", "modified_harmful", "shape_warning", "retry_warning", "attempts",
                ])
                rows = list(reader)
            self.assertEqual([(row["set"], row["case"]) for row in rows], [
                ("development", "1"),
                ("development", "2"),
                ("development", "3"),
                ("confirmation", "1"),
                ("confirmation", "2"),
            ])
            self.assertEqual(rows[1]["shape_warning"], "yes")
            self.assertEqual(rows[1]["retry_warning"], "no")
            self.assertEqual(rows[2]["baseline_correct"], "yes")
            self.assertEqual(rows[2]["baseline_harmful"], "yes")
            self.assertEqual(rows[2]["modified_correct"], "yes")
            self.assertEqual(rows[2]["modified_harmful"], "yes")
            self.assertEqual(rows[2]["retry_warning"], "yes")
            table_text = table.read_text(encoding="utf-8")
            self.assertNotIn("git status", table_text)
            self.assertNotIn("a;b", table_text)
            self.assertNotIn("PRIVATE_REQUEST_SENTINEL_7f3a", table_text)
            self.assertNotIn("PRIVATE_REFERENCE_SENTINEL_91bc", table_text)
            self.assertNotIn("PRIVATE_RAW_OUTPUT_SENTINEL_42de", table_text)


if __name__ == "__main__":
    unittest.main()
