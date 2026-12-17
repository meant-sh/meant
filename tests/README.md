# Tests

Everything here was used to choose the design in the [technical requirements](../docs/TRD.md). All credentials are random or invented fakes.

## Masking

```sh
python3 tests/masking/score.py
```

This generates the blind masking set, runs `lib/mask.pl` on it, and prints the totals and every miss. Results can shift slightly between machines, because any command on your `PATH` counts as a known word.

- `masking/compare.py`: checks that `lib/mask.pl` still matches the Python prototype it was ported from.
- `masking/generate_masking.py`: 100 lines with secrets and 100 harmless lines, plus the words a model needs to see in each.
- `masking/generate_detection.py`: an earlier set of 200 lines. The rules were written while looking at it, so it is not a fair score.

The generated `.jsonl` files are ignored by git because they contain realistic fake tokens, which can trip secret scanners. The generators use fixed seeds, so the output is always the same.

Both masking sets have now been seen. Write a new one before trusting the score of changed rules.

## Plugin

```sh
python3 tests/plugin/test.py      # types into a real zsh, needs tmux
python3 tests/plugin/settings_test.py   # the settings screen and saving, needs tmux
python3 tests/plugin/score.py     # line and destructive checks
python3 tests/restoring/test.py   # hidden values can't run as code
python3 tests/plugin/options_test.py   # finds the options of each command in a loop
python3 tests/plugin/score_intent.py   # does a request ask to delete something? runs fm
```

- `plugin/test.py` uses `plugin/fake-fm`, which gives fixed answers, so no model runs. It also tests zsh-autosuggestions and zsh-syntax-highlighting if Homebrew has installed them.
- `plugin/sips.jsonl`: 60 `sips` commands, half of which overwrite an image. They were written without sight of the code, and each label was confirmed by running the command.
- `plugin/lines.jsonl`, `plugin/quoted.jsonl`, `plugin/commands.jsonl` and `plugin/intent.jsonl` were written without sight of the code. The rules have been changed since, so write new ones before you report a score.

## Project facts

```sh
python3 tests/context/test.py
```

This creates sample projects in a temporary folder and checks which facts `lib/context.pl` finds. No model runs. `context/requests.tsv` has 110 requests with the project each belongs to and a reference command. They were written without sight of the code, and were graded by hand.

## Commands

- `commands/requests-3.tsv`: 100 more requests with a reference command each, used to test smarter matching, which was dropped.
- `commands/requests-2.tsv`: 100 requests with a reference command each, used to compare the two sizes of cookbook.
- `commands/requests.tsv`: 60 requests with a reference command each. Many have several correct answers, so judge what a command does, not whether it matches.
- `commands/requests-seen.txt`: 90 earlier requests used during development, without references.

There is no automatic scoring for commands. The [results for `fm`](../docs/TRD.md#how-accurate-it-is) were graded by hand.

## Word list

`lib/vocab.txt` is a list of technical words taken from the [tldr-pages](https://github.com/tldr-pages/tldr) project, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
