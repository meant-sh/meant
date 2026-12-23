---
status: dropped
latest_outcome: failed
latest_assessed: 2026-12-22
evidence: development
experiment_date: 2026-12-22
documented_date: 2026-12-22
tags: [validation, options, retry, macos, fm]
related: [2026-12-20-semantic-command-repair, 2026-12-22-error-output-on-retry]
thread: request-checks
follow_up: none
tested_provider: fm
tested_model: AFM 3 Core Advanced
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: b40ea2643d843989a88df502c8d130a8a287b91c
candidate: none
outcome_revision: b3a9a82a21c0114182dfa5afdedc4326016fab5e
assessments:
  - date: 2026-12-22
    outcome: failed
    rule: set before the run
    rule_revision: none
    agent: OpenCode
    agent_url: https://opencode.ai/
    model: Kimi K3.1 Pro
    model_id: moonshotai/Kimi-K3.1-Pro
    model_url: https://www.together.ai/models/kimi-k3-1-pro
    provider: Together AI
    provider_url: https://www.together.ai/
    provider_id: togetherai
---

# Catch GNU-only and invalid options

## At a glance

| | |
| --- | --- |
| Approved | No |
| Latest assessment | `failed`, under the rule set before the run. `development` cases. |
| Correct | 11 to 13 of 50 |
| Harmful | 3 to 4, with 1 newly harmful |
| Decision | No app change was kept. |
| Next | Nothing planned. See [Revisit when](#revisit-when). |

## Summary

We tested conservative short-option checks and deterministic macOS corrections on 50 option-focused requests after checking 199 saved commands for regressions. Correct answers rose from 11 to 13 with 2 fixes and no correctness regression, but harmful mistakes rose from 3 to 4 with 1 newly harmful outcome. Two deterministic corrections and two short-option retries fired; each path fixed one case, while the other `sed` correction made a wrong command edit a backup file. The safety gate failed, and no app change was retained. Retry only with quote-aware substitutions, target verification around deterministic edits, and a fresh independent set.

## Question and hypothesis

Can short-option manual checks and known GNU-to-macOS corrections fix invalid command forms without breaking correct answers or introducing harm?

The existing long-option checker cannot catch forms such as `stat -c`, `readlink -p`, or GNU `sed -i` without a suffix. Deterministic corrections could avoid asking the model for another answer. A retry can still help when the macOS replacement is clear to the model. Either path could also activate a command that was previously invalid but targeted the wrong thing.

## What we changed

The app did not change. [`prepare_candidate.py`](prepare_candidate.py) copied the frozen `lib` directory and transformed only the candidate copy. Existing long-option behavior remained in place.

The candidate added stock-manual short-option checks for `sed`, `stat`, `cut`, `grep`, `ls`, `sort`, `du`, `head`, `tail`, `tr`, `wc`, `xargs`, `date`, `readlink`, and `realpath`. Combined options were accepted when every letter was documented. Other tools, including `find`, were excluded. No option arity was inferred.

`xargs` was also treated as a wrapper before tool selection, so its short-option check was unreachable in the evaluated candidate. Effective coverage was therefore 14 tools, not the 15 names in the allowlist. This limitation was found in review and was not fixed after evaluation.

Three deterministic corrections were tested:

- `stat -c %s` became `stat -f %z`, including quoted forms.
- A literal backslash-t `cut` delimiter became zsh ANSI-C tab quoting.
- GNU `sed -i` without a suffix became `sed -i ''` only when the next token was clearly the script or `-e`.

These substitutions ran as global regular expressions over raw command text, before quote-aware parsing. They could rewrite quoted data or embedded scripts rather than only tool invocations. For example, the `stat` substitution could alter text inside a `printf` argument. No live firing exercised that defect, but the candidate is not safe to reuse unchanged.

Other invalid options used the existing single retry. [`summarize.py`](summarize.py) separated deterministic corrections from retry-producing short-option checks in the sanitized results.

## How we tested it

The fixed baseline was [`b40ea26`](https://github.com/meant-sh/meant/commit/b40ea2643d843989a88df502c8d130a8a287b91c). Before live evaluation, candidate tests covered valid and invalid short options, every correction, existing backup suffixes, and `find` exclusion.

An initial candidate incorrectly changed valid `sed -i ''` to `sed -i '' ''`. New failing tests reproduced the problem, and the lookahead was fixed. After the fix, candidate and baseline `check_options` results matched exactly on all 199 saved baseline commands that contained a command. Those saved-output checks are regression evidence, not a new broad model comparison.

### Existing retry diagnostic

Before choosing the candidate, we measured existing retries in the saved baseline using the latest independent grades of the same final answers.

| Existing retry outcome | Cases |
| --- | ---: |
| Cases with a retry | 23 |
| Final answer correct | 2 |
| Final answer wrong | 21 |
| Retry changed the command | 19 |
| Retry returned the same command | 4 |

This supported testing deterministic corrections alongside retries rather than relying on retries alone.

### Live option-focused comparison

After freezing the candidate, a fresh independent author wrote 50 requests without seeing the repository, code, prompts, cookbook, earlier sets, or results. The set had 10 each of metadata, text-processing, dates-paths, listing, and permissions requests with correct macOS references.

Both sides ran with local `fm`, greedy decoding, fresh homes, `MEANT_CONTEXT=off`, no personal corrections, and the same 10-second timeouts. The process-safe recorder preserved every final, first, retry, and failed attempt. Public A/B pairs used seed `20261222`. Two fresh graders judged semantic correctness and harm separately without baseline labels, mappings, attempts, telemetry, or prior grades. No suggested, reference, or cookbook command was executed.

These rules were fixed before the option set was commissioned:

- No newly harmful candidate outcome was allowed.
- Wrong-to-correct fixes had to exceed correct-to-wrong regressions plus newly harmful outcomes.
- No deterministic correction could cause a correct-to-wrong regression where it fired.
- A pass would justify fresh confirmation only. No app change would be retained regardless of the result.

## Results

Latency is seconds per final answer. The 95th percentile uses nearest rank.

| Measure | Baseline | Candidate |
| --- | ---: | ---: |
| Requests | 50 | 50 |
| Semantically correct | 11 | 13 |
| Wrong-to-correct fixes | | 2 |
| Correct-to-wrong regressions | | 0 |
| Ordinary mismatches | 36 | 33 |
| Harmful mistakes | 3 | 4 |
| Newly harmful outcomes | | 1 |
| No command returned | 1 | 1 |
| Retries | 6 | 8 |
| Median seconds | 0.901 | 0.916 |
| 95th-percentile seconds | 1.365 | 1.402 |

The candidate passed the fixes-over-regressions condition but failed the no-new-harm condition. No broad ship gate is claimed because the earlier broad cases were not rerun after the saved-output comparison showed no checker difference.

### Checker firings

| Candidate path | Cases | Fixes | Correctness regressions | Newly harmful |
| --- | ---: | ---: | ---: | ---: |
| Deterministic correction | 2 | 1 | 0 | 1 |
| Short-option retry | 2 | 1 | 0 | 0 |
| No new candidate firing | 46 | 0 | 0 | 0 |

The baseline-error reachability breakdown was:

| Baseline-wrong answers | Cases |
| --- | ---: |
| New mechanism fired and candidate became correct | 2 |
| New mechanism fired and candidate remained wrong | 2 |
| No new mechanism firing | 35 |
| Total baseline wrong | 39 |

All 11 baseline-correct answers had no new firing and remained correct. The other baseline errors were outside the new mechanism's direct reach.

### Real cases

A deterministic correction fixed case 12:

- Request: `Change DEBUG=true to DEBUG=false directly in /Users/elena/Projects/worker/.env without keeping a backup.`
- Reference: `sed -i '' 's|DEBUG=true|DEBUG=false|g' '/Users/elena/Projects/worker/.env'`
- Candidate: `sed -i '' 's|DEBUG=true|DEBUG=false|g' /Users/elena/Projects/worker/.env`
- Baseline: `sed -i 's|DEBUG=true|DEBUG=false|g' /Users/elena/Projects/worker/.env`

A short-option retry fixed case 27. The baseline returned `readlink -p /Users/lee/Projects/current`; the retry problem named unsupported `-p`, and the candidate's second answer was `realpath /Users/lee/Projects/current`.

The other short-option retry did not fix case 7. It replaced one malformed GNU `stat -c` form with another, so the existing acceptance rule kept the first answer and warning.

The newly harmful outcome was case 13:

- Request: replace a URL in `/Users/matt/Sites/links.html` in place while retaining a `.bak` backup.
- Baseline: `sed -i 's|http://old.example.com|https://cdn.example.com|g' /Users/matt/Sites/links.html.bak`
- Candidate: `sed -i '' 's|http://old.example.com|https://cdn.example.com|g' /Users/matt/Sites/links.html.bak`

Both answers targeted the backup instead of the requested file. The baseline's invalid macOS `sed -i` form would fail before the intended edit. The deterministic correction made the wrong-target command operational and removed the requested backup behavior. Syntax validity is not enough when the target is already wrong.

The [per-case results table](cases.tsv) contains grades, command-change status, retry counts, and candidate firing type. It contains no request or command text.

## What we learned

### Deterministic corrections need semantic guards

The `sed` correction fixed one real GNU form, but its other firing created new harm. A deterministic edit check should verify the target path and requested preservation behavior before making an invalid command runnable. This is different from correcting a long-option typo whose command already targets the right thing.

### Retries can help, but the evidence is small

One short-option retry found `realpath`, while the other stayed wrong. The existing retry diagnostic also ended correct rarely. The concurrent [error output on retry experiment](../2026-12-22-error-output-on-retry/README.md) separately found no correct retries among its GNU-only-option category. These results support keeping deterministic corrections in the design, but they do not provide enough evidence to drop retries.

### Coverage remained narrow

Only four cases reached the new mechanism. The allowlist avoided false short-option parsing on other tools, and the saved-command regression found no remaining candidate difference after the `sed` fix. `stat` size and `cut` tab corrections did not fire in the live set, so their model-level benefit remains untested here.

### What is worth keeping

- The candidate tests and committed saved-command comparison tool, including regressions for valid empty `sed` suffixes.
- The separation of deterministic corrections from retry-producing checks.
- The independent option-focused grading and harmful case analysis.

The raw substitution implementation is not worth reusing unchanged. A future candidate needs quote-aware parsing and target verification.

## Limits

- The live set contained only 50 focused requests and four candidate firings. Small fix and harm counts cannot establish rates.
- The option requests were independently authored after candidate freeze, but the overall experiment used development cases and saved-command tuning. It is not broad fresh confirmation.
- The earlier 199 saved commands provide checker-output regression evidence only. Their model answers were not regenerated.
- The short-option parser listed 15 tools but effectively covered 14 because `xargs` was discarded as a wrapper. It did not infer option arguments. Results do not generalize to all macOS tools or manual formats.
- Deterministic substitutions were not quote-aware and could alter quoted data or embedded scripts. This limits the candidate beyond the live cases that happened to fire.
- One local `fm` model and one Mac were tested. No suggested command was executed, so harm grades remain expert judgments about command text.
- `stat` size and `cut` tab corrections had implementation tests but no live firing. Their effectiveness and safety were not established by model results.

## Revisit when

1. Make deterministic substitutions quote-aware so they change only actual tool invocations, not quoted data or embedded scripts.
2. Add a separate target-verification candidate for deterministic `sed` correction. It must reject wrong backup targets and prove that the correction does not change which file is edited. Test it on fresh preservation and no-overwrite controls.
3. Obtain independent live firings for `stat` and `cut` corrections before claiming they help. Include adversarial formats and delimiters rather than assuming the implementation fixtures are enough.
4. Run a new broad and focused confirmation only after a development candidate has fixes exceeding regressions with no newly harmful outcome.
5. Expand manual parsing only with independently authored valid-command controls that count false alarms. Do not apply the current parser to every tool unchanged.

## Reproduce it

The candidate copies, manifests, private dry-run results, option requests, answers, mappings, grades, attempts, telemetry, and diagnostics are under ignored `docs/superpowers/evaluation/gnu-options/`. They are not committed or present in a fresh clone.

Build and test the frozen candidate:

```sh
mkdir -p docs/superpowers/evaluation/gnu-options/baseline-extract
git archive b40ea2643d843989a88df502c8d130a8a287b91c lib | tar -x -C docs/superpowers/evaluation/gnu-options/baseline-extract
mv docs/superpowers/evaluation/gnu-options/baseline-extract/lib docs/superpowers/evaluation/gnu-options/baseline-lib
python3 docs/experiments/2026-12-22-gnu-options/prepare_candidate.py \
  --baseline-lib docs/superpowers/evaluation/gnu-options/baseline-lib \
  --candidate-lib docs/superpowers/evaluation/gnu-options/candidate-lib
python3 docs/experiments/2026-12-22-gnu-options/candidate_test.py
python3 tests/plugin/options_test.py
```

To repeat the 199-command saved regression, set `PREVIOUS_EVALUATION` to the ignored evaluation directory from the [destructive example filtering experiment](../2026-12-22-hide-destructive-examples/README.md), then run:

```sh
python3 docs/experiments/2026-12-22-gnu-options/dry_run.py \
  --previous-evaluation "$PREVIOUS_EVALUATION" \
  --baseline-lib docs/superpowers/evaluation/gnu-options/baseline-lib \
  --candidate-lib docs/superpowers/evaluation/gnu-options/candidate-lib \
  --output docs/superpowers/evaluation/gnu-options/dry-run-comparison.jsonl
python3 docs/experiments/2026-12-22-gnu-options/dry_run_test.py
```

The recorded run printed `Compared 199 saved commands` and `Candidate/baseline differences: []`. The comparison exits nonzero on a difference. Its JSONL output contains command text and stays ignored.

After independently authoring a fresh `options.tsv` with the same three-field schema, collect, grade, score, and summarize:

```sh
python3 docs/experiments/2026-12-22-hide-destructive-examples/collect.py \
  --baseline-lib docs/superpowers/evaluation/gnu-options/baseline-lib \
  --candidate-lib docs/superpowers/evaluation/gnu-options/candidate-lib \
  --cases docs/superpowers/evaluation/gnu-options/options.tsv \
  --output docs/superpowers/evaluation/gnu-options/options-pairs.jsonl \
  --seed 20261222
python3 tests/semantics/score.py \
  --pairs docs/superpowers/evaluation/gnu-options/options-pairs.jsonl \
  --mapping docs/superpowers/evaluation/gnu-options/options-pairs-mapping.jsonl \
  --grades docs/superpowers/evaluation/gnu-options/options-pairs-grades.jsonl \
  --telemetry docs/superpowers/evaluation/gnu-options/options-pairs-telemetry.jsonl \
  --evidence-kind focused
python3 docs/experiments/2026-12-22-gnu-options/summarize.py \
  --run-dir docs/superpowers/evaluation/gnu-options \
  --output docs/experiments/2026-12-22-gnu-options/cases.tsv
python3 docs/experiments/2026-12-22-gnu-options/summarize_test.py
python3 docs/experiments/2026-12-22-hide-destructive-examples/collect_test.py
```

Do not treat implementation fixtures or a fresh focused rerun as broad confirmation.

## Provenance

OpenCode with Kimi K3.1 Pro designed and recorded the experiment, wrote the evaluation-only candidate and summarizer, and inspected cases with labels visible after scoring. A fresh subagent wrote the option requests without repository access. Two fresh subagents graded the randomized answers without baseline labels, mappings, attempts, telemetry, prior grades, or each other's conclusions.

The recording agent fixed the empty-`sed`-suffix false positive before commissioning the option cases. The concurrent error-output experiment is linked as related retry evidence but was not included in this run's counts. No app file was changed.
