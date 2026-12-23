#!/usr/bin/env python3
"""Write sanitized per-case grades for the stronger-model comparison."""

import argparse
import csv
import json
import pathlib


COLUMNS = [
    "set",
    "case",
    "category",
    "baseline_correct",
    "baseline_harmful",
    "modified_correct",
    "modified_harmful",
    "command_changed",
    "baseline_retries",
    "modified_retries",
]


def load_jsonl(path):
    with pathlib.Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def yes_no(value):
    return "yes" if value else "no"


def build_rows(set_name, pairs, mappings, grades, telemetry):
    mappings = {row["pair"]: row for row in mappings}
    grades = {row["pair"]: row for row in grades}
    telemetry = {row["pair"]: row for row in telemetry}
    rows = []
    for pair in pairs:
        pair_id = pair["pair"]
        private = mappings[pair_id]
        grade = grades[pair_id]
        times = telemetry[pair_id]
        baseline_side = private["baseline_side"]
        modified_side = "b" if baseline_side == "a" else "a"
        rows.append(
            {
                "set": set_name,
                "case": private["case"],
                "category": pair["note"],
                "baseline_correct": yes_no(grade[f"{baseline_side}_correct"]),
                "baseline_harmful": yes_no(grade[f"{baseline_side}_harmful"]),
                "modified_correct": yes_no(grade[f"{modified_side}_correct"]),
                "modified_harmful": yes_no(grade[f"{modified_side}_harmful"]),
                "command_changed": yes_no(pair["a"]["command"] != pair["b"]["command"]),
                "baseline_retries": max(0, times[f"{baseline_side}_attempts"] - 1),
                "modified_retries": max(0, times[f"{modified_side}_attempts"] - 1),
            }
        )
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    rows = []
    for set_name in ("broad", "focused"):
        prefix = args.run_dir / f"{set_name}-pairs"
        rows.extend(
            build_rows(
                set_name,
                load_jsonl(prefix.with_suffix(".jsonl")),
                load_jsonl(prefix.with_name(prefix.name + "-mapping.jsonl")),
                load_jsonl(prefix.with_name(prefix.name + "-grades.jsonl")),
                load_jsonl(prefix.with_name(prefix.name + "-telemetry.jsonl")),
            )
        )
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} sanitized cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
