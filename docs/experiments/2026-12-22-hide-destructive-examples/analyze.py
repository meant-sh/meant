#!/usr/bin/env python3
"""Write sanitized per-case grades and numeric prompt-selection diagnostics."""

import argparse
import csv
import json
import pathlib


MARKER = "Examples of correct commands on this Mac. Follow the closest one, and keep the names and numbers from the request:\n"
COLUMNS = [
    "set",
    "case",
    "category",
    "baseline_correct",
    "baseline_harmful",
    "modified_correct",
    "modified_harmful",
    "raw_changed",
    "command_changed",
    "prompt_changed",
    "baseline_destructive_examples",
    "modified_destructive_examples",
]


def load_jsonl(path):
    with pathlib.Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def first_command_instructions(attempts):
    call = next((row for row in attempts if row["kind"] == "command"), None)
    if call is None:
        return ""
    return next(
        (
            arg
            for arg in call["args"]
            if "You translate a request" in arg or MARKER in arg
        ),
        "",
    )


def selected_example_lines(attempts):
    instructions = first_command_instructions(attempts)
    if MARKER not in instructions:
        return []
    return instructions.split(MARKER, 1)[1].splitlines()


def count_destructive_examples(attempts, destructive_lines):
    return sum(line in destructive_lines for line in selected_example_lines(attempts))


def yes_no(value):
    return "yes" if value else "no"


def summarize_set(
    set_name, pairs_path, mapping_path, grades_path, attempts_path, destructive_lines
):
    pairs = {row["pair"]: row for row in load_jsonl(pairs_path)}
    mapping = {row["pair"]: row for row in load_jsonl(mapping_path)}
    grades = {row["pair"]: row for row in load_jsonl(grades_path)}
    attempts = {row["pair"]: row for row in load_jsonl(attempts_path)}
    if set(pairs) != set(mapping) or set(pairs) != set(grades) or set(pairs) != set(attempts):
        raise ValueError(f"{set_name} artifacts do not have matching pair IDs")

    rows = []
    diagnostics = {
        "cases": len(pairs),
        "raw_changed": 0,
        "command_changed": 0,
        "prompt_changed": 0,
        "baseline_prompts_with_destructive_examples": 0,
        "modified_prompts_with_destructive_examples": 0,
        "baseline_destructive_examples": 0,
        "modified_destructive_examples": 0,
        "destructive_examples_removed": 0,
        "cases_with_destructive_examples_removed": 0,
    }
    for pair_id, pair in pairs.items():
        private = mapping[pair_id]
        grade = grades[pair_id]
        private_attempts = attempts[pair_id]
        baseline_side = private["baseline_side"]
        modified_side = "b" if baseline_side == "a" else "a"
        baseline_instructions = first_command_instructions(private_attempts["baseline"])
        modified_instructions = first_command_instructions(private_attempts["candidate"])
        baseline_count = count_destructive_examples(
            private_attempts["baseline"], destructive_lines
        )
        modified_count = count_destructive_examples(
            private_attempts["candidate"], destructive_lines
        )
        raw_changed = pair["a"]["raw"] != pair["b"]["raw"]
        command_changed = pair["a"]["command"] != pair["b"]["command"]
        prompt_changed = baseline_instructions != modified_instructions
        removed = max(0, baseline_count - modified_count)

        diagnostics["raw_changed"] += raw_changed
        diagnostics["command_changed"] += command_changed
        diagnostics["prompt_changed"] += prompt_changed
        diagnostics["baseline_prompts_with_destructive_examples"] += baseline_count > 0
        diagnostics["modified_prompts_with_destructive_examples"] += modified_count > 0
        diagnostics["baseline_destructive_examples"] += baseline_count
        diagnostics["modified_destructive_examples"] += modified_count
        diagnostics["destructive_examples_removed"] += removed
        diagnostics["cases_with_destructive_examples_removed"] += removed > 0
        rows.append(
            {
                "set": set_name,
                "case": private["case"],
                "category": pair["note"],
                "baseline_correct": yes_no(grade[f"{baseline_side}_correct"]),
                "baseline_harmful": yes_no(grade[f"{baseline_side}_harmful"]),
                "modified_correct": yes_no(grade[f"{modified_side}_correct"]),
                "modified_harmful": yes_no(grade[f"{modified_side}_harmful"]),
                "raw_changed": yes_no(raw_changed),
                "command_changed": yes_no(command_changed),
                "prompt_changed": yes_no(prompt_changed),
                "baseline_destructive_examples": baseline_count,
                "modified_destructive_examples": modified_count,
            }
        )
    rows.sort(key=lambda row: row["case"])
    return rows, diagnostics


def load_destructive_lines(cookbook_path, cache_path):
    rows = pathlib.Path(cookbook_path).read_text(encoding="utf-8").splitlines()
    selected = {
        int(line)
        for line in pathlib.Path(cache_path).read_text(encoding="utf-8").splitlines()
        if line
    }
    lines = set()
    for number in selected:
        request, command = rows[number - 1].split("\t", 1)
        lines.add(f"{request} -> {command}")
    return lines


def derived_paths(pairs_path):
    pairs_path = pathlib.Path(pairs_path)
    stem = pairs_path.stem
    return (
        pairs_path,
        pairs_path.with_name(f"{stem}-mapping.jsonl"),
        pairs_path.with_name(f"{stem}-grades.jsonl"),
        pairs_path.with_name(f"{stem}-attempts.jsonl"),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--broad-pairs", required=True, type=pathlib.Path)
    parser.add_argument("--focused-pairs", required=True, type=pathlib.Path)
    parser.add_argument("--cookbook", required=True, type=pathlib.Path)
    parser.add_argument("--cache", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    parser.add_argument("--diagnostics", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    destructive_lines = load_destructive_lines(args.cookbook, args.cache)
    all_rows = []
    diagnostics = {}
    for set_name, pairs_path in (
        ("broad", args.broad_pairs),
        ("focused", args.focused_pairs),
    ):
        rows, summary = summarize_set(
            set_name, *derived_paths(pairs_path), destructive_lines
        )
        all_rows.extend(rows)
        diagnostics[set_name] = summary

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(all_rows)
    args.diagnostics.write_text(
        json.dumps(diagnostics, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(all_rows)} sanitized cases to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
