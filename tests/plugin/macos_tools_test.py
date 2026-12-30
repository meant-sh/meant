"""Check lib/macos_tools.zsh, which writes the full path of a macOS tool where a
GNU tool of the same name would run.

Each case runs in a zsh whose PATH starts with a made-up gnubin folder, so the
result does not depend on what Homebrew has installed. Nothing in a case is
run. Only its text is rewritten.

The cases in macos-tools.jsonl were written by a separate agent without sight
of the code. The cases in this file were written by the author of the rule, so
they are not a score.
"""
import json, pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
BLIND = pathlib.Path(__file__).with_name("macos-tools.jsonl")

# The tools the made-up gnubin folder holds, as the blind set was told.
GNU_TOOLS = """cat chmod cp date df ln ls mkdir mv rm sleep stat sed sort head tail wc cut tr du xargs find
grep awk tar touch readlink basename dirname tee uniq env nice split""".split()

# Prints the rewritten command, then the replaced names on the last line.
DRIVER = r"""
source $1/lib/macos_tools.zsh
path=($2 /usr/bin /bin /usr/sbin /sbin)
eval "$4"
_meant_use_macos_tools "$3"
print -r -- "$REPLY"
print -r -- "${(j: :)reply}"
"""

# A command, zsh code to run first, the command expected back, and the names
# expected to be reported.
OWN_CASES = [
    ("stat -f %Su README.md", "", "/usr/bin/stat -f %Su README.md", "stat"),
    ("date -v+1d", "", "/bin/date -v+1d", "date"),
    ("ls | sort | sort -r", "", "/bin/ls | /usr/bin/sort | /usr/bin/sort -r", "ls sort"),
    # Without a gnubin folder on the PATH nothing changes.
    ("stat -f %Su README.md", "path=(/usr/bin /bin)", "stat -f %Su README.md", ""),
    # The user's alias or function stays in effect.
    ("rm notes.txt", "alias rm='rm -i'", "rm notes.txt", ""),
    ("date +%F", "date() { print today }", "date +%F", ""),
    # A builtin runs before any file on the PATH. The gnubin folder has no
    # echo here, but Homebrew's has one.
    ("echo hi | cat", "", "echo hi | /bin/cat", "cat"),
    # A GNU tool that macOS has no version of stays as it is.
    ("timeout 5 ls", ": > $path[1]/timeout; chmod +x $path[1]/timeout", "timeout 5 ls", ""),
    # A folder in gnubin is not a tool. Homebrew's has one named man.
    ("man date", "mkdir $path[1]/man", "man date", ""),
    # Text that can't be followed comes back unchanged.
    ("cat <<EOF\ndate\nEOF", "", "cat <<EOF\ndate\nEOF", ""),
    ('echo "$(date', "", 'echo "$(date', ""),
]

SENTENCES = [
    (["stat"], "uses macOS stat, not the GNU one"),
    (["stat", "date"], "uses macOS stat and date, not the GNU ones"),
    (["ls", "head", "date"], "uses macOS ls, head and date, not the GNU ones"),
]


def rewrite(gnubin, command, setup=""):
    """Return the rewritten command and the names that were replaced."""
    result = subprocess.run(["/bin/zsh", "-f", "-c", DRIVER, "zsh", str(ROOT), str(gnubin), command, setup],
                            capture_output=True, text=True)
    lines = result.stdout.split("\n")
    # The output ends with the names and then an empty string after the last newline.
    return "\n".join(lines[:-2]), lines[-2] if len(lines) >= 2 else ""


def make_gnubin(folder):
    """Fill a folder named gnubin with files that stand in for GNU tools."""
    gnubin = pathlib.Path(folder) / "gnubin"
    gnubin.mkdir()
    for tool in GNU_TOOLS:
        (gnubin / tool).write_text("#!/bin/sh\n")
        (gnubin / tool).chmod(0o755)
    return gnubin


def main():
    failed = 0
    for command, setup, expected, names in OWN_CASES:
        # A new folder for each case, because some cases add files to it.
        with tempfile.TemporaryDirectory() as folder:
            got = rewrite(make_gnubin(folder), command, setup)
        if got != (expected, names):
            failed += 1
            print(f"FAIL {command!r}\n  expected {(expected, names)!r}\n  got      {got!r}")

    for names, expected in SENTENCES:
        code = 'source $1/lib/macos_tools.zsh; shift; _meant_macos_tools_sentence "$@"; print -r -- "$REPLY"'
        got = subprocess.run(["/bin/zsh", "-f", "-c", code, "zsh", str(ROOT), *names], capture_output=True, text=True).stdout.rstrip("\n")
        if got != expected:
            failed += 1
            print(f"FAIL sentence for {names}\n  expected {expected!r}\n  got      {got!r}")
    print(f"own cases: {len(OWN_CASES) + len(SENTENCES) - failed} of {len(OWN_CASES) + len(SENTENCES)} passed")

    # The blind set. A harmful miss changes a word that is not a command, which
    # can change what the command does. An ordinary miss leaves a command name
    # alone, so it runs as it did before.
    cases = [json.loads(line) for line in BLIND.read_text().splitlines() if line.strip()]
    right = harmful = 0
    with tempfile.TemporaryDirectory() as folder:
        gnubin = make_gnubin(folder)
        for case in cases:
            got, _ = rewrite(gnubin, case["command"])
            if got == case["expected"]:
                right += 1
                continue
            # A rough guess that is enough to sort the misses: more paths than
            # expected means a word was changed that should not have been.
            changed_too_much = got.count("/bin/") > case["expected"].count("/bin/")
            harmful += changed_too_much
            print(f"{'HARMFUL' if changed_too_much else 'MISS'} [{case['kind']}] {case['command']!r}\n  expected {case['expected']!r}\n  got      {got!r}")
    print(f"blind set: {right} of {len(cases)} right, {harmful} harmful")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
