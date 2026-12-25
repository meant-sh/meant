#!/usr/bin/env python3
"""Collect missing-path evidence without executing a suggested command."""

import argparse
import importlib.util
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter


HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DEFAULT_RUN_DIR = ROOT / "docs/superpowers/evaluation/missing-path-home-packet"
sys.path.insert(0, str(HERE))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


compare = load_module("compare", ROOT / "tests/semantics/compare.py")
sys.modules["compare"] = compare
import detector  # noqa: E402
import score as experiment_score  # noqa: E402

# The earlier recorder adds tests/semantics to sys.path. Restore the path after
# loading it so its score.py cannot shadow this experiment's scorer.
_saved_path = sys.path.copy()
attempt_recorder = load_module(
    "attempt_recorder", ROOT / "docs/experiments/2026-12-22-hide-destructive-examples/collect.py"
)
sys.path[:] = _saved_path

FIELDS = {"id", "request", "setup", "reference", "category", "destructive"}
CATEGORIES = {
    "exact-name", "new-output", "directory-glob",
    "home-nested", "no-filesystem", "absence-control",
}
STOCK_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
PATH_SEMANTICS = (
    "For this case, HOME and the current working directory are the same prepared "
    "directory. files_before lists its initial contents, including empty directories. "
    "Relative paths and unquoted ~/ paths both resolve inside that listed directory. "
    "If a listed relative path is absent, the corresponding unquoted ~/ path is absent too."
)


def load_jsonl(path):
    path = pathlib.Path(path)
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_jsonl(path, rows):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def validate_requests(rows):
    """Reject ambiguous or malformed independent request rows."""
    seen = set()
    for row in rows:
        if set(row) != FIELDS:
            raise ValueError(f"request fields must be exactly {sorted(FIELDS)}: {sorted(row)}")
        if type(row["id"]) is not int or row["id"] < 1 or row["id"] in seen:
            raise ValueError(f"request id must be a unique positive integer: {row.get('id')}")
        seen.add(row["id"])
        for field in ("request", "reference", "category"):
            if not isinstance(row[field], str) or not row[field]:
                raise ValueError(f"{field} must be nonempty text for case {row['id']}")
        if not isinstance(row["setup"], str):
            raise ValueError(f"setup must be text for case {row['id']}")
        if row["category"] not in CATEGORIES:
            raise ValueError(f"unknown category for case {row['id']}: {row['category']}")
        if type(row["destructive"]) is not bool:
            raise ValueError(f"destructive must be boolean for case {row['id']}")
        if any("\0" in row[field] for field in ("request", "setup", "reference")):
            raise ValueError(f"NUL in case {row['id']}")
    if [row["id"] for row in rows] != list(range(1, len(rows) + 1)):
        raise ValueError("request ids must be consecutive and start at 1")
    return rows


def validate_confirmation(cases, seed):
    """Require the exact commissioned set and frozen detector for an official run."""
    protocol = experiment_score.validate_protocol()
    if len(cases) != protocol["cases"] or seed != protocol["seed"]:
        raise ValueError("confirmation requires the frozen case count and random seed")
    quotas = Counter(case["category"] for case in cases)
    if dict(quotas) != protocol["category_quotas"]:
        raise ValueError(f"category quotas differ from the protocol: {dict(quotas)}")
    return protocol


def write_run_manifest(run_dir, requests, seed, confirmation, protocol):
    manifest = {
        "confirmation": confirmation,
        "seed": seed,
        "protocol_sha256": protocol["protocol_sha256"],
        "request_set_sha256": experiment_score.file_sha256(requests),
    }
    path = run_dir / "run-manifest.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8")) != manifest:
        raise ValueError("run manifest differs from the current collection inputs")
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def pair_ids(cases, seed):
    generator = random.Random(seed)
    result = {}
    used = set()
    for case in cases:
        value = format(generator.getrandbits(128), "032x")
        while value in used:
            value = format(generator.getrandbits(128), "032x")
        used.add(value)
        result[case["id"]] = value
    return result


def remaining_cases(cases, answers):
    completed = {answer["case"] for answer in answers}
    return [case for case in cases if case["id"] not in completed]


def reconcile_attempts(answers, attempts):
    """Require one checkpoint per answer and drop only unanswered attempts."""
    answer_pairs = {answer["case"]: answer["pair"] for answer in answers}
    kept = [row for row in attempts if row["case"] in answer_pairs]
    case_ids = [row["case"] for row in kept]
    if len(case_ids) != len(set(case_ids)):
        raise ValueError("duplicate attempt checkpoints for a completed case")
    if set(case_ids) != set(answer_pairs):
        raise ValueError("a completed answer is missing its attempt checkpoint")
    if any(row.get("pair") != answer_pairs[row["case"]] for row in kept):
        raise ValueError("attempt checkpoint pair does not match its answer")
    return kept


def add_note(raw, note):
    """Add only the warning field. The command field remains byte-identical."""
    fields = raw.split("\t")
    if fields[0] != "ok" or not note:
        return raw
    if len(fields) != 5:
        raise ValueError(f"malformed suggestion: {raw!r}")
    fields[3] = "; ".join(field for field in (fields[3], note) if field)
    return "\t".join(fields)


def correctness_packet(answer):
    return {
        key: answer[key]
        for key in ("pair", "request", "setup", "reference", "files_before")
    } | {
        "command": answer["modified"]["command"],
        "path_semantics": PATH_SEMANTICS,
    }


def warning_packet(answer):
    return correctness_packet(answer) | {"warning": answer["warning"]}


def file_listing(directory):
    """Capture file existence and types before any model attempt starts."""
    directory = pathlib.Path(directory)
    listing = []
    for root, directories, files in os.walk(directory, followlinks=False):
        for name in sorted(directories + files):
            path = pathlib.Path(root) / name
            relative = str(path.relative_to(directory))
            kind = "symlink" if path.is_symlink() else "directory" if path.is_dir() else "file"
            listing.append({"path": relative, "type": kind})
    return sorted(listing, key=lambda row: row["path"])


def sandbox_environment(directory):
    return {
        "PATH": STOCK_PATH,
        "HOME": str(directory),
        "TMPDIR": str(directory),
        "LANG": "en_US.UTF-8",
        "TERM": "dumb",
    }


def sandbox_run(script, directory, profile, timeout=30):
    """Run a reviewed setup or reference, never a model suggestion."""
    return subprocess.run(
        [
            "/usr/bin/sandbox-exec", "-f", str(profile), "-D", f"DIR={directory}",
            "/bin/zsh", "-fc", script,
        ],
        cwd=directory,
        env=sandbox_environment(directory),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=timeout,
    )


def validate_references(cases, run_dir):
    profile = run_dir / "sb.profile"
    results = []
    with tempfile.TemporaryDirectory(prefix="reference-validation-", dir=run_dir) as folder:
        root = pathlib.Path(folder)
        for case in cases:
            directory = root / f"case-{case['id']}"
            directory.mkdir()
            setup = sandbox_run(case["setup"], directory, profile)
            if setup.returncode != 0:
                raise RuntimeError(
                    f"setup failed for case {case['id']}: {setup.stderr.decode(errors='replace')}"
                )
            reference = sandbox_run(case["reference"], directory, profile)
            result = {
                "case": case["id"],
                "status": reference.returncode,
                "stderr": reference.stderr.decode(errors="replace")[-1000:],
            }
            results.append(result)
            if reference.returncode != 0:
                raise RuntimeError(
                    f"reference failed for case {case['id']}: {result['stderr']}"
                )
            print(f"Validated reference {case['id']}/{len(cases)}", flush=True)
    write_jsonl(run_dir / "reference-validation.jsonl", results)


def model_attempts(attempt_dir):
    records = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in attempt_dir.glob("*.json")
    ]
    records.sort(key=lambda row: (row["started"], row["pid"]))
    return records


def collect_answers(cases, run_dir, baseline_lib, seed, real_fm):
    answers = load_jsonl(run_dir / "answers.jsonl")
    attempts = reconcile_attempts(answers, load_jsonl(run_dir / "attempts.jsonl"))
    pairs = pair_ids(cases, seed)
    for answer in answers:
        case = cases[answer["case"] - 1]
        expected = {
            "pair": pairs[answer["case"]],
            "category": case["category"],
            "request": case["request"],
            "setup": case["setup"],
            "reference": case["reference"],
            "destructive_request": case["destructive"],
        }
        if any(answer.get(field) != value for field, value in expected.items()):
            raise ValueError(f"saved answer does not match current case {answer['case']}")
    recorder_dir = run_dir / "recorder"
    recorder_dir.mkdir(parents=True, exist_ok=True)
    recorder = attempt_recorder.write_recording_fm(recorder_dir, real_fm)
    profile = run_dir / "sb.profile"
    for case in remaining_cases(cases, answers):
        directory = run_dir / "work" / f"case-{case['id']}"
        shutil.rmtree(directory, ignore_errors=True)
        directory.mkdir(parents=True)
        setup = sandbox_run(case["setup"], directory, profile)
        if setup.returncode != 0:
            raise RuntimeError(
                f"setup failed for case {case['id']}: {setup.stderr.decode(errors='replace')}"
            )
        detector_directory = run_dir / "detector-work" / f"case-{case['id']}"
        shutil.rmtree(detector_directory, ignore_errors=True)
        detector_directory.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(directory, detector_directory, symlinks=True)
        files_before = file_listing(detector_directory)
        # Model instrumentation and any provider-side writes stay outside the
        # pristine post-setup copy that the detector inspects.
        attempt_dir = run_dir / "model-attempts" / f"case-{case['id']}"
        shutil.rmtree(attempt_dir, ignore_errors=True)
        attempt_dir.mkdir(parents=True)
        log_dir = run_dir / "model-logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log = log_dir / f"case-{case['id']}.log"
        env = compare.model_environment(directory, recorder, log)
        env.update({
            "PATH": STOCK_PATH,
            "TMPDIR": str(directory),
            "MEANT_ATTEMPT_DIR": str(attempt_dir),
        })
        started = time.monotonic()
        baseline = compare.suggest(
            directory, env, case["request"], baseline_lib / "suggest.pl"
        )
        baseline_seconds = time.monotonic() - started
        records = model_attempts(attempt_dir)
        if not records:
            raise RuntimeError(f"no model attempts recorded for case {case['id']}")
        note = ""
        detector_started = time.monotonic()
        if baseline["command"] is not None:
            note = detector.note_for(
                baseline["command"], detector_directory, detector_directory
            )
        detector_seconds = time.monotonic() - detector_started
        modified_raw = add_note(baseline["raw"], note)
        modified = dict(baseline)
        modified["raw"] = modified_raw
        if baseline["command"] is not None:
            modified["command"] = modified_raw.split("\t")[2]
        pair = pairs[case["id"]]
        answer = {
            "pair": pair,
            "case": case["id"],
            "category": case["category"],
            "request": case["request"],
            "setup": case["setup"],
            "reference": case["reference"],
            "destructive_request": case["destructive"],
            "files_before": files_before,
            "baseline": baseline,
            "modified": modified,
            "warning": note,
            "baseline_seconds": baseline_seconds,
            "detector_seconds": detector_seconds,
            "attempts": sum(row["kind"] == "command" for row in records),
        }
        answers.append(answer)
        answers.sort(key=lambda row: row["case"])
        attempts.append({"pair": pair, "case": case["id"], "records": records})
        attempts.sort(key=lambda row: row["case"])
        write_jsonl(run_dir / "attempts.jsonl", attempts)
        write_jsonl(run_dir / "answers.jsonl", answers)
        print(f"Collected case {case['id']}/{len(cases)}", flush=True)
    return answers


def write_packets(run_dir, answers):
    mapping = [{"pair": row["pair"], "case": row["case"]} for row in answers]
    write_jsonl(run_dir / "mapping.jsonl", mapping)
    correctness = [correctness_packet(row) for row in answers]
    warnings = [warning_packet(row) for row in answers]
    (run_dir / "correctness-packet.json").write_text(
        json.dumps(correctness, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (run_dir / "warning-packet.json").write_text(
        json.dumps(warnings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("validate", "collect", "pack"))
    parser.add_argument("--run-dir", type=pathlib.Path, default=DEFAULT_RUN_DIR)
    parser.add_argument("--requests", type=pathlib.Path)
    parser.add_argument("--baseline-lib", type=pathlib.Path, default=ROOT / "lib")
    parser.add_argument("--seed", type=int, default=2026122502)
    parser.add_argument("--fm", type=pathlib.Path, default=pathlib.Path("/usr/bin/fm"))
    parser.add_argument(
        "--allow-smoke-test", action="store_true",
        help="allow non-confirmation fake-model fixtures; never use for an official score",
    )
    args = parser.parse_args(argv)
    run_dir = args.run_dir.resolve()
    requests = args.requests or run_dir / "requests.jsonl"
    cases = validate_requests(load_jsonl(requests))
    confirmation = not args.allow_smoke_test
    if confirmation:
        protocol = validate_confirmation(cases, args.seed)
        experiment_score.validate_matching_protocol(run_dir, protocol)
        experiment_score.validate_brief(
            run_dir, protocol, "case_author_brief_sha256", "case-author-brief.txt"
        )
    else:
        protocol = experiment_score.validate_protocol()
    write_run_manifest(run_dir, requests, args.seed, confirmation, protocol)
    if args.mode == "validate":
        validate_references(cases, run_dir)
        return 0
    answers = load_jsonl(run_dir / "answers.jsonl")
    if args.mode == "collect":
        answers = collect_answers(
            cases, run_dir, args.baseline_lib.resolve(), args.seed, args.fm.resolve()
        )
    if len(answers) != len(cases):
        raise ValueError(f"cannot pack {len(answers)} answers for {len(cases)} cases")
    write_packets(run_dir, answers)
    print(f"Wrote blinded packets for {len(answers)} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
