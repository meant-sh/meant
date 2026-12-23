#!/usr/bin/env python3
"""Summarize option-focused grades and candidate checker firings."""

import argparse
import csv
import json
import pathlib
import re
import sys


HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "docs" / "experiments" / "2026-12-22-stronger-model"))
import summarize as base_summary  # noqa: E402


def normalized(text):
    return " ".join(text.split())


def candidate_firing(final_command, attempts):
    calls = [row for row in attempts if row["kind"] == "command"]
    for call in calls[1:]:
        if re.search(r"has no option -[A-Za-z](?![A-Za-z0-9_-])", call["stdin"]):
            return "short-retry"
    if not calls or final_command is None:
        return "none"
    first = calls[0]["stdout"].strip()
    if normalized(first) == normalized(final_command):
        return "none"
    if "stat -c" in first and "stat -f" in final_command:
        return "deterministic"
    if "cut -d" in first and "\\t" in first and "$'\\t'" in final_command:
        return "deterministic"
    if re.search(r"\bsed\s+-i(?! '')", first) and "sed -i ''" in final_command:
        return "deterministic"
    return "none"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    prefix = args.run_dir / "options-pairs"
    pairs = base_summary.load_jsonl(prefix.with_suffix(".jsonl"))
    mapping = base_summary.load_jsonl(prefix.with_name(prefix.name + "-mapping.jsonl"))
    grades = base_summary.load_jsonl(prefix.with_name(prefix.name + "-grades.jsonl"))
    telemetry = base_summary.load_jsonl(prefix.with_name(prefix.name + "-telemetry.jsonl"))
    attempts = {
        row["pair"]: row["candidate"]
        for row in base_summary.load_jsonl(prefix.with_name(prefix.name + "-attempts.jsonl"))
    }
    rows = base_summary.build_rows("options", pairs, mapping, grades, telemetry)
    by_pair = {pair["pair"]: pair for pair in pairs}
    for row, pair in zip(rows, pairs):
        private = next(item for item in mapping if item["pair"] == pair["pair"])
        modified_side = "b" if private["baseline_side"] == "a" else "a"
        row["candidate_firing"] = candidate_firing(
            pair[modified_side]["command"], attempts[pair["pair"]]
        )
    columns = base_summary.COLUMNS + ["candidate_firing"]
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} sanitized option cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
