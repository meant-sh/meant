"""Check that lib/suggest.pl matches each long option to the right command.

If it picks the wrong command, it reports a correct option as a mistake, and the
model is asked to change an answer that was right.
"""
import pathlib, subprocess, sys

SUGGEST = pathlib.Path(__file__).resolve().parents[2] / "lib" / "suggest.pl"
PRINT_OPTIONS = 'require $ARGV[0]; print join(" ", map { "$_->[0]:$_->[1]" } long_options($ARGV[1]))'

CASES = {
    'for f in *.heic; do sips -s format jpeg "$f" --out "${f%.heic}.jpg"; done': "sips:--out",
    "if grep --quiet x y; then git log --oneline; else ls --color; fi": "grep:--quiet git-log:--oneline ls:--color",
    "while ! curl --fail example.com; do sleep 1; done": "curl:--fail",
    "sudo rsync --delete a b && sort --reverse c": "rsync:--delete sort:--reverse",
}

failed = False
for command, expected in CASES.items():
    run = subprocess.run(["perl", "-e", PRINT_OPTIONS, str(SUGGEST), command], capture_output=True, text=True, check=True)
    passed = run.stdout == expected
    failed |= not passed
    print("ok  " if passed else "FAIL", command, "" if passed else f"\n     got {run.stdout}, expected {expected}")
sys.exit(failed)
