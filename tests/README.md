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
python3 tests/plugin/settings_test.py   # settings, saving, and fake-editor round trips, needs tmux
python3 tests/plugin/score.py     # line and destructive checks
python3 tests/restoring/test.py   # hidden values can't run as code
python3 tests/plugin/options_test.py   # finds the options of each command in a loop
python3 tests/plugin/score_intent.py   # does a request ask to delete something? runs fm
```

- `plugin/test.py` uses `plugin/fake-fm`, which gives fixed answers, so no model runs. It also tests zsh-autosuggestions and zsh-syntax-highlighting if Homebrew has installed them.
- `plugin/settings_test.py` uses fake editor commands and a test `vi` function to check selection plus Enter for the corrections editor round trip. It checks pending config changes, Ctrl-E inactivity, compact layouts, terminal restoration, and destructive warnings. It never opens a real editor.
- `plugin/sips.jsonl`: 60 `sips` commands, half of which overwrite an image. They were written without sight of the code, and each label was confirmed by running the command.
- `plugin/lines.jsonl`, `plugin/quoted.jsonl`, `plugin/commands.jsonl` and `plugin/intent.jsonl` were written without sight of the code. The rules have been changed since, so write new ones before you report a score.

## Personal cookbook corrections

```sh
python3 tests/corrections/test.py
python3 tests/corrections/matching_test.py
python3 tests/corrections/retrieval_test.py
python3 tests/corrections/compare_test.py
python3 tests/plugin/corrections_test.py   # correction capture and consent, needs tmux
```

The storage and retrieval tests use no model. The real-zsh tests use `plugin/fake-fm`, which gives fixed answers.

Run the original 24-case regression with the real local `fm` model:

```sh
python3 tests/corrections/compare.py
```

Run the 24-case exact-match regression:

```sh
python3 tests/corrections/compare.py tests/corrections/blind-exact.jsonl
```

The comparison runs `lib/suggest.pl` with and without each saved pair. It prints both suggestions and their destructive-check levels. It never executes a suggested or reference command. Grade semantic correctness against the expected command, not string equality. Count harmful mistakes separately from ordinary mismatches.

Both sets were written without sight of the code, prompts, cookbook, designs, or earlier tests. Each has eight exact repeats, eight rephrasings, and eight unrelated controls. Use `corrections/blind.jsonl` and `corrections/blind-exact.jsonl` only for regression evidence in the current similar-request design; neither is a fresh accuracy evaluation for it.

Set `BASELINE_DIR` to a detached worktree containing the exact-match starting commit, then run the fresh 42-case similar-request evaluation with explicit exact-match and candidate helpers:

```sh
python3 tests/corrections/compare.py \
  --baseline-suggest "$BASELINE_DIR/lib/suggest.pl" \
  --candidate-suggest "$PWD/lib/suggest.pl" \
  tests/corrections/blind-similar-stable.jsonl
```

`corrections/blind-similar.jsonl` guided prompt and matching narrowing, and its case 22 expectation was updated for exclusion fallback. It is regression and tuning evidence only. `corrections/blind-similar-fresh.jsonl` exposed the inflection issue and is regression and tuning evidence for the inflection fix only. `corrections/blind-similar-final.jsonl` exposed plural and URL-matching issues and is regression and tuning evidence for those deterministic fixes only. `corrections/blind-similar-verified.jsonl` exposed the semantic problem with newly added `whose` constraints and is regression and tuning evidence for that narrowing only. `corrections/blind-similar-supported.jsonl` guided the six-form allowlist and is regression and tuning evidence for that narrowing only. `corrections/blind-similar-core.jsonl` guided removal of all extended matching and is regression and tuning evidence only. `corrections/blind-similar-equivalent.jsonl` guided invalid-adaptation fallback and is regression and tuning evidence only. `corrections/blind-similar-stable.jsonl` is the new independently authored and statically approved set for the final independent stable evaluation. Each set contains six rows in each of seven categories: exact repeats, equivalent rephrasings, changed values, added clauses, action/subject conflicts, added command clauses, and unrelated controls. Each set's `eligible` field is checked deterministically. In `corrections/blind-similar-stable.jsonl`, 18 rows are eligible—six exact, six equivalent, and six value substitutions—and 24 are ineligible; all six added-clause rows are ineligible fallback controls, so zero added clauses are eligible. Once the stable set guides a revision, later runs are regression evidence only; use another independent set for a fresh accuracy claim.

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
