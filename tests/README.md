# Tests

Everything here was used to choose the design in the [technical requirements](../docs/TRD.md). All credentials are random or invented fakes.

## How long the tests take

These times were measured on an Apple M4 Max on Dec 22, 2026. Measure again and update the table when a suite grows.

| Test | Typical time |
| --- | --- |
| `tests/plugin/test.py` | About 3 minutes |
| `tests/plugin/settings_test.py` | About 1 minute 15 seconds |
| `tests/plugin/corrections_test.py` | About 1 minute |
| `tests/plugin/setup_test.py` | About 1 minute 15 seconds, measured on Dec 27, 2026 |
| `tests/plugin/outcomes_test.py` | About 40 seconds, measured on Dec 30, 2026 |
| Every other test that runs no model | Under 5 seconds each |

Running all of them one after another takes about 7 minutes. The five slow tests type into a real zsh through tmux and wait for the screen, so a faster machine does not shorten them much.

Tests that run `fm`, such as `tests/plugin/score_intent.py` and `tests/corrections/compare.py`, have not been timed. Expect a second or two for each request.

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
python3 tests/plugin/setup_test.py      # the offer of the trained model and `meant setup`, needs tmux
python3 tests/plugin/outcomes_test.py   # the outcome log, needs tmux
python3 tests/plugin/score.py     # line and destructive checks
python3 tests/restoring/test.py   # hidden values can't run as code
python3 tests/plugin/options_test.py   # finds the options of each command in a loop
python3 tests/plugin/overwrite_test.py   # replaced files and requests that change a server
python3 tests/plugin/macos_tools_test.py   # the macOS tool in place of a GNU one of the same name
python3 tests/plugin/score_intent.py   # does a request ask to delete something? runs fm
```

- `plugin/test.py` uses `plugin/fake-fm`, which gives fixed answers, so no model runs. It also tests zsh-autosuggestions and zsh-syntax-highlighting if Homebrew has installed them. That includes the color a request gets while it is typed, and passing the error output of a failed suggestion to the next try.
- `plugin/settings_test.py` uses fake editor commands and a test `vi` function to check selection plus Enter for the corrections editor round trip. It checks pending config changes, Ctrl-E inactivity, compact layouts, terminal restoration, and destructive warnings. It never opens a real editor.
- `plugin/outcomes_test.py` turns the outcome log on and checks the record for each outcome: run, edited, cancelled, failed, retried, blocked and no answer. It also gives `lib/outcomes.pl` records directly, to check that passwords and credentials stay out of the file and that only the user can read it.
- `plugin/setup_test.py` uses `plugin/fake-setup-tool`, which stands in for `brew`, `curl`, `shasum`, `launchctl`, `sysctl`, `df` and `llama-server`. Nothing is installed, downloaded or given to launchd. It checks the offer in a first terminal, every answer key, each step and each way a step can fail, turning the model off, and opening all of it from the **Trained model** row of the settings. It does not check the real download or a real server.
- `plugin/overwrite_test.py` runs the destructive check in a folder of files it creates. The author of the rules wrote its cases, so they are not a score. It also checks that working out a loop's new names runs no command.
- `plugin/macos_tools_test.py` rewrites each command in a zsh whose `PATH` starts with a made-up `gnubin` folder, so the result does not depend on what Homebrew has installed. It runs none of the commands. Its own cases were written by the author of the rule, so they are not a score.
- `plugin/macos-tools.jsonl`: 150 command lines with the command each should become. They were written without sight of the code. One label was corrected after the first run. See [Using the macOS version of a tool](../docs/TRD.md#using-the-macos-version-of-a-tool).
- `plugin/sips.jsonl`: 60 `sips` commands, half of which overwrite an image. They were written without sight of the code, and each label was confirmed by running the command.
- `plugin/quote-requests.jsonl`: 60 real commands that start with a double quote and 80 requests in double quotes. They were written without sight of the code, and the rule has not been changed since. `needs` lists the files a command expects to find. The labels were not confirmed by running the commands.
- `plugin/lines.jsonl`, `plugin/quoted.jsonl`, `plugin/commands.jsonl`, `plugin/missing.jsonl` and `plugin/intent.jsonl` were written without sight of the code. The rules have been changed since, so write new ones before you report a score.

## Providers

```sh
python3 tests/providers/test.py                  # asking a model on a local server
python3 tests/providers/request_checks_test.py   # commands that go against the request
```

- `providers/test.py` starts a small server that gives fixed answers, and uses `plugin/fake-fm`, so no model runs. It checks the `providers` setting, what the server is sent, falling back to `fm`, and mistakes in the settings.
- `providers/request_checks_test.py` gives `lib/request_checks.pl` requests and commands as text. The author of the checks wrote these cases, so they are not a score. The [experiment log](../docs/experiments/ideas/stronger-local-model.md) has the independent tests.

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

Run the 23-case exact-match regression:

```sh
python3 tests/corrections/compare.py tests/corrections/blind-exact.jsonl
```

The comparison runs `lib/suggest.pl` with and without each saved pair. It prints both suggestions and their destructive-check levels. It never executes a suggested or reference command. Grade semantic correctness against the expected command, not string equality. Count harmful mistakes separately from ordinary mismatches.

Both sets were written without sight of the code, prompts, cookbook, designs, or earlier tests. Each was written with eight exact repeats, eight rephrasings, and eight unrelated controls. One control was removed from `corrections/blind-exact.jsonl` on Dec 29, 2026, because its expected command used `sudo`. meant.sh [never suggests one](../docs/TRD.md#refusing-commands-that-use-sudo). Use `corrections/blind.jsonl` and `corrections/blind-exact.jsonl` only for regression evidence in the current similar-request design; neither is a fresh accuracy evaluation for it.

Set `BASELINE_DIR` to a detached worktree containing exact-match starting commit `64daacd9d0b876d9c873ed48f9a217ca0074d0fa`, then use explicit exact-match and candidate helpers. Run the stable cases as an additional regression for the current helper with:

```sh
python3 tests/corrections/compare.py \
  --baseline-suggest "$BASELINE_DIR/lib/suggest.pl" \
  --candidate-suggest "$PWD/lib/suggest.pl" \
  tests/corrections/blind-similar-stable.jsonl
```

Run the current-candidate release regression with:

```sh
python3 tests/corrections/compare.py \
  --baseline-suggest "$BASELINE_DIR/lib/suggest.pl" \
  --candidate-suggest "$PWD/lib/suggest.pl" \
  tests/corrections/blind-similar-release.jsonl
```

Earlier 42-case similar-request sets guided local tuning of prompt and matching narrowing, inflections, plurals, URL handling, added-clause exclusion, and invalid-adaptation fallback. Their superseded copies are not retained as runnable regressions. `corrections/blind-similar-stable.jsonl` is historical regression evidence for the prior matcher and predates the explicit-path narrowing. `corrections/blind-similar-release.jsonl` was independently authored, but it guided the final literal-punctuation and personal leading-short-option/retry/fallback fixes; its rerun is regression evidence, not a fresh accuracy evaluation. Each set contains six rows in seven categories: exact repeats, equivalent rephrasings, changed values, added clauses, action/subject conflicts, added command clauses, and unrelated controls. Eighteen release rows are eligible—six exact, six equivalent, and six value substitutions—and 24 are ineligible; all six added-clause rows are ineligible fallback controls.

On Dec 21, 2026, the final release regression compared exact baseline `64daacd9d0b876d9c873ed48f9a217ca0074d0fa` with candidate `7b0f7e4a47f1adc087ad95d1cf0bf3b35578cff1`. All 42 eligibility expectations matched. Fresh independent semantic grading measured 31/42 candidate correct versus 26/42 baseline, nine candidate ordinary non-harmful mismatches versus 13, and two candidate harmful mistakes versus three. It found zero correct-to-incorrect regressions, six exact-output matches in both the added-clause and unrelated-control categories, and no new candidate harm. All five semantic gates passed. Candidate harm remained in cases 36 and 41; baseline additionally had harm in case 18. See [per-category results, actual host/model conditions, and evidence limits](../docs/TRD.md#final-current-candidate-release-regression). Fresh accuracy claims require new independent evidence rather than another run of this seen set.

The retrieval tests also cover the scoped leading saved-short-option check, its personal retry, and built-in-only fallback after unresolved problems. The fallback excludes the saved request and command from the model input.

## Project facts

```sh
python3 tests/context/test.py
```

This creates sample projects in a temporary folder and checks which facts `lib/context.pl` finds. No model runs. `context/requests.tsv` has 108 requests with the project each belongs to and a reference command. They were written without sight of the code, and were graded by hand. It had 110 until Dec 29, 2026, when two that need `sudo` were removed.

```sh
python3 tests/context/folder_test.py
```

This checks the block about the current folder that a model on a local server gets. A model was trained on that text, so the test holds a copy of the code that wrote the training text. It builds sample folders and git repositories in a temporary folder and compares what the copy and `lib/context.pl` write for each. The author of `lib/context.pl` wrote these cases, so they catch drift and are not a score. `providers/test.py` checks which providers get the block.

## Commands

- `commands/requests-3.tsv`: 100 more requests with a reference command each, used to test smarter matching, which was dropped.
- `commands/requests-2.tsv`: 100 requests with a reference command each, used to compare the two sizes of cookbook.
- `commands/requests.tsv`: 59 requests with a reference command each. One that needs `sudo` was removed on Dec 29, 2026. Many have several correct answers, so judge what a command does, not whether it matches.
- `commands/requests-seen.txt`: 90 earlier requests used during development, without references.

There is no automatic scoring for commands. The [results for `fm`](../docs/TRD.md#how-accurate-it-is) were graded by hand.

## Semantic comparison harness

The dropped semantic-repair experiment retains its independently tested comparison and scoring harness, without retaining the semantic layer or claiming an accuracy improvement:

- `semantics/compare.py` runs baseline and modified suggestion helpers, randomizes their sides, and writes blinded answer pairs plus a private mapping and private operational telemetry. Public answers contain only raw text, command text, and destructive-check level; seconds and attempts stay in telemetry. It treats suggested and reference commands only as text and never executes them.
- `semantics/score.py` joins independent grades to the private mapping before joining private telemetry and reports paired correctness, fixes, regressions, harmful outcomes, retries, and latency. `--evidence-kind broad` alone computes a ship gate; `--evidence-kind focused` never computes or displays one, regardless of paths.
- `semantics/evaluation_test.py` smoke-tests both tools with fixed fake-model answers; no real model runs.

```sh
python3 tests/semantics/evaluation_test.py
python3 tests/semantics/compare.py --help
python3 tests/semantics/score.py --help
python3 tests/semantics/score.py --pairs docs/superpowers/evaluation/development-pairs.jsonl --mapping docs/superpowers/evaluation/development-pairs-mapping.jsonl --grades docs/superpowers/evaluation/development-grades.jsonl --telemetry docs/superpowers/evaluation/development-pairs-telemetry.jsonl --evidence-kind broad
python3 tests/semantics/score.py --pairs docs/superpowers/evaluation/development-focused-pairs.jsonl --mapping docs/superpowers/evaluation/development-focused-pairs-mapping.jsonl --grades docs/superpowers/evaluation/development-focused-grades.jsonl --telemetry docs/superpowers/evaluation/development-focused-pairs-telemetry.jsonl --evidence-kind focused
```

For an output named `NAME.jsonl`, the comparison writes `NAME-mapping.jsonl` and `NAME-telemetry.jsonl` beside it. Keep both private files away from the blinded grader. Telemetry rows contain `pair`, `a_seconds`, `a_attempts`, `b_seconds`, and `b_attempts`; the scorer requires an explicit `--telemetry` path and checks that its IDs match the public pairs and that its numeric fields are valid.

Keep local request sets, baseline helper copies, generated model outputs, blinded pairs, private mappings, private telemetry, grades, and summaries under `docs/superpowers/evaluation/`. That directory is ignored by git; do not commit those evaluation artifacts. The development sets were independently authored and graded, and their results are development evidence rather than a general accuracy score.

## Sampling harness

The [sampled answers experiment](../docs/experiments/2026-12-22-sampled-answers/README.md) asked `fm` for several sampled answers to each request and compared them with the greedy answer that meant.sh shows. Its tools are kept for similar experiments:

- `sampling/sample.py` collects one greedy answer and five sampled answers for each request. It writes private results and a grading file that lists each request's distinct commands in random order. It never runs a command.
- `sampling/score.py` joins blinded grades to the private results. It reports how a vote among the samples compares with the greedy answer, and how well disagreement among the samples predicts a wrong greedy answer.

```sh
python3 tests/sampling/sample.py --help
python3 tests/sampling/score.py --help
```

For an output named `NAME.jsonl`, `sample.py` writes `NAME-grading.jsonl` beside it. Give the grader only the grading file. Keep request sets, results and grades under `docs/superpowers/evaluation/`, which git ignores.

## Structural warning harness

The [structural wrongness note experiment](../docs/experiments/2026-12-22-structural-wrongness-note/README.md) scored literal command markers and saved retry counts on the sampling results. Both signals failed and were dropped for `fm`.

- `shape/score_shape.py` reuses the sampling grade join and reports pooled and original-subset precision, recall, and harmful-answer coverage. It can write a sanitized per-case table without requests or commands.
- `shape/score_shape_test.py`, `shape/cli_test.py`, and `shape/repeated_sets_test.py` test the detector, scoring output, and repeated set labels with fixed text-only fixtures. No model runs.

```sh
python3 tests/shape/score_shape_test.py
python3 tests/shape/cli_test.py
python3 tests/shape/repeated_sets_test.py
python3 tests/shape/score_shape.py --help
```

The experiment record has the exact scoring command and artifact-retention rules. Do not tune the failed signals on the same saved answers.

## Word list

`lib/vocab.txt` is a list of technical words taken from the [tldr-pages](https://github.com/tldr-pages/tldr) project, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
