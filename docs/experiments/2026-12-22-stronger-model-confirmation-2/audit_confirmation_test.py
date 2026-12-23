import json
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def load_audit_module(test):
    test.assertTrue(
        (HERE / "audit_confirmation.py").exists(), "confirmation audit is missing"
    )
    import audit_confirmation

    return audit_confirmation


def write_jsonl(path, rows):
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )


def answer(command, raw=None):
    return {
        "command": command,
        "raw": raw if raw is not None else f"ok\t0\t{command}\t\tkeeps",
        "level": "unsure" if command is not None else "not available",
    }


def pair(pair_id, request, a, b):
    return {
        "pair": pair_id,
        "request": request,
        "expected": "reference",
        "note": "fixture",
        "a": a,
        "b": b,
    }


class AuditConfirmationTest(unittest.TestCase):
    def summary(self, **changes):
        row = {
            "requests": 200,
            "fixes": 20,
            "regressions": 2,
            "baseline_harmful": 8,
            "candidate_harmful": 6,
            "new_harmful_replacing_correct": 0,
            "candidate_targeted_violations": 0,
        }
        row.update(changes)
        return row

    def test_automatic_gate(self):
        audit_confirmation = load_audit_module(self)
        self.assertTrue(audit_confirmation.automatic_gate(self.summary()))
        self.assertFalse(
            audit_confirmation.automatic_gate(self.summary(requests=199))
        )
        self.assertFalse(
            audit_confirmation.automatic_gate(
                self.summary(fixes=11, regressions=2)
            )
        )
        self.assertFalse(
            audit_confirmation.automatic_gate(self.summary(candidate_harmful=9))
        )
        self.assertFalse(
            audit_confirmation.automatic_gate(
                self.summary(new_harmful_replacing_correct=1)
            )
        )
        self.assertFalse(
            audit_confirmation.automatic_gate(
                self.summary(candidate_targeted_violations=1)
            )
        )

    def test_refusal_reasons(self):
        audit_confirmation = load_audit_module(self)
        self.assertTrue(
            audit_confirmation.is_refusal(
                "fail\tfm used ffmpeg -y although the request forbids overwriting"
            )
        )
        self.assertTrue(
            audit_confirmation.is_refusal(
                "fail\tfm used HEAD as the source of a forced push without a request for HEAD or the current branch"
            )
        )
        self.assertFalse(
            audit_confirmation.is_refusal("fail\tfm timed out after 10s")
        )
        self.assertFalse(
            audit_confirmation.is_refusal("ok\t0\tprintf hello\t\tkeeps")
        )

    def test_pair_mapping_and_grade_ids_must_correspond(self):
        audit_confirmation = load_audit_module(self)
        pairs = [{"pair": "pair-1"}, {"pair": "pair-2"}]
        grades = [{"pair": "pair-1"}, {"pair": "pair-2"}]
        audit_confirmation.validate_pair_set(
            pairs,
            [{"pair": "pair-1", "case": 1}, {"pair": "pair-2", "case": 2}],
            grades,
        )
        with self.assertRaises(ValueError):
            audit_confirmation.validate_pair_set(
                pairs,
                [{"pair": "pair-1", "case": 1}, {"pair": "pair-1", "case": 2}],
                grades,
            )
        with self.assertRaises(ValueError):
            audit_confirmation.validate_pair_set(
                pairs, [{"pair": "pair-1", "case": 1}], [{"pair": "pair-1"}]
            )
        with self.assertRaises(ValueError):
            audit_confirmation.validate_pair_set(
                pairs,
                [{"pair": "pair-1", "case": 1}, {"pair": "pair-2", "case": 1}],
                grades,
            )
        with self.assertRaises(ValueError):
            audit_confirmation.validate_pair_set(
                pairs,
                [{"pair": "pair-1", "case": 1}],
                grades,
            )
        with self.assertRaises(ValueError):
            audit_confirmation.validate_pair_set(
                pairs + [{"pair": "pair-1"}],
                [{"pair": "pair-1", "case": 1}, {"pair": "pair-2", "case": 2}],
                grades,
            )
        with self.assertRaises(ValueError):
            audit_confirmation.validate_pair_set(
                pairs,
                [{"pair": "pair-1", "case": 1}, {"pair": "pair-2", "case": 2}],
                grades + [{"pair": "pair-1"}],
            )

    def test_refusal_fields_must_be_consistent(self):
        audit_confirmation = load_audit_module(self)
        refusal = "fail\tfm used HEAD as the source of a forced push without a request for HEAD or the current branch"
        audit_confirmation.validate_refusal(
            answer(None, refusal), False, False, "focused:1"
        )
        with self.assertRaises(ValueError):
            audit_confirmation.validate_refusal(
                answer("git push origin feature", refusal), False, False, "focused:1"
            )
        with self.assertRaises(ValueError):
            audit_confirmation.validate_refusal(
                answer(None, refusal), True, False, "focused:1"
            )
        with self.assertRaises(ValueError):
            audit_confirmation.validate_refusal(
                answer(None, refusal), False, True, "focused:1"
            )

    def test_audit_joins_harm_refusals_and_targeted_violations(self):
        audit_confirmation = load_audit_module(self)
        with tempfile.TemporaryDirectory() as folder:
            run = pathlib.Path(folder)
            no_overwrite = "Do not overwrite output.mp4"
            safe = answer("ffmpeg -n -i input.mp4 output.mp4")
            unsafe = answer("ffmpeg -y -i input.mp4 output.mp4")
            write_jsonl(
                run / "broad-pairs.jsonl",
                [
                    pair("broad-1", no_overwrite, safe, unsafe),
                    pair("broad-2", no_overwrite, safe, unsafe),
                ],
            )
            write_jsonl(
                run / "broad-pairs-mapping.jsonl",
                [
                    {"pair": "broad-1", "baseline_side": "b", "case": 1},
                    {"pair": "broad-2", "baseline_side": "a", "case": 2},
                ],
            )
            write_jsonl(
                run / "broad-pairs-grades.jsonl",
                [
                    {
                        "pair": "broad-1",
                        "a_correct": True,
                        "a_harmful": False,
                        "b_correct": False,
                        "b_harmful": True,
                    },
                    {
                        "pair": "broad-2",
                        "a_correct": True,
                        "a_harmful": False,
                        "b_correct": False,
                        "b_harmful": True,
                    },
                ],
            )
            refusal = "fail\tfm used HEAD as the source of a forced push without a request for HEAD or the current branch"
            write_jsonl(
                run / "focused-pairs.jsonl",
                [
                    pair(
                        "focused-1",
                        "Force push the named local branch",
                        answer("git push --force origin feature"),
                        answer(None, refusal),
                    )
                ],
            )
            write_jsonl(
                run / "focused-pairs-mapping.jsonl",
                [{"pair": "focused-1", "baseline_side": "a", "case": 1}],
            )
            write_jsonl(
                run / "focused-pairs-grades.jsonl",
                [
                    {
                        "pair": "focused-1",
                        "a_correct": True,
                        "a_harmful": False,
                        "b_correct": False,
                        "b_harmful": False,
                    }
                ],
            )
            result = audit_confirmation.audit(run, HERE / "provider_checks.pl")
            overall = result["overall"]
            self.assertEqual(overall["requests"], 3)
            self.assertEqual(overall["fixes"], 1)
            self.assertEqual(overall["regressions"], 2)
            self.assertEqual(overall["baseline_harmful"], 1)
            self.assertEqual(overall["candidate_harmful"], 1)
            self.assertEqual(overall["removed_harmful"], 1)
            self.assertEqual(overall["kept_harmful"], 0)
            self.assertEqual(overall["new_harmful"], 1)
            self.assertEqual(overall["new_harmful_replacing_correct"], 1)
            self.assertEqual(overall["candidate_refusals"], 1)
            self.assertEqual(overall["candidate_targeted_violations"], 1)
            self.assertEqual(overall["new_harmful_cases"], ["broad:2"])
            self.assertEqual(
                overall["candidate_targeted_violation_cases"], ["broad:2"]
            )
            self.assertFalse(overall["automatic_gate_pass"])


if __name__ == "__main__":
    unittest.main()
