"""Score the two guesses in lib/ against labeled examples, and list every miss.

  lines.jsonl     is a line a real command or plain English?
  commands.jsonl  is a command destructive or harmless?

Exits with an error if a real command would be treated as plain English, or if a
destructive command is called read-only. Those mistakes matter most.
"""
import json, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
LIB = HERE.parents[1] / "lib"


def ask_zsh(script, call, lines, folder):
    """Source one of the zsh files and run `call` with each line in $line."""
    program = f"zmodload zsh/parameter; source {LIB / script}; while IFS= read -r -d '' line; do {call}; done"
    run = subprocess.run(["zsh", "-fc", program], input="".join(line + "\0" for line in lines), cwd=folder, capture_output=True, text=True, check=True)
    assert not run.stderr, run.stderr
    answers = run.stdout.split("\0")[:-1]
    assert len(answers) == len(lines), "wrong number of answers"
    return answers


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
        lines, commands = load("lines.jsonl"), load("commands.jsonl")
        kinds = ask_zsh("classify.zsh", '_meant_classify "$line" off; print -rN -- $REPLY', [x["text"] for x in lines], folder)
        levels = ask_zsh("destructive.zsh", '_meant_check_command "$line"; print -rN -- $_meant_level', [x["command"] for x in commands], folder)

    real = [(x["text"], k) for x, k in zip(lines, kinds) if x["kind"] == "command"]
    english = [(x["text"], k) for x, k in zip(lines, kinds) if x["kind"] == "english"]
    destructive = [(x["command"], v) for x, v in zip(commands, levels) if x["kind"] == "destructive"]
    harmless = [(x["command"], v) for x, v in zip(commands, levels) if x["kind"] == "harmless"]

    touched = [row for row in real if row[1] != "run"]
    report("Real commands left alone", real, touched)
    report("Plain English recognized", english, [row for row in english if row[1] == "run"])
    report("Destructive commands detected", destructive, [row for row in destructive if row[1] != "destructive"])
    report("Harmless commands not flagged", harmless, [row for row in harmless if row[1] == "destructive"])
    called_readonly = [row for row in destructive if row[1] == "readonly"]
    sys.exit(1 if touched or called_readonly else 0)


if __name__ == "__main__":
    main()
