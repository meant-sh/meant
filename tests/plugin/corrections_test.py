"""Check correction capture in a real zsh through tmux.

Uses tests/plugin/fake-fm, so no model runs. Needs tmux.
"""
import sys
import time

from test import Shell, check, failures, tmux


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
    s.key("Enter")
    check_pending("a replacement that fails is not remembered", s)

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

    tmux("kill-server")
    print(f"\n{len(failures)} failed" if failures else "\nall passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
