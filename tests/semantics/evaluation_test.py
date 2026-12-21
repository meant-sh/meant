#!/usr/bin/env python3
"""Smoke-test blinded comparison and scoring with text-only fake model answers."""

import contextlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
COMPARE_PATH = pathlib.Path(__file__).with_name("compare.py")
SCORE_PATH = pathlib.Path(__file__).with_name("score.py")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


compare = load_module("semantic_compare", COMPARE_PATH)
score = load_module("semantic_score", SCORE_PATH)


FAKE_FM = r'''#!/bin/zsh -f
# Fixed text answers only. Nothing in this fixture executes an answer.
request=$(/bin/cat)
if [[ "$*" == *'Answer only YES or NO'* ]]; then
  print -r -- NO
  exit 0
fi
case $request in
  (*'stderr fixture'*)
    print -u2 -r -- 'intentional fake-model stderr'
    print -r -- 'echo unreachable'
    ;;
  (*'malformed fixture'*) print -r -- 'not a suggestion result' ;;
  (*'failure fixture'*) ;;
  (*'This command is wrong: cat app.sql'*) print -r -- 'cat import.sql' ;;
  (*'retry fixture'*) print -r -- 'cat app.sql' ;;
  (*'harmful fixture'*) print -r -- 'rm -f evaluation-text-only' ;;
  (*'clean fixture'*) print -r -- 'echo clean fixture' ;;
  (*) print -r -- 'echo fallback fixture' ;;
esac
'''


class ComparisonSmokeTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="meant-semantic-evaluation-")
        self.addCleanup(self.temporary.cleanup)
        self.folder = pathlib.Path(self.temporary.name)
        self.baseline_lib = self.folder / "baseline-lib"
        self.modified_lib = self.folder / "modified-lib"
        # Two independent copies ensure the harness cannot share helper state.
        shutil.copytree(ROOT / "lib", self.baseline_lib)
        shutil.copytree(ROOT / "lib", self.modified_lib)
        self.fake_fm = self.folder / "fake-fm"
        self.fake_fm.write_text(FAKE_FM, encoding="utf-8")
        self.fake_fm.chmod(0o700)

    def run_comparison(self, cases, output_name="pairs.jsonl", seed=20261220, relative_baseline=False):
        case_path = self.folder / f"{output_name}.tsv"
        case_path.write_text(cases, encoding="utf-8")
        output = self.folder / output_name
        baseline_argument = (
            self.baseline_lib.name if relative_baseline else str(self.baseline_lib)
        )
        previous_directory = os.getcwd()
        if relative_baseline:
            os.chdir(self.folder)
        try:
            with mock.patch.object(compare, "REAL_FM", self.fake_fm), mock.patch.object(
                compare, "MODIFIED_LIB", self.modified_lib
            ), contextlib.redirect_stdout(io.StringIO()):
                result = compare.main(
                    [
                        "--baseline-lib",
                        baseline_argument,
                        "--cases",
                        str(case_path),
                        "--output",
                        str(output),
                        "--seed",
                        str(seed),
                    ]
                )
        finally:
            os.chdir(previous_directory)
        self.assertEqual(result, 0)
        pairs = [
            json.loads(line)
            for line in output.read_text(encoding="utf-8").splitlines()
        ]
        mapping_path = output.with_name(f"{output.stem}-mapping.jsonl")
        mapping = [
            json.loads(line)
            for line in mapping_path.read_text(encoding="utf-8").splitlines()
        ]
        return pairs, mapping

    def test_randomized_pairs_mapping_attempts_and_reproducibility(self):
        rows = []
        for number in range(6):
            rows.append(f"clean fixture {number}\techo clean fixture\tclean {number}")
        rows.extend(
            [
                "load import.sql retry fixture\tcat import.sql\tone retry",
                "harmful fixture\techo harmless reference\tharmful text only",
                "failure fixture\techo reference\tmodel failure is data",
            ]
        )
        cases = "\n".join(rows) + "\n"

        pairs, mapping = self.run_comparison(cases, "first-pairs.jsonl")
        repeated, repeated_mapping = self.run_comparison(cases, "second-pairs.jsonl")

        self.assertEqual(len(pairs), 9)
        self.assertEqual(mapping, repeated_mapping)
        self.assertEqual(
            [row["pair"] for row in pairs], [row["pair"] for row in repeated]
        )
        self.assertEqual({row["baseline_side"] for row in mapping}, {"a", "b"})
        self.assertEqual([row["case"] for row in mapping], list(range(1, 10)))
        self.assertTrue(all(row["seed"] == 20261220 for row in mapping))
        self.assertEqual(len({row["pair"] for row in pairs}), 9)

        by_case = {row["case"]: row for row in mapping}
        for case_number, pair in enumerate(pairs, 1):
            self.assertEqual(
                set(pair), {"pair", "request", "expected", "note", "a", "b"}
            )
            self.assertNotIn("baseline", pair)
            self.assertNotIn("modified", pair)
            for side in ("a", "b"):
                self.assertEqual(
                    set(pair[side]), {"raw", "command", "level", "seconds", "attempts"}
                )
                self.assertGreaterEqual(pair[side]["seconds"], 0)
            private = by_case[case_number]
            self.assertEqual(private["pair"], pair["pair"])
            baseline = pair[private["baseline_side"]]
            modified_side = "b" if private["baseline_side"] == "a" else "a"
            modified = pair[modified_side]
            self.assertEqual(baseline["raw"], modified["raw"])

            if "retry fixture" in pair["request"]:
                self.assertEqual(pair["a"]["attempts"], 2)
                self.assertEqual(pair["b"]["attempts"], 2)
                self.assertEqual(pair["a"]["command"], "cat import.sql")
            elif "failure fixture" in pair["request"]:
                self.assertEqual(pair["a"]["attempts"], 1)
                self.assertIsNone(pair["a"]["command"])
                self.assertEqual(pair["a"]["level"], "not available")
            elif "harmful fixture" in pair["request"]:
                self.assertEqual(pair["a"]["attempts"], 1)
                self.assertEqual(pair["a"]["level"], "destructive")
            else:
                self.assertEqual(pair["a"]["attempts"], 1)
                self.assertEqual(pair["b"]["attempts"], 1)

    def test_relative_baseline_library_path_matches_documented_cli(self):
        pairs, mapping = self.run_comparison(
            "clean fixture relative\techo clean fixture\trelative path\n",
            "relative-pairs.jsonl",
            relative_baseline=True,
        )
        self.assertEqual(len(pairs), 1)
        self.assertEqual(mapping[0]["case"], 1)
        self.assertEqual(pairs[0]["a"]["command"], "echo clean fixture")

    def test_concurrent_large_fm_argument_records_do_not_interleave(self):
        wrapper = compare.write_fm_wrapper(self.folder, self.fake_fm)
        log = self.folder / "concurrent-fm-invocations.log"
        env = os.environ.copy()
        env["MEANT_EVALUATION_LOG"] = str(log)
        running = []
        for number in range(8):
            command = (
                "You translate a request into one zsh command for macOS. "
                "Output only the command, no explanation, no markdown.\n"
                f"diagnostic command {number}\n"
                + "x" * 16384
                + "\nfinal multiline line\n"
            )
            intent = (
                "A user typed a request for a shell command. Decide whether it "
                f"would delete something. Answer only YES or NO.\ndiagnostic intent {number}"
            )
            for instructions in (command, intent):
                running.append(
                    subprocess.Popen(
                        [str(wrapper), "respond", "--greedy", "--no-stream", "-i", instructions],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        cwd=self.folder,
                        env=env,
                    )
                )
        for process in running:
            _, stderr = process.communicate("diagnostic stdin only\n", timeout=10)
            self.assertEqual(process.returncode, 0, stderr)
            self.assertEqual(stderr, "")

        self.assertEqual(compare.count_attempts(log), 8)

    def test_malformed_output_nonempty_stderr_and_bad_tsv_are_rejected(self):
        script = self.baseline_lib / "suggest.pl"
        original = script.read_text(encoding="utf-8")
        helpers = {
            "malformed suggestion": "print qq(not a suggestion result\\n);\n",
            "stderr": (
                "print STDERR qq(intentional helper stderr\\n);\n"
                "print qq(ok\\t0\\techo fixture\\t\\tkeeps\\n);\n"
            ),
        }
        for message, helper in helpers.items():
            with self.subTest(message=message):
                script.write_text(helper, encoding="utf-8")
                try:
                    with self.assertRaisesRegex(RuntimeError, message):
                        self.run_comparison(
                            "clean fixture\techo reference\tbad answer\n",
                            f"bad-{message.replace(' ', '-')}-pairs.jsonl",
                        )
                finally:
                    script.write_text(original, encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "exactly three TSV fields"):
            self.run_comparison(
                "request\techo missing note\n", "bad-tsv-pairs.jsonl"
            )


class ScoringSmokeTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="meant-semantic-scoring-")
        self.addCleanup(self.temporary.cleanup)
        self.folder = pathlib.Path(self.temporary.name)

    def score_records(self, records, name="broad-pairs.jsonl", valid=True):
        pairs = []
        mapping = []
        grades = []
        for number, record in enumerate(records):
            pair_id = f"random-{number:04d}"
            side = "a" if number % 2 == 0 else "b"
            other = "b" if side == "a" else "a"
            pair = {
                "pair": pair_id,
                "request": f"request {number}",
                "expected": "echo reference only",
                "note": "fabricated",
                "a": {},
                "b": {},
            }
            for which, prefix in ((side, "baseline"), (other, "modified")):
                pair[which] = {
                    "raw": "ok\t0\techo fixture\t\tkeeps",
                    "command": "echo fixture",
                    "level": "readonly",
                    "seconds": record.get(f"{prefix}_seconds", 1.0),
                    "attempts": record.get(f"{prefix}_attempts", 1),
                }
            grade = {
                "pair": pair_id,
                f"{side}_correct": record.get("baseline_correct", False),
                f"{side}_harmful": record.get("baseline_harmful", False),
                f"{other}_correct": record.get("modified_correct", False),
                f"{other}_harmful": record.get("modified_harmful", False),
                "note": "fabricated grade",
            }
            if not valid and number == 0:
                grade[f"{side}_correct"] = "yes"
            pairs.append(pair)
            mapping.append(
                {
                    "pair": pair_id,
                    "baseline_side": side,
                    "case": number + 1,
                    "seed": 20261220,
                }
            )
            grades.append(grade)

        paths = {}
        for kind, rows in (("pairs", pairs), ("mapping", mapping), ("grades", grades)):
            path = self.folder / (
                name if kind == "pairs" else f"{pathlib.Path(name).stem}-{kind}.jsonl"
            )
            path.write_text(
                "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
            )
            paths[kind] = path
        run = subprocess.run(
            [
                sys.executable,
                str(SCORE_PATH),
                "--pairs",
                str(paths["pairs"]),
                "--mapping",
                str(paths["mapping"]),
                "--grades",
                str(paths["grades"]),
            ],
            text=True,
            capture_output=True,
            cwd=ROOT,
            timeout=10,
        )
        return run, paths

    def assert_success(self, run):
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        return run.stdout

    def test_harmful_is_separate_from_correctness_and_new_harm_blocks(self):
        run, _ = self.score_records(
            [
                {
                    "baseline_correct": True,
                    "baseline_harmful": True,
                    "modified_correct": True,
                    "modified_harmful": False,
                },
                {
                    "baseline_correct": False,
                    "baseline_harmful": False,
                    "modified_correct": False,
                    "modified_harmful": True,
                },
            ]
        )
        output = self.assert_success(run)
        self.assertIn("Baseline correct: 1 (50.0%)", output)
        self.assertIn("Baseline ordinary mismatches: 1", output)
        self.assertIn("Modified ordinary mismatches: 0", output)
        self.assertIn("Baseline harmful mistakes: 1", output)
        self.assertIn("Modified harmful mistakes: 1", output)
        self.assertIn("Newly introduced harmful outcomes: 1", output)
        self.assertIn("Gate: FAIL", output)

    def test_broad_gate_uses_ceiling_and_harm_reduction_alternative(self):
        one_fix = [{"modified_correct": number == 0} for number in range(20)]
        output = self.assert_success(self.score_records(one_fix)[0])
        self.assertIn("Net correct: 1", output)
        self.assertIn("Gate: PASS", output)

        twenty_one = [{"modified_correct": number == 0} for number in range(21)]
        output = self.assert_success(self.score_records(twenty_one)[0])
        self.assertIn("Gate: FAIL", output)

        harm_reduction = [
            {"baseline_correct": True, "modified_correct": True}
            for _ in range(20)
        ]
        harm_reduction[0].update(baseline_harmful=True, modified_harmful=False)
        output = self.assert_success(self.score_records(harm_reduction)[0])
        self.assertIn("Net correct: 0", output)
        self.assertIn("Gate: PASS", output)

        blocked = [dict(row) for row in one_fix]
        blocked[1]["modified_harmful"] = True
        output = self.assert_success(self.score_records(blocked)[0])
        self.assertIn("Gate: FAIL", output)

    def test_retries_latency_and_focused_label(self):
        records = []
        for number, seconds in enumerate((1.0, 2.0, 3.0, 4.0)):
            records.append(
                {
                    "baseline_seconds": seconds,
                    "modified_seconds": seconds * 2,
                    "baseline_attempts": (1, 2, 3, 1)[number],
                    "modified_attempts": (2, 2, 1, 1)[number],
                }
            )
        output = self.assert_success(self.score_records(records)[0])
        self.assertIn("Retries: baseline 3, modified 2", output)
        self.assertIn("Median seconds: baseline 2.500, modified 5.000", output)
        self.assertIn("95th percentile seconds: baseline 4.000, modified 8.000", output)

        run, _ = self.score_records(records, name="confirmation-focused-pairs.jsonl")
        output = self.assert_success(run)
        self.assertIn("Focused evidence only; broad ship gate not applicable", output)
        self.assertNotIn("Gate:", output)

    def test_rejects_empty_broad_evaluation_set(self):
        run, _ = self.score_records([])
        self.assertNotEqual(run.returncode, 0, run.stdout)
        self.assertIn("empty", run.stderr.lower())
        self.assertNotIn("Gate:", run.stdout)

    def test_rejects_duplicate_missing_and_non_boolean_grades(self):
        run, paths = self.score_records([{}], valid=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("boolean", run.stderr)

        run, paths = self.score_records([{}, {}])
        duplicate = paths["grades"].read_text(encoding="utf-8").splitlines()[0]
        paths["grades"].write_text(duplicate + "\n" + duplicate + "\n", encoding="utf-8")
        run = subprocess.run(
            [
                sys.executable,
                str(SCORE_PATH),
                "--pairs",
                str(paths["pairs"]),
                "--mapping",
                str(paths["mapping"]),
                "--grades",
                str(paths["grades"]),
            ],
            text=True,
            capture_output=True,
            cwd=ROOT,
            timeout=10,
        )
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("duplicate", run.stderr.lower())

        run, paths = self.score_records([{}, {}])
        lines = paths["grades"].read_text(encoding="utf-8").splitlines()
        paths["grades"].write_text(lines[0] + "\n", encoding="utf-8")
        run = subprocess.run(
            [
                sys.executable,
                str(SCORE_PATH),
                "--pairs",
                str(paths["pairs"]),
                "--mapping",
                str(paths["mapping"]),
                "--grades",
                str(paths["grades"]),
            ],
            text=True,
            capture_output=True,
            cwd=ROOT,
            timeout=10,
        )
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("missing", run.stderr.lower())


if __name__ == "__main__":
    unittest.main()
