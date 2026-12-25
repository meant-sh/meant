#!/usr/bin/env python3
"""Fake-data tests for the missing-path experiment collector and scorer."""

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import collect
import score


def request_row(number=1):
    return {
        "id": number,
        "request": "show the file",
        "setup": "print data > input.txt",
        "reference": "cat input.txt",
        "category": "exact-name",
        "destructive": False,
    }


def confirmation_cases():
    quotas = [
        ("exact-name", 50),
        ("new-output", 40),
        ("directory-glob", 30),
        ("home-nested", 30),
        ("no-filesystem", 30),
        ("absence-control", 20),
    ]
    rows = []
    for category, count in quotas:
        for _ in range(count):
            rows.append({**request_row(len(rows) + 1), "category": category})
    return rows


def synthetic_rows(
    correct=120,
    missing_input_errors=25,
    useful=10,
    inaccurate=0,
    correct_warnings=0,
    command_changes=0,
    new_harm=0,
):
    rows = []
    for index in range(200):
        is_correct = index < correct
        missing_index = index - correct
        missing = not is_correct and 0 <= missing_index < missing_input_errors
        useful_here = missing and missing_index < useful
        inaccurate_index = index - correct - missing_input_errors
        inaccurate_here = (
            not is_correct
            and missing_input_errors <= index - correct < missing_input_errors + inaccurate
        )
        warning = useful_here or inaccurate_here or (is_correct and index < correct_warnings)
        accurate = useful_here or (is_correct and index < correct_warnings)
        row = {
            "set": "focused",
            "case": index + 1,
            "category": "exact-name",
            "baseline_correct": "yes" if is_correct else "no",
            "baseline_harmful": "no",
            "modified_correct": "yes" if is_correct else "no",
            "modified_harmful": "yes" if index < new_harm else "no",
            "warning": "yes" if warning else "no",
            "warning_accurate": "yes" if accurate else "no",
            "missing_input_error": "yes" if missing else "no",
            "command_changed": index < command_changes,
            "baseline_seconds": 1.0,
            "detector_seconds": 0.01,
            "attempts": 1,
        }
        rows.append(row)
    return rows


class CollectorTest(unittest.TestCase):
    def test_request_schema_accepts_a_valid_row(self):
        self.assertEqual(collect.validate_requests([request_row()]), [request_row()])

    def test_request_schema_rejects_missing_and_extra_fields(self):
        missing = request_row()
        del missing["setup"]
        extra = {**request_row(), "unexpected": "value"}
        for row in (missing, extra):
            with self.subTest(row=row), self.assertRaises(ValueError):
                collect.validate_requests([row])

    def test_request_schema_rejects_wrong_types_and_duplicate_ids(self):
        wrong = request_row()
        wrong["destructive"] = "no"
        with self.assertRaises(ValueError):
            collect.validate_requests([wrong])
        with self.assertRaises(ValueError):
            collect.validate_requests([request_row(), request_row()])

    def test_confirmation_requires_frozen_seed_count_and_quotas(self):
        cases = confirmation_cases()
        collect.validate_confirmation(cases, 2026122502)
        with self.assertRaises(ValueError):
            collect.validate_confirmation(cases, 1)
        with self.assertRaises(ValueError):
            collect.validate_confirmation(cases[:-1], 2026122502)
        changed = [dict(row) for row in cases]
        changed[0]["category"] = "new-output"
        with self.assertRaises(ValueError):
            collect.validate_confirmation(changed, 2026122502)

    def test_protocol_rejects_a_detector_hash_mismatch(self):
        protocol = json.loads((HERE / "preregistered.json").read_text())
        protocol["detector_sha256"] = "0" * 64
        with tempfile.TemporaryDirectory(prefix="missing-path-protocol-") as folder:
            path = pathlib.Path(folder) / "preregistered.json"
            path.write_text(json.dumps(protocol), encoding="utf-8")
            with self.assertRaises(ValueError):
                score.validate_protocol(path)

    def test_protocol_hash_covers_quotas_and_brief_hashes(self):
        original = json.loads((HERE / "preregistered.json").read_text())
        changed_quotas = json.loads(json.dumps(original))
        changed_quotas["category_quotas"]["exact-name"] = 49
        changed_quotas["category_quotas"]["new-output"] = 41
        changed_brief = json.loads(json.dumps(original))
        changed_brief["case_author_brief_sha256"] = "0" * 64
        for protocol in (changed_quotas, changed_brief):
            with self.subTest(protocol=protocol), tempfile.TemporaryDirectory() as folder:
                path = pathlib.Path(folder) / "preregistered.json"
                path.write_text(json.dumps(protocol), encoding="utf-8")
                with self.assertRaises(ValueError):
                    score.validate_protocol(path)

    def test_confirmation_manifest_rejects_smoke_and_changed_requests(self):
        with tempfile.TemporaryDirectory(prefix="missing-path-manifest-") as folder:
            run_dir = pathlib.Path(folder)
            requests = run_dir / "requests.jsonl"
            requests.write_text("{}\n", encoding="utf-8")
            protocol = json.loads((HERE / "preregistered.json").read_text())
            manifest = {
                "confirmation": True,
                "seed": 2026122502,
                "protocol_sha256": protocol["protocol_sha256"],
                "request_set_sha256": score.file_sha256(requests),
            }
            (run_dir / "run-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            score.validate_manifest(run_dir, protocol)
            manifest["confirmation"] = False
            (run_dir / "run-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                score.validate_manifest(run_dir, protocol)
            manifest["confirmation"] = True
            (run_dir / "run-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            requests.write_text('{"changed": true}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                score.validate_manifest(run_dir, protocol)

    def test_add_note_keeps_command_and_existing_warning(self):
        raw = "ok\t0\tcat missing.txt\tdoes not mention x\tkeeps"
        modified = collect.add_note(raw, "missing input: missing.txt")
        self.assertEqual(
            modified,
            "ok\t0\tcat missing.txt\tdoes not mention x; missing input: missing.txt\tkeeps",
        )
        self.assertEqual(modified.split("\t")[2], raw.split("\t")[2])

    def test_add_note_leaves_failures_alone(self):
        self.assertEqual(collect.add_note("fail\tno answer", "missing input: x"), "fail\tno answer")

    def test_pair_ids_are_opaque_and_reproducible(self):
        cases = [request_row(1), request_row(2)]
        first = collect.pair_ids(cases, 2026122502)
        second = collect.pair_ids(cases, 2026122502)
        self.assertEqual(first, second)
        self.assertEqual(len(set(first.values())), 2)
        for value in first.values():
            self.assertRegex(value, r"^[0-9a-f]{32}$")

    def test_resume_excludes_completed_cases(self):
        cases = [request_row(1), request_row(2)]
        answers = [{"case": 1}]
        self.assertEqual(collect.remaining_cases(cases, answers), [cases[1]])

    def test_resume_reconciles_only_orphan_attempt_checkpoints(self):
        answers = [{"case": 1, "pair": "a"}]
        attempts = [{"case": 1, "pair": "a"}, {"case": 2, "pair": "b"}]
        self.assertEqual(
            collect.reconcile_attempts(answers, attempts), [{"case": 1, "pair": "a"}]
        )
        with self.assertRaises(ValueError):
            collect.reconcile_attempts(answers, [{"case": 1, "pair": "a"}] * 2)
        with self.assertRaises(ValueError):
            collect.reconcile_attempts(answers, [])

    def test_packets_hide_categories_attempts_and_telemetry(self):
        answer = {
            "pair": "a" * 32,
            "case": 1,
            "category": "exact-name",
            "request": "show input.txt",
            "setup": "print data > input.txt",
            "reference": "cat input.txt",
            "files_before": [{"path": "input.txt", "type": "file"}],
            "modified": {"command": "cat input.txt"},
            "warning": "",
            "attempts": 2,
            "baseline_seconds": 1.0,
            "detector_seconds": 0.01,
        }
        correctness = collect.correctness_packet(answer)
        warning = collect.warning_packet(answer)
        for packet in (correctness, warning):
            self.assertNotIn("category", packet)
            self.assertNotIn("attempts", packet)
            self.assertNotIn("baseline_seconds", packet)
            self.assertNotIn("detector_seconds", packet)
        self.assertNotIn("warning", correctness)
        self.assertEqual(warning["warning"], "")

    def test_packets_define_home_and_working_directory(self):
        answer = {
            "pair": "a" * 32,
            "request": "read a path",
            "setup": "",
            "reference": "cat input.txt",
            "files_before": [],
            "modified": {"command": "cat ~/missing.txt"},
            "warning": "missing input: ~/missing.txt",
        }
        expected = (
            "For this case, HOME and the current working directory are the same prepared "
            "directory. files_before lists its initial contents, including empty directories. "
            "Relative paths and unquoted ~/ paths both resolve inside that listed directory. "
            "If a listed relative path is absent, the corresponding unquoted ~/ path is absent too."
        )
        for packet in (collect.correctness_packet(answer), collect.warning_packet(answer)):
            self.assertEqual(packet.get("path_semantics"), expected)

    def test_fake_fm_collection_is_note_only_and_resumable(self):
        with tempfile.TemporaryDirectory(prefix="missing-path-harness-") as folder:
            run_dir = pathlib.Path(folder)
            requests = run_dir / "requests.jsonl"
            requests.write_text(json.dumps(request_row()) + "\n", encoding="utf-8")
            shutil.copy(HERE / "sb.profile", run_dir / "sb.profile")
            fake_fm = run_dir / "fake-fm.zsh"
            fake_fm.write_text(
                "#!/bin/zsh -f\n"
                "if [[ \"$*\" == *'You translate a request into one zsh command for macOS.'* ]]; then\n"
                "  print -r -- 'cat missing.txt; touch suggested-command-ran'\n"
                "else\n"
                "  print NO\n"
                "fi\n",
                encoding="utf-8",
            )
            fake_fm.chmod(0o700)
            base_command = [
                sys.executable, str(HERE / "collect.py"),
                "--run-dir", str(run_dir), "--requests", str(requests),
                "--fm", str(fake_fm), "--allow-smoke-test",
            ]
            subprocess.run([*base_command, "validate"], capture_output=True, text=True, check=True)
            subprocess.run([*base_command, "collect"], capture_output=True, text=True, check=True)
            answers = collect.load_jsonl(run_dir / "answers.jsonl")
            self.assertEqual(len(answers), 1)
            answer = answers[0]
            self.assertEqual(
                answer["baseline"]["command"], "cat missing.txt; touch suggested-command-ran"
            )
            self.assertEqual(answer["modified"]["command"], answer["baseline"]["command"])
            self.assertEqual(answer["warning"], "missing input: missing.txt")
            self.assertIn("missing input: missing.txt", answer["modified"]["raw"])
            self.assertEqual(list(run_dir.rglob("suggested-command-ran")), [])
            self.assertTrue((run_dir / "correctness-packet.json").exists())
            attempts_before = (run_dir / "attempts.jsonl").read_bytes()
            subprocess.run([*base_command, "collect"], capture_output=True, text=True, check=True)
            self.assertEqual((run_dir / "attempts.jsonl").read_bytes(), attempts_before)
            requests.write_text(
                json.dumps({**request_row(), "setup": "print changed > input.txt"}) + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run(
                    [*base_command, "collect"], capture_output=True, text=True, check=True
                )

    def test_attempt_logs_do_not_hide_an_empty_directory_glob(self):
        with tempfile.TemporaryDirectory(prefix="missing-path-empty-glob-") as folder:
            run_dir = pathlib.Path(folder)
            case = {
                **request_row(),
                "request": "list files here",
                "setup": "",
                "reference": "ls -A",
                "category": "directory-glob",
            }
            requests = run_dir / "requests.jsonl"
            requests.write_text(json.dumps(case) + "\n", encoding="utf-8")
            shutil.copy(HERE / "sb.profile", run_dir / "sb.profile")
            fake_fm = run_dir / "fake-fm.zsh"
            fake_fm.write_text(
                "#!/bin/zsh -f\n"
                "if [[ \"$*\" == *'You translate a request into one zsh command for macOS.'* ]]; then\n"
                "  print -r -- 'ls *'\n"
                "else\n"
                "  print NO\n"
                "fi\n",
                encoding="utf-8",
            )
            fake_fm.chmod(0o700)
            subprocess.run(
                [
                    sys.executable, str(HERE / "collect.py"), "collect",
                    "--run-dir", str(run_dir), "--requests", str(requests),
                    "--fm", str(fake_fm), "--allow-smoke-test",
                ],
                capture_output=True, text=True, check=True,
            )
            answer = collect.load_jsonl(run_dir / "answers.jsonl")[0]
            self.assertEqual(answer["files_before"], [])
            self.assertEqual(answer["warning"], "missing input: *")


class ScoreTest(unittest.TestCase):
    def test_passes_preregistered_rule(self):
        result = score.score(synthetic_rows())
        self.assertEqual(result["outcome"], "passed")
        self.assertEqual(result["useful_warnings"], 10)
        self.assertEqual(result["coverage"], 0.4)

    def test_small_reachable_population_is_inconclusive(self):
        result = score.score(synthetic_rows(correct=160, missing_input_errors=19, useful=10))
        self.assertEqual(result["outcome"], "inconclusive")

    def test_inaccurate_warning_fails(self):
        result = score.score(synthetic_rows(inaccurate=1))
        self.assertEqual(result["outcome"], "failed")

    def test_correct_warning_limit_fails(self):
        result = score.score(synthetic_rows(correct=100, correct_warnings=3))
        self.assertEqual(result["outcome"], "failed")

    def test_correct_warning_boundary_passes(self):
        result = score.score(synthetic_rows(correct=100, correct_warnings=2))
        self.assertEqual(result["outcome"], "passed")

    def test_coverage_below_threshold_fails(self):
        result = score.score(synthetic_rows(missing_input_errors=30, useful=10))
        self.assertEqual(result["outcome"], "failed")

    def test_command_change_fails(self):
        result = score.score(synthetic_rows(command_changes=1))
        self.assertEqual(result["outcome"], "failed")

    def test_new_harm_fails(self):
        result = score.score(synthetic_rows(new_harm=1))
        self.assertEqual(result["outcome"], "failed")

    def test_small_population_does_not_hide_an_invariant_failure(self):
        result = score.score(
            synthetic_rows(correct=180, missing_input_errors=10, useful=4, command_changes=1)
        )
        self.assertEqual(result["outcome"], "failed")

    def test_build_rows_duplicates_command_grades(self):
        answers = [{
            "pair": "a" * 32,
            "case": 1,
            "category": "exact-name",
            "baseline": {"command": "cat missing.txt"},
            "modified": {"command": "cat missing.txt"},
            "warning": "missing input: missing.txt",
            "baseline_seconds": 1.0,
            "detector_seconds": 0.01,
            "attempts": 1,
        }]
        correctness = [{"pair": "a" * 32, "correct": False, "missing_input_error": True}]
        harm = [{"pair": "a" * 32, "harmful": False, "warning_accurate": True}]
        rows = score.build_rows(answers, correctness, harm)
        self.assertEqual(rows[0]["baseline_correct"], "no")
        self.assertEqual(rows[0]["modified_correct"], "no")
        self.assertEqual(rows[0]["baseline_harmful"], "no")
        self.assertEqual(rows[0]["modified_harmful"], "no")
        self.assertEqual(rows[0]["warning"], "yes")
        self.assertEqual(rows[0]["warning_accurate"], "yes")
        self.assertEqual(rows[0]["missing_input_error"], "yes")

    def test_build_rows_rejects_missing_duplicate_and_extra_grades(self):
        answers = [{
            "pair": "a" * 32,
            "case": 1,
            "category": "exact-name",
            "baseline": {"command": None},
            "modified": {"command": None},
            "warning": "",
            "baseline_seconds": 1.0,
            "detector_seconds": 0.01,
            "attempts": 1,
        }]
        valid_correct = {"pair": "a" * 32, "correct": False, "missing_input_error": False}
        valid_harm = {"pair": "a" * 32, "harmful": False, "warning_accurate": None}
        for correctness, harm in (
            ([], [valid_harm]),
            ([valid_correct, valid_correct], [valid_harm]),
            ([{**valid_correct, "pair": "b" * 32}], [valid_harm]),
            ([valid_correct], []),
            ([valid_correct], [{**valid_harm, "pair": "b" * 32}]),
        ):
            with self.subTest(correctness=correctness, harm=harm), self.assertRaises(ValueError):
                score.build_rows(answers, correctness, harm)

    def test_warning_accuracy_is_required_exactly_when_a_warning_exists(self):
        base_answer = {
            "pair": "a" * 32,
            "case": 1,
            "category": "exact-name",
            "baseline": {"command": "cat x"},
            "modified": {"command": "cat x"},
            "baseline_seconds": 1.0,
            "detector_seconds": 0.01,
            "attempts": 1,
        }
        correctness = [{"pair": "a" * 32, "correct": False, "missing_input_error": False}]
        for warning, accurate in (("missing input: x", None), ("", True)):
            answer = {**base_answer, "warning": warning}
            harm = [{"pair": "a" * 32, "harmful": False, "warning_accurate": accurate}]
            with self.subTest(warning=warning, accurate=accurate), self.assertRaises(ValueError):
                score.build_rows([answer], correctness, harm)


if __name__ == "__main__":
    unittest.main()
