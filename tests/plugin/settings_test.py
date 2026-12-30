"""Use the settings screen in a real zsh, and check what it saves.

Never touches your own config file. Needs tmux.
"""
import os, pathlib, random, subprocess, sys, tempfile, time

from test import ROOT, Shell, check, failures, ran, tmux

ROWS = [("meant", "automatic", "off"), ("meant", "prefix", "m"), ("meant", "project_context", "off"),
        ("fm", "destructive", "confirm"), ("meant", "destructive", "block"), ("fm", "timeout", "20"),
        ("meant", "error_output", "off"), ("meant", "highlight", "off"), ("meant", "outcome_log", "on")]


def passes(name, passed, details=""):
    print("ok  " if passed else "FAIL", name)
    if not passed:
        failures.append(name)
        print("      " + str(details).replace("\n", "\n      "))


def zsh(home, script, *args, timeout=10):
    """Run a script that can use the functions of the plugin."""
    # The plugin only loads in an interactive shell, so take what we need from it.
    load = f"""
      for name in _meant_config_file _meant_setting _meant_is_valid_prefix; do
        eval "$(sed -n "/^$name() {{/,/^}}/p" {ROOT}/meant.plugin.zsh | sed '/^_meant_config_file/q')"
      done
      source {ROOT}/lib/settings.zsh
    """
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "LANG": "en_US.UTF-8"}
    return subprocess.run(["/bin/zsh", "-fc", load + script, "test", *args], capture_output=True, text=True, env=env, timeout=timeout)


def save(home, *changes):
    result = zsh(home, '_meant_save_settings "$@" || { print -r -- "$REPLY"; exit 1 }', *changes)
    return result.returncode == 0, result.stdout + result.stderr


def new_home(text=None):
    home = pathlib.Path(tempfile.mkdtemp(prefix="meant-"))
    config = home / ".config/meant/config.ini"
    if text is not None:
        config.parent.mkdir(parents=True)
        config.write_text(text)
    return home, config


def test_saving():
    home, config = new_home()
    ok, why = save(home, "fm timeout", "20")
    passes("saving creates the file", ok and config.read_text() == "[fm]\ntimeout = 20\n", why)

    home, config = new_home("# mine\n[meant]\n; note\n  automatic=on\ncolor = blue\n\n[fm]\ntimeout = 10\n")
    ok, why = save(home, "meant automatic", "off", "meant prefix", "m")
    passes("comments and unknown settings stay", ok and config.read_text() ==
           "# mine\n[meant]\n; note\nautomatic = off\ncolor = blue\nprefix = m\n\n[fm]\ntimeout = 10\n", why + config.read_text())

    home, config = new_home("[meant]\nprefix = a\nautomatic = off\nprefix = b\n")
    ok, why = save(home, "meant prefix", "")
    passes("removing a setting removes every copy", ok and config.read_text() == "[meant]\nautomatic = off\n", why + config.read_text())

    home, config = new_home("[meant]\nautomatic = off")
    config.chmod(0o600)
    ok, why = save(home, "fm timeout", "5")
    passes("a file with no final newline works", ok and config.read_text() == "[meant]\nautomatic = off\n\n[fm]\ntimeout = 5\n", why + config.read_text())
    passes("permissions stay the same", config.stat().st_mode & 0o777 == 0o600)

    home, config = new_home("")
    dotfile = home / "dotfiles/my config.ini"
    dotfile.parent.mkdir()
    dotfile.write_text("[meant]\n")
    config.unlink(); config.symlink_to(dotfile)
    ok, why = save(home, "meant prefix", "m")
    passes("a link stays a link", ok and config.is_symlink() and dotfile.read_text() == "[meant]\nprefix = m\n", why)
    passes("no copies are left behind", sorted(p.name for p in dotfile.parent.iterdir()) == ["my config.ini"])
    dotfile.unlink()
    ok, why = save(home, "meant prefix", "m")
    passes("a broken link is reported and left alone", not ok and "doesn't exist" in why and config.is_symlink(), why)

    home, config = new_home("[meant]\n")
    config.chmod(0o400)
    ok, why = save(home, "meant prefix", "m")
    passes("a read-only file is left alone", not ok and "read-only" in why and config.read_text() == "[meant]\n", why)
    config.chmod(0o200)
    ok, why = save(home, "meant prefix", "m")
    config.chmod(0o600)
    passes("an unreadable file is left alone", not ok and config.read_text() == "[meant]\n", why)
    config.parent.chmod(0o500)
    ok, why = save(home, "meant prefix", "m")
    config.parent.chmod(0o700)
    passes("a folder we can't write to is reported", not ok and "can't be written" in why and config.read_text() == "[meant]\n", why)


def test_random_files(count=150):
    """Change settings in messy files, then read every setting back."""
    rng = random.Random(1)
    pieces = ["[meant]", "[fm]", " [meant] ", "[other]", "[meant", "", "# [fm]", "; prefix = x", "automatic = off", "automatic=on", "  prefix = z  ",
              "destructive = allow", "destructive", "timeout = 30", "timeout = 5", "project_context = off", "color = a = b", "path = C:\\new\\t", "emoji = 🛑 é", "* = $(date)"]
    read = 'for row in "$@"; do _meant_setting ${=row}; print -r -- "$REPLY"; done'
    names = [f"{section} {key}" for section, key, _ in ROWS]
    bad = []
    for _ in range(count):
        before = "\n".join(rng.choices(pieces, k=rng.randint(0, 14))) + rng.choice(["", "\n", "\n\n"])
        home, config = new_home(before)
        wanted = dict(zip(names, zsh(home, read, *names).stdout.split("\n")))
        changes = []
        for section, key, value in rng.sample(ROWS, rng.randint(1, 4)):
            value = "" if key == "prefix" and rng.random() < 0.5 else value
            wanted[f"{section} {key}"] = value
            changes += [f"{section} {key}", value]
        ok, why = save(home, *changes)
        after = config.read_text()
        found = dict(zip(names, zsh(home, read, *names).stdout.split("\n")))
        # Every line about something else has to still be there, in the same order.
        changed_keys = {name.split()[1] for name in changes[::2]}
        others = lambda text: [l for l in text.split("\n") if l.strip() and l.split("=")[0].strip() not in changed_keys]
        kept, rest = others(before), iter(others(after))
        if not ok or found != wanted or not all(line in rest for line in kept):
            bad.append(f"{before!r}\n{changes}\n{after!r}\n{why}")
    passes(f"{count} random files keep their other lines and give the new values", not bad, bad[0] if bad else "")


def test_screen():
    open_screen = lambda s, command="meant settings": (s.enter(command), s.wait("Esc cancel"))
    config = lambda s: (s.home / ".config/meant/config.ini")

    s = Shell(); open_screen(s)
    check("the screen shows the defaults", all(t in s.screen() for t in ("‹ auto ›", "‹ on ›", "not set", "‹ move to Trash or block ›", "‹ ask for y ›", "‹ 10 seconds ›")), s)
    check("and has no stray escape codes", "\\e" not in s.screen() and "$" not in s.screen(), s)
    s.key("Enter"); check("saving with no changes writes nothing", s.wait("Nothing was changed") and not config(s).exists(), s)
    open_screen(s); s.key("Right"); check("a change is marked", s.wait("‹ only when asked ›  changed"), s)
    s.key("Escape"); check("Esc cancels", s.wait("Nothing was changed") and not config(s).exists(), s)
    open_screen(s); s.key("Right", "C-c"); check("Ctrl-C cancels", s.wait("Nothing was changed") and not config(s).exists(), s)
    s.enter("echo typed normally"); check("the terminal works afterward", ran(s, "typed normally") and "% echo typed normally" in s.screen(), s)
    open_screen(s); s.key("Right", "Enter"); s.wait("Saved")
    check("Enter saves", config(s).read_text() == "[meant]\nautomatic = off\n", s)
    s.enter("ehco hello"); check("and it takes effect right away", s.wait("command not found: ehco"), s)

    s = Shell(config="[meant]\nprefix = m\n")
    for command in ("meant --settings", "m --settings"):
        open_screen(s, command); check(f"{command} opens the screen too", "Esc cancel" in s.screen(), s)
        s.key("Escape"); s.wait("Nothing was changed")

    s = Shell(before="alias g='git status'"); open_screen(s)
    s.key("Down"); s.type("g"); check("a taken prefix is explained", s.wait("already an alias for git status"), s)
    s.key("Enter"); time.sleep(0.3); check("and can't be saved", "Esc cancel" in s.screen() and not config(s).exists(), s)
    s.key("BSpace"); s.type("*"); check("a symbol is explained", s.wait("Start with a letter"), s)
    s.key("C-u"); s.type("meant"); check("meant can't be your own prefix", s.wait("meant always works"), s)
    s.key("C-u"); s.type("rj"); s.key("Enter"); s.wait("Saved")
    check("letters type into the prefix", config(s).read_text() == "[meant]\nprefix = rj\n", s)
    s.enter("rj show me the commits"); check("the new prefix works", s.wait("% echo five commits"), s)
    s.key("Escape"); time.sleep(0.8); s.key("C-u")
    open_screen(s, "rj settings"); check("your own prefix opens the settings", "Esc cancel" in s.screen() and "already" not in s.screen(), s)
    s.key("Down"); time.sleep(0.2); check("and doesn't count as taken", "already" not in s.screen(), s)
    s.key("C-u", "Enter"); s.wait("Saved"); check("clearing it removes the setting", config(s).read_text() == "[meant]\n", s)

    s = Shell(); open_screen(s)
    s.key("Down", "Down", "Down", "Left"); check("allowing destructive commands is possible", s.wait("‹ allow with Enter ›  changed"), s)
    s.key("Enter"); check("but asks first", s.wait("y save"), s)
    s.key("Enter"); time.sleep(0.3); check("Enter is not enough", "Esc cancel" in s.screen() and not config(s).exists(), s)
    s.key("Enter"); s.wait("y save"); s.type("y"); s.wait("Saved"); check("y saves it", config(s).read_text() == "[fm]\ndestructive = allow\n", s)
    open_screen(s); s.key("Down", "Down", "Down"); s.type("r"); s.key("Enter"); s.wait("Saved"); check("r goes back to the default without asking", config(s).read_text() == "[fm]\ndestructive = block\n", s)

    s = Shell(config="[fm]\ntimeout = 45\n"); open_screen(s)
    s.key("Up"); check("Up from the top selects the corrections action", s.wait("❯ Personal corrections") and
                      "Open in editor" in s.screen(), s)
    s.key("Up"); check("Up from the action reaches the outcome log, which is off", s.wait("❯ Log of each suggestion") and
                      "Nothing about your requests or suggestions is saved" in s.screen(), s)
    s.key("Right"); check("turning it on says what is saved and where", s.wait("‹ on ›  changed") and
                      "~/.local/share/meant/outcomes.jsonl" in s.screen(), s)
    s.key("Left")
    s.key("Up"); check("Up again reaches the request color", s.wait("❯ Color requests") and "‹ on ›" in s.screen(), s)
    s.key("Up"); check("Up again reaches the error output setting", s.wait("❯ Use its error output") and "‹ on ›" in s.screen(), s)
    s.key("Up"); check("Up again reaches your own timeout", s.wait("❯ Wait for an answer") and
                      "‹ 45 seconds ›" in s.screen(), s)
    s.key("Right"); check("the next choice is in order", s.wait("‹ 60 seconds ›"), s)
    s.key("Left"); check("and yours stays on offer", s.wait("‹ 45 seconds ›") and "changed" not in s.screen(), s)
    tmux("resize-window", "-x", "50", "-y", "15"); time.sleep(1.2)
    check("a small window still shows every row", all(t in s.screen() for t in ("Mode", "detected as destructive", "Wait for an answer", "↑↓ choose")), s)
    s.key("Up", "Up", "Up", "Left", "Enter"); s.wait("y save"); tmux("resize-window", "-x", "90", "-y", "30"); time.sleep(1.2)
    check("a new window size doesn't answer the question", "y save" in s.screen(), s)
    s.key("Escape", "Escape")

    s = Shell(config="[meant]\nautomatic = on\n"); (config(s)).chmod(0o400); open_screen(s)
    s.key("Right", "Enter"); check("a file that can't be saved is explained", s.wait("Not saved") and "read-only" in s.screen(), s)
    s.key("Escape")
    s.enter("\\meant settings | cat"); check("a pipe gets a message and no screen", s.wait("needs a terminal"), s)
    s = Shell(before="setopt ksh_arrays sh_word_split noclobber"); open_screen(s)
    s.key("Right", "Enter"); check("unusual zsh options don't matter", s.wait("Saved") and config(s).read_text() == "[meant]\nautomatic = off\n", s)
    tmux("kill-server")


def wait_for_file(path, lines=1, seconds=6):
    """Wait until a fake editor has recorded a complete invocation."""
    end = time.time() + seconds
    while time.time() < end:
        if path.exists() and len(path.read_text().splitlines()) >= lines:
            return True
        time.sleep(0.05)
    return False


def terminal_state(shell):
    """Read the live tmux terminal without leaving the settings screen."""
    tty = tmux("display-message", "-p", "#{pane_tty}").strip()
    return subprocess.run(["/bin/stty", "-g", "-f", tty], capture_output=True, text=True).stdout.strip()


def action_screen(shell, path_lines):
    """Return the wrapped path and normalized text visible on an action screen."""
    lines = shell.screen().splitlines()
    path_start = next((i for i, line in enumerate(lines) if line.strip().startswith("~/.local")), -1)
    visible_path = "".join(line.strip() for line in lines[path_start:path_start + path_lines]) if path_start >= 0 else ""
    return visible_path, " ".join(shell.screen().split())


def editor_shell(editor="fake-editor --wait", status=0, changes_terminal=False):
    # The normal-terminal snapshot must match what the fake editor sees. The vi
    # function catches both fallback cases without ever starting a real editor.
    before = f"""
      fake-editor() {{
        print -rl -- "$@" >| $HOME/editor-args
        /bin/stty -g >| $HOME/editor-terminal
        {"/bin/stty -opost -icrnl -ixon" if changes_terminal else ":"}
        print -r -- 'fake editor running'
        return {status}
      }}
      vi() {{
        print -rl -- "$@" >| $HOME/vi-args
        print -r -- called >> $HOME/vi-calls
        /bin/stty -g >| $HOME/editor-terminal
      }}
    """
    before += "unset EDITOR" if editor is None else f"EDITOR={editor!r}"
    return Shell(before=before)


def test_tiny_widths_return():
    home, _ = new_home()
    script = """
      typeset -A values originals
      for row in "${_meant_rows[@]}"; do
        values[$row]=$_meant_row_defaults[$row]
        originals[$row]=$_meant_row_defaults[$row]
      done
      typeset -i selected=1 COLUMNS LINES
      mode=choosing problem='' NO_COLOR=1 LINES=14
      for width in 1 2 3 4; do
        COLUMNS=$width
        _meant_draw_settings >/dev/null
        print -r -- "drawn $width"
      done
    """
    name = "path wrapping returns at widths one through four"
    try:
        result = zsh(home, script, timeout=3)
    except subprocess.TimeoutExpired:
        passes(name, False, "drawing timed out")
    else:
        passes(name, result.returncode == 0 and result.stdout.splitlines() ==
               [f"drawn {width}" for width in range(1, 5)], result.stdout + result.stderr)


def test_corrections_editor():
    config = lambda s: s.home / ".config/meant/config.ini"

    def open_screen(s):
        # Take the baseline at the prompt, where zsh has the same terminal state
        # that _meant_open_settings saves before entering raw mode.
        s.enter("/bin/stty -g >| $HOME/normal-terminal")
        return s.enter("meant settings"), s.wait("Esc cancel")

    personal = lambda s: s.home / ".local/share/meant/corrections.jsonl"

    s = editor_shell()
    original = b'{"request":"do-not-show-request","command":"echo do-not-show-command"}\n'
    personal(s).parent.mkdir(parents=True)
    personal(s).write_bytes(original)
    personal(s).chmod(0o600)
    open_screen(s)
    check("the corrections path is visible without Ctrl-E", all(text in s.screen() for text in
          ("Personal corrections", "~/.local/share/meant/corrections.jsonl")) and "Ctrl-E" not in s.screen(), s)
    check("correction contents stay out of settings", "do-not-show" not in s.screen(), s)
    s.key("Up")
    check("Up from the first row selects Personal corrections", s.wait("❯ Personal corrections") and
          all(text in s.screen() for text in ("Open in editor", "Enter open editor")), s)
    s.key("Left", "Right"); s.type("r")
    check("left, right and reset leave the action unchanged", "❯ Personal corrections" in s.screen() and
          "Open in editor" in s.screen() and "changed" not in s.screen(), s)
    s.key("Down")
    check("Down from the action wraps to the first row", s.wait("❯ Mode"), s)
    s.key("Right", "Down"); s.type("mj"); s.key("C-e"); time.sleep(0.4)
    check("Ctrl-E opens nothing and leaves a prefix unchanged", not (s.home / "editor-args").exists() and
          not (s.home / "vi-calls").exists() and "mj▏  changed" in s.screen() and "Ctrl-E" not in s.screen(), s)
    s.key("Up", "Up")
    check("the action keeps pending mode and prefix edits", s.wait("❯ Personal corrections") and
          "‹ only when asked ›  changed" in s.screen() and "mj  changed" in s.screen(), s)
    s.key("Enter")
    invoked = wait_for_file(s.home / "editor-terminal")
    check("Enter splits EDITOR and passes the exact path", invoked and
          (s.home / "editor-args").read_text().splitlines() == ["--wait", str(personal(s))], s)
    time.sleep(0.4)
    check("the editor gets the normal terminal", invoked and
          (s.home / "editor-terminal").read_bytes() == (s.home / "normal-terminal").read_bytes(), s)
    check("settings return to the action without editor output", "❯ Personal corrections" in s.screen() and
          "Esc cancel" in s.screen() and "fake editor running" not in s.screen(), s)
    check("unsaved mode and prefix changes survive the editor", "‹ only when asked ›  changed" in s.screen() and
          "mj  changed" in s.screen(), s)
    check("the editor neither rewrites corrections nor saves settings", personal(s).read_bytes() == original and
          not config(s).exists(), s)
    s.key("Down", "Down", "Enter"); s.wait("Saved")
    check("Enter on an actual setting saves pending values without action config",
          config(s).read_text() == "[meant]\nautomatic = off\nprefix = mj\n" and
          "[action]" not in config(s).read_text(), s)

    s = editor_shell(editor=None); open_screen(s); s.key("Up", "Enter")
    check("an unset EDITOR uses the test vi function", wait_for_file(s.home / "vi-calls") and
          (s.home / "vi-args").read_text().splitlines() == [str(personal(s))], s)
    s.key("Escape"); s.wait("Nothing was changed"); s.enter("EDITOR="); open_screen(s); s.key("Up", "Enter")
    check("an empty EDITOR also uses the test vi function", wait_for_file(s.home / "vi-calls", lines=2) and
          (s.home / "vi-args").read_text().splitlines() == [str(personal(s))], s)
    s.key("Escape"); s.wait("Nothing was changed")

    s = editor_shell(status=17); open_screen(s); s.key("Up", "Enter")
    check("an editor failure returns with a short error", s.wait("Editor failed") and "Esc cancel" in s.screen(), s)
    s.key("Down", "Right")
    check("keys still work after an editor failure", s.wait("‹ only when asked ›  changed"), s)
    check("a failed editor also gets the normal terminal", wait_for_file(s.home / "editor-terminal") and
          (s.home / "editor-terminal").read_bytes() == (s.home / "normal-terminal").read_bytes(), s)
    s.key("Escape"); s.wait("Nothing was changed"); s.enter("echo terminal after failure")
    check("the shell terminal works after an editor failure", ran(s, "terminal after failure"), s)

    s = editor_shell(); target = s.home / "original.jsonl"; target.write_text("keep me\n")
    personal(s).parent.mkdir(parents=True); personal(s).symlink_to(target); open_screen(s); s.key("Up", "Enter")
    check("helper refusal reports an error without opening the editor", s.wait("Couldn't prepare personal corrections") and
          not (s.home / "editor-args").exists() and personal(s).is_symlink() and target.read_text() == "keep me\n", s)
    s.key("Escape"); s.wait("Nothing was changed")

    s = editor_shell(status=17); open_screen(s); s.key("Up")
    tmux("resize-window", "-x", "20", "-y", "14"); time.sleep(1.2); s.key("Enter"); s.wait("Editor failed")
    visible_path, visible_text = action_screen(s, path_lines=3)
    check("a 20 by 14 editor failure keeps the complete error, action and path",
          "Editor failed. Your changes are still here." in visible_text and
          visible_path == "~/.local/share/meant/corrections.jsonl" and
          "❯ Personal corrections" in visible_text and "Open in editor" in visible_text, s)
    s.key("Escape"); s.wait("Nothing was changed")

    s = editor_shell(); target = s.home / "original.jsonl"; target.write_text("keep me\n")
    personal(s).parent.mkdir(parents=True); personal(s).symlink_to(target); open_screen(s); s.key("Up")
    tmux("resize-window", "-x", "20", "-y", "14"); time.sleep(1.2); s.key("Enter"); s.wait("Couldn't prepare")
    visible_path, visible_text = action_screen(s, path_lines=3)
    check("a 20 by 14 helper refusal keeps the complete error, action and path",
          "Couldn't prepare personal corrections." in visible_text and
          visible_path == "~/.local/share/meant/corrections.jsonl" and
          "❯ Personal corrections" in visible_text and "Open in editor" in visible_text, s)
    s.key("Escape"); s.wait("Nothing was changed")

    s = Shell(); open_screen(s); s.key("Up"); tmux("resize-window", "-x", "50", "-y", "14"); time.sleep(1.2)
    check("a short window keeps the selected action and path visible", all(text in s.screen() for text in
          ("❯ Personal corrections", "Open in editor", "~/.local/share/meant/corrections.jsonl")) and
          "Ctrl-E" not in s.screen(), s)
    s.key("Escape"); s.wait("Nothing was changed")

    for status in (0, 17):
        s = editor_shell(status=status, changes_terminal=True); open_screen(s)
        before = terminal_state(s); s.key("Up", "Enter"); invoked = wait_for_file(s.home / "editor-terminal"); time.sleep(0.4)
        check(f"an editor with status {status} cannot leave other terminal modes changed",
              invoked and terminal_state(s) == before, s)
        s.key("Escape"); s.wait("Nothing was changed")

    s = Shell(); open_screen(s); s.key("Up"); tmux("resize-window", "-x", "50", "-y", "12"); time.sleep(1.2)
    check("a 12-line window keeps the selected action and path visible", all(text in s.screen() for text in
          ("❯ Personal corrections", "Open in editor", "~/.local/share/meant/corrections.jsonl")) and
          "Ctrl-E" not in s.screen(), s)
    s.key("Escape"); s.wait("Nothing was changed")

    s = editor_shell(); target = s.home / "original.jsonl"; target.write_text("keep me\n")
    personal(s).parent.mkdir(parents=True); personal(s).symlink_to(target); open_screen(s); s.key("Up")
    tmux("resize-window", "-x", "50", "-y", "13"); time.sleep(1.2); s.key("Enter")
    check("a 13-line window shows the action, path and helper refusal", s.wait("Couldn't prepare personal corrections") and
          all(text in s.screen() for text in ("❯ Personal corrections", "~/.local/share/meant/corrections.jsonl")) and
          "Ctrl-E" not in s.screen(), s)
    s.key("Escape"); s.wait("Nothing was changed")

    s = editor_shell(status=17); open_screen(s); s.key("Up"); tmux("resize-window", "-x", "50", "-y", "13"); time.sleep(1.2)
    s.key("Enter")
    check("a 13-line window shows the action, path and editor failure", s.wait("Editor failed") and
          all(text in s.screen() for text in ("❯ Personal corrections", "~/.local/share/meant/corrections.jsonl")) and
          "Ctrl-E" not in s.screen(), s)
    s.key("Escape"); s.wait("Nothing was changed")

    s = Shell(); open_screen(s); s.key("Down", "Down", "Down", "Left", "Enter"); s.wait("y save")
    tmux("resize-window", "-x", "50", "-y", "14"); time.sleep(1.2)
    check("a 14-line confirmation shows the entire warning", all(text in s.screen() for text in
          ("may be gone for good.", "y save")), s)
    s.key("Escape", "Escape"); s.wait("Nothing was changed")

    s = Shell(); open_screen(s); s.key("Down", "Down", "Down", "Left", "Enter"); s.wait("y save")
    tmux("resize-window", "-x", "20", "-y", "14"); time.sleep(1.2)
    warning = ("🛑 If you allow this, Enter runs commands from the model even if they are detected as destructive. "
               "The model makes mistakes, and deleted files may be gone for good.")
    visible_text = " ".join(s.screen().split())
    check("a 20 by 14 confirmation shows the complete warning and controls",
          warning in visible_text and "y save any other key go back" in visible_text, s)
    tmux("resize-window", "-x", "20", "-y", "10"); time.sleep(1.2); s.type("y"); time.sleep(0.4)
    check("y cannot save while the warning is clipped",
          not config(s).exists() and "Nothing was changed" not in s.screen(), s)
    tmux("resize-window", "-x", "20", "-y", "14"); time.sleep(1.2); s.type("y"); s.wait("Saved")
    check("y saves after resizing shows the complete warning",
          config(s).read_text() == "[fm]\ndestructive = allow\n", s)

    for height in (14, 13, 12):
        s = Shell(); open_screen(s); s.key("Up"); tmux("resize-window", "-x", "20", "-y", str(height)); time.sleep(1.2)
        visible_path, visible_text = action_screen(s, path_lines=3)
        check(f"a 20 by {height} window keeps the selected action and whole path",
              visible_path == "~/.local/share/meant/corrections.jsonl" and
              "❯ Personal corrections" in visible_text and "Open in editor" in visible_text and "Ctrl-E" not in visible_text, s)
        s.key("Escape"); s.wait("Nothing was changed")

    s = Shell(); open_screen(s); s.key("Up"); tmux("resize-window", "-x", "30", "-y", "14"); time.sleep(1.2)
    visible_path, visible_text = action_screen(s, path_lines=2)
    check("a narrow window keeps the selected action and whole path",
          visible_path == "~/.local/share/meant/corrections.jsonl" and "❯ Personal corrections" in visible_text and
          "Open in editor" in visible_text and "Ctrl-E" not in visible_text, s)
    s.key("Escape"); s.wait("Nothing was changed")
    tmux("kill-server")


if __name__ == "__main__":
    test_saving()
    test_random_files()
    test_screen()
    test_tiny_widths_return()
    test_corrections_editor()
    print(f"\n{len(failures)} failed" if failures else "\nall passed")
    sys.exit(1 if failures else 0)
