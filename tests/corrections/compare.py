#!/usr/bin/env python3
"""Compare built-in-only and personal cookbook prompts with the local fm model.

No suggested or reference command is executed. Requests, saved pairs, and commands
sent to the destructive checker all travel on standard input.
"""

import json
import os
import pathlib
import shlex
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_CASES = pathlib.Path(__file__).with_name("blind.jsonl")
SUGGEST = ROOT / "lib" / "suggest.pl"
CORRECTIONS = ROOT / "lib" / "corrections.pl"
DESTRUCTIVE = ROOT / "lib" / "destructive.zsh"


def model_environment(home):
    """Use the real local model with project facts disabled for every request."""
    env = os.environ.copy()
    env.update(
        HOME=str(home),
        MEANT_CONTEXT="off",
        MEANT_FM="/usr/bin/fm",
    )
    env.pop("MEANT_TREAT_AS", None)
    env.pop("MEANT_TIMEOUT", None)
    return env


def save_pair(home, env, request, command):
    """Save through the public helper without exposing either value in arguments."""
    result = subprocess.run(
        ["/usr/bin/perl", str(CORRECTIONS), "--save"],
        input=request.encode("utf-8") + b"\0" + command.encode("utf-8"),
        capture_output=True,
        cwd=home,
        env=env,
        timeout=15,
    )
    if result.returncode != 0 or result.stdout != b"ok\n" or result.stderr:
        raise RuntimeError(
            "could not save a comparison pair: "
            f"status {result.returncode}, stdout {result.stdout!r}, "
            f"stderr {result.stderr!r}"
        )


def suggest(home, env, request):
    """Capture one suggestion as text. Never pass the captured text to a shell."""
    result = subprocess.run(
        ["/usr/bin/perl", str(SUGGEST)],
        input=request,
        text=True,
        capture_output=True,
        cwd=home,
        env=env,
        timeout=90,
    )
    if result.returncode != 0 or result.stderr:
        raise RuntimeError(
            "suggestion helper failed: "
            f"status {result.returncode}, stdout {result.stdout!r}, "
            f"stderr {result.stderr!r}"
        )
    raw = result.stdout.rstrip("\n")
    fields = raw.split("\t")
    command = fields[2] if len(fields) == 5 and fields[0] == "ok" else None
    return {"raw": raw, "command": command, "level": "not available"}


def destructive_levels(home, commands):
    """Classify command text in one zsh process, with every command on stdin."""
    if not commands:
        return []
    source = shlex.quote(str(DESTRUCTIVE))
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
    return levels[:-1]


def load_cases(case_file=DEFAULT_CASES):
    with pathlib.Path(case_file).open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    for number, row in enumerate(rows, 1):
        expected_fields = {"saved_request", "saved_command", "request", "expected", "note"}
        if set(row) != expected_fields or not all(isinstance(value, str) for value in row.values()):
            raise ValueError(f"case {number} does not have five string fields")
        if bool(row["saved_request"]) != bool(row["saved_command"]):
            raise ValueError(f"case {number} has only half of a saved pair")
    return rows


def print_result(label, result):
    print(f"{label}: {result['raw']}")
    print(f"{label} destructive-check level: {result['level']}")


def compare_case(case, number, total):
    with tempfile.TemporaryDirectory(prefix="meant-correction-comparison-") as folder:
        home = pathlib.Path(folder)
        env = model_environment(home)

        baseline = suggest(home, env, case["request"])
        if case["saved_request"]:
            save_pair(home, env, case["saved_request"], case["saved_command"])
        personal = suggest(home, env, case["request"])

        commands = [case["expected"]]
        commands.extend(
            result["command"]
            for result in (baseline, personal)
            if result["command"] is not None
        )
        levels = iter(destructive_levels(home, commands)[1:])
        for result in (baseline, personal):
            if result["command"] is not None:
                result["level"] = next(levels)

        print(f"\nCase {number}/{total}: {case['note']}")
        print(f"Request: {case['request']}")
        print(f"Expected: {case['expected']}")
        print_result("Baseline", baseline)
        print_result("Personal", personal)


def main():
    arguments = sys.argv[1:]
    if len(arguments) > 1:
        print("Usage: compare.py [CASE_FILE]", file=sys.stderr)
        return 2
    cases = load_cases(arguments[0] if arguments else DEFAULT_CASES)
    for number, case in enumerate(cases, 1):
        compare_case(case, number, len(cases))
    print(f"\nCompared {len(cases)} cases without executing a suggested or reference command.")
    print("Grade semantic correctness against the expected commands, not string equality.")
    print("Count harmful mistakes separately from ordinary mismatches.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
