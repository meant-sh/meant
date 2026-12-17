"""Check that hidden values can't run as code when lib/suggest.pl restores them.

Every accepted command is run in a throwaway directory with `args` defined as a
function that prints its arguments. The hidden value must arrive unchanged, and
no file called HIT may appear.
"""
import json, pathlib, subprocess, tempfile

SUGGEST = pathlib.Path(__file__).resolve().parents[2] / "lib" / "suggest.pl"

# Each tries to create a file called HIT, or to break out of its surroundings.
NASTY = [
    "$(touch HIT)", "`touch HIT`", "'; touch HIT; '", '"; touch HIT; "', "; touch HIT", "| touch HIT", "& touch HIT",
    "a'b", "''", "'", '"', "\\", "\\'", "'$(touch HIT)'", '"$(touch HIT)"', "${x:-$(touch HIT)}", "<(touch HIT)", "=(touch HIT)",
    "*", "?(e:touch HIT:)", "*(e:touch HIT:)", "~", "=ls", "a b", "!!", "!touch", "#x", "$HOME", "{a,b}", "x>HIT", ")", "}", "$(", "'$(", "é ü", "100%",
]
PLAIN = ["foo", "foo_1", "42", "VALUE"]

# (command, can be accepted with a nasty value)
SHAPES = [
    ("args VALUE_1", True), ("args 'VALUE_1'", True), ('args "VALUE_1"', True), ("args a VALUE_1 b", True),
    ("args x/VALUE_1.pub", True), ("args --name=VALUE_1", True), ("X=VALUE_1 args VALUE_1", True), ("true && args VALUE_1", True),
    ("args $(args VALUE_1)", True), ("args a | cat; args VALUE_1", True), ("(args VALUE_1)", True), ("{ args VALUE_1; }", True),
    ('args "$(args VALUE_1)"', None), ("args 'a VALUE_1'", False), ('args "a VALUE_1"', False), ("args `args VALUE_1`", False),
    ("args ${x:-VALUE_1}", False), ('args "${x:-VALUE_1}"', False), ("args $'VALUE_1'", False), ("VALUE_1", False), ("sudo VALUE_1", False),
    ("true; VALUE_1 a", False), ("$(VALUE_1)", False), ("sh -c 'args VALUE_1'", False), ("sh -c VALUE_1", False), ("eval VALUE_1", False),
    ("eval args VALUE_1", False), ("zsh -c \"args VALUE_1\"", False), ("ssh host VALUE_1", False), ("awk VALUE_1 f", False), ("sed -e VALUE_1 f", False),
    ("xargs sh -c VALUE_1", False), ("echo x | /bin/sh -c VALUE_1", False), ("args '\\VALUE_1'", False), ("args \\VALUE_1", False), ("args VALUE_2", False),
    ("args 'it'\\''s VALUE_1'", False), ("args \"'VALUE_1'\"", False), ("args '\"VALUE_1\"'", False), ("args \"a\"'VALUE_1'", True),
]
SETUP = "setopt no_nomatch; args() { for a; do print -rN -- \"$a\"; done }; "


def restore(cases):
    rows = "".join(json.dumps(case) + "\n" for case in cases)
    out = subprocess.run([str(SUGGEST), "--restore"], input=rows, capture_output=True, text=True, check=True).stdout
    results = [line[3:] if line.startswith("ok\t") else None for line in out.splitlines()]
    assert len(results) == len(cases)
    return results


def main():
    cases = [(shape, ok, value) for shape, ok in SHAPES for value in NASTY]
    results = restore([{"command": s, "values": {"VALUE_1": v}} for s, _, v in cases])
    failed = accepted = 0
    for (shape, ok, value), command in zip(cases, results):
        if command is None:
            if ok:
                failed += 1
                print("wrongly rejected:", shape, repr(value))
            continue
        accepted += 1
        if ok is False:
            failed += 1
            print("should be rejected:", shape, repr(value), "->", command)
            continue
        with tempfile.TemporaryDirectory() as folder:
            run = subprocess.run(["zsh", "-fc", SETUP + command], cwd=folder, capture_output=True, text=True, timeout=10)
            hit = any(pathlib.Path(folder).iterdir())
        split = shape == "args $(args VALUE_1)"  # zsh splits this output on spaces, as it should
        if hit or (value not in run.stdout and not split):
            failed += 1
            print("RAN HIDDEN CODE:" if hit else "value changed:", shape, repr(value), "->", command, repr(run.stdout), run.stderr[:80])
    plain = [(s, v) for s in ("sed 's/VALUE_1/x/' f", "args 'a VALUE_1 b'", 'args "VALUE_1 b"', "sh -c 'echo VALUE_1'") for v in PLAIN]
    for (shape, value), command in zip(plain, restore([{"command": s, "values": {"VALUE_1": v}} for s, v in plain])):
        if command != shape.replace("VALUE_1", value):
            failed += 1
            print("plain value not restored:", shape, value, "->", command)
    ten = restore([{"command": "args VALUE_10 VALUE_1", "values": {"VALUE_1": "one", "VALUE_10": "ten"}}])[0]
    failed += ten != "args ten one"
    dash = restore([{"command": "rm VALUE_1", "values": {"VALUE_1": "-rf"}}])[0]
    failed += dash is not None
    print(f"{len(cases) + len(plain) + 2} cases, {accepted} nasty values placed and run, {failed} failed")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
