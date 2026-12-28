#!/usr/bin/env python3
"""Tests for completion-option experiment scoring."""

import json
import pathlib
import tempfile
import unittest

import run_evaluation


TARGET_AUDIT = [
    {"tool": tool, "safe": True} for tool in ("cut", "head", "stat", "tail")
]


def case(number, tool="cut", simple="yes", category="invalid_single", expected=None):
    return {
        "id": f"C{number:03d}",
        "tool": tool,
        "category": category,
        "simple": simple,
        "command": f"{tool} -Z file",
        "expected_invalid": ["-Z"] if expected is None else expected,
    }


def grade(row, invalid=None, gradeable="yes"):
    return {
        "id": row["id"],
        "invalid_options": ["-Z"] if invalid is None else invalid,
        "gradeable": gradeable,
        "note": "fixture",
    }


def output(row, option="-Z", changed=False, checked=True):
    warnings = []
    if option is not None:
        warnings.append({"tool": row["tool"], "option": option, "message": "fixture"})
    return {
        "id": row["id"],
        "command": f"{row['tool']} -n file" if changed else row["command"],
        "checked": checked,
        "skip_reason": "" if checked else "fixture skip",
        "warnings": warnings,
    }


class EvaluationTest(unittest.TestCase):
    def require(self, name):
        self.assertTrue(
            callable(getattr(run_evaluation, name, None)),
            f"run_evaluation.{name} is missing",
        )

    def test_audit_selects_only_safe_target_tools(self):
        self.require("enabled_tools")
        audit = TARGET_AUDIT + [{"tool": "grep", "safe": True}]
        audit[1]["safe"] = False
        self.assertEqual(run_evaluation.enabled_tools(audit), {"cut", "stat", "tail"})

    def test_twenty_useful_warnings_pass(self):
        self.require("score")
        rows = [case(number) for number in range(1, 21)]
        result = run_evaluation.score(
            rows,
            [grade(row) for row in rows],
            [output(row) for row in rows],
            {"cut", "head"},
        )
        self.assertEqual(result["summary"]["outcome"], "passed")
        self.assertEqual(result["summary"]["useful_warnings"], 20)
        self.assertEqual(result["summary"]["recall"], 1.0)

    def test_one_inaccurate_warning_fails(self):
        self.require("score")
        rows = [case(number) for number in range(1, 22)]
        grades = [grade(row) for row in rows]
        grades[-1]["invalid_options"] = []
        result = run_evaluation.score(
            rows, grades, [output(row) for row in rows], {"cut", "head"}
        )
        self.assertEqual(result["summary"]["inaccurate_warnings"], 1)
        self.assertEqual(result["summary"]["outcome"], "failed")

    def test_less_than_eighty_percent_recall_fails(self):
        self.require("score")
        rows = [case(number) for number in range(1, 21)]
        outputs = [output(row) for row in rows[:15]] + [
            output(row, option=None, checked=False) for row in rows[15:]
        ]
        result = run_evaluation.score(
            rows, [grade(row) for row in rows], outputs, {"cut", "head"}
        )
        self.assertEqual(result["summary"]["useful_warnings"], 15)
        self.assertEqual(result["summary"]["missed_warnings"], 5)
        self.assertEqual(result["summary"]["recall"], 0.75)
        self.assertEqual(result["summary"]["outcome"], "failed")

    def test_warning_on_non_allowlisted_tool_fails(self):
        self.require("score")
        rows = [case(number) for number in range(1, 21)]
        rows.append(case(21, tool="grep", category="non_target_invalid"))
        result = run_evaluation.score(
            rows,
            [grade(row) for row in rows],
            [output(row) for row in rows],
            {"cut", "head"},
        )
        self.assertEqual(result["summary"]["non_allowlisted_warnings"], 1)
        self.assertEqual(result["summary"]["outcome"], "failed")

    def test_changed_command_fails(self):
        self.require("score")
        rows = [case(number) for number in range(1, 21)]
        outputs = [output(row) for row in rows]
        outputs[0] = output(rows[0], changed=True)
        result = run_evaluation.score(
            rows, [grade(row) for row in rows], outputs, {"cut", "head"}
        )
        self.assertEqual(result["summary"]["changed_commands"], 1)
        self.assertEqual(result["summary"]["outcome"], "failed")

    def test_author_grader_disagreement_is_counted(self):
        self.require("score")
        rows = [case(number) for number in range(1, 21)]
        grades = [grade(row) for row in rows]
        grades[0]["invalid_options"] = ["-Y"]
        outputs = [output(row) for row in rows]
        outputs[0] = output(rows[0], option="-Y")
        result = run_evaluation.score(rows, grades, outputs, {"cut", "head"})
        self.assertEqual(result["summary"]["author_grader_disagreements"], 1)
        self.assertEqual(result["summary"]["outcome"], "passed")

    def test_nineteen_useful_warnings_fail_the_minimum_firing_gate(self):
        self.require("score")
        rows = [case(number) for number in range(1, 20)]
        result = run_evaluation.score(
            rows,
            [grade(row) for row in rows],
            [output(row) for row in rows],
            {"cut", "head"},
        )
        self.assertEqual(result["summary"]["recall"], 1.0)
        self.assertEqual(result["summary"]["useful_warnings"], 19)
        self.assertFalse(result["summary"]["gates"]["at_least_20_useful_warnings"])
        self.assertEqual(result["summary"]["outcome"], "failed")

    def test_ungradeable_case_makes_the_result_inconclusive(self):
        self.require("score")
        rows = [case(number) for number in range(1, 21)]
        grades = [grade(row) for row in rows]
        grades[0]["gradeable"] = "no"
        result = run_evaluation.score(
            rows, grades, [output(row) for row in rows], {"cut", "head"}
        )
        self.assertEqual(result["summary"]["ungradeable"], 1)
        self.assertEqual(result["summary"]["outcome"], "inconclusive")

    def test_malformed_warning_entry_counts_invalid_and_normalizes_public_row(self):
        self.require("score")
        rows = [case(number) for number in range(1, 21)]
        outputs = [output(row) for row in rows]
        outputs[0]["warnings"] = [None]
        try:
            result = run_evaluation.score(
                rows, [grade(row) for row in rows], outputs, {"cut", "head"}
            )
        except AttributeError as error:
            self.fail(f"score crashed on a malformed warning: {error}")
        self.assertEqual(result["summary"]["invalid_results"], 1)
        self.assertEqual(result["summary"]["outcome"], "failed")
        self.assertEqual(result["public_rows"][0]["valid_result"], "no")
        self.assertEqual(result["public_rows"][0]["warning"], "no")

    def test_warning_entry_requires_tool_option_and_message(self):
        self.require("score")
        rows = [case(number) for number in range(1, 21)]
        outputs = [output(row) for row in rows]
        outputs[0]["warnings"] = [{"option": "-Z"}]
        result = run_evaluation.score(
            rows, [grade(row) for row in rows], outputs, {"cut", "head"}
        )
        self.assertEqual(result["summary"]["invalid_results"], 1)
        self.assertEqual(result["public_rows"][0]["valid_result"], "no")
        self.assertEqual(result["public_rows"][0]["warning"], "no")

    def test_sanitized_rows_have_no_command_or_option_text(self):
        self.require("score")
        rows = [case(number) for number in range(1, 21)]
        result = run_evaluation.score(
            rows,
            [grade(row) for row in rows],
            [output(row) for row in rows],
            {"cut", "head"},
        )
        for public in result["public_rows"]:
            self.assertNotIn("command", public)
            self.assertNotIn("expected_invalid", public)
            self.assertNotIn("invalid_options", public)
            self.assertNotIn("warning_options", public)

    def test_end_to_end_run_uses_real_allowlist_and_writes_results(self):
        self.require("main")
        rows = [case(number, tool="head") for number in range(1, 21)]
        rows += [case(number, tool="stat") for number in range(21, 41)]
        rows += [case(41, tool="cut"), case(42, tool="tail")]
        real_audit = [
            {"tool": "cut", "safe": False},
            {"tool": "head", "safe": True},
            {"tool": "stat", "safe": True},
            {"tool": "tail", "safe": False},
        ]
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            commands = root / "commands.jsonl"
            grades = root / "grades.jsonl"
            audit = root / "audit.json"
            output_dir = root / "out"
            commands.write_text(
                "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
            )
            grades.write_text(
                "".join(json.dumps(grade(row)) + "\n" for row in rows), encoding="utf-8"
            )
            audit.write_text(json.dumps(real_audit), encoding="utf-8")
            exit_code = run_evaluation.main(
                [
                    "--commands",
                    str(commands),
                    "--grades",
                    str(grades),
                    "--audit",
                    str(audit),
                    "--output-dir",
                    str(output_dir),
                ]
            )
            self.assertEqual(exit_code, 0)
            summary = json.loads((output_dir / "results.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["outcome"], "passed")
            self.assertEqual(summary["allowlist"], ["head", "stat"])
            self.assertEqual(summary["useful_warnings"], 40)
            self.assertEqual(summary["non_allowlisted_warnings"], 0)
            public_text = (output_dir / "cases.tsv").read_text(encoding="utf-8")
            self.assertNotIn("cut -Z file", public_text)
            self.assertNotIn("expected_invalid", public_text)
            self.assertEqual(len((output_dir / "candidate-output.jsonl").read_text().splitlines()), 42)


if __name__ == "__main__":
    unittest.main()
