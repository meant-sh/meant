#!/usr/bin/env python3
"""Compare candidate and baseline check_options on saved baseline commands."""

import argparse
import json
import pathlib
import subprocess


def load_jsonl(path):
    with pathlib.Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def load_commands(previous_evaluation):
    previous_evaluation = pathlib.Path(previous_evaluation)
    commands = []
    for set_name in ("broad", "focused"):
        pairs = {
            row["pair"]: row
            for row in load_jsonl(previous_evaluation / f"{set_name}-pairs.jsonl")
        }
        for private in load_jsonl(previous_evaluation / f"{set_name}-pairs-mapping.jsonl"):
            command = pairs[private["pair"]][private["baseline_side"]]["command"]
            if command is not None:
                commands.append(
                    {"set": set_name, "case": private["case"], "original": command}
                )
    return commands


def run_checker(suggest, commands):
    program = r'''require $ARGV[0]; my $json = JSON::PP->new->utf8;
while (my $line = <STDIN>) {
  my $command = $json->decode($line);
  my ($checked, @problems) = check_options($command);
  print $json->encode({command => $checked, problems => \@problems}), "\n";
}
'''
    result = subprocess.run(
        ["/usr/bin/perl", "-e", program, str(pathlib.Path(suggest).resolve())],
        input="".join(json.dumps(row["original"]) + "\n" for row in commands),
        text=True,
        capture_output=True,
        check=True,
    )
    return [json.loads(line) for line in result.stdout.splitlines()]


def find_differences(originals, baseline, candidate):
    if not len(originals) == len(baseline) == len(candidate):
        raise ValueError("checker result counts do not match")
    differences = []
    for original, base, modified in zip(originals, baseline, candidate):
        if base["command"] != modified["command"] or base["problems"] != modified["problems"]:
            differences.append((original["set"], original["case"]))
    return differences


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous-evaluation", required=True, type=pathlib.Path)
    parser.add_argument("--baseline-lib", required=True, type=pathlib.Path)
    parser.add_argument("--candidate-lib", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)
    commands = load_commands(args.previous_evaluation)
    baseline = run_checker(args.baseline_lib / "suggest.pl", commands)
    candidate = run_checker(args.candidate_lib / "suggest.pl", commands)
    differences = find_differences(commands, baseline, candidate)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as stream:
        for original, base, modified in zip(commands, baseline, candidate):
            row = {
                **original,
                "baseline_command": base["command"],
                "baseline_problems": base["problems"],
                "candidate_command": modified["command"],
                "candidate_problems": modified["problems"],
            }
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Compared {len(commands)} saved commands")
    print(f"Candidate/baseline differences: {differences}")
    return 1 if differences else 0


if __name__ == "__main__":
    raise SystemExit(main())
