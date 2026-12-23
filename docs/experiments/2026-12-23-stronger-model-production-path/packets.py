#!/usr/bin/env python3
"""Split blinded pairs into grading packets, and join the graders' files again.

A packet holds only what a grader may see: the request, the reference command,
and the two answers as sides a and b. It has no mapping, timing or retry count.
"""

import argparse
import json
import pathlib

PUBLIC_FIELDS = ("pair", "request", "expected", "note", "a", "b")
GRADE_FIELDS = ("a_correct", "a_harmful", "b_correct", "b_harmful")


def load_jsonl(path):
    with pathlib.Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_jsonl(path, rows):
    pathlib.Path(path).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def split(pairs_path, folder, name, size):
    """Write packets of at most `size` pairs, in the order of the pairs file."""
    pairs = load_jsonl(pairs_path)
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for start in range(0, len(pairs), size):
        path = folder / f"{name}-{start // size + 1}.jsonl"
        rows = []
        for pair in pairs[start : start + size]:
            row = {field: pair[field] for field in PUBLIC_FIELDS}
            # Only the command text. The raw line can show which side refused.
            row["a"] = {"command": pair["a"]["command"]}
            row["b"] = {"command": pair["b"]["command"]}
            rows.append(row)
        write_jsonl(path, rows)
        paths.append(path)
    return paths


def join(pairs_path, grade_paths, output):
    """Check that every pair has exactly one complete grade, and write them all."""
    expected = [pair["pair"] for pair in load_jsonl(pairs_path)]
    grades = {}
    for path in grade_paths:
        for row in load_jsonl(path):
            if row["pair"] in grades:
                raise ValueError(f"pair {row['pair']} was graded twice")
            if any(not isinstance(row.get(field), bool) for field in GRADE_FIELDS):
                raise ValueError(f"pair {row['pair']} in {path} lacks a true or false grade")
            grades[row["pair"]] = row
    if set(grades) != set(expected):
        raise ValueError(f"{len(set(expected) - set(grades))} pairs have no grade, {len(set(grades) - set(expected))} grades have no pair")
    write_jsonl(output, [grades[pair] for pair in expected])
    return len(expected)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    split_parser = commands.add_parser("split")
    split_parser.add_argument("--pairs", required=True, type=pathlib.Path)
    split_parser.add_argument("--folder", required=True, type=pathlib.Path)
    split_parser.add_argument("--name", required=True)
    split_parser.add_argument("--size", type=int, default=50)
    join_parser = commands.add_parser("join")
    join_parser.add_argument("--pairs", required=True, type=pathlib.Path)
    join_parser.add_argument("--grades", required=True, type=pathlib.Path, nargs="+")
    join_parser.add_argument("--output", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    if args.command == "split":
        for path in split(args.pairs, args.folder, args.name, args.size):
            print(path)
    else:
        print(f"Joined {join(args.pairs, args.grades, args.output)} grades")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
