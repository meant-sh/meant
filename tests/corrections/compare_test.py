"""Test correction-comparison plumbing without invoking a model."""

import contextlib
import importlib.util
import io
import json
import pathlib
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("compare", ROOT / "tests/corrections/compare.py")
compare = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(compare)


class ComparisonTest(unittest.TestCase):
    def case(self):
        return {
            "saved_request": "show me the last 5 commits",
            "saved_command": "git log -5 --format=preferred",
            "request": "show me the last 10 commits",
            "expected": "git log -10 --format=preferred",
            "note": "Changed count",
        }

    def result(self):
        raw = "ok\t0\tprintf ok\t\tkeeps"
        return {"raw": raw, "command": "printf ok", "level": "not available"}

    def test_load_cases_accepts_only_boolean_eligibility(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "cases.jsonl"
            row = {**self.case(), "eligible": True}
            path.write_text(json.dumps(row) + "\n")
            self.assertEqual(compare.load_cases(path), [row])
            row["eligible"] = "true"
            path.write_text(json.dumps(row) + "\n")
            with self.assertRaises(ValueError):
                compare.load_cases(path)

    @mock.patch.object(compare, "destructive_levels", return_value=["safe", "safe", "safe"])
    @mock.patch.object(compare, "save_pair")
    @mock.patch.object(compare, "suggest")
    def test_explicit_baseline_receives_saved_pair_before_both_suggestions(self, suggest, save, levels):
        events = []
        save.side_effect = lambda *args: events.append("save")
        suggest.side_effect = lambda *args, **kwargs: (
            events.append(pathlib.Path(kwargs["script"]).name), self.result()
        )[1]
        with contextlib.redirect_stdout(io.StringIO()):
            eligible = compare.compare_case(
                self.case(), 1, 1,
                baseline_suggest=pathlib.Path("baseline-suggest.pl"),
                candidate_suggest=pathlib.Path("candidate-suggest.pl"),
            )
        self.assertTrue(eligible)
        self.assertEqual(events, ["save", "baseline-suggest.pl", "candidate-suggest.pl"])

    @mock.patch.object(compare, "destructive_levels", return_value=["safe", "safe", "safe"])
    @mock.patch.object(compare, "save_pair")
    @mock.patch.object(compare, "suggest")
    def test_default_baseline_still_has_no_personal_pair(self, suggest, save, levels):
        events = []
        save.side_effect = lambda *args: events.append("save")
        suggest.side_effect = lambda *args, **kwargs: (
            events.append(pathlib.Path(kwargs["script"]).name), self.result()
        )[1]
        with contextlib.redirect_stdout(io.StringIO()):
            eligible = compare.compare_case(self.case(), 1, 1)
        self.assertTrue(eligible)
        self.assertEqual(events, ["suggest.pl", "save", "suggest.pl"])


if __name__ == "__main__":
    unittest.main()
