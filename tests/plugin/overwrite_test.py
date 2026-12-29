"""Check the rules for replaced files and server requests in lib/destructive.zsh.

The author of the rules wrote these cases, so they are not a score. Each case
runs the check in a folder that holds the files listed in FILES. The check only
reads the command's text and looks at which files exist. It runs nothing.
"""
import pathlib, subprocess, sys, tempfile

LIB = pathlib.Path(__file__).resolve().parents[2] / "lib"
FILES = ["notes.txt", "notes.md", "todo.txt", "site plan.txt", "site_plan.txt", "report.pdf", "export", "Photo.JPG"]
SERVER = "sends a request that can change something on a server"

# Each case is a command, the level the check should give, and the reason it
# should give for waiting for y ("" for none).
CASES = [
    # curl saving over a file that is already there.
    ("curl -fLO https://example.com/files/report.pdf", "destructive", ""),
    ("curl -fLO 'https://example.com/export?id=7'", "destructive", ""),
    ("curl -sSo notes.txt https://example.com/n", "destructive", ""),
    ("curl -s https://example.com/a.txt -O https://example.com/notes.md", "destructive", ""),
    ("curl --output-dir . -O https://example.com/todo.txt", "destructive", ""),
    ("curl -fLO https://example.com/files/new.pdf", "unsure", ""),
    ("curl -fL -o new.txt https://example.com/n", "unsure", ""),
    ("curl -fL --no-clobber -O https://example.com/files/report.pdf", "unsure", ""),
    ("curl -fL -C - -O https://example.com/files/report.pdf", "unsure", ""),
    ("curl -fLOJ https://example.com/files/report.pdf", "unsure", ""),
    ("curl -s https://example.com/report.pdf", "readonly", ""),
    ("curl -s -H 'Accept: text/plain' -o - https://example.com/notes.txt", "unsure", ""),
    # Requests that can change something on a server.
    ("curl -d name=kim https://example.com/users", "unsure", SERVER),
    ("curl -sfT report.pdf https://example.com/upload/", "unsure", SERVER),
    ("curl -XPOST https://example.com/jobs", "unsure", SERVER),
    ("curl -X put https://example.com/doc", "unsure", SERVER),
    ("curl --json '{\"a\":1}' https://example.com/api", "unsure", SERVER),
    ("curl -F file=@report.pdf https://example.com/upload", "unsure", SERVER),
    ("curl --request=PATCH https://example.com/doc", "unsure", SERVER),
    ("wget --post-data 'a=1' https://example.com/form", "unsure", SERVER),
    ("curl -G -d q=cats https://example.com/search", "readonly", ""),
    ("curl -X GET https://example.com/items", "readonly", ""),
    ("curl -sI https://example.com", "readonly", ""),
    ("curl -H 'X-Token: abc' -u kim:pw https://example.com/me", "readonly", ""),
    ("curl -X DELETE https://example.com/items/3", "destructive", ""),
    # Loops that give a file a name another file already has.
    ('for f in *.txt; do mv -- "$f" "${f%.txt}.md"; done', "destructive", ""),
    ('for f in *.txt; do mv "$f" "${f:r}.md"; done', "destructive", ""),
    ('for f in *\\ *; do mv -- "$f" "${f// /_}"; done', "destructive", ""),
    ('for f in *.txt(.N); do cp $f ${f:r}.md; done', "destructive", ""),
    ('for f in *.txt; do mv -n -- "$f" "${f%.txt}.md"; done', "unsure", ""),
    ('for f in *.txt; do mv -- "$f" "${f%.txt}.bak"; done', "unsure", ""),
    ('for f in *.pdf; do mv -- "$f" "${f:e}/"; done', "unsure", ""),
    # Only upper and lower case differ, so the file is renamed and nothing is replaced.
    ('for f in *.JPG; do mv -- "$f" "${f:l}"; done', "unsure", ""),
    # Text that could run a command while the new name is worked out is never expanded.
    ('for f in *.txt; do mv -- "$f" "$(touch ran-a-command).md"; done', "unsure", ""),
    ('for f in *.txt; do mv -- "$f" "${(e)f}.md"; done', "unsure", ""),
    ('for f in *.txt; do mv -- "$f" "`touch ran-a-command`"; done', "unsure", ""),
    ('for f in $(touch ran-a-command; ls); do mv -- "$f" "${f%.txt}.md"; done', "unsure", ""),
    ('for path in *.txt; do mv -- "$path" "${path%.txt}.md"; done', "unsure", ""),
]

PROGRAM = (
    f"zmodload zsh/parameter; source {LIB / 'destructive.zsh'}; "
    "while IFS= read -r -d '' line; do _meant_check_command \"$line\"; "
    "print -rn -- \"$_meant_level|$_meant_confirm_reason\"; print -n '\\0'; done"
)


def main():
    with tempfile.TemporaryDirectory() as folder:
        for name in FILES:
            pathlib.Path(folder, name).write_text("something\n")
        run = subprocess.run(["zsh", "-fc", PROGRAM], input="".join(command + "\0" for command, _, _ in CASES),
                             cwd=folder, capture_output=True, text=True)
        answers = run.stdout.split("\0")[:-1]
        left_behind = sorted(set(p.name for p in pathlib.Path(folder).iterdir()) - set(FILES))
    failures = 0
    if run.stderr or len(answers) != len(CASES):
        print("FAIL the check printed an error or the wrong number of answers:", run.stderr)
        failures += 1
    for (command, level, reason), answer in zip(CASES, answers):
        passed = answer == f"{level}|{reason}"
        failures += not passed
        print("ok  " if passed else "FAIL", command, "" if passed else f"-> {answer}")
    if left_behind:
        print("FAIL the check created files:", left_behind)
        failures += 1
    print("all passed" if not failures else f"{failures} failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
