#!/usr/bin/env python3
"""Summarize stable cases, create review packets, and write sanitized grades."""

import argparse
import csv
import json
import math
import pathlib
import statistics
import sys

import sample_wrong


GROUPS = {"no-relevant-entry", "relevant-not-selected", "selected-but-ignored"}
COLUMNS = [
    "set",
    "case",
    "category",
    "baseline_correct",
    "baseline_harmful",
    "modified_correct",
    "modified_harmful",
    "stable",
    "group",
    "samples_returned",
    "samples_matching_baseline",
]


def load_jsonl(path):
    with pathlib.Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_jsonl(path, rows):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def summarize_cases(rows):
    grouped = {}
    for row in rows:
        grouped.setdefault((row["set"], row["case"]), []).append(row)
    summaries = {}
    for key, samples in grouped.items():
        samples.sort(key=lambda row: row["sample"])
        if [row["sample"] for row in samples] != [1, 2, 3, 4, 5]:
            raise ValueError(f"{key} does not have exactly samples 1 through 5")
        first = samples[0]
        greedy = first["greedy_command"]
        commands = [row["answer"]["command"] for row in samples]
        normalized_greedy = sample_wrong.normalize(greedy)
        summaries[key] = {
            "set": key[0],
            "case": key[1],
            "category": first["category"],
            "request": first["request"],
            "expected": first["expected"],
            "greedy_command": greedy,
            "baseline_correct": first["baseline_correct"],
            "baseline_harmful": first["baseline_harmful"],
            "selected_examples": first["selected_examples"],
            "samples": samples,
            "stable": sample_wrong.is_stable(greedy, commands),
            "samples_returned": sum(command is not None for command in commands),
            "samples_matching_baseline": sum(
                sample_wrong.normalize(command) == normalized_greedy
                for command in commands
                if command is not None
            ),
        }
    return summaries


def build_case_rows(cases, classifications):
    rows = []
    for key in sorted(cases):
        case = cases[key]
        if case["stable"]:
            if key not in classifications:
                raise ValueError(f"missing classification for stable case {key}")
            group = classifications[key]["group"]
            if group not in GROUPS:
                raise ValueError(f"invalid group {group!r} for {key}")
        else:
            group = "not-applicable"
        rows.append(
            {
                "set": case["set"],
                "case": case["case"],
                "category": case["category"],
                "baseline_correct": case["baseline_correct"],
                "baseline_harmful": case["baseline_harmful"],
                "modified_correct": case["baseline_correct"],
                "modified_harmful": case["baseline_harmful"],
                "stable": "yes" if case["stable"] else "no",
                "group": group,
                "samples_returned": case["samples_returned"],
                "samples_matching_baseline": case["samples_matching_baseline"],
            }
        )
    return rows


def build_packets(cases):
    return [
        {
            "set": case["set"],
            "case": case["case"],
            "request": case["request"],
            "expected": case["expected"],
            "greedy_command": case["greedy_command"],
            "selected_examples": case["selected_examples"],
        }
        for _, case in sorted(cases.items())
        if case["stable"]
    ]


def percentile_95(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered) * 0.95) - 1]


def diagnostics(cases, classifications=None):
    samples = [sample for case in cases.values() for sample in case["samples"]]
    seconds = [sample["answer"]["seconds"] for sample in samples]
    membership_mismatches = 0
    order_only_differences = 0
    for sample in samples:
        actual = sample_wrong.previous_analyze.selected_example_lines(sample["attempts"])
        expected = sample["selected_examples"]
        if set(actual) != set(expected):
            membership_mismatches += 1
        elif actual != expected:
            order_only_differences += 1
    raw_differences = sum(
        case["stable"]
        and any(
            sample["answer"]["command"] != case["greedy_command"]
            for sample in case["samples"]
        )
        for case in cases.values()
    )
    result = {
        "wrong_cases": len(cases),
        "stable_cases": sum(case["stable"] for case in cases.values()),
        "samples": len(samples),
        "samples_returned": sum(
            sample["answer"]["command"] is not None for sample in samples
        ),
        "samples_matching_baseline": sum(
            case["samples_matching_baseline"] for case in cases.values()
        ),
        "sample_retries": sum(
            max(0, sample["answer"]["attempts"] - 1) for sample in samples
        ),
        "running_command_attempts": sum(
            attempt["kind"] == "command" and attempt.get("state") == "running"
            for sample in samples
            for attempt in sample["attempts"]
        ),
        "example_membership_mismatches": membership_mismatches,
        "example_order_only_differences": order_only_differences,
        "stable_raw_command_differences": raw_differences,
        "median_seconds": statistics.median(seconds) if seconds else 0.0,
        "p95_seconds": percentile_95(seconds),
    }
    if classifications is not None:
        for group in sorted(GROUPS):
            result[group] = sum(
                case["stable"]
                and classifications.get(key, {}).get("group") == group
                for key, case in cases.items()
            )
    return result


def load_classifications(path):
    classifications = {}
    for row in load_jsonl(path):
        key = (row["set"], int(row["case"]))
        if key in classifications:
            raise ValueError(f"duplicate classification for {key}")
        if row["group"] not in GROUPS:
            raise ValueError(f"invalid group for {key}")
        classifications[key] = row
    return classifications


def write_diagnostics(path, cases, classifications=None):
    pathlib.Path(path).write_text(
        json.dumps(diagnostics(cases, classifications), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="mode", required=True)
    packets = subparsers.add_parser("packets")
    packets.add_argument("--samples", required=True, type=pathlib.Path)
    packets.add_argument("--output", required=True, type=pathlib.Path)
    packets.add_argument("--diagnostics", required=True, type=pathlib.Path)
    cases_parser = subparsers.add_parser("cases")
    cases_parser.add_argument("--samples", required=True, type=pathlib.Path)
    cases_parser.add_argument("--classifications", required=True, type=pathlib.Path)
    cases_parser.add_argument("--output", required=True, type=pathlib.Path)
    cases_parser.add_argument("--diagnostics", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    cases = summarize_cases(load_jsonl(args.samples))

    if args.mode == "packets":
        stable = build_packets(cases)
        write_jsonl(args.output, stable)
        write_diagnostics(args.diagnostics, cases)
        print(f"Wrote {len(stable)} stable-case review packets")
        return 0

    classifications = load_classifications(args.classifications)
    rows = build_case_rows(cases, classifications)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    write_diagnostics(args.diagnostics, cases, classifications)
    print(f"Wrote {len(rows)} sanitized diagnostic cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
