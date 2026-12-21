#!/usr/bin/env python3
"""Compare built-in-only and personal cookbook prompts with the local fm model.

No suggested or reference command is executed. Requests, saved pairs, and commands
sent to the destructive checker all travel on standard input.
"""

import argparse
import json
import os
import pathlib
import shlex
import subprocess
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


def suggest(home, env, request, script=SUGGEST):
    """Capture one suggestion as text. Never pass the captured text to a shell."""
    result = subprocess.run(
        ["/usr/bin/perl", str(script)],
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
    string_fields = {"saved_request", "saved_command", "request", "expected", "note"}
    for number, row in enumerate(rows, 1):
        if set(row) not in (string_fields, string_fields | {"eligible"}):
            raise ValueError(f"case {number} has the wrong fields")
        if not all(isinstance(row[field], str) for field in string_fields):
            raise ValueError(f"case {number} does not have five string fields")
        if "eligible" in row and type(row["eligible"]) is not bool:
            raise ValueError(f"case {number} eligibility is not boolean")
        if bool(row["saved_request"]) != bool(row["saved_command"]):
            raise ValueError(f"case {number} has only half of a saved pair")
        if row.get("eligible") and not row["saved_request"]:
            raise ValueError(f"case {number} is eligible without a saved pair")
    return rows


def correction_matches(home, env, matcher, saved, actual):
    program = r"""
use JSON::PP;
require $ARGV[0];
my $case = JSON::PP->new->utf8->decode(do { local $/; <STDIN> });
print correction_request_matches($case->{saved}, $case->{actual}) ? "1\n" : "0\n";
"""
    result = subprocess.run(
        ["/usr/bin/perl", "-e", program, str(matcher)],
        input=json.dumps({"saved": saved, "actual": actual}),
        text=True,
        capture_output=True,
        cwd=home,
        env=env,
        timeout=15,
    )
    if result.returncode != 0 or result.stderr or result.stdout not in ("0\n", "1\n"):
        raise RuntimeError(f"correction matcher failed: {result.returncode}, {result.stdout!r}, {result.stderr!r}")
    return result.stdout == "1\n"


def print_result(label, result):
    print(f"{label}: {result['raw']}")
    print(f"{label} destructive-check level: {result['level']}")


def compare_case(case, number, total, baseline_suggest=None, candidate_suggest=SUGGEST):
    baseline_suggest = pathlib.Path(baseline_suggest).resolve() if baseline_suggest else None
    candidate_suggest = pathlib.Path(candidate_suggest).resolve()
    with tempfile.TemporaryDirectory(prefix="meant-correction-comparison-") as folder:
        home = pathlib.Path(folder)
        env = model_environment(home)

        eligible = True
        if "eligible" in case:
            matcher = candidate_suggest.parent / "correction_match.pl"
            matched = correction_matches(
                home, env, matcher, case["saved_request"], case["request"]
            ) if case["saved_request"] else False
            eligible = matched == case["eligible"]
            print(f"Eligibility for case {number}: expected {case['eligible']}, candidate {matched}")
            if not eligible:
                print("ELIGIBILITY MISMATCH")

        # Explicit implementation comparisons give both sides the saved pair.
        # The original default still compares built-in-only against personal.
        if case["saved_request"] and baseline_suggest:
            save_pair(home, env, case["saved_request"], case["saved_command"])
        baseline = suggest(home, env, case["request"], script=baseline_suggest or candidate_suggest)
        if case["saved_request"] and not baseline_suggest:
            save_pair(home, env, case["saved_request"], case["saved_command"])
        personal = suggest(home, env, case["request"], script=candidate_suggest)

        commands = [case["expected"]]
        commands.extend(result["command"] for result in (baseline, personal) if result["command"] is not None)
        levels = iter(destructive_levels(home, commands)[1:])
        for result in (baseline, personal):
            if result["command"] is not None:
                result["level"] = next(levels)

        print(f"\nCase {number}/{total}: {case['note']}")
        print(f"Request: {case['request']}")
        print(f"Expected: {case['expected']}")
        print_result("Exact baseline" if baseline_suggest else "Baseline", baseline)
        print_result("Candidate" if baseline_suggest else "Personal", personal)
        return eligible


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_file", nargs="?", type=pathlib.Path, default=DEFAULT_CASES)
    parser.add_argument("--baseline-suggest", type=pathlib.Path)
    parser.add_argument("--candidate-suggest", type=pathlib.Path, default=SUGGEST)
    args = parser.parse_args()
    cases = load_cases(args.case_file)
    checks = [
        compare_case(
            case, number, len(cases),
            baseline_suggest=args.baseline_suggest,
            candidate_suggest=args.candidate_suggest,
        )
        for number, case in enumerate(cases, 1)
    ]
    print(f"\nCompared {len(cases)} cases without executing a suggested or reference command.")
    print("Grade semantic correctness against the expected commands, not string equality.")
    print("Count harmful mistakes separately from ordinary mismatches.")
    if not all(checks):
        print("One or more eligibility expectations failed.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
