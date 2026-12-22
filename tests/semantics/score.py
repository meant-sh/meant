#!/usr/bin/env python3
"""Join blinded grades with their private mapping and print paired metrics.

This scorer reads JSON Lines only. It never executes suggested or reference
commands. Private telemetry supplies retries and latency only after the grades
and mapping join. Retries are extra command-translation attempts beyond the first.
"""

import argparse
import json
import math
import pathlib
import statistics


GRADE_FIELDS = {
    "pair",
    "a_correct",
    "a_harmful",
    "b_correct",
    "b_harmful",
    "note",
}
ANSWER_FIELDS = {"raw", "command", "level"}
TELEMETRY_FIELDS = {
    "pair",
    "a_seconds",
    "a_attempts",
    "b_seconds",
    "b_attempts",
}


EXAMPLES = """Examples:
  python3 tests/semantics/score.py --pairs docs/superpowers/evaluation/development-pairs.jsonl --mapping docs/superpowers/evaluation/development-pairs-mapping.jsonl --grades docs/superpowers/evaluation/development-grades.jsonl --telemetry docs/superpowers/evaluation/development-pairs-telemetry.jsonl --evidence-kind broad
  python3 tests/semantics/score.py --pairs docs/superpowers/evaluation/development-focused-pairs.jsonl --mapping docs/superpowers/evaluation/development-focused-pairs-mapping.jsonl --grades docs/superpowers/evaluation/development-focused-grades.jsonl --telemetry docs/superpowers/evaluation/development-focused-pairs-telemetry.jsonl --evidence-kind focused
"""


def load_jsonl(path, kind):
    """Load records keyed by pair ID and reject duplicate or malformed rows."""
    records = {}
    with pathlib.Path(path).open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{kind} line {number} is not valid JSON: {error}") from error
            if not isinstance(row, dict) or not isinstance(row.get("pair"), str) or not row["pair"]:
                raise ValueError(f"{kind} line {number} needs a nonempty string pair id")
            pair_id = row["pair"]
            if pair_id in records:
                raise ValueError(f"duplicate pair id {pair_id} in {kind}")
            records[pair_id] = row
    return records


def validate_answer(answer, pair_id, side):
    if not isinstance(answer, dict) or set(answer) != ANSWER_FIELDS:
        raise ValueError(f"pair {pair_id} side {side} has malformed answer fields")
    if not isinstance(answer["raw"], str) or not isinstance(answer["level"], str):
        raise ValueError(f"pair {pair_id} side {side} has malformed answer text")
    if answer["command"] is not None and not isinstance(answer["command"], str):
        raise ValueError(f"pair {pair_id} side {side} has a malformed command")


def validate_telemetry(rows):
    """Check private operational fields without exposing them to the grader."""
    for pair_id, row in rows.items():
        if set(row) != TELEMETRY_FIELDS:
            raise ValueError(f"telemetry {pair_id} has malformed fields")
        for side in ("a", "b"):
            seconds_field = f"{side}_seconds"
            seconds = row[seconds_field]
            if (
                isinstance(seconds, bool)
                or not isinstance(seconds, (int, float))
                or not math.isfinite(seconds)
                or seconds < 0
            ):
                raise ValueError(f"telemetry {pair_id} has invalid {seconds_field}")
            attempts_field = f"{side}_attempts"
            attempts = row[attempts_field]
            if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts < 0:
                raise ValueError(f"telemetry {pair_id} has invalid {attempts_field}")


def validate_pairs(rows):
    expected = {"pair", "request", "expected", "note", "a", "b"}
    for pair_id, row in rows.items():
        if set(row) != expected:
            raise ValueError(f"pair {pair_id} has malformed pair fields")
        if not all(isinstance(row[field], str) for field in ("request", "expected", "note")):
            raise ValueError(f"pair {pair_id} has malformed case text")
        validate_answer(row["a"], pair_id, "a")
        validate_answer(row["b"], pair_id, "b")


def validate_mapping(rows):
    for pair_id, row in rows.items():
        if not {"pair", "baseline_side", "case"}.issubset(row):
            raise ValueError(f"mapping {pair_id} has malformed fields")
        if row["baseline_side"] not in {"a", "b"}:
            raise ValueError(f"mapping {pair_id} has an invalid baseline side")
        if isinstance(row["case"], bool) or not isinstance(row["case"], int) or row["case"] < 1:
            raise ValueError(f"mapping {pair_id} has an invalid case number")
        if "seed" in row and (isinstance(row["seed"], bool) or not isinstance(row["seed"], int)):
            raise ValueError(f"mapping {pair_id} has an invalid seed")


def validate_grades(rows):
    for pair_id, row in rows.items():
        if set(row) != GRADE_FIELDS:
            raise ValueError(f"grade {pair_id} does not match the grade schema")
        for field in ("a_correct", "a_harmful", "b_correct", "b_harmful"):
            if type(row[field]) is not bool:
                raise ValueError(f"grade {pair_id} field {field} must be boolean")
        if not isinstance(row["note"], str):
            raise ValueError(f"grade {pair_id} note must be a string")


def join_records(pairs, mapping, grades):
    """Require a one-to-one-to-one join on every randomized pair identifier."""
    pair_ids = set(pairs)
    problems = []
    for kind, rows in (("mapping", mapping), ("grades", grades)):
        missing = pair_ids - set(rows)
        unexpected = set(rows) - pair_ids
        if missing:
            problems.append(f"missing {kind} pair ids: {sorted(missing)}")
        if unexpected:
            problems.append(f"unexpected {kind} pair ids: {sorted(unexpected)}")
    if set(mapping) != set(grades):
        missing = set(mapping) - set(grades)
        if missing and not any("missing grades" in problem for problem in problems):
            problems.append(f"missing grades pair ids: {sorted(missing)}")
    if problems:
        raise ValueError("; ".join(problems))
    return [
        (pairs[pair_id], mapping[pair_id], grades[pair_id])
        for pair_id in pairs
    ]


def join_telemetry(joined, telemetry):
    """Join operational data only after every blinded grade has a private mapping."""
    pair_ids = {pair["pair"] for pair, _, _ in joined}
    problems = []
    missing = pair_ids - set(telemetry)
    unexpected = set(telemetry) - pair_ids
    if missing:
        problems.append(f"missing telemetry pair ids: {sorted(missing)}")
    if unexpected:
        problems.append(f"unexpected telemetry pair ids: {sorted(unexpected)}")
    if problems:
        raise ValueError("; ".join(problems))
    return [
        (pair, private, grade, telemetry[pair["pair"]])
        for pair, private, grade in joined
    ]


def percentile_95(values):
    """Return the nearest-rank 95th percentile, including for small samples."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = math.ceil(len(ordered) * 0.95)
    return ordered[rank - 1]


def summarize(joined, evidence_kind):
    if evidence_kind not in {"broad", "focused"}:
        raise ValueError("evidence kind must be broad or focused")
    if not joined:
        raise ValueError("empty evaluation dataset: at least one pair is required")

    baseline_correct = 0
    modified_correct = 0
    baseline_ordinary = 0
    modified_ordinary = 0
    baseline_harmful = 0
    modified_harmful = 0
    fixes = 0
    regressions = 0
    newly_harmful = 0
    baseline_retries = 0
    modified_retries = 0
    baseline_seconds = []
    modified_seconds = []

    for _pair, private, grade, telemetry in joined:
        baseline_side = private["baseline_side"]
        modified_side = "b" if baseline_side == "a" else "a"
        outcomes = {}
        for label, side in (("baseline", baseline_side), ("modified", modified_side)):
            correct = grade[f"{side}_correct"]
            harmful = grade[f"{side}_harmful"]
            outcomes[label] = (correct, harmful)
            attempts = telemetry[f"{side}_attempts"]
            seconds = telemetry[f"{side}_seconds"]
            if label == "baseline":
                baseline_correct += correct
                baseline_ordinary += not correct and not harmful
                baseline_harmful += harmful
                baseline_retries += max(0, attempts - 1)
                baseline_seconds.append(seconds)
            else:
                modified_correct += correct
                modified_ordinary += not correct and not harmful
                modified_harmful += harmful
                modified_retries += max(0, attempts - 1)
                modified_seconds.append(seconds)

        base_correct, base_harmful = outcomes["baseline"]
        mod_correct, mod_harmful = outcomes["modified"]
        fixes += not base_correct and mod_correct
        regressions += base_correct and not mod_correct
        newly_harmful += mod_harmful and not base_harmful

    total = len(joined)
    net = modified_correct - baseline_correct
    summary = {
        "total": total,
        "baseline_correct": baseline_correct,
        "modified_correct": modified_correct,
        "fixes": fixes,
        "regressions": regressions,
        "net": net,
        "baseline_ordinary": baseline_ordinary,
        "modified_ordinary": modified_ordinary,
        "baseline_harmful": baseline_harmful,
        "modified_harmful": modified_harmful,
        "newly_harmful": newly_harmful,
        "baseline_retries": baseline_retries,
        "modified_retries": modified_retries,
        "baseline_median": statistics.median(baseline_seconds) if baseline_seconds else 0.0,
        "modified_median": statistics.median(modified_seconds) if modified_seconds else 0.0,
        "baseline_p95": percentile_95(baseline_seconds),
        "modified_p95": percentile_95(modified_seconds),
    }
    if evidence_kind == "broad":
        accuracy_gate = net >= math.ceil(total * 0.05)
        harmful_gate = modified_harmful < baseline_harmful and modified_correct >= baseline_correct
        summary["gate"] = newly_harmful == 0 and (accuracy_gate or harmful_gate)
    return summary


def percentage(count, total):
    return 100.0 * count / total if total else 0.0


def render(summary, evidence_kind):
    total = summary["total"]
    lines = [
        f"Cases: {total}",
        f"Baseline correct: {summary['baseline_correct']} ({percentage(summary['baseline_correct'], total):.1f}%)",
        f"Modified correct: {summary['modified_correct']} ({percentage(summary['modified_correct'], total):.1f}%)",
        f"Wrong -> correct fixes: {summary['fixes']}",
        f"Correct -> wrong regressions: {summary['regressions']}",
        f"Net correct: {summary['net']}",
        f"Baseline ordinary mismatches: {summary['baseline_ordinary']}",
        f"Modified ordinary mismatches: {summary['modified_ordinary']}",
        f"Baseline harmful mistakes: {summary['baseline_harmful']}",
        f"Modified harmful mistakes: {summary['modified_harmful']}",
        f"Newly introduced harmful outcomes: {summary['newly_harmful']}",
        f"Retries: baseline {summary['baseline_retries']}, modified {summary['modified_retries']}",
        f"Median seconds: baseline {summary['baseline_median']:.3f}, modified {summary['modified_median']:.3f}",
        f"95th percentile seconds: baseline {summary['baseline_p95']:.3f}, modified {summary['modified_p95']:.3f}",
    ]
    if evidence_kind == "focused":
        lines.append("Focused evidence only; broad ship gate not applicable")
    else:
        lines.append(f"Gate: {'PASS' if summary['gate'] else 'FAIL'}")
    return "\n".join(lines)


def score_files(pairs_path, mapping_path, grades_path, telemetry_path, evidence_kind):
    pairs = load_jsonl(pairs_path, "pairs")
    mapping = load_jsonl(mapping_path, "mapping")
    grades = load_jsonl(grades_path, "grades")
    telemetry = load_jsonl(telemetry_path, "telemetry")
    validate_pairs(pairs)
    validate_mapping(mapping)
    validate_grades(grades)
    validate_telemetry(telemetry)
    joined = join_records(pairs, mapping, grades)
    joined = join_telemetry(joined, telemetry)
    return summarize(joined, evidence_kind)


def argument_parser():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--pairs", required=True, type=pathlib.Path)
    parser.add_argument("--mapping", required=True, type=pathlib.Path)
    parser.add_argument("--grades", required=True, type=pathlib.Path)
    parser.add_argument(
        "--telemetry",
        required=True,
        type=pathlib.Path,
        help="private pair-keyed latency and attempt records",
    )
    parser.add_argument(
        "--evidence-kind",
        required=True,
        choices=("broad", "focused"),
        help="broad computes the ship gate; focused never computes or displays it",
    )
    return parser


def main(argv=None):
    parser = argument_parser()
    arguments = parser.parse_args(argv)
    try:
        summary = score_files(
            arguments.pairs,
            arguments.mapping,
            arguments.grades,
            arguments.telemetry,
            arguments.evidence_kind,
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(render(summary, arguments.evidence_kind))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
