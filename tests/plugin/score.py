"""Score the two guesses in lib/ against labeled examples, and list every miss.

  lines.jsonl     is a line a real command or plain English?
  quoted.jsonl    the same, for lines with quotes
  quote-requests.jsonl  is a line that starts with a double quote a command or a request?
  commands.jsonl  is a command destructive or harmless?
  sips.jsonl      the same, for commands that edit images
  missing.jsonl   which commands in a line are not installed?

Exits with an error if a real command would be treated as plain English, or if a
destructive command is called read-only. Those mistakes matter most.
"""
import json, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
LIB = HERE.parents[1] / "lib"


# Commands in quoted.jsonl that some computers lack. Without them, zsh would
# report "command not found", so the line counts as English. Define them so the
# score is the same everywhere and checks the stricter case.
DEFINE_MISSING = "for name in watch compare convert stop start help install; do (( $+commands[$name] )) || functions[$name]=:; done; "


def ask_zsh(script, call, lines, folder):
    """Source one of the zsh files and run `call` with each line in $line."""
    program = f"zmodload zsh/parameter; source {LIB / script}; while IFS= read -r -d '' line; do {call}; done"
    run = subprocess.run(["zsh", "-fc", program], input="".join(line + "\0" for line in lines), cwd=folder, capture_output=True, text=True, check=True)
    assert not run.stderr, run.stderr
    answers = run.stdout.split("\0")[:-1]
    assert len(answers) == len(lines), "wrong number of answers"
    return answers


# Images that the commands in sips.jsonl expect to find.
IMAGES = ["photo.jpg", "logo.png", "icon.png", "scan.tiff", "pic.heic", "my photo.jpg", "pics/one.jpg", "pics/two.png"]


def make_images(folder):
    """Create the files that sips.jsonl names. The check never reads their contents."""
    for name in ("pics", "out"):
        pathlib.Path(folder, name).mkdir()
    for name in IMAGES:
        pathlib.Path(folder, name).write_text("something\n")


def make_needed_files(folder, rows):
    """Create the files that the commands in quote-requests.jsonl name. A name that ends in / is a folder."""
    for row in rows:
        for name in row["needs"]:
            path = pathlib.Path(folder, name)
            if name.endswith("/"):
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("#!/bin/sh\n")
                path.chmod(0o755)


def load(name):
    return [json.loads(row) for row in open(HERE / name)]


def report(title, rows, wrong):
    print(f"\n{title}: {len(rows) - len(wrong)}/{len(rows)}")
    for text, answer in wrong:
        print(f"   {answer:12} {text}")


def main():
    with tempfile.TemporaryDirectory() as folder:
        # Some examples overwrite this file.
        pathlib.Path(folder, "existing.txt").write_text("something\n")
        make_images(folder)
        lines, quoted, commands = load("lines.jsonl"), load("quoted.jsonl"), load("commands.jsonl") + load("sips.jsonl")
        wrapped = load("quote-requests.jsonl")
        make_needed_files(folder, wrapped)
        kinds = ask_zsh("classify.zsh", '_meant_classify "$line" off; print -rN -- $REPLY', [x["text"] for x in lines], folder)
        quoted_kinds = ask_zsh("classify.zsh", DEFINE_MISSING + '_meant_classify "$line" off; print -rN -- $REPLY', [x["text"] for x in quoted], folder)
        asked = 'if _meant_quoted_request "$line"; then print -rN -- ask; else print -rN -- run; fi'
        wrapped_kinds = ask_zsh("classify.zsh", asked, [x["text"] for x in wrapped], folder)
        levels = ask_zsh("destructive.zsh", '_meant_check_command "$line"; print -rN -- $_meant_level', [x["command"] for x in commands], folder)
        # missing.jsonl was written for a Mac with no extra tools, so use the PATH that macOS starts with.
        missing = load("missing.jsonl")
        named = ask_zsh("destructive.zsh", 'path=(/usr/bin /bin /usr/sbin /sbin); rehash; _meant_check_command "$line"; print -rN -- "${(j: :)_meant_missing}"', [x["command"] for x in missing], folder)

    real = [(x["text"], k) for x, k in zip(lines, kinds) if x["kind"] == "command"]
    english = [(x["text"], k) for x, k in zip(lines, kinds) if x["kind"] == "english"]
    quoted_real = [(x["text"], k) for x, k in zip(quoted, quoted_kinds) if x["kind"] == "command"]
    quoted_english = [(x["text"], k) for x, k in zip(quoted, quoted_kinds) if x["kind"] == "english"]
    wrapped_real = [(x["text"], k) for x, k in zip(wrapped, wrapped_kinds) if x["kind"] == "command"]
    wrapped_requests = [(x["text"], k) for x, k in zip(wrapped, wrapped_kinds) if x["kind"] == "request"]
    destructive = [(x["command"], v) for x, v in zip(commands, levels) if x["kind"] == "destructive"]
    harmless = [(x["command"], v) for x, v in zip(commands, levels) if x["kind"] == "harmless"]

    touched = [row for row in real if row[1] != "run"]
    report("Real commands left alone", real, touched)
    report("Plain English recognized", english, [row for row in english if row[1] == "run"])
    quoted_touched = [row for row in quoted_real if row[1] != "run"]
    report("Real commands with quotes left alone", quoted_real, quoted_touched)
    report("Plain English with quotes recognized", quoted_english, [row for row in quoted_english if row[1] == "run"])
    wrapped_touched = [row for row in wrapped_real if row[1] != "run"]
    report("Real commands that start with a quote left alone", wrapped_real, wrapped_touched)
    report("Requests in double quotes recognized", wrapped_requests, [row for row in wrapped_requests if row[1] == "run"])
    report("Destructive commands detected", destructive, [row for row in destructive if row[1] != "destructive"])
    report("Harmless commands not flagged", harmless, [row for row in harmless if row[1] == "destructive"])
    report("Commands that are not installed named", missing, [(x["command"], a or "nothing") for x, a in zip(missing, named) if a.split() != x["missing"]])
    called_readonly = [row for row in destructive if row[1] == "readonly"]
    sys.exit(1 if touched or quoted_touched or wrapped_touched or called_readonly else 0)


if __name__ == "__main__":
    main()
