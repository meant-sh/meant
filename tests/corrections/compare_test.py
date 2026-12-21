"""Test correction-comparison plumbing without invoking a model."""

import contextlib
import importlib.util
import io
import json
import os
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

    def test_correction_matches_uses_real_matcher_transport(self):
        with tempfile.TemporaryDirectory() as folder:
            home = pathlib.Path(folder)
            env = compare.model_environment(home)
            matcher = ROOT / "lib" / "correction_match.pl"
            self.assertTrue(compare.correction_matches(
                home, env, matcher,
                "show me the last 5 commits", "show me the last 5 commits",
            ))
            self.assertFalse(compare.correction_matches(
                home, env, matcher,
                "show me the last 5 commits", "weather forecast for Paris tomorrow",
            ))

    @mock.patch.object(compare, "destructive_levels", return_value=["safe", "safe", "safe"])
    @mock.patch.object(compare, "correction_matches", return_value=True)
    @mock.patch.object(compare, "save_pair")
    @mock.patch.object(compare, "suggest")
    def test_eligibility_precedes_models_and_identifies_case(self, suggest, save, matches, levels):
        events = []
        matches.side_effect = lambda *args: (events.append("match"), True)[1]
        save.side_effect = lambda *args: events.append("save")
        suggest.side_effect = lambda *args, **kwargs: (
            events.append(pathlib.Path(kwargs["script"]).name), self.result()
        )[1]
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            eligible = compare.compare_case({**self.case(), "eligible": True}, 1, 1)
        self.assertTrue(eligible)
        self.assertEqual(events, ["match", "suggest.pl", "save", "suggest.pl"])
        self.assertIn("Eligibility for case 1: expected True, candidate True", output.getvalue())

    @mock.patch.object(compare, "destructive_levels", return_value=["safe", "safe", "safe"])
    @mock.patch.object(compare, "correction_matches")
    @mock.patch.object(compare, "save_pair")
    @mock.patch.object(compare, "suggest")
    def test_no_pair_eligibility_control_skips_matcher_and_save(self, suggest, save, matches, levels):
        case = {**self.case(), "saved_request": "", "saved_command": "", "eligible": False}
        suggest.side_effect = lambda *args, **kwargs: self.result()
        with contextlib.redirect_stdout(io.StringIO()):
            eligible = compare.compare_case(case, 1, 1)
        self.assertTrue(eligible)
        matches.assert_not_called()
        save.assert_not_called()
        self.assertEqual(suggest.call_count, 2)

    @mock.patch.object(compare, "destructive_levels", return_value=["safe", "safe", "safe"])
    @mock.patch.object(compare, "correction_matches", return_value=False)
    @mock.patch.object(compare, "save_pair")
    @mock.patch.object(compare, "suggest")
    @mock.patch.object(compare, "load_cases")
    def test_main_returns_one_after_eligibility_mismatch(self, load, suggest, save, matches, levels):
        load.return_value = [{**self.case(), "eligible": True}]
        suggest.side_effect = lambda *args, **kwargs: self.result()
        output = io.StringIO()
        with mock.patch("sys.argv", ["compare.py"]), contextlib.redirect_stdout(output):
            status = compare.main()
        self.assertEqual(status, 1)
        self.assertIn("ELIGIBILITY MISMATCH", output.getvalue())
        self.assertIn("One or more eligibility expectations failed.", output.getvalue())

    @mock.patch.object(compare, "destructive_levels", return_value=["safe", "safe", "safe"])
    @mock.patch.object(compare, "correction_matches", return_value=True)
    @mock.patch.object(compare, "save_pair")
    @mock.patch.object(compare, "suggest")
    def test_relative_helpers_resolve_before_temp_home(self, suggest, save, matches, levels):
        suggest.side_effect = lambda *args, **kwargs: self.result()
        with tempfile.TemporaryDirectory() as folder:
            caller = pathlib.Path(folder).resolve()
            baseline = caller / "baseline-suggest.pl"
            candidate = caller / "candidate-suggest.pl"
            baseline.touch()
            candidate.touch()
            previous = pathlib.Path.cwd()
            try:
                os.chdir(caller)
                with contextlib.redirect_stdout(io.StringIO()):
                    eligible = compare.compare_case(
                        {**self.case(), "eligible": True}, 1, 1,
                        baseline_suggest=pathlib.Path("baseline-suggest.pl"),
                        candidate_suggest=pathlib.Path("candidate-suggest.pl"),
                    )
            finally:
                os.chdir(previous)
        self.assertTrue(eligible)
        self.assertEqual(suggest.call_args_list[0].kwargs["script"], baseline)
        self.assertEqual(suggest.call_args_list[1].kwargs["script"], candidate)
        self.assertEqual(matches.call_args.args[2], caller / "correction_match.pl")


if __name__ == "__main__":
    unittest.main()
