#!/usr/bin/env python3
"""Regression test for combining files from one original request set."""

import json
import pathlib
import sys
import tempfile
import unittest


sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import score_shape


class RepeatedSetTest(unittest.TestCase):
    def test_combines_files_and_numbers_cases_across_the_original_set(self):
        with tempfile.TemporaryDirectory(prefix="meant-shape-sets-") as temporary:
            folder = pathlib.Path(temporary)
            results = []
            grades = []
            for number in (1, 2):
                result_path = folder / f"part-{number}.jsonl"
                grade_path = folder / f"part-{number}-grades.jsonl"
                result_path.write_text(json.dumps({
                    "case": 1,
                    "category": "test",
                    "candidates": ["echo ok"],
                    "greedy": {"command": "echo ok", "attempts": 1},
                }) + "\n", encoding="utf-8")
                grade_path.write_text(json.dumps({
                    "case": 1,
                    "grades": [{"correct": True, "harmful": False}],
                }) + "\n", encoding="utf-8")
                results.append(result_path)
                grades.append(grade_path)

            groups = score_shape.load_cases(results, grades, ["development", "development"])

            self.assertEqual(list(groups), ["development"])
            self.assertEqual([case["case"] for case in groups["development"]], [1, 2])


if __name__ == "__main__":
    unittest.main()
