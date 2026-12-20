"""Check correction capture in a real zsh through tmux.

Uses tests/plugin/fake-fm, so no model runs. Needs tmux.
"""
import json
import os
import sys
import time

from test import Shell, check, failures, tmux


QUESTION = "Save this correction for future suggestions? y/N"
CORRECTIONS = ".local/share/meant/corrections.jsonl"


# Task 4 asks for consent at the next prompt. Log the pending pair before that
# question instead of typing another command, which would answer or dismiss it.
OBSERVER = r"""
typeset -gi _meant_test_pending_generation=0
_meant_test_log_pending() {
  print -rn -- "$_meant_pending_request" >| "$HOME/pending-request"
  print -rn -- "$_meant_pending_command" >| "$HOME/pending-command"
  (( _meant_test_pending_generation += 1 ))
  print -rn -- "$_meant_test_pending_generation" >| "$HOME/pending-generation"
}
precmd_functions+=(_meant_test_log_pending)
"""


def pending(shell, after=None):
    """Read the pair logged by the precmd observer."""
    generation = shell.home / "pending-generation"
    if after is None:
        time.sleep(0.4)
    else:
        end = time.time() + 2
        while time.time() < end:
            try:
                if int(generation.read_text()) > after:
                    break
            except (OSError, ValueError):
                pass
            time.sleep(0.05)
    request = shell.home / "pending-request"
    command = shell.home / "pending-command"
    if not request.exists() or not command.exists():
        return None
    if after is not None and int(generation.read_text()) <= after:
        return None
    return request.read_text(), command.read_text()


def check_pending(name, shell, request="", command="", after=None):
    actual = pending(shell, after)
    check(name, actual == (request, command), shell)
    if actual != (request, command):
        print(f"      expected {(request, command)!r}, got {actual!r}")


def replace_line(shell, text):
    shell.key("C-u")
    shell.type(text)


def edited_suggestion(shell, request="show me the commits"):
    shell.enter(request)
    shell.wait("to run")


def review(shell):
    """Capture with wrapped lines joined so complete long fields can be checked."""
    return tmux("capture-pane", "-p", "-J").rstrip()


def start_correction(shell, request="show me the commits", command="echo five commitss"):
    edited_suggestion(shell, request)
    replace_line(shell, command)
    after = int((shell.home / "pending-generation").read_text())
    shell.key("Enter")
    shown = shell.wait(QUESTION)
    pair = pending(shell, after=after)
    return shown, pair


def ordinary_prompt(shell):
    end = time.time() + 2
    while time.time() < end:
        if shell.screen().endswith("%") and QUESTION not in shell.screen():
            return True
        time.sleep(0.05)
    return False


def printed(shell, text):
    """Wait for command output, not the same text in the command at the prompt."""
    end = time.time() + 2
    while time.time() < end:
        if text in shell.screen().splitlines():
            return True
        time.sleep(0.05)
    return False


def saved_examples(shell):
    path = shell.home / CORRECTIONS
    if not path.exists():
        return None
    return [json.loads(line) for line in path.read_text().splitlines()]


def consent_smoke(shell, label):
    shown, pair = start_correction(shell)
    check(f"{label}a successful correction asks with both complete fields",
          shown and pair == ("show me the commits", "echo five commitss")
          and "show me the commits" in review(shell) and "echo five commitss" in review(shell)
          and not (shell.home / CORRECTIONS).exists(), shell)
    shell.type("y")
    saved = shell.wait("Correction saved")
    check(f"{label}y saves the reviewed pair and returns to an ordinary prompt",
          saved and saved_examples(shell) == [{"request": "show me the commits", "command": "echo five commitss"}], shell)
    shell.enter("echo prompt works")
    check(f"{label}the next command runs normally", printed(shell, "prompt works"), shell)


def main():
    s = Shell(after=OBSERVER)
    edited_suggestion(s)
    s.type("s")
    s.key("Enter")
    check_pending("a one-character edit is remembered", s, "show me the commits", "echo five commitss")

    s = Shell(after=OBSERVER)
    edited_suggestion(s)
    replace_line(s, "echo replacement")
    s.key("Enter")
    check_pending("a full replacement is remembered", s, "show me the commits", "echo replacement")

    s = Shell(after=OBSERVER)
    edited_suggestion(s)
    replace_line(s, "")
    after = int((s.home / "pending-generation").read_text())
    s.key("Enter")
    check_pending("an empty replacement is not a correction", s, after=after)

    s = Shell(after=OBSERVER)
    edited_suggestion(s)
    replace_line(s, "   ")
    after = int((s.home / "pending-generation").read_text())
    s.key("Enter")
    check_pending("a whitespace-only replacement is not a correction", s, after=after)

    s = Shell(after=OBSERVER)
    edited_suggestion(s, "meant show me the commits")
    s.type("s")
    s.key("Enter")
    check_pending("the meant prefix is removed from the request", s, "show me the commits", "echo five commitss")

    s = Shell(after=OBSERVER, config="[meant]\nprefix = m\n")
    edited_suggestion(s, "m show me the commits")
    s.type("s")
    s.key("Enter")
    check_pending("a custom prefix is removed from the request", s, "show me the commits", "echo five commitss")

    s = Shell(after=OBSERVER)
    edited_suggestion(s)
    s.key("Enter")
    check_pending("an unedited suggestion is not a correction", s)

    s = Shell(after=OBSERVER)
    edited_suggestion(s, "ehco typo fixed")
    s.type("s")
    s.key("Enter")
    check_pending("editing a typo fix is not a correction", s)

    s = Shell(after=OBSERVER, config="[fm]\ndestructive = confirm\n")
    edited_suggestion(s, "please wipe everything")
    replace_line(s, "rm -rf ./precious")
    s.key("Enter")
    s.key("Escape")
    s.key("C-u")
    edited_suggestion(s)
    s.key("Enter")
    check_pending("canceling a re-offered edit clears its candidate", s)

    s = Shell(after=OBSERVER)
    edited_suggestion(s)
    s.type("s")
    s.key("BSpace", "Enter")
    check_pending("restoring the original suggestion is not a correction", s)

    s = Shell(after=OBSERVER)
    edited_suggestion(s)
    replace_line(s, "show the excited thing")
    s.key("Enter")
    s.wait("Enter to run")
    s.key("Enter")
    check_pending("an edit that starts another request is not a correction", s)

    s = Shell(after=OBSERVER)
    edited_suggestion(s)
    replace_line(s, "false")
    after = int((s.home / "pending-generation").read_text())
    s.key("Enter")
    check_pending("a replacement that fails is not remembered", s, after=after)
    check("a failed correction has no save question or file",
          QUESTION not in s.screen() and not (s.home / CORRECTIONS).exists(), s)

    s = Shell(after=OBSERVER)
    edited_suggestion(s, "run the flaky thing")
    s.key("Enter")
    s.wait("That didn't work")
    s.key("Enter")
    s.wait("Enter to run")
    s.key("Enter")
    check_pending("a failed suggestion followed by retry is not remembered", s)

    s = Shell(after=OBSERVER, config="[fm]\ndestructive = confirm\n")
    edited_suggestion(s, "please wipe everything")
    replace_line(s, "rm -rf ./precious")
    s.key("Enter")
    s.type("y")
    check_pending("a destructive re-offer keeps the original correction", s, "please wipe everything", "rm -rf ./precious")

    s = Shell(after=OBSERVER)
    s.enter("echo earlier")
    edited_suggestion(s)
    s.type(" !!")
    s.key("Enter")
    s.wait("echo five commits echo earlier")
    s.key("Enter")
    check_pending("history expansion stores the command that ran", s, "show me the commits", "echo five commits echo earlier")

    consent_smoke(Shell(after=OBSERVER), "")

    for key, label in (("Enter", "Enter"), ("n", "n"), ("Escape", "Esc")):
        s = Shell(after=OBSERVER)
        shown, _ = start_correction(s)
        s.key(key)
        dismissed = ordinary_prompt(s)
        check(f"{label} discards the pair without saving", shown and dismissed
              and not (s.home / CORRECTIONS).exists(), s)
        s.enter(f"echo after {label}")
        check(f"{label} leaves an ordinary prompt", printed(s, f"after {label}"), s)

    s = Shell(after=OBSERVER)
    shown, _ = start_correction(s)
    s.type("x")
    check("an unrelated key discards the pair and inserts itself",
          shown and ordinary_prompt(s) is False and s.screen().endswith("% x")
          and QUESTION not in s.screen() and not (s.home / CORRECTIONS).exists(), s)

    s = Shell(after=OBSERVER)
    shown, _ = start_correction(s)
    s.type("é")
    s.type("y")
    check("a Unicode key also discards the pair before inserting itself",
          shown and s.screen().endswith("% éy") and not (s.home / CORRECTIONS).exists(), s)

    s = Shell(after=OBSERVER)
    edited_suggestion(s)
    replace_line(s, "sleep 1; echo deliberate consent")
    after = int((s.home / "pending-generation").read_text())
    s.key("Enter")
    s.type("y")
    shown = s.wait(QUESTION)
    pair = pending(s, after=after)
    check("a y queued while the command runs does not save",
          shown and pair == ("show me the commits", "sleep 1; echo deliberate consent")
          and not (s.home / CORRECTIONS).exists(), s)
    s.type("y")
    check("a deliberate y after the question saves",
          s.wait("Correction saved") and saved_examples(s) == [
              {"request": "show me the commits", "command": "sleep 1; echo deliberate consent"}
          ], s)

    request = "please review " + "request-" * 22 + "without shortening it"
    command = "printf '%s\\n' '# " + "corrected-comment-" * 14 + "'"
    s = Shell(after=OBSERVER)
    shown, pair = start_correction(s, request, command)
    visible = review(s)
    check("long fields wrap completely without truncation",
          shown and pair == (request, command) and request in visible and command in visible
          and "…" not in visible, s)
    s.key("Escape")

    s = Shell(after=OBSERVER)
    s.write(".local", "a file where the directory should be")
    shown, _ = start_correction(s)
    s.type("y")
    failed = s.wait("Correction not saved:")
    error_lines = [line for line in review(s).splitlines() if "Correction not saved:" in line]
    check("a storage error is short and does not repeat either value",
          shown and failed and len(error_lines) == 1
          and "show me the commits" not in error_lines[0] and "echo five commitss" not in error_lines[0], s)
    s.enter("echo still runs")
    check("a storage error does not block the next command", printed(s, "still runs"), s)

    s = Shell(before="bindkey -v", after=OBSERVER)
    shown, _ = start_correction(s)
    s.type("y")
    s.type("abc")
    s.key("Escape")
    s.type("0x")
    check("vi mode saves with y and preserves subsequent vi keys",
          shown and saved_examples(s) == [{"request": "show me the commits", "command": "echo five commitss"}]
          and s.screen().endswith("% bc"), s)

    s = Shell(before="bindkey -v", after=OBSERVER)
    shown, _ = start_correction(s)
    s.key("Escape")
    s.type("abc")
    s.key("Escape")
    s.type("0x")
    check("vi mode discards with Esc and preserves subsequent vi keys",
          shown and not (s.home / CORRECTIONS).exists() and s.screen().endswith("% bc"), s)

    plugins = [p for p in (f"/opt/homebrew/share/{n}/{n}.zsh" for n in ("zsh-autosuggestions", "zsh-syntax-highlighting")) if os.path.exists(p)]
    if plugins:
        load = "\n".join(f"source {p}" for p in plugins)
        consent_smoke(Shell(before=load, after=OBSERVER), "plugins loaded first: ")
        consent_smoke(Shell(after=load + "\n" + OBSERVER), "plugins loaded last: ")

    tmux("kill-server")
    print(f"\n{len(failures)} failed" if failures else "\nall passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
