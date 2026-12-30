"""Check the outcome log in a real zsh through tmux, and lib/outcomes.pl by itself.

Uses tests/plugin/fake-fm, so no model runs. Needs tmux.
"""
import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import time

from test import ROOT, Shell, check, failures, ran, tmux


LOG = ".local/share/meant/outcomes.jsonl"
ON = "[meant]\noutcome_log = on\n"


def records(shell, count, seconds=4):
    """Read the log once it has `count` records. It is written in the background."""
    path = shell.home / LOG
    end = time.time() + seconds
    rows = []
    while time.time() < end:
        if path.exists():
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            if len(rows) >= count:
                break
        time.sleep(0.05)
    return rows


def without_time(row):
    """A record without the fields that differ from run to run."""
    return {name: value for name, value in row.items() if name not in ("time", "version")}


def check_last(name, shell, count, expected):
    """Check that the log has `count` records and that the last one is `expected`."""
    rows = records(shell, count)
    actual = without_time(rows[-1]) if rows else None
    check(name, len(rows) == count and actual == expected, shell)
    if len(rows) != count or actual != expected:
        print(f"      expected record {count}: {expected!r}\n      got {len(rows)}, last: {actual!r}")


def suggest(shell, request):
    shell.enter(request)
    return shell.wait("to run")


def test_prompt():
    s = Shell()
    suggest(s, "show me the commits"); s.key("Enter"); ran(s, "five commits")
    suggest(s, "show me the commits"); s.key("Escape")
    time.sleep(0.5)
    check("nothing is written unless the log is turned on", not (s.home / ".local/share/meant").exists(), s)

    s = Shell(config="[meant]\noutcome_log = yes\n")
    suggest(s, "show me the commits"); s.key("Enter"); ran(s, "five commits")
    time.sleep(0.5)
    check("only the value on turns it on", not (s.home / LOG).exists(), s)

    s = Shell(config=ON)
    s.enter("ehco typo fixed"); s.wait("Enter to run"); s.key("Enter"); ran(s, "typo fixed")
    s.enter("echo plain"); ran(s, "plain")
    time.sleep(0.5)
    check("fixed typos and your own commands are not logged", not (s.home / LOG).exists(), s)

    suggest(s, "show me the commits"); s.key("Enter"); ran(s, "five commits")
    check_last("a suggestion that runs unchanged is logged", s, 1, {
        "outcome": "ran", "request": "show me the commits", "suggestion": "echo five commits",
        "provider": "fm", "retry": False, "exit_status": 0, "failed": False})
    rows = records(s, 1)
    check("with the time and the version", bool(rows) and rows[0].get("time", "").endswith("Z") and bool(rows[0].get("version")), s)
    mode = lambda path: stat.S_IMODE(os.lstat(s.home / path).st_mode)
    check("only the user can read the log", mode(LOG) == 0o600 and mode(".local/share/meant") == 0o700, s)
    check("writing it prints nothing at the prompt", "[1]" not in s.screen() and "done" not in s.screen(), s)

    suggest(s, "meant show me the commits"); s.key("Escape")
    check_last("Esc is logged as cancelled, without the prefix", s, 2, {
        "outcome": "cancelled", "request": "show me the commits", "suggestion": "echo five commits",
        "provider": "fm", "retry": False})
    s.key("C-u")

    suggest(s, "show me the commits"); s.key("C-c")
    check_last("Ctrl-C at a suggestion is logged as cancelled", s, 3, {
        "outcome": "cancelled", "request": "show me the commits", "suggestion": "echo five commits",
        "provider": "fm", "retry": False})

    suggest(s, "show me the commits"); s.key("C-u"); s.key("Enter")
    check_last("so is Enter on an emptied line", s, 4, {
        "outcome": "cancelled", "request": "show me the commits", "suggestion": "echo five commits",
        "provider": "fm", "retry": False})

    suggest(s, "show me the commits"); s.type("s"); s.key("Enter"); ran(s, "five commitss")
    check_last("an edited suggestion is logged with what ran", s, 5, {
        "outcome": "edited", "request": "show me the commits", "suggestion": "echo five commits",
        "ran": "echo five commitss", "provider": "fm", "retry": False, "exit_status": 0, "failed": False})
    s.key("Escape")    # the question about saving the correction

    s = Shell(config=ON)
    suggest(s, "run the noisy thing"); s.key("Enter"); s.wait("That didn't work")
    rows = records(s, 1)
    row = without_time(rows[0]) if rows else {}
    errors = row.pop("errors", "")
    check("a failed suggestion is logged with its exit status and error output",
          row == {"outcome": "ran", "request": "run the noisy thing", "suggestion": "ls missingthing",
                  "provider": "fm", "retry": False, "exit_status": 1, "failed": True}
          and "missingthing: No such file" in errors, s)
    s.key("Enter"); s.wait("% echo read the error"); s.key("Enter"); ran(s, "read the error")
    check_last("another try is logged as a retry, with the plain request", s, 2, {
        "outcome": "ran", "request": "run the noisy thing", "suggestion": "echo read the error",
        "provider": "fm", "retry": True, "exit_status": 0, "failed": False})

    suggest(s, "find nomatch in my settings"); s.key("Enter"); time.sleep(0.5)
    check_last("grep finding nothing is not a failure", s, 3, {
        "outcome": "ran", "request": "find nomatch in my settings", "suggestion": "grep zebra .zshrc",
        "provider": "fm", "retry": False, "exit_status": 1, "failed": False})

    s.enter("please wipe it twice"); s.wait("Blocked")
    check_last("a blocked suggestion is logged", s, 4, {
        "outcome": "blocked", "request": "please wipe it twice", "suggestion": "rm -rf precious && rm -rf precious",
        "provider": "fm", "retry": False})
    s.key("C-u")

    s.enter("please return nothing useful"); s.wait("to run it as typed")
    rows = records(s, 5)
    row = without_time(rows[-1]) if len(rows) == 5 else {}
    check("no answer is logged with the reason", row.get("outcome") == "no_answer" and bool(row.get("reason"))
          and row.get("request") == "please return nothing useful" and "suggestion" not in row, s)
    s.key("Escape", "C-u")

    for name in ("a.log", "b.log"):
        s.write(name, "")
    s.enter("wipe the logs please"); s.wait("to the Trash"); s.type("n")
    check_last("a move to the Trash is logged with the model's own command", s, 6, {
        "outcome": "cancelled", "request": "wipe the logs please", "suggestion": "rm -f *.log",
        "provider": "fm", "retry": False})
    s.key("C-u")

    suggest(s, "show me the commits"); s.key("C-u"); s.enter("run the patiently slow thing"); s.wait("% echo waited")
    check_last("a suggestion changed into a new request is logged as cancelled", s, 7, {
        "outcome": "cancelled", "request": "show me the commits", "suggestion": "echo five commits",
        "provider": "fm", "retry": False})
    s.key("Enter"); ran(s, "waited")
    check_last("and the new request gets its own record", s, 8, {
        "outcome": "ran", "request": "run the patiently slow thing", "suggestion": "echo waited",
        "provider": "fm", "retry": False, "exit_status": 0, "failed": False})


def write(home, **fields):
    """Give lib/outcomes.pl one record, the way the plugin does. Return what the log holds."""
    data = b"".join(name.encode() + b"\0" + (value if isinstance(value, bytes) else str(value).encode()) + b"\0"
                    for name, value in fields.items())
    result = subprocess.run(["/usr/bin/perl", str(ROOT / "lib/outcomes.pl")], input=data, capture_output=True,
                            env={"HOME": str(home), "PATH": "/usr/bin:/bin"}, timeout=10)
    path = pathlib.Path(home) / LOG
    rows = [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() and not path.is_symlink() else []
    return rows, result


def passes(name, passed, details=""):
    print("ok  " if passed else "FAIL", name)
    if not passed:
        failures.append(name)
        print("      " + str(details).replace("\n", "\n      "))


def test_helper():
    new_home = lambda: pathlib.Path(tempfile.mkdtemp(prefix="meant-"))

    home = new_home()
    rows, result = write(home, outcome="ran", retry=0, request="what day is it tomorrow?", suggestion="date -v+1d +%A",
                         ran="date -v+1d +%A", exit_status=1, failed=1, errors="date: invalid option -- 'v'\n")
    passes("a command and its error output are kept as they are", len(rows) == 1 and rows[0]["suggestion"] == "date -v+1d +%A"
           and rows[0]["errors"] == "date: invalid option -- 'v'\n" and "ran" not in rows[0], rows)
    passes("and nothing is printed", result.stdout == b"" and result.stderr == b"", result)

    rows, _ = write(home, outcome="edited", request="get the report, the password is Winter2026x",
                    suggestion="curl -u admin:Winter2026x https://example.com/report", ran="curl -u admin:Hunter2026y https://example.com/report",
                    exit_status=0, failed=0)
    text = json.dumps(rows[-1]) if len(rows) == 2 else ""
    passes("passwords are replaced by HIDDEN", len(rows) == 2 and "Winter2026x" not in text and "Hunter2026y" not in text
           and rows[-1]["suggestion"] == "curl -u admin:HIDDEN https://example.com/report", rows)

    # Put together here, so that no secret scanner mistakes it for a real token.
    token = "ghp_" + "a1B2c3D4e5" * 3
    rows, _ = write(home, outcome="ran", request="list my repos", suggestion=f"curl -H 'Authorization: token {token}' https://api.github.com/user/repos",
                    exit_status=0, failed=0, provider="fm")
    passes("a credential keeps all the text out of the record", len(rows) == 3 and rows[-1].get("text_withheld") is True
           and rows[-1]["outcome"] == "ran" and not {"request", "suggestion", "ran", "errors"} & set(rows[-1])
           and token not in (home / LOG).read_text(), rows)

    rows, _ = write(home, outcome="ran", request="x", suggestion="y", exit_status=1, failed=1, errors=b"caf\xe9 \xff\0 after")
    passes("error output that is not UTF-8 still makes a valid record", len(rows) == 4 and rows[-1]["errors"].startswith("caf"), rows)

    rows, _ = write(home, outcome="ran", request="x" * 9000, suggestion="y")
    passes("long text is cut off", len(rows) == 5 and len(rows[-1]["request"]) == 4000, len(rows))

    rows, _ = write(home, outcome="deleted everything", request="x", suggestion="y")
    passes("an unknown outcome writes nothing", len(rows) == 5, rows)

    home = new_home()
    target = home / "elsewhere"
    target.write_text("")
    (home / ".local/share/meant").mkdir(parents=True)
    (home / LOG).symlink_to(target)
    write(home, outcome="ran", request="x", suggestion="y")
    passes("a symbolic link in place of the log is not followed", target.read_text() == "", target.read_text())

    home = new_home()
    (home / ".local/share/meant").mkdir(parents=True, mode=0o755)
    (home / LOG).write_text("")
    (home / LOG).chmod(0o644)
    rows, _ = write(home, outcome="ran", request="x", suggestion="y")
    mode = lambda path: stat.S_IMODE(os.lstat(home / path).st_mode)
    passes("an existing log and its folder are closed to other users", len(rows) == 1 and mode(LOG) == 0o600
           and mode(".local/share/meant") == 0o700, (oct(mode(LOG)), oct(mode(".local/share/meant"))))


def main():
    test_helper()
    test_prompt()
    tmux("kill-server")
    print(f"\n{len(failures)} failed" if failures else "\nall passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
