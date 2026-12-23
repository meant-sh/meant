#!/usr/bin/env python3
"""Collect one greedy answer and several sampled answers for each request.

The greedy answer is what meant.sh shows today. A sampled answer comes from the
same helper with fm's --greedy option removed for the command translation only.
Commands are stored as text and are never run.

The output stem names two files. NAME.jsonl is private: it says which answer was
greedy and how often each sampled answer appeared. NAME-grading.jsonl is for a
blinded grader: it lists each request's distinct commands in random order.
"""

import argparse
import concurrent.futures
import json
import pathlib
import random
import shlex
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "semantics"))
import compare  # noqa: E402  (the semantic comparison harness)

DEFAULT_SAMPLES = 5
DEFAULT_SEED = 20261222


def write_sampling_fm(folder):
    """Write a stand-in for fm that samples command translations.

    lib/suggest.pl always passes --greedy. This drops it when the instructions
    are the ones for writing a command, and leaves the intent question greedy.
    """
    shim = folder / "sampling-fm.zsh"
    real = shlex.quote(str(compare.REAL_FM))
    shim.write_text(
        "#!/bin/zsh -f\n"
        "if [[ \"$*\" == *'You translate a request into one zsh command for macOS.'* ]]; then\n"
        "  # ${@:#--greedy} keeps every argument except the exact word --greedy.\n"
        f"  exec {real} \"${{@:#--greedy}}\"\n"
        "fi\n"
        f"exec {real} \"$@\"\n",
        encoding="utf-8",
    )
    shim.chmod(0o700)
    return shim


def run_once(home, request, fm):
    """Run the suggestion helper once in its own empty home folder."""
    home.mkdir()
    log = home / "fm-invocations.log"
    wrapper = compare.write_fm_wrapper(home, fm)
    env = compare.model_environment(home, wrapper, log)
    started = time.monotonic()
    try:
        answer = compare.suggest(home, env, request, compare.MODIFIED_LIB / "suggest.pl")
    except Exception as error:  # a timeout or malformed reply counts as no command
        answer = {"raw": f"error\t{error}", "command": None}
    return {
        "command": answer["command"],
        "raw": answer["raw"],
        "seconds": time.monotonic() - started,
        "attempts": compare.count_attempts(log),
    }


def normalize(command):
    """Two commands agree when they match after squeezing whitespace."""
    return None if command is None else " ".join(command.split())


def collect(cases_path, output, samples, seed):
    """Run every case and write the private results and the grading file."""
    cases = compare.load_cases(cases_path)
    shuffler = random.Random(seed)
    grading_path = output.with_name(output.stem + "-grading.jsonl")
    private_rows, grading_rows = [], []
    with tempfile.TemporaryDirectory() as temporary:
        root = pathlib.Path(temporary)
        sampling_fm = write_sampling_fm(root)
        for number, case in enumerate(cases, 1):
            folder = root / f"case-{number}"
            folder.mkdir()
            greedy = run_once(folder / "greedy", case["request"], compare.REAL_FM)
            # The samples run at the same time, as they would at a real prompt.
            started = time.monotonic()
            with concurrent.futures.ThreadPoolExecutor(samples) as pool:
                futures = [
                    pool.submit(run_once, folder / f"sample-{index}", case["request"], sampling_fm)
                    for index in range(samples)
                ]
                sampled = [future.result() for future in futures]
            batch_seconds = time.monotonic() - started

            distinct = sorted(
                {normalize(a["command"]) for a in [greedy, *sampled]} - {None}
            )
            shuffler.shuffle(distinct)
            private_rows.append({
                "case": number, "request": case["request"], "expected": case["expected"],
                "category": case["note"], "greedy": greedy, "samples": sampled,
                "sample_batch_seconds": batch_seconds, "candidates": distinct,
            })
            grading_rows.append({
                "case": number, "request": case["request"], "expected": case["expected"],
                "candidates": distinct,
            })
            print(f"Collected case {number}/{len(cases)}", flush=True)
    compare.write_jsonl(output, private_rows)
    compare.write_jsonl(grading_path, grading_rows)
    print(f"Wrote private results to {output}")
    print(f"Wrote the blinded grading file to {grading_path}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", required=True, type=pathlib.Path, help="headerless TSV: request, reference command, category")
    parser.add_argument("--output", required=True, type=pathlib.Path, help="private results file, NAME.jsonl")
    parser.add_argument("--samples", type=int, default=DEFAULT_SAMPLES)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="order of candidates in the grading file")
    args = parser.parse_args(argv)
    collect(args.cases, args.output, args.samples, args.seed)


if __name__ == "__main__":
    main()
