#!/usr/bin/env python3
"""Run independently authored semantic cases. Commands are text, never executed."""
import collections
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECKER = ROOT / "lib" / "semantics.pl"
DEFAULT = pathlib.Path(__file__).with_name("cases")


def load(paths):
    rows = []
    for path in paths:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if set(row) != {"id", "request", "command", "codes", "harmful"}:
                raise ValueError(f"{path}:{number}: wrong fields")
            if not isinstance(row["codes"], list) or not isinstance(row["harmful"], bool):
                raise ValueError(f"{path}:{number}: wrong types")
            rows.append((path, row))
    return rows


def main(paths):
    rows = load(paths)
    payload = "".join(json.dumps({"request": row["request"], "command": row["command"]}) + "\n" for _, row in rows)
    run = subprocess.run(
        ["/usr/bin/perl", str(CHECKER), "--check"], input=payload, text=True,
        capture_output=True, cwd=ROOT, timeout=20,
    )
    if run.returncode or run.stderr:
        raise RuntimeError(f"checker failed: {run.returncode}: {run.stderr}")
    output = run.stdout.splitlines()
    if len(output) != len(rows):
        raise RuntimeError(f"got {len(output)} answers for {len(rows)} cases")
    failures = []
    harmful_misses = 0
    false_alarms = 0
    for (path, row), line in zip(rows, output):
        actual = sorted(p["code"] for p in json.loads(line)["problems"])
        expected = sorted(row["codes"])
        if actual == expected:
            print(f"ok   {row['id']}")
            continue
        failures.append(row["id"])
        harmful_misses += bool(row["harmful"] and expected and not actual)
        false_alarms += bool(not expected and actual)
        print(f"FAIL {row['id']}: got {actual}, expected {expected}")
    print(f"\n{len(failures)} failed; {harmful_misses} harmful misses; {false_alarms} false alarms")
    return bool(failures)


if __name__ == "__main__":
    arguments = [pathlib.Path(arg) for arg in sys.argv[1:]]
    paths = arguments or sorted(DEFAULT.glob("*.jsonl"))
    raise SystemExit(main(paths))
