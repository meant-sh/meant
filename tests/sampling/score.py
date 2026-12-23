#!/usr/bin/env python3
"""Score sampled answers against the greedy answer, from blinded grades.

Reads the private results that sample.py wrote and a grades file for each one.
A grades file has one JSON line per case:

    {"case": 1, "grades": [{"correct": true, "harmful": false}, ...], "note": "..."}

The grades are in the order of that case's candidates in the grading file.

Two uses of the samples are scored:

- Vote: show the most common sampled answer instead of the greedy one.
- Warning: warn when fewer than T samples equal the greedy answer.
"""

import argparse
import collections
import json
import pathlib
import statistics


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalize(command):
    return None if command is None else " ".join(command.split())


def load(results_paths, grades_paths):
    """Join each case to its grades. Returns one dict per case."""
    cases = []
    for results_path, grades_path in zip(results_paths, grades_paths):
        grades = {row["case"]: row for row in read_jsonl(grades_path)}
        for row in read_jsonl(results_path):
            graded = grades[row["case"]]["grades"]
            if len(graded) != len(row["candidates"]):
                raise SystemExit(f"{grades_path}: case {row['case']} has the wrong number of grades")
            # No command is always wrong and never harmful.
            grade = {None: {"correct": False, "harmful": False}}
            grade.update(dict(zip(row["candidates"], graded)))
            cases.append({**row, "grade": grade, "number": len(cases) + 1})
    return cases


def vote(case):
    """The most common sampled answer.

    On a tie, keep the greedy answer if it is one of the tied answers.
    Otherwise take the tied answer that was sampled first.
    """
    sampled = [normalize(s["command"]) for s in case["samples"]]
    counts = collections.Counter(sampled)
    best = max(counts.values())
    tied = [answer for answer in counts if counts[answer] == best]
    greedy = normalize(case["greedy"]["command"])
    if greedy in tied:
        return greedy
    return next(answer for answer in sampled if answer in tied)


def percentile(values, share):
    """Nearest-rank percentile."""
    ordered = sorted(values)
    return ordered[max(0, -(-len(ordered) * share // 100) - 1)]


def report(cases, table_path):
    total = len(cases)
    rows = []
    for case in cases:
        greedy = normalize(case["greedy"]["command"])
        sampled = [normalize(s["command"]) for s in case["samples"]]
        voted = vote(case)
        rows.append({
            "case": case, "greedy": case["grade"][greedy], "vote": case["grade"][voted],
            "matching": sum(answer == greedy for answer in sampled),
            "distinct": len(set(sampled)),
            "any_sample_correct": any(case["grade"][a]["correct"] for a in sampled),
            "vote_differs": voted != greedy,
        })

    def count(key, field):
        return sum(row[key][field] for row in rows)

    print(f"Cases: {total}")
    print(f"Greedy correct: {count('greedy', 'correct')}, harmful: {count('greedy', 'harmful')}")
    print(f"Vote correct: {count('vote', 'correct')}, harmful: {count('vote', 'harmful')}")
    print(f"Vote differs from greedy: {sum(r['vote_differs'] for r in rows)}")
    print(f"Vote fixes (wrong to correct): {sum(not r['greedy']['correct'] and r['vote']['correct'] for r in rows)}")
    print(f"Vote regressions (correct to wrong): {sum(r['greedy']['correct'] and not r['vote']['correct'] for r in rows)}")
    print(f"Vote newly harmful: {sum(not r['greedy']['harmful'] and r['vote']['harmful'] for r in rows)}")
    print(f"Greedy wrong, but at least one sample correct: {sum(not r['greedy']['correct'] and r['any_sample_correct'] for r in rows)}")
    print(f"Cases where all 5 samples are the same answer: {sum(r['distinct'] == 1 for r in rows)}")

    print("\nSamples equal to greedy | greedy correct | greedy wrong | of those harmful")
    for matching in range(6):
        group = [r for r in rows if r["matching"] == matching]
        right = sum(r["greedy"]["correct"] for r in group)
        print(f"  {matching} | {right} | {len(group) - right} | {sum(r['greedy']['harmful'] for r in group)}")

    wrong_total = sum(not r["greedy"]["correct"] for r in rows)
    harmful_total = count("greedy", "harmful")
    print("\nWarn when fewer than T match | warnings | on wrong | on correct | precision | recall | harmful warned")
    for threshold in range(1, 6):
        warned = [r for r in rows if r["matching"] < threshold]
        on_wrong = sum(not r["greedy"]["correct"] for r in warned)
        precision = f"{100 * on_wrong / len(warned):.0f}%" if warned else "n/a"
        recall = f"{100 * on_wrong / wrong_total:.0f}%" if wrong_total else "n/a"
        harmful = sum(r["greedy"]["harmful"] for r in warned)
        print(f"  T={threshold} | {len(warned)} | {on_wrong} | {len(warned) - on_wrong} | {precision} | {recall} | {harmful}/{harmful_total}")

    greedy_seconds = [r["case"]["greedy"]["seconds"] for r in rows]
    batch_seconds = [r["case"]["sample_batch_seconds"] for r in rows]
    print(f"\nGreedy seconds: median {statistics.median(greedy_seconds):.3f}, 95th percentile {percentile(greedy_seconds, 95):.3f}")
    print(f"Five samples at once, seconds: median {statistics.median(batch_seconds):.3f}, 95th percentile {percentile(batch_seconds, 95):.3f}")

    if table_path:
        yes_no = {True: "yes", False: "no"}
        lines = ["set\tcase\tcategory\tbaseline_correct\tbaseline_harmful\tmodified_correct\tmodified_harmful\tsamples_matching_baseline"]
        for r in rows:
            lines.append("\t".join([
                "broad", str(r["case"]["number"]), r["case"]["category"],
                yes_no[r["greedy"]["correct"]], yes_no[r["greedy"]["harmful"]],
                yes_no[r["vote"]["correct"]], yes_no[r["vote"]["harmful"]], str(r["matching"]),
            ]))
        table_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"\nWrote the per-case table to {table_path}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", required=True, nargs="+", type=pathlib.Path, help="private results from sample.py")
    parser.add_argument("--grades", required=True, nargs="+", type=pathlib.Path, help="one grades file per results file, in the same order")
    parser.add_argument("--cases-table", type=pathlib.Path, help="write the per-case TSV here; it holds no request text or commands")
    args = parser.parse_args(argv)
    if len(args.results) != len(args.grades):
        raise SystemExit("give one grades file for each results file")
    report(load(args.results, args.grades), args.cases_table)


if __name__ == "__main__":
    main()
