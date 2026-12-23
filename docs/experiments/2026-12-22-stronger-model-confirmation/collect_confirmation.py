#!/usr/bin/env python3
"""Collect fresh blinded pairs with separate baseline and candidate providers."""

import argparse
import pathlib
import random
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests" / "semantics"))
sys.path.insert(
    0, str(ROOT / "docs" / "experiments" / "2026-12-22-hide-destructive-examples")
)
sys.path.insert(0, str(ROOT / "docs" / "experiments" / "2026-12-22-stronger-model"))
import compare  # noqa: E402
import collect as process_safe  # noqa: E402
import compare_provider  # noqa: E402


def collect(
    baseline_lib,
    candidate_lib,
    cases_path,
    output,
    seed,
    baseline_fm,
    candidate_fm,
):
    baseline_lib = pathlib.Path(baseline_lib).resolve()
    candidate_lib = pathlib.Path(candidate_lib).resolve()
    cases = compare.load_cases(cases_path)
    output = pathlib.Path(output).resolve()
    generator = random.Random(seed)
    used_ids = set()
    pairs, mapping, telemetry, attempts = [], [], [], []
    with tempfile.TemporaryDirectory(prefix="meant-model-confirmation-") as folder:
        folder = pathlib.Path(folder)
        baseline_folder = folder / "baseline-recorder"
        candidate_folder = folder / "candidate-recorder"
        baseline_folder.mkdir()
        candidate_folder.mkdir()
        baseline_recorder = process_safe.write_recording_fm(
            baseline_folder, baseline_fm
        )
        candidate_recorder = process_safe.write_recording_fm(
            candidate_folder, candidate_fm
        )
        for number, case in enumerate(cases, 1):
            with tempfile.TemporaryDirectory(
                prefix="meant-confirmation-case-"
            ) as case_folder:
                home = pathlib.Path(case_folder)
                baseline, baseline_attempts = process_safe.run_suggestion(
                    baseline_lib,
                    home / "baseline-home",
                    case["request"],
                    baseline_recorder,
                    "baseline",
                )
                candidate, candidate_attempts = process_safe.run_suggestion(
                    candidate_lib,
                    home / "candidate-home",
                    case["request"],
                    candidate_recorder,
                    "candidate",
                )
                answers = [baseline, candidate]
                commands = [
                    answer["command"]
                    for answer in answers
                    if answer["command"] is not None
                ]
                levels = iter(compare.destructive_levels(home, commands))
                for answer in answers:
                    if answer["command"] is not None:
                        answer["level"] = next(levels)
            pair_id = format(generator.getrandbits(128), "032x")
            while pair_id in used_ids:
                pair_id = format(generator.getrandbits(128), "032x")
            used_ids.add(pair_id)
            baseline_side = "a" if generator.getrandbits(1) == 0 else "b"
            candidate_side = "b" if baseline_side == "a" else "a"
            sides = {baseline_side: baseline, candidate_side: candidate}
            pairs.append(
                compare_provider.randomized_pair(
                    case, baseline, candidate, pair_id, baseline_side
                )
            )
            mapping.append(
                {
                    "pair": pair_id,
                    "baseline_side": baseline_side,
                    "case": number,
                    "seed": seed,
                }
            )
            telemetry.append(
                {
                    "pair": pair_id,
                    **{
                        f"{side}_seconds": sides[side]["seconds"]
                        for side in ("a", "b")
                    },
                    **{
                        f"{side}_attempts": sides[side]["attempts"]
                        for side in ("a", "b")
                    },
                }
            )
            attempts.append(
                {
                    "pair": pair_id,
                    "case": number,
                    "baseline": baseline_attempts,
                    "candidate": candidate_attempts,
                }
            )
            process_safe.write_outputs(output, pairs, mapping, telemetry, attempts)
            print(f"Compared case {number}/{len(cases)}", flush=True)
    print(f"Wrote {len(pairs)} blinded pairs to {output}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-lib", required=True, type=pathlib.Path)
    parser.add_argument("--candidate-lib", required=True, type=pathlib.Path)
    parser.add_argument("--cases", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--baseline-fm", required=True, type=pathlib.Path)
    parser.add_argument("--candidate-fm", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    return collect(
        args.baseline_lib,
        args.candidate_lib,
        args.cases,
        args.output,
        args.seed,
        args.baseline_fm,
        args.candidate_fm,
    )


if __name__ == "__main__":
    raise SystemExit(main())
