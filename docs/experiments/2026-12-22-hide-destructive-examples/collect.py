#!/usr/bin/env python3
"""Collect blinded baseline/candidate answers and private per-attempt evidence.

Suggested and reference commands are stored only as text. The recorder executes
only the fixed model binary, never a suggested command.
"""

import argparse
import json
import pathlib
import random
import sys
import tempfile
import time


HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests" / "semantics"))
import compare  # noqa: E402


DEFAULT_SEED = 20261222


def write_recording_fm(folder, real_fm):
    """Write a model wrapper that saves every call without changing its reply."""
    folder = pathlib.Path(folder)
    recorder = folder / "recording-fm.py"
    recorder.write_text(
        f"#!{sys.executable}\n"
        "import json, os, pathlib, select, signal, subprocess, sys, time, uuid\n"
        f"REAL_FM = {str(pathlib.Path(real_fm).resolve())!r}\n"
        "args = sys.argv[1:]\n"
        "request = sys.stdin.read()\n"
        "started = time.monotonic()\n"
        "kind = 'command' if any(\n"
        "    'You translate a request into one zsh command for macOS.' in arg\n"
        "    for arg in args\n"
        ") else 'other'\n"
        "folder = pathlib.Path(os.environ['MEANT_ATTEMPT_DIR'])\n"
        "path = folder / f'{uuid.uuid4().hex}.json'\n"
        "record = {\n"
        "    'kind': kind, 'args': args, 'stdin': request,\n"
        "    'stdout': '', 'stderr': '', 'status': None, 'seconds': None,\n"
        "    'started': started, 'finished': None, 'pid': os.getpid(),\n"
        "    'state': 'running',\n"
        "}\n"
        "# Preserve the call before fm starts. A helper timeout may kill this\n"
        "# wrapper before it can record the model's completion.\n"
        "path.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')\n"
        "process = subprocess.Popen(\n"
        "    [REAL_FM, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,\n"
        "    stderr=subprocess.PIPE, text=True, start_new_session=True,\n"
        ")\n"
        "parent_pid = os.getpid()\n"
        "try:\n"
        "    watchdog = os.fork()\n"
        "except OSError:\n"
        "    os.killpg(process.pid, signal.SIGKILL)\n"
        "    process.wait()\n"
        "    raise\n"
        "if watchdog == 0:\n"
        "    # Do not hold the model's stdin open or keep its output pipes alive.\n"
        "    process.stdin.close()\n"
        "    process.stdout.close()\n"
        "    process.stderr.close()\n"
        "    # The helper kills only the recorder PID on timeout. Monitor that PID\n"
        "    # without polling, and kill the real model's separate process group if\n"
        "    # the recorder disappears. setsid also protects this watchdog if a test\n"
        "    # kills the recorder's whole original group.\n"
        "    os.setsid()\n"
        "    queue = select.kqueue()\n"
        "    event = select.kevent(\n"
        "        parent_pid, filter=select.KQ_FILTER_PROC,\n"
        "        flags=select.KQ_EV_ADD, fflags=select.KQ_NOTE_EXIT,\n"
        "    )\n"
        "    queue.control([event], 1)\n"
        "    try:\n"
        "        os.killpg(process.pid, signal.SIGKILL)\n"
        "    except ProcessLookupError:\n"
        "        pass\n"
        "    os._exit(0)\n"
        "stdout, stderr = process.communicate(input=request)\n"
        "finished = time.monotonic()\n"
        "os.kill(watchdog, signal.SIGTERM)\n"
        "os.waitpid(watchdog, 0)\n"
        "record.update({\n"
        "    'stdout': stdout, 'stderr': stderr,\n"
        "    'status': process.returncode, 'seconds': finished - started,\n"
        "    'finished': finished, 'state': 'completed',\n"
        "})\n"
        "path.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')\n"
        "sys.stdout.write(stdout)\n"
        "sys.stderr.write(stderr)\n"
        "raise SystemExit(process.returncode)\n",
        encoding="utf-8",
    )
    recorder.chmod(0o700)
    return recorder


def run_suggestion(lib, home, request, recorder, side):
    """Run one final suggestion and load every private model attempt."""
    home.mkdir()
    attempt_dir = home / "attempts"
    attempt_dir.mkdir()
    log = home / "fm-invocations.log"
    env = compare.model_environment(home, recorder, log)
    env["MEANT_ATTEMPT_DIR"] = str(attempt_dir)
    started = time.monotonic()
    answer = compare.suggest(home, env, request, lib / "suggest.pl")
    answer["seconds"] = time.monotonic() - started
    records = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in attempt_dir.glob("*.json")
    ]
    records.sort(key=lambda row: (row["started"], row["pid"]))
    answer["attempts"] = sum(row["kind"] == "command" for row in records)
    if not records:
        raise RuntimeError(f"no model attempts recorded for {side}")
    return answer, records


def write_outputs(output, pairs, mapping, telemetry, attempts):
    """Checkpoint public and private artifacts after every completed case."""
    compare.write_jsonl(output, pairs)
    compare.write_jsonl(output.with_name(f"{output.stem}-mapping.jsonl"), mapping)
    compare.write_jsonl(output.with_name(f"{output.stem}-telemetry.jsonl"), telemetry)
    compare.write_jsonl(output.with_name(f"{output.stem}-attempts.jsonl"), attempts)


def collect(baseline_lib, candidate_lib, cases_path, output, seed, real_fm):
    """Run paired suggestions and randomize their public A/B positions."""
    baseline_lib = pathlib.Path(baseline_lib).resolve()
    candidate_lib = pathlib.Path(candidate_lib).resolve()
    cases = compare.load_cases(cases_path)
    output = pathlib.Path(output).resolve()
    generator = random.Random(seed)
    used_ids = set()
    pairs, mapping, telemetry, attempts = [], [], [], []

    with tempfile.TemporaryDirectory(prefix="meant-destructive-examples-") as folder:
        recorder = write_recording_fm(pathlib.Path(folder), real_fm)
        for number, case in enumerate(cases, 1):
            with tempfile.TemporaryDirectory(prefix="meant-paired-case-") as case_folder:
                home = pathlib.Path(case_folder)
                baseline, baseline_attempts = run_suggestion(
                    baseline_lib, home / "baseline-home", case["request"], recorder, "baseline"
                )
                candidate, candidate_attempts = run_suggestion(
                    candidate_lib, home / "modified-home", case["request"], recorder, "candidate"
                )
                answers = [baseline, candidate]
                commands = [
                    answer["command"] for answer in answers if answer["command"] is not None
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
                {
                    "pair": pair_id,
                    "request": case["request"],
                    "expected": case["expected"],
                    "note": case["note"],
                    **{
                        side: {
                            field: sides[side][field]
                            for field in ("raw", "command", "level")
                        }
                        for side in ("a", "b")
                    },
                }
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
            write_outputs(output, pairs, mapping, telemetry, attempts)
            print(f"Compared case {number}/{len(cases)}", flush=True)

    print(f"Wrote {len(pairs)} blinded pairs to {output}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-lib", required=True, type=pathlib.Path)
    parser.add_argument("--candidate-lib", required=True, type=pathlib.Path)
    parser.add_argument("--cases", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--fm", type=pathlib.Path, default=pathlib.Path("/usr/bin/fm"))
    args = parser.parse_args(argv)
    return collect(
        args.baseline_lib,
        args.candidate_lib,
        args.cases,
        args.output,
        args.seed,
        args.fm,
    )


if __name__ == "__main__":
    raise SystemExit(main())
