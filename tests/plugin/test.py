"""Type into a real zsh through tmux and check what the plugin does.

Uses tests/plugin/fake-fm, so no model runs. Needs tmux.
"""
import os, pathlib, shutil, socket, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
SESSION = f"meant-test-{os.getpid()}"
failures = []


def tmux(*args):
    return subprocess.run(["tmux", "-L", SESSION, *args], capture_output=True, text=True).stdout


class Shell:
    """A fresh zsh with the plugin loaded, in a throwaway home folder."""

    def __init__(self, before="", after="", config="", remote=False, offer_setup=False, environment="", prompt="%"):
        self.home = pathlib.Path(tempfile.mkdtemp(prefix="meant-"))
        (self.home / "precious").mkdir()
        # A new home folder would get the offer to set up the trained model in
        # its first terminal. Only tests/plugin/setup_test.py wants that.
        if not offer_setup:
            self.write(".local/state/meant/setup-offered", "")
        if config:
            self.write(".config/meant/config.ini", config)
        self.write(".zshrc", f"PS1='%% '\n{before}\nsource {ROOT}/meant.plugin.zsh\n{after}\n")
        command = f"env -i HOME={self.home} TERM=xterm-256color LANG=en_US.UTF-8 PATH=/usr/bin:/bin:/usr/sbin:/sbin MEANT_FM={ROOT}/tests/plugin/fake-fm {'MEANT_TREAT_AS=remote' if remote else ''} {environment} /bin/zsh -i"
        tmux("kill-server")
        tmux("new-session", "-d", "-x", "110", "-y", "30", "-c", str(self.home), command)
        self.wait(prompt)

    def write(self, name, text):
        path = self.home / name
        # A test may put a file where a folder was, such as ~/.local.
        if path.is_dir():
            shutil.rmtree(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def screen(self):
        return tmux("capture-pane", "-p").rstrip()

    def colors(self):
        """The last line of the screen, with the escape codes that color it."""
        return tmux("capture-pane", "-p", "-e").rstrip().split("\n")[-1]

    def type(self, text):
        tmux("send-keys", "-l", text)
        time.sleep(0.15)

    def key(self, *names):
        for name in names:
            tmux("send-keys", name)
            time.sleep(0.15)

    def enter(self, text):
        self.type(text)
        self.key("Enter")

    def wait(self, text, seconds=6):
        end = time.time() + seconds
        while time.time() < end:
            if text in self.screen():
                return True
            time.sleep(0.05)
        return False


def check(name, passed, shell):
    print("ok  " if passed else "FAIL", name)
    if not passed:
        failures.append(name)
        print("      " + shell.screen().replace("\n", "\n      "))


def ran(shell, output):
    """True if a command printed exactly this line."""
    time.sleep(0.4)
    return output in shell.screen().split("\n")


def run_all(label="", **options):
    say = lambda name: f"{label}{name}"
    s = Shell(**options)
    s.enter("echo plain"); check(say("a valid command runs right away"), ran(s, "plain") and "Esc" not in s.screen(), s)
    s.enter("ehco typo fixed"); ok = s.wait("Enter to run"); check(say("a typo is fixed and waits"), ok and "% echo typo fixed" in s.screen() and not ran(s, "typo fixed"), s)
    s.key("Enter"); check(say("Enter runs a fixed typo"), ran(s, "typo fixed"), s)
    s.enter("show me the commits"); ok = s.wait("Enter to run"); check(say("plain English gets a suggestion"), ok and "was: show me the commits" in s.screen() and not ran(s, "five commits"), s)
    s.key("Enter"); check(say("Enter runs a suggestion"), ran(s, "five commits"), s)

    s = Shell(**options)
    s.enter("show me the commits"); s.wait("Enter to run"); s.key("Escape"); time.sleep(0.8)
    check(say("Esc brings the text back"), s.screen().endswith("% show me the commits"), s)
    s.key("C-u"); s.enter("show me the commits"); s.wait("Enter to run"); s.key("C-_"); time.sleep(0.4)
    check(say("undo brings the text back"), "% show me the commits" in s.screen().split("\n")[-1], s)

    missing = 0
    for _ in range(8):
        # No pause before Enter, the way people type.
        tmux("send-keys", "-l", "gti status"); tmux("send-keys", "Enter"); time.sleep(0.6)
        missing += "Enter to run" not in s.screen()
        s.key("Escape"); time.sleep(0.6); s.key("C-u")
    check(say("the note shows when typing fast"), not missing, s)

    s = Shell(**options)
    s.enter("show me the commits"); s.wait("Enter to run"); s.key("Left", "Left", "Left"); s.type("X")
    check(say("arrow keys still work and the note goes away"), "echo five commXits" in s.screen() or "echo five comXmits" in s.screen() and "Enter to run" not in s.screen(), s)
    s.key("Enter"); check(say("an edited suggestion runs"), any(x in s.screen() for x in ("five commXits\n", "five comXmits\n")) or ran(s, "five commXits") or ran(s, "five comXmits"), s)


CYAN, RED = "\x1b[36m", "\x1b[31m"


def highlight_tests(label="", **options):
    """A line that Enter will send to the model turns cyan while it is typed."""
    say = lambda name: f"{label}{name}"
    s = Shell(**options)
    s.type("the last 5 commits"); time.sleep(0.3)
    check(say("a request turns cyan while it is typed"), CYAN + "the last 5 commits" in s.colors() and RED not in s.colors(), s)
    s.key("C-u"); s.type("echo the last 5 commits"); time.sleep(0.3)
    check(say("a valid command is not cyan"), CYAN not in s.colors(), s)
    s.key("C-u"); s.type("ehco the last"); time.sleep(0.3)
    check(say("a typo is not cyan"), CYAN not in s.colors(), s)
    s.key("C-u"); s.type("meant list files"); time.sleep(0.3)
    check(say("a line with the prefix is cyan"), CYAN + "meant list files" in s.colors(), s)
    s.key("C-u"); s.type("meant --version"); time.sleep(0.3)
    check(say("meant's own options are not cyan"), CYAN not in s.colors(), s)
    s.key("C-u"); s.enter("show me the commits"); ok = s.wait("Enter to run")
    check(say("a suggestion is not cyan"), ok and not any(CYAN + "echo" in line for line in tmux("capture-pane", "-p", "-e").split("\n")), s)
    s.key("Enter"); check(say("and still runs"), ran(s, "five commits"), s)


def main():
    run_all()

    s = Shell()
    s.enter("last 4 commits"); check("a bare count after `last` reads as English", s.wait("was: last 4 commits"), s)

    s = Shell()
    s.enter('make me a new folder called "Dog" in this directory'); check("English with a name in quotes is recognized", s.wait("% echo default answer"), s)

    s = Shell()
    s.enter("please wipe it twice"); ok = s.wait("Blocked")
    check("a destructive fm command is blocked", ok and "% please wipe it twice" in s.screen() and (s.home / "precious").exists(), s)

    s = Shell(config="[meant]\ndestructive = allow\n")
    s.enter("please wipe it twice"); check("[meant] can't loosen fm", s.wait("Blocked"), s)

    s = Shell(config="[fm]\ndestructive = confirm\n")
    s.enter("please wipe everything"); ok = s.wait("Type y to run"); s.key("Enter", "Enter"); time.sleep(0.3)
    check("the warning is not garbled", "Detected as destructive: deletes files. Type y to run, Esc to cancel" in s.screen(), s)
    check("Enter can't run a destructive command", ok and (s.home / "precious").exists() and "Type y" in s.screen(), s)
    s.type("y"); time.sleep(0.4); check("y runs it", not (s.home / "precious").exists(), s)

    s = Shell(config="[fm]\ndestructive = confirm\n")
    s.enter("please wipe everything"); s.wait("Type y to run"); s.key("BSpace"); s.key("Enter"); time.sleep(0.4)
    check("an edited destructive command still needs y", (s.home / "precious").exists() and "Type y to run" in s.screen(), s)

    s = Shell()
    s.enter("squash the last three"); check("an unexpected destructive command says so", s.wait("This may not be what you asked for."), s)
    s = Shell()
    s.enter("please wipe it twice"); s.wait("Blocked"); check("an expected one does not", "may not be what you asked" not in s.screen(), s)
    s = Shell()
    s.enter("remove the old backups"); ok = s.wait("May delete something"); s.key("Enter"); time.sleep(0.4)
    check("an unclear command needs y if the request was to delete", ok and "Type y to run" in s.screen() and "cleanup.sh: " not in s.screen(), s)
    s.type("y"); check("y runs the unclear command", s.wait("no such file or directory: ./cleanup.sh"), s)

    # Nothing presses y here, so no request is sent.
    s = Shell()
    s.enter("announce the build"); ok = s.wait("Can't be undone: sends a request"); s.key("Enter"); time.sleep(0.4)
    check("a request that changes something on a server needs y", ok and "Type y to run" in s.screen() and "Could not resolve" not in s.screen(), s)
    s.key("BSpace"); s.key("Enter"); time.sleep(0.4)
    check("it still needs y after an edit", "Type y to run" in s.screen() and "Could not resolve" not in s.screen(), s)

    # None of these press y, so nothing is put in the real Trash.
    s = Shell()
    for name in "abcde": s.write(f"{name}.log", "x")
    s.enter("wipe the logs please"); ok = s.wait("Moves 5 items to the Trash"); s.key("Enter", "Enter"); time.sleep(0.4)
    check("a blocked rm becomes a move to the Trash", ok and "% trash *.log" in s.screen() and "a.log, b.log, c.log and 2 more · was: wipe the logs please" in s.screen(), s)
    check("Enter can't run it", (s.home / "a.log").exists() and "Type y to run" in s.screen(), s)
    s.type("n"); time.sleep(0.3); check("n brings the text back", s.screen().endswith("% wipe the logs please"), s)
    s = Shell()
    s.write("a.log", "x"); s.enter("neaten things up please"); check("an unexpected move to the Trash says so", s.wait("Moves 1 item to the Trash") and "may not be what you asked for" in s.screen(), s)
    s = Shell()
    s.enter("wipe the logs please"); check("rm stays blocked if no file matches", s.wait("Blocked"), s)
    s = Shell(after="trash() { print -r -- my own trash; }")
    s.enter("please wipe everything"); check("another command called trash is not used", s.wait("% /usr/bin/trash precious"), s)

    s = Shell(config="[fm]\ndestructive = allow\n")
    s.enter("please wipe everything"); ok = s.wait("Enter to run"); s.key("Enter"); time.sleep(0.4)
    check("allow lets Enter run it, with a warning", ok and not (s.home / "precious").exists(), s)

    s = Shell()
    s.enter("rmm -r precious"); s.wait("to run"); s.key("Enter"); time.sleep(0.3)
    check("a typo fixed into rm needs y", (s.home / "precious").exists() and "Type y to run" in s.screen(), s)

    s = Shell()
    s.enter("wait patiently for it"); spinning = s.wait(" meant", 1)
    s.key("Enter", "Enter"); s.type("zzz"); ok = s.wait("Enter to run")
    check("keys pressed while waiting are thrown away", spinning and ok and "% echo waited" in s.screen() and "zzz" not in s.screen() and not ran(s, "waited"), s)

    s = Shell()
    s.enter("wait patiently for it"); check("the provider's name shows while waiting", s.wait(" meant · fm", 1), s)
    s.wait("Enter to run")

    # A server that accepts the request and never answers, so its name stays
    # on the screen until its timeout. Then fm is asked.
    silent = socket.socket(); silent.bind(("127.0.0.1", 0)); silent.listen()
    port = silent.getsockname()[1]
    s = Shell(config=f"[meant]\nproviders = silent, fm\n[silent]\nbase_url = http://127.0.0.1:{port}/v1\nmodel = none\nlocation = local\ntimeout = 2\n")
    s.enter("wait patiently for it"); first = s.wait(" meant · silent", 1); second = s.wait(" meant · fm", 4)
    check("the name changes when the next provider is asked", first and second, s)
    s.wait("Enter to run"); silent.close()

    s = Shell()
    s.enter("do it slowly please"); ok = s.wait("meant · fm · 3s · Ctrl-C to stop", 5); s.key("C-c"); time.sleep(0.4)
    line = s.screen()
    check("Ctrl-C while waiting keeps the line", ok and line.endswith("% do it slowly please"), s)
    time.sleep(0.5); left = subprocess.run(["pgrep", "-f", f"^/bin/zsh -f {ROOT}/tests/plugin/fake-fm"], capture_output=True, text=True).stdout
    check("Ctrl-C stops the request", not left, s)
    s.key("C-u"); s.enter("echo still fine"); check("the shell works after Ctrl-C", ran(s, "still fine"), s)

    s = Shell(config="[fm]\ntimeout = 1\n")
    s.enter("do it slowly please"); ok = s.wait("timed out after 1s"); check("a timeout leaves the line", ok and "% do it slowly please" in s.screen(), s)
    s.key("Enter"); check("Enter again runs it as typed", s.wait("command not found: do it") or "not found" in s.screen() or "parse error" in s.screen(), s)

    s = Shell()
    s.enter("show the broken thing"); check("an unfinished command is rejected", s.wait("did not return a usable command"), s)
    s = Shell()
    s.enter("give me nothing today"); check("an empty answer is rejected", s.wait("did not return a usable command"), s)
    s = Shell()
    s.enter("check the license please"); check("unaccepted terms are explained", s.wait("sudo fm license"), s)
    s = Shell()
    s.enter("show the secretfile with password Winter2026!"); check("a local model gets the line as typed", s.wait("to run") and "hidden" not in s.screen(), s)
    s = Shell()
    s.enter("call claude with sk-ant-" + "a1B2" * 6); check("a credential is fine for a local model", s.wait("% echo default answer"), s)
    s = Shell(remote=True)
    s.enter("call claude with sk-ant-" + "a1B2" * 6); check("a credential is never sent to a remote model", s.wait("Not sent") and "default answer" not in s.screen(), s)
    s = Shell(remote=True)
    s.enter("extract it with password Winter2026!"); ok = s.wait("1 value hidden"); check("a hidden value is put back", ok and "% echo 'Winter2026!'" in s.screen(), s)

    s = Shell(config="[fm]\ndestructive = confirm\n")
    s.enter("please wipe everything"); s.wait("Type y to run"); s.type("x"); s.key("BSpace"); time.sleep(0.3)
    check("the destructive warning comes back after undoing an edit", "Type y to run" in s.screen(), s)
    s.type("n"); time.sleep(0.3); check("n cancels a destructive command", s.screen().endswith("% please wipe everything") and (s.home / "precious").exists(), s)

    s = Shell()
    s.enter("run the misspelled thing"); check("a misspelled option is corrected", s.wait("% git log --max-count=1"), s)
    s = Shell()
    s.enter("run the imaginary thing"); check("an option that does not exist is replaced", s.wait("% ls -l"), s)

    s = Shell()
    s.enter("show me import.sql please"); check("a name copied from an example is corrected", s.wait("% cat import.sql"), s)

    s = Shell()
    s.enter("run the flaky thing"); s.wait("Enter to run"); s.key("Enter"); ok = s.wait("That didn't work")
    check("a failed suggestion offers another try", ok, s)
    s.key("Enter"); check("Enter tries again with another command", s.wait("% echo second try") and "was: run the flaky thing" in s.screen(), s)
    s.key("Enter"); time.sleep(0.5); check("a working command ends it", s.screen().count("That didn't work") == 0 and ran(s, "second try"), s)

    s = Shell()
    s.enter("run the flaky thing"); s.wait("Enter to run"); s.key("Enter"); s.wait("That didn't work"); s.enter("echo moving on")
    check("typing something else skips the retry", ran(s, "moving on") and "That didn't work" not in s.screen(), s)
    s.enter("false"); time.sleep(0.4); check("your own failed commands are left alone", "That didn't work" not in s.screen(), s)

    s = Shell()
    s.enter("run the noisy thing"); s.wait("Enter to run"); s.key("Enter"); ok = s.wait("That didn't work")
    check("a suggestion's error output still shows", ok and "missingthing: No such file" in s.screen(), s)
    s.key("Enter"); check("the next try is told what the command printed", s.wait("% echo read the error"), s)
    s.key("Enter"); time.sleep(0.5)
    s.enter("[[ -t 2 ]] && echo errors go to the terminal; print -l /tmp/meant-errors.*(N) | wc -c")
    check("error output goes back to the terminal", ran(s, "errors go to the terminal"), s)
    check("the kept error output is deleted", ran(s, "       1"), s)
    s = Shell(config="[meant]\nerror_output = off\n")
    s.enter("run the noisy thing"); s.wait("Enter to run"); s.key("Enter"); s.wait("That didn't work"); s.key("Enter")
    check("error_output = off only passes the exit status", s.wait("% echo only the status"), s)
    s = Shell()
    s.enter("describe pkg.sh for me"); s.wait("Enter to run"); s.key("Enter"); s.wait("That didn't work"); s.key("Enter")
    check("a name the error output complains about is not required again", s.wait("% echo pkg") and "ls pkg.sh" not in s.screen().split("\n")[-1], s)
    s = Shell()
    s.enter("run the locked thing"); s.wait("Enter to run"); s.key("Enter"); s.wait("That didn't work"); s.key("Enter")
    check("another try never adds sudo", s.wait("does not write commands that use it") and "% sudo" not in s.screen(), s)
    for request, name in (("as root, add myapp.test to the hosts file", "a command with sudo is never offered, even when asked for"),
                          ("run the wrapped thing", "sudo inside another command is found"),
                          ("ask with applescript", "AppleScript's admin prompt counts as sudo")):
        s = Shell()
        s.enter(request)
        check(name, s.wait("that needs sudo") and "Enter to run it as typed" in s.screen() and "/var/root" not in s.screen() and "tee" not in s.screen(), s)
    s = Shell()
    s.enter("show the pseudo words"); check("a word that only contains sudo is fine", s.wait("% echo pseudo code and sudoku"), s)
    s = Shell()
    s.enter("show the gadget version"); ok = s.wait("Enter to run")
    check("a suggestion says when its tool is not installed", ok and "nosuchgadget is not installed. Enter to run" in s.screen(), s)

    # A folder named gnubin first on the PATH stands in for Homebrew's GNU
    # tools. Its stat fails the way GNU stat fails on the macOS option -f.
    gnubin = pathlib.Path(tempfile.mkdtemp(prefix="meant-gnu-")) / "gnubin"
    gnubin.mkdir()
    (gnubin / "stat").write_text("#!/bin/sh\necho this is GNU stat\nexit 1\n")
    (gnubin / "stat").chmod(0o755)
    s = Shell(environment=f"PATH={gnubin}:/usr/bin:/bin:/usr/sbin:/sbin")
    s.enter("show the owner of this folder"); ok = s.wait("Enter to run")
    check("a GNU tool on the PATH is replaced by the macOS one", ok and "% /usr/bin/stat -f %Su ." in s.screen() and "uses macOS stat, not the GNU one" in s.screen(), s)
    s.key("Enter"); time.sleep(0.4)
    check("and the macOS tool runs", "this is GNU stat" not in s.screen() and os.environ.get("USER", "") in s.screen().split("\n")[-2], s)
    s = Shell()
    s.enter("show the owner of this folder"); ok = s.wait("Enter to run")
    check("a tool is left alone without GNU tools on the PATH", ok and "% stat -f %Su ." in s.screen() and "uses macOS" not in s.screen(), s)
    s = Shell()
    s.enter("show me the last 5 commits"); ok = s.wait("Enter to run")
    check("a suggestion with installed tools says nothing about it", ok and "not installed" not in s.screen(), s)
    s = Shell()
    s.enter("run the noisy thing"); s.wait("Enter to run"); s.key("Enter"); s.wait("That didn't work")
    s.enter("ls alsomissing 2>&1 | wc -l"); check("your own commands keep their error output", ran(s, "       1"), s)

    s = Shell()
    s.enter("run the nomatch thing"); s.wait("Enter to run"); s.key("Enter"); time.sleep(0.6)
    check("grep finding nothing is not a failure", "That didn't work" not in s.screen(), s)

    s = Shell()
    s.enter("meant show me the commits"); ok = s.wait("% echo five commits"); check("the meant prefix asks for a command", ok and "was: meant show me the commits" in s.screen(), s)
    s.key("Escape"); time.sleep(0.8); check("Esc keeps the prefix", s.screen().endswith("% meant show me the commits"), s)
    s.key("C-u"); s.enter("/meant show me the commits"); check("/meant works too", s.wait("% echo five commits"), s)
    s = Shell()
    s.enter("meant what's in the commits"); check("the prefix allows apostrophes", s.wait("% echo five commits"), s)
    s = Shell()
    s.enter("meant echo commits"); check("the prefix works before a valid command", s.wait("% echo five commits"), s)
    s = Shell()
    s.enter("meant gti status"); check("the prefix fixes typos", s.wait("% git status"), s)
    s = Shell(); s.enter("meant"); check("meant alone explains itself", s.wait("Type what you want after"), s)

    tip = 'Tip: run "meant settings" to change how meant.sh works'
    marker = ".local/state/meant/settings-tip-shown"
    s = Shell()
    s.enter("ehco one"); s.wait("Enter to run"); check("the first suggestion has a tip about settings", tip in s.screen(), s)
    s.key("Enter"); ran(s, "one"); s.enter("ehco two"); ok = s.wait("was: ehco two"); check("the second one does not", ok and "Tip:" not in s.screen(), s)
    s.key("Enter"); s.enter("exec zsh"); time.sleep(0.5); s.enter("ehco three"); ok = s.wait("was: ehco three"); check("a new shell doesn't show the tip again", ok and "Tip:" not in s.screen(), s)
    s = Shell()
    s.enter("rmm -r precious"); ok = s.wait("Type y to run"); check("a warning has no tip", ok and "Tip:" not in s.screen() and not (s.home / marker).exists(), s)
    s.key("Escape"); time.sleep(0.8); s.key("C-u"); s.enter("ehco one"); s.wait("Enter to run"); check("the tip waits for a suggestion without a warning", tip in s.screen(), s)
    s = Shell(config="[meant]\nprefix = m\n")
    s.enter("ehco one"); check("the tip uses your own prefix", s.wait('Tip: run "m settings"'), s)
    s = Shell()
    s.write(".local/state", "a file where the folder should be")
    s.enter("ehco one"); ok = s.wait("Enter to run"); check("there is no tip if it can't be remembered", ok and "Tip:" not in s.screen() and "mkdir" not in s.screen(), s)
    s = Shell()
    s.enter("meant settings"); s.wait("Esc cancel"); s.key("Escape"); time.sleep(0.8)
    s.enter("ehco one"); ok = s.wait("Enter to run"); check("opening the settings turns the tip off", ok and "Tip:" not in s.screen(), s)

    s = Shell(config="[meant]\nautomatic = off\n")
    s.enter("ehco hello"); check("automatic = off leaves typos alone", s.wait("command not found: ehco") and "Esc" not in s.screen(), s)
    s.enter("show me the commits"); check("automatic = off leaves English alone", s.wait("command not found: show"), s)
    s.enter("meant show me the commits"); check("automatic = off still answers the prefix", s.wait("% echo five commits"), s)
    s.key("Enter"); check("and the suggestion runs", ran(s, "five commits"), s)

    s = Shell()
    s.enter('"show me the commits"'); ok = s.wait("% echo five commits"); check("a request in double quotes asks for a command", ok and 'was: "show me the commits"' in s.screen(), s)
    s.key("Escape"); time.sleep(0.8); check("Esc keeps the quotes", s.screen().endswith('% "show me the commits"'), s)
    s.key("C-u"); s.enter('"echo commits"'); check("quotes work around a valid command", s.wait("% echo five commits"), s)
    s.key("Enter"); check("and the suggestion runs", ran(s, "five commits"), s)
    s = Shell()
    s.enter('"show me what\'s in the commits'); ok = s.wait("% echo five commits"); check("a missing closing quote still asks", ok and "dquote" not in s.screen(), s)
    s = Shell()
    s.enter('"echo" plain commits'); check("a command name in quotes runs as typed", ran(s, "plain commits") and "Enter to run" not in s.screen(), s)
    s = Shell(config="[meant]\nautomatic = off\n")
    s.enter('"show me the commits"'); check("automatic = off still answers quotes", s.wait("% echo five commits"), s)

    own = "[meant]\nautomatic = off\nprefix = m\n"
    s = Shell(config=own)
    s.enter("m show me the commits"); ok = s.wait("% echo five commits"); check("your own prefix asks for a command", ok and "was: m show me the commits" in s.screen(), s)
    s.key("Escape"); time.sleep(0.8); check("Esc keeps your own prefix", s.screen().endswith("% m show me the commits"), s)
    s.key("C-u"); s.enter("meant show me the commits"); check("meant still works next to your own prefix", s.wait("% echo five commits"), s)
    s.key("Escape"); time.sleep(0.8); s.key("C-u")
    s.enter("mm show me the commits"); check("a word that only starts with your prefix is left alone", s.wait("command not found: mm"), s)
    s = Shell(config=own)
    s.enter("m"); check("your own prefix alone explains itself", s.wait('after "m"') and "not found" not in s.screen(), s)
    s.enter("m --version"); check("your own prefix takes options", s.wait("meant.sh 0."), s)
    s.enter("whence -w m"); check("your own prefix leaves no command behind", ran(s, "m: none"), s)
    s.enter("m run the flaky thing"); s.wait("Enter to run"); s.key("Enter"); s.wait("That didn't work"); s.key("Enter")
    check("asking again works with your own prefix", s.wait("% echo second try"), s)
    s = Shell(config="[meant]\nprefix = /m\n")
    s.enter("/m show me the commits"); check("your own prefix can start with a slash", s.wait("% echo five commits"), s)
    s.key("Escape"); time.sleep(0.8); s.key("C-u"); s.enter("/m"); check("and works alone", s.wait('after "/m"'), s)

    s = Shell(config=own, before="alias m='echo real'")
    s.enter("m show me the commits"); check("a real command wins over your own prefix", ran(s, "real show me the commits"), s)
    check("and a note says so", "m is also a command" in s.screen(), s)
    s.enter("m again"); check("but only once", ran(s, "real again") and s.screen().count("m is also a command") == 1, s)
    s.enter("meant"); check("the help doesn't offer a taken prefix", s.wait('after "meant"'), s)
    s = Shell(config="[meant]\nprefix = *\n")
    s.enter("echo plain"); check("a prefix that isn't a name is ignored", ran(s, "plain"), s)
    s.enter("gti status"); check("and changes nothing else", s.wait("% git status"), s)

    s = Shell(before="export MEANT_DISABLE=1")
    s.enter("ehco hello"); check("MEANT_DISABLE at startup leaves typos alone", s.wait("command not found: ehco") and "Esc" not in s.screen(), s)
    s.enter("print functions: ${(k)functions[(I)_meant*]}"); check("MEANT_DISABLE at startup loads nothing", ran(s, "functions:"), s)
    s = Shell(before="export MEANT_DISABLE=0")
    s.enter("ehco hello"); check("MEANT_DISABLE=0 leaves meant.sh on", s.wait("% echo hello"), s)
    s = Shell()
    s.enter("export MEANT_DISABLE=1"); s.enter("ehco hello"); check("MEANT_DISABLE turns meant.sh off in a running shell", s.wait("command not found: ehco") and "Esc" not in s.screen(), s)
    s.enter("meant show me the commits"); time.sleep(0.6); check("MEANT_DISABLE turns off the prefix", "five commits" not in s.screen() and "Enter to run" not in s.screen(), s)
    s.enter("unset MEANT_DISABLE"); s.enter("ehco again"); check("unsetting MEANT_DISABLE turns it back on", s.wait("% echo again"), s)

    s = Shell(); s.enter("\\ehco skip me"); check("a backslash skips meant.sh", s.wait("command not found: ehco"), s)
    s = Shell(); s.enter("echo yay yes"); check("y types normally", ran(s, "yay yes"), s)
    s = Shell(); s.enter("for i in 1 2; do"); s.enter("echo n$i; done"); check("continuation lines work", ran(s, "n1") and ran(s, "n2"), s)

    # zsh replaces !! with the last command after Enter, when nobody can see it.
    s = Shell()
    s.enter("echo earlier"); s.enter("show the excited thing"); ok = s.wait("Enter to run"); s.key("Enter")
    check("a suggestion with !! runs exactly as shown", ok and ran(s, "done!!"), s)
    s.enter("echo next !!:0"); check("!! works as usual afterward", ran(s, "next echo"), s)
    s = Shell(before="setopt interactive_comments")
    s.enter("ehco one # two"); s.wait("Enter to run"); s.key("Enter"); check("a comment in a suggestion stays a comment", ran(s, "one"), s)
    s = Shell()
    s.enter("echo earlier"); s.enter("ehco again !!"); ok = s.wait("Enter to run")
    check("a fixed typo shows what !! stands for", ok and "% echo again echo earlier" in s.screen() and "was: ehco again !!" in s.screen(), s)
    s.key("Enter"); check("and runs what it showed", ran(s, "again echo earlier"), s)
    s = Shell()
    s.enter("echo rm -r precious"); s.enter("ehco hi; !!:1-3"); s.wait("to run"); s.key("Enter"); time.sleep(0.4)
    check("a command that !! brings back is checked too", (s.home / "precious").exists() and "Type y to run" in s.screen(), s)
    s = Shell()
    s.enter("echo earlier"); s.enter("show me the commits"); s.wait("Enter to run"); s.type(" !!"); s.key("Enter"); time.sleep(0.4)
    check("!! added to a suggestion is shown before it runs", "% echo five commits echo earlier" in s.screen() and "Enter to run" in s.screen(), s)
    s.key("Enter"); check("and then runs", ran(s, "five commits echo earlier"), s)
    s = Shell(before="setopt no_bang_hist")
    s.enter("ehco again !!"); s.wait("Enter to run"); s.key("Enter"); check("!! stays as it is if history expansion is off", ran(s, "again !!"), s)

    s = Shell(before="bindkey -v")
    s.enter("show me the commits"); s.wait("Enter to run"); s.key("Escape"); time.sleep(0.8)
    check("vi mode: Esc cancels", s.screen().endswith("% show me the commits"), s)
    s.key("Escape"); time.sleep(0.6); s.type("0x"); check("vi mode: Esc works as usual afterward", s.screen().endswith("% how me the commits"), s)

    highlight_tests()
    s = Shell(config="[meant]\nhighlight = off\n"); s.type("the last 5 commits"); time.sleep(0.3)
    check("highlight = off leaves a request alone", CYAN not in s.colors(), s)
    s = Shell(before="export NO_COLOR=1"); s.type("the last 5 commits"); time.sleep(0.3)
    check("NO_COLOR leaves a request alone", CYAN not in s.colors(), s)
    s = Shell(config="[meant]\nautomatic = off\n"); s.type("the last 5 commits"); time.sleep(0.3)
    check("a request is not cyan if Enter would run it as typed", CYAN not in s.colors(), s)
    s.key("C-u"); s.type("meant the last 5 commits"); time.sleep(0.3)
    check("but is cyan with the prefix", CYAN in s.colors(), s)
    s.key("C-u"); s.type('"the last 5 commits"'); time.sleep(0.3)
    check("and in double quotes", CYAN in s.colors(), s)
    s = Shell(config="[meant]\nprefix = ls\n"); s.type("ls show me files"); time.sleep(0.3); s.key("C-u"); s.enter("echo plain")
    check("typing a taken prefix without running it gives no warning", ran(s, "plain") and "can't be your prefix" not in s.screen(), s)

    plugins = [p for p in (f"/opt/homebrew/share/{n}/{n}.zsh" for n in ("zsh-autosuggestions", "zsh-syntax-highlighting")) if os.path.exists(p)]
    if plugins:
        load = "\n".join(f"source {p}" for p in plugins)
        run_all("plugins loaded first: ", before=load)
        run_all("plugins loaded last: ", after=load)
        highlight_tests("plugins loaded first: ", before=load)
        highlight_tests("plugins loaded last: ", after=load)
    tmux("kill-server")
    print(f"\n{len(failures)} failed" if failures else "\nall passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
