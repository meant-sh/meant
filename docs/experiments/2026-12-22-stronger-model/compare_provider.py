#!/usr/bin/env python3
"""Collect stronger-model answers and pair them with saved baseline answers."""

import argparse
import json
import pathlib
import random
import sys
import tempfile


HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREVIOUS_EXPERIMENT = ROOT / "docs" / "experiments" / "2026-12-22-hide-destructive-examples"
sys.path.insert(0, str(PREVIOUS_EXPERIMENT))
import collect as previous_collect  # noqa: E402


def load_jsonl(path):
    with pathlib.Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def randomized_pair(case, baseline, candidate, pair_id, baseline_side):
    candidate_side = "b" if baseline_side == "a" else "a"
    answers = {baseline_side: baseline, candidate_side: candidate}
    return {
        "pair": pair_id,
        "request": case["request"],
        "expected": case["expected"],
        "note": case["note"],
        **{
            side: {
                field: answers[side][field]
                for field in ("raw", "command", "level")
            }
            for side in ("a", "b")
        },
    }


def load_saved_cases(previous_evaluation, set_name):
    previous_evaluation = pathlib.Path(previous_evaluation)
    cases = previous_collect.compare.load_cases(previous_evaluation / f"{set_name}.tsv")
    pairs = {
        row["pair"]: row
        for row in load_jsonl(previous_evaluation / f"{set_name}-pairs.jsonl")
    }
    attempts = {
        row["pair"]: row
        for row in load_jsonl(previous_evaluation / f"{set_name}-pairs-attempts.jsonl")
    }
    telemetry = {
        row["pair"]: row
        for row in load_jsonl(previous_evaluation / f"{set_name}-pairs-telemetry.jsonl")
    }
    saved = []
    for private in load_jsonl(previous_evaluation / f"{set_name}-pairs-mapping.jsonl"):
        case_number = private["case"]
        pair_id = private["pair"]
        baseline_side = private["baseline_side"]
        baseline = dict(pairs[pair_id][baseline_side])
        baseline["seconds"] = telemetry[pair_id][f"{baseline_side}_seconds"]
        baseline["attempts"] = telemetry[pair_id][f"{baseline_side}_attempts"]
        saved.append(
            {
                "case": cases[case_number - 1],
                "case_number": case_number,
                "baseline": baseline,
                "baseline_attempts": attempts[pair_id]["baseline"],
            }
        )
    return saved


def collect_set(saved, baseline_lib, output, recorder, generator, used_ids, seed, set_name):
    pairs, mappings, telemetry_rows, attempt_rows = [], [], [], []
    for item in saved:
        case = item["case"]
        baseline = item["baseline"]
        with tempfile.TemporaryDirectory(prefix="meant-stronger-case-") as folder:
            home = pathlib.Path(folder)
            candidate, candidate_attempts = previous_collect.run_suggestion(
                baseline_lib,
                home / "candidate-home",
                case["request"],
                recorder,
                "stronger model",
            )
            if candidate["command"] is not None:
                candidate["level"] = previous_collect.compare.destructive_levels(
                    home, [candidate["command"]]
                )[0]

        pair_id = format(generator.getrandbits(128), "032x")
        while pair_id in used_ids:
            pair_id = format(generator.getrandbits(128), "032x")
        used_ids.add(pair_id)
        baseline_side = "a" if generator.getrandbits(1) == 0 else "b"
        candidate_side = "b" if baseline_side == "a" else "a"
        answers = {baseline_side: baseline, candidate_side: candidate}
        pairs.append(randomized_pair(case, baseline, candidate, pair_id, baseline_side))
        mappings.append(
            {
                "pair": pair_id,
                "baseline_side": baseline_side,
                "case": item["case_number"],
                "seed": seed,
            }
        )
        telemetry_rows.append(
            {
                "pair": pair_id,
                **{
                    f"{side}_seconds": answers[side]["seconds"]
                    for side in ("a", "b")
                },
                **{
                    f"{side}_attempts": answers[side]["attempts"]
                    for side in ("a", "b")
                },
            }
        )
        attempt_rows.append(
            {
                "pair": pair_id,
                "case": item["case_number"],
                "baseline": item["baseline_attempts"],
                "candidate": candidate_attempts,
            }
        )
        previous_collect.write_outputs(output, pairs, mappings, telemetry_rows, attempt_rows)
        print(f"Collected {set_name} case {item['case_number']}/{len(saved)}", flush=True)


def collect_candidate(previous_evaluation, output_dir, provider_fm, seed):
    previous_evaluation = pathlib.Path(previous_evaluation).resolve()
    output_dir = pathlib.Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    generator = random.Random(seed)
    used_ids = set()
    with tempfile.TemporaryDirectory(prefix="meant-stronger-model-") as folder:
        recorder = previous_collect.write_recording_fm(folder, provider_fm)
        for set_name in ("broad", "focused"):
            saved = load_saved_cases(previous_evaluation, set_name)
            collect_set(
                saved,
                previous_evaluation / "baseline-lib",
                output_dir / f"{set_name}-pairs.jsonl",
                recorder,
                generator,
                used_ids,
                seed,
                set_name,
            )
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous-evaluation", required=True, type=pathlib.Path)
    parser.add_argument("--provider-fm", required=True, type=pathlib.Path)
    parser.add_argument("--output-dir", required=True, type=pathlib.Path)
    parser.add_argument("--seed", type=int, default=20261222)
    args = parser.parse_args(argv)
    return collect_candidate(
        args.previous_evaluation,
        args.output_dir,
        args.provider_fm,
        args.seed,
    )


if __name__ == "__main__":
    raise SystemExit(main())
