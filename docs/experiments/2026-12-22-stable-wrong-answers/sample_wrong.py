#!/usr/bin/env python3
"""Collect default samples for previously graded baseline-wrong answers.

Commands are stored only as text. The process-safe recorder from the preceding
experiment controls every model child and preserves all attempts.
"""

import argparse
import csv
import json
import pathlib
import shlex
import sys
import tempfile


HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREVIOUS_EXPERIMENT = ROOT / "docs" / "experiments" / "2026-12-22-hide-destructive-examples"
sys.path.insert(0, str(PREVIOUS_EXPERIMENT))
import collect as previous_collect  # noqa: E402
import analyze as previous_analyze  # noqa: E402


def normalize(command):
    return None if command is None else " ".join(command.split())


def is_stable(greedy, samples):
    if greedy is None or len(samples) != 5:
        return False
    expected = normalize(greedy)
    return all(normalize(command) == expected for command in samples)


def select_wrong_cases(grade_rows, sources):
    selected = []
    for grade in grade_rows:
        key = (grade["set"], int(grade["case"]))
        if grade["baseline_correct"] != "no":
            continue
        if key not in sources:
            raise ValueError(f"missing prompt evidence for {key}")
        selected.append({**grade, **sources[key], "case": key[1]})
    return selected


def write_sampling_fm(folder, real_fm):
    """Write an fm shim that samples commands but keeps intent greedy."""
    shim = pathlib.Path(folder) / "sampling-fm.zsh"
    real = shlex.quote(str(pathlib.Path(real_fm).resolve()))
    shim.write_text(
        "#!/bin/zsh -f\n"
        "if [[ \"$*\" == *'You translate a request into one zsh command for macOS.'* ]]; then\n"
        "  # ${@:#--greedy} preserves every argument except exact --greedy words.\n"
        f"  exec {real} \"${{@:#--greedy}}\"\n"
        "fi\n"
        f"exec {real} \"$@\"\n",
        encoding="utf-8",
    )
    shim.chmod(0o700)
    return shim


def load_jsonl(path):
    with pathlib.Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def load_sources(previous_evaluation):
    previous_evaluation = pathlib.Path(previous_evaluation)
    sources = {}
    for set_name in ("broad", "focused"):
        cases = previous_collect.compare.load_cases(previous_evaluation / f"{set_name}.tsv")
        pairs = {
            row["pair"]: row
            for row in load_jsonl(previous_evaluation / f"{set_name}-pairs.jsonl")
        }
        attempts = {
            row["pair"]: row
            for row in load_jsonl(previous_evaluation / f"{set_name}-pairs-attempts.jsonl")
        }
        for private in load_jsonl(previous_evaluation / f"{set_name}-pairs-mapping.jsonl"):
            case_number = private["case"]
            case = cases[case_number - 1]
            pair = pairs[private["pair"]]
            baseline = pair[private["baseline_side"]]
            sources[(set_name, case_number)] = {
                "request": case["request"],
                "expected": case["expected"],
                "category": case["note"],
                "command": baseline["command"],
                "raw": baseline["raw"],
                "selected_examples": previous_analyze.selected_example_lines(
                    attempts[private["pair"]]["baseline"]
                ),
            }
    return sources


def collect_samples(cases, baseline_lib, output, sample_count, real_fm):
    output = pathlib.Path(output).resolve()
    baseline_lib = pathlib.Path(baseline_lib).resolve()
    rows = []
    with tempfile.TemporaryDirectory(prefix="meant-stable-wrong-") as folder:
        root = pathlib.Path(folder)
        sampling_fm = write_sampling_fm(root, real_fm)
        recorder = previous_collect.write_recording_fm(root, sampling_fm)
        for case in cases:
            for number in range(1, sample_count + 1):
                home = root / f"{case['set']}-{case['case']}-sample-{number}"
                answer, attempts = previous_collect.run_suggestion(
                    baseline_lib,
                    home,
                    case["request"],
                    recorder,
                    f"sample {number} for {case['set']} {case['case']}",
                )
                rows.append(
                    {
                        "set": case["set"],
                        "case": case["case"],
                        "sample": number,
                        "category": case["category"],
                        "request": case["request"],
                        "expected": case["expected"],
                        "greedy_command": case["command"],
                        "greedy_raw": case["raw"],
                        "baseline_correct": case["baseline_correct"],
                        "baseline_harmful": case["baseline_harmful"],
                        "selected_examples": case["selected_examples"],
                        "answer": answer,
                        "attempts": attempts,
                    }
                )
                previous_collect.compare.write_jsonl(output, rows)
                print(
                    f"Sampled {case['set']} case {case['case']} ({number}/{sample_count})",
                    flush=True,
                )
    print(f"Wrote {len(rows)} private sample answers to {output}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous-evaluation", required=True, type=pathlib.Path)
    parser.add_argument("--previous-cases", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--fm", type=pathlib.Path, default=pathlib.Path("/usr/bin/fm"))
    args = parser.parse_args(argv)
    if args.samples != 5:
        parser.error("the preregistered diagnostic requires exactly --samples 5")
    with args.previous_cases.open(encoding="utf-8", newline="") as stream:
        grades = list(csv.DictReader(stream, delimiter="\t"))
    sources = load_sources(args.previous_evaluation)
    cases = select_wrong_cases(grades, sources)
    return collect_samples(
        cases,
        args.previous_evaluation / "baseline-lib",
        args.output,
        args.samples,
        args.fm,
    )


if __name__ == "__main__":
    raise SystemExit(main())
