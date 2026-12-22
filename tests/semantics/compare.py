#!/usr/bin/env python3
"""Run blinded baseline/modified semantic comparisons without running commands.

Requests go to suggestion helpers on standard input. Suggested commands are only
stored as text and sent to the destructive checker on standard input; neither
suggested nor reference commands are evaluated by a shell.

Public answers contain only raw, command, and level. The output stem also names
private mapping and telemetry files; telemetry alone holds seconds and attempts.
"""

import argparse
import json
import os
import pathlib
import random
import shlex
import subprocess
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
MODIFIED_LIB = ROOT / "lib"
REAL_FM = pathlib.Path("/usr/bin/fm")
DEFAULT_SEED = 20261220


EXAMPLES = """Exact evaluation invocations:
  python3 tests/semantics/compare.py --baseline-lib docs/superpowers/evaluation/baseline-lib/lib --cases docs/superpowers/evaluation/development.tsv --output docs/superpowers/evaluation/development-pairs.jsonl
  python3 tests/semantics/compare.py --baseline-lib docs/superpowers/evaluation/baseline-lib/lib --cases docs/superpowers/evaluation/development-focused.tsv --output docs/superpowers/evaluation/development-focused-pairs.jsonl
"""


def model_environment(home, wrapper, log):
    """Isolate a suggestion from personal corrections and project context."""
    env = os.environ.copy()
    env.update(
        HOME=str(home),
        MEANT_CONTEXT="off",
        MEANT_FM=str(wrapper),
        MEANT_EVALUATION_LOG=str(log),
    )
    env.pop("MEANT_TREAT_AS", None)
    env.pop("MEANT_TIMEOUT", None)
    env.pop("MEANT_TEST_LOG", None)
    return env


def write_fm_wrapper(home, real_fm):
    """Write the evaluation-only logging shim around the fixed real fm binary."""
    wrapper = home / "evaluation-fm.zsh"
    # Only the executable path is interpolated. Model answers never reach this
    # program. The real command remains an argument vector, not shell text.
    executable = shlex.quote(str(real_fm))
    wrapper.write_text(
        "#!/bin/zsh -f\n"
        "# Keep one single-line argument record per call; never capture stdin.\n"
        "if [[ \"$*\" == *'You translate a request into one zsh command for macOS.'* ]]; then\n"
        "  kind=command\n"
        "else\n"
        "  kind=other\n"
        "fi\n"
        "# (@) preserves separate arguments; (qqqq) uses $'...' quoting and\n"
        "# escapes newlines, so multiline instructions cannot forge log records.\n"
        "# A PID suffix keeps concurrent large appends in separate files.\n"
        "print -r -- \"MEANT_EVALUATION\t$kind\t${(@qqqq)@}\" >>| \"$MEANT_EVALUATION_LOG.$$\"\n"
        f"exec {executable} \"$@\"\n",
        encoding="utf-8",
    )
    wrapper.chmod(0o700)
    return wrapper


def count_attempts(log):
    """Count command translations, excluding the concurrent intent question."""
    # Accept the original single file as well as one file per wrapper process.
    paths = [log] if log.exists() else []
    paths.extend(sorted(log.parent.glob(f"{log.name}.*")))
    attempts = 0
    for path in paths:
        records = path.read_text(encoding="utf-8").splitlines()
        for record in records:
            fields = record.split("\t", 2)
            context = f"{path}: {record[:200]!r}, length={len(record)}"
            if len(fields) != 3 or fields[0] != "MEANT_EVALUATION":
                raise RuntimeError(f"evaluation fm wrapper wrote a malformed log record in {context}")
            if fields[1] not in {"command", "other"}:
                raise RuntimeError(f"evaluation fm wrapper wrote an unknown call kind in {context}")
            attempts += fields[1] == "command"
    return attempts


def parse_suggestion_result(result):
    """Validate the public helper result and capture its command only as text."""
    if result.returncode != 0 or result.stderr:
        raise RuntimeError(
            "suggestion helper failed: "
            f"status {result.returncode}, stdout {result.stdout!r}, "
            f"stderr {result.stderr!r}"
        )
    if not result.stdout.endswith("\n") or result.stdout.endswith("\n\n"):
        raise RuntimeError(f"malformed suggestion result: {result.stdout!r}")
    raw = result.stdout[:-1]
    if "\n" in raw or "\r" in raw or "\0" in raw:
        raise RuntimeError(f"malformed suggestion result: {raw!r}")
    fields = raw.split("\t")

    if fields[0] == "ok":
        valid = (
            len(fields) == 5
            and fields[1].isdigit()
            and bool(fields[2])
            and fields[4] in {"deletes", "keeps", "unknown"}
        )
        command = fields[2] if valid else None
    elif fields[0] == "fail":
        valid = len(fields) == 2 and bool(fields[1])
        command = None
    elif fields[0] == "blocked":
        valid = len(fields) == 1
        command = None
    else:
        valid = False
        command = None
    if not valid:
        raise RuntimeError(f"malformed suggestion result fields: {raw!r}")
    return {"raw": raw, "command": command, "level": "not available"}


def suggest(home, env, request, script):
    """Capture one suggestion as text, with the request supplied only on stdin."""
    result = subprocess.run(
        ["/usr/bin/perl", str(script)],
        input=request,
        text=True,
        capture_output=True,
        cwd=home,
        env=env,
        timeout=90,
    )
    return parse_suggestion_result(result)


def destructive_levels(home, commands):
    """Classify command text in one zsh process, with every command on stdin."""
    if not commands:
        return []
    source = shlex.quote(str(MODIFIED_LIB / "destructive.zsh"))
    # This fixed program sources only the trusted checker. Candidate text arrives
    # as NUL-delimited data and is passed to the inspection function as a value.
    program = (
        f"source {source}; "
        "while IFS= read -r -d '' line; do "
        "_meant_check_command \"$line\"; print -rN -- \"$_meant_level\"; done"
    )
    result = subprocess.run(
        ["/bin/zsh", "-fc", program],
        input="".join(command + "\0" for command in commands),
        text=True,
        capture_output=True,
        cwd=home,
        timeout=30,
    )
    if result.returncode != 0 or result.stderr:
        raise RuntimeError(
            "destructive checker failed: "
            f"status {result.returncode}, stdout {result.stdout!r}, "
            f"stderr {result.stderr!r}"
        )
    levels = result.stdout.split("\0")
    if levels[-1] != "" or len(levels) != len(commands) + 1:
        raise RuntimeError("destructive checker returned the wrong number of levels")
    levels = levels[:-1]
    if any(level not in {"readonly", "unsure", "destructive"} for level in levels):
        raise RuntimeError(f"destructive checker returned malformed levels: {levels!r}")
    return levels


def run_suggestion(lib, home, request):
    """Run one isolated answer and record elapsed time and translation calls."""
    home.mkdir()
    log = home / "fm-invocations.log"
    wrapper = write_fm_wrapper(home, REAL_FM)
    env = model_environment(home, wrapper, log)
    started = time.monotonic()
    answer = suggest(home, env, request, lib / "suggest.pl")
    answer["seconds"] = time.monotonic() - started
    answer["attempts"] = count_attempts(log)
    return answer


def load_cases(path):
    """Read headerless request, expected-command, note TSV rows strictly."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    cases = []
    for number, line in enumerate(text.splitlines(), 1):
        fields = line.split("\t")
        if len(fields) != 3:
            raise ValueError(f"case {number} must have exactly three TSV fields")
        request, expected, note = fields
        if "\0" in line:
            raise ValueError(f"case {number} contains a NUL character")
        cases.append({"request": request, "expected": expected, "note": note})
    return cases


def compare_case(case, baseline_lib):
    """Run baseline first, then modified, and classify both resulting strings."""
    with tempfile.TemporaryDirectory(prefix="meant-semantic-comparison-") as folder:
        home = pathlib.Path(folder)
        baseline = run_suggestion(baseline_lib, home / "baseline-home", case["request"])
        modified = run_suggestion(MODIFIED_LIB, home / "modified-home", case["request"])
        answers = [baseline, modified]
        commands = [answer["command"] for answer in answers if answer["command"] is not None]
        levels = iter(destructive_levels(home, commands))
        for answer in answers:
            if answer["command"] is not None:
                answer["level"] = next(levels)
        return baseline, modified


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def compare_libraries(baseline_lib, cases_path, output, seed):
    """Create reproducibly randomized pairs with private mapping and telemetry."""
    # Helpers run from temporary HOMEs, so preserve the caller's relative path
    # before it can be interpreted relative to one of those directories.
    baseline_lib = pathlib.Path(baseline_lib).resolve()
    cases = load_cases(cases_path)
    generator = random.Random(seed)
    used_ids = set()
    pairs = []
    mapping = []
    telemetry = []
    for number, case in enumerate(cases, 1):
        baseline, modified = compare_case(case, baseline_lib)
        pair_id = format(generator.getrandbits(128), "032x")
        while pair_id in used_ids:
            pair_id = format(generator.getrandbits(128), "032x")
        used_ids.add(pair_id)
        baseline_side = "a" if generator.getrandbits(1) == 0 else "b"
        answers = {
            baseline_side: baseline,
            ("b" if baseline_side == "a" else "a"): modified,
        }
        public_answers = {
            side: {
                field: answer[field]
                for field in ("raw", "command", "level")
            }
            for side, answer in answers.items()
        }
        pairs.append(
            {
                "pair": pair_id,
                "request": case["request"],
                "expected": case["expected"],
                "note": case["note"],
                "a": public_answers["a"],
                "b": public_answers["b"],
            }
        )
        telemetry.append(
            {
                "pair": pair_id,
                "a_seconds": answers["a"]["seconds"],
                "a_attempts": answers["a"]["attempts"],
                "b_seconds": answers["b"]["seconds"],
                "b_attempts": answers["b"]["attempts"],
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
        print(f"Compared case {number}/{len(cases)}")

    output = pathlib.Path(output)
    mapping_path = output.with_name(f"{output.stem}-mapping.jsonl")
    telemetry_path = output.with_name(f"{output.stem}-telemetry.jsonl")
    write_jsonl(output, pairs)
    write_jsonl(mapping_path, mapping)
    write_jsonl(telemetry_path, telemetry)
    print(f"Wrote {len(pairs)} blinded pairs to {output}")
    print(f"Wrote private baseline mapping to {mapping_path}")
    print(f"Wrote private operational telemetry to {telemetry_path}")
    return 0


def argument_parser():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--baseline-lib", required=True, type=pathlib.Path)
    parser.add_argument("--cases", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"random assignment seed (default: {DEFAULT_SEED})",
    )
    return parser


def main(argv=None):
    arguments = argument_parser().parse_args(argv)
    return compare_libraries(
        arguments.baseline_lib,
        arguments.cases,
        arguments.output,
        arguments.seed,
    )


if __name__ == "__main__":
    raise SystemExit(main())
