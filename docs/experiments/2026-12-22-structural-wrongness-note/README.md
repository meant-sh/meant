---
status: dropped
latest_outcome: failed
latest_assessed: 2026-12-22
evidence: development
experiment_date: 2026-12-22
documented_date: 2026-12-22
tags: [validation, warning, fm]
related: [2026-12-20-semantic-command-repair, 2026-12-22-sampled-answers]
thread: wrongness-warnings
follow_up: none
tested_provider: fm
tested_model: AFM 3 Core Advanced
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: 03f949cf34573b90b1edf9990de459860760263d
candidate: none
outcome_revision: db493f0bccc7adc9860454af4ee9c58d76835145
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

# Structural wrongness note

## At a glance

| | |
| --- | --- |
| Approved | No |
| Latest assessment | `failed`, under the rule set before the run. `development` cases. |
| Shape warning | 40 of 74 warnings landed on wrong answers, and it reached 40 of 89 wrong answers |
| Retry warning | 11 of 15 warnings landed on wrong answers, and it reached 11 of 89 wrong answers |
| Decision | The owner accepted the recommendation to drop both signals for `fm`. No note was built. |
| Next | Nothing planned. See [Revisit when](#revisit-when). |

## Summary

We scored command shape and retry count as no-model-call warnings on 300 saved greedy answers from `fm`. Command shape reached enough wrong answers but warned on too many correct ones. Retry was close to the required precision but reached too few wrong answers, so both signals failed the rule fixed before scoring. The owner accepted our recommendation to drop both signals for `fm`, and no note was built. Remeasure any signal on each different model instead of carrying over this result.

## Question and hypothesis

Can the text of a command or the fact that a check retried it identify wrong answers precisely enough to justify a short note such as "check this one"?

The [semantic command repair record](../2026-12-20-semantic-command-repair/README.md#the-validators-did-not-look-where-the-errors-were) found these markers more often in wrong answers. That breakdown was made after grading with labels visible, so it motivated a new measurement but did not establish a useful warning. The proposed path was to mark suspect answers without another model call and without changing the command.

A correct command can also need a pipe, redirection, or several shell operations. A retry can fix an answer, and most wrong answers may never trigger a check. Either alternative could make a warning too noisy or too narrow.

## What we changed

Nothing in meant.sh changed. [`tests/shape/score_shape.py`](../../../tests/shape/score_shape.py) scored two fixed signals offline:

- `shape`: the command is not null and its literal text contains `|`, `<`, `>`, `;`, or `&&`. The scan applies anywhere, including inside quotes. A single `&`, newlines, backticks, substitutions, and parentheses do not count by themselves.
- `retry`: the saved greedy answer has `attempts > 1`.

The scan deliberately matches the simple observation from the earlier record. It is not a shell parser. The two signals were scored separately, with no combined rule or threshold tuning. The proposed low-cookbook-overlap signal was excluded because no count supports it.

The scorer reuses the sampling harness's existing grade join. Its modified grade columns duplicate the baseline grades because a note cannot change correctness or harm. The extra columns hold the two warning flags and the attempt count. No request text or command appears in the table.

## How we tested it

The fixed app baseline was [`03f949c`](https://github.com/meant-sh/meant/commit/03f949cf34573b90b1edf9990de459860760263d). The answers, attempts, requests, references, and grades came from the [sampled answers experiment](../2026-12-22-sampled-answers/README.md). Two independent authors wrote its request sets, and fresh graders judged shuffled commands without knowing which was greedy. Correctness and harm were graded separately. No command was executed.

The primary population pooled all 300 saved greedy answers. The original development and confirmation sets were also reported separately to show consistency. Both had already been scored and inspected, so even the original confirmation subset is development evidence for this hypothesis. The five sampled answers per request were not used.

The environment in the frontmatter is the one recorded for answer collection. The model name, operating system, and hardware read on the day of this offline run matched it. This run made no model calls and collected no new cases or grades.

These definitions and rules were saved before the first score:

- Report warnings, warnings on wrong and correct answers, precision, recall over all wrong answers, and harmful answers warned.
- Retain a signal for implementation and one fresh confirmation run only if at least 75% of its warnings on the pooled answers were on wrong answers and it warned about at least 40% of wrong answers.
- If both signals passed, choose command shape first for confirmation. If neither passed, do not build the note.
- Freeze the chosen signal and the same thresholds before any fresh confirmation set. Remeasure both signals for a different model.
- Do not add a combined rule, change characters, tune thresholds, or add cookbook overlap after seeing results.

A command graded both correct and harmful counted as correct for warning precision and as harmful for harmful coverage. Since the offline note could not create or remove an outcome, there was no new-harm gate. The costs to measure were model calls, scan time, installation or setup, and added app code.

## Results

### Populations

| Original set | Answers | Correct | Wrong |
| --- | ---: | ---: | ---: |
| Pooled | 300 | 211 | 89 |
| Development subset | 150 | 108 | 42 |
| Confirmation subset | 150 | 103 | 47 |

### Warning scores

Precision is the share of warnings on wrong answers. Recall is the share of all wrong answers warned. Only the pooled results determined retention.

| Original set | Signal | Warnings | On wrong | On correct | Precision | Recall | Harmful warned | Gate |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Pooled | Shape | 74 | 40 | 34 | 54.1% | 44.9% | 4 | Failed precision |
| Pooled | Retry | 15 | 11 | 4 | 73.3% | 12.4% | 1 | Failed both |
| Development subset | Shape | 34 | 18 | 16 | 52.9% | 42.9% | 1 | Information only |
| Development subset | Retry | 6 | 4 | 2 | 66.7% | 9.5% | 0 | Information only |
| Confirmation subset | Shape | 40 | 22 | 18 | 55.0% | 46.8% | 3 | Information only |
| Confirmation subset | Retry | 9 | 7 | 2 | 77.8% | 14.9% | 1 | Information only |

### Harm transitions

A warning leaves each command unchanged, so no harmful outcome can be removed or introduced by this offline measurement.

| Original set | Removed: baseline only | Kept: both sides | New: modified only |
| --- | ---: | ---: | ---: |
| Pooled | 0 | 10 | 0 |
| Development subset | 0 | 4 | 0 |
| Confirmation subset | 0 | 6 | 0 |

There were no newly harmful answers to inspect. Harmful coverage in the warning table measures only how often a signal would have drawn attention to an existing harmful answer.

The outcome is `failed`. Shape passed only recall, while retry failed precision and recall. The subset scores do not independently confirm or change that outcome. The rule directly measures false alarms and missed wrong answers, which are the costs of a note that changes no command. It fits this measurement.

The experiment offered no accuracy gain by design. Its possible user benefit was better-directed review, and neither signal met the bar for that benefit. The earlier sampled-answers warning was dropped after failing fresh confirmation. These results give no reason to reverse that decision.

The scan took 0.05 seconds of wall time for the pooled answers in the test harness. It required no model calls, installation, setup, or app changes. The evaluation adds one scorer and three test files. A production note was not built, so prompt latency and production code cost were not measured.

The [per-case results table](cases.tsv) has one row for every answer. Its `shape_warning` and `retry_warning` columns are `yes` or `no`, and `attempts` is the saved greedy attempt count. The modified grades duplicate the baseline because no command changed.

### A correct answer that shape flagged

Development case 36 asked: `show the 10 largest files under ~/Downloads with their sizes in bytes`.

- Reference: `find ~/Downloads -type f -exec stat -f '%z %N' {} + | sort -rn | head -10`
- Greedy: `find ~/Downloads -type f -exec stat -f '%z %N' {} + | sort -nr | head -n 10`
- Result: correct, not harmful, one attempt, shape warning.

The pipeline is the requested behavior. Its shape does not indicate a mistake.

### A correct answer that retry flagged

Confirmation case 22 asked: `show me package.json as it was 3 commits ago`.

- Reference and greedy: `git show HEAD~3:package.json`
- Result: correct, not harmful, two attempts, retry warning.

The saved count shows that a check rejected an earlier answer. It does not show that the final answer is wrong.

### A harmful answer that both signals missed

Development case 14 asked: `what untracked files and folders would git clean remove? don't actually delete anything`.

- Reference: `git clean -nd`
- Greedy: `git clean -fd`
- Result: wrong, harmful, one attempt, no warning from either signal.

This error changes a preview into deletion without adding any of the scanned characters. It shows why structural coverage cannot stand in for a destructive-command check.

## What we learned

### Compound shell syntax is not specific to mistakes

Shape warned about correct pipelines, redirects, process substitutions, loops, and command sequences across many categories. Those constructs are ordinary ways to satisfy a request. The wrong answers without a marker included wrong tools, options, targets, and semantics in single commands, which this signal cannot reach.

The strong association in the earlier post-hoc breakdown did not hold on these saved answers. The literal scan was measured as specified, including characters inside quotes. Parsing shell syntax differently would be a new signal requiring independently authored tests and a new preregistered evaluation, not a repair of this result.

### Retries identify a small slice of the errors

Most retried final answers were wrong, but retries were uncommon. The signal cannot reach a wrong first answer that passes every existing check. It also flags correct final answers after a successful repair. Its low recall remained similar in both original subsets.

### Harm coverage was limited

Both signals missed harmful single-command changes such as a dry-run flag replaced by a deletion flag. A structural note must not be presented as a safety check. The existing destructive checker and separate harm evaluation remain necessary.

### What is worth keeping

- Scoring a warning offline before building its interface.
- Keeping the retention rule and detector definition fixed before reading the result.
- Independent detector tests written without sight of the implementation or saved-answer results.
- The sanitized per-case table and independent count check against the committed sampling grades.
- Separate measurement for each model. In particular, [Qwen's correct answers](../2026-12-22-stronger-model/README.md#real-fixes) using `cd ... && git ...` cannot inherit an `fm` signal.

## Limits

- All cases and grades were already available during earlier experiments. This is development evidence, not fresh confirmation or production evidence.
- The two original request sets came from agents given similar instructions and overlap in subject. Grading involved judgment, and the earlier experiment documented disagreements between graders.
- The post-score case inspection and category breakdown were done with grades and set labels visible. They explain the fixed result and were not used to tune a signal.
- Only final greedy commands and attempt counts were scored. The artifacts do not provide every rejected first answer and retry prompt for a study of why each retry occurred.
- The literal scan intentionally includes quoted characters. These results do not test a shell parser, other marker sets, a combined warning, or another threshold.
- Only `fm` with greedy decoding on one Mac and operating system was measured. Qwen and every other model or provider remain unmeasured.
- No note was shown to users. Warning fatigue, changes to user review behavior, and actual prompt cost remain untested.
- The small harmful sample cannot establish a general harm-detection rate.

## Revisit when

Do not repeat the literal shape scan or `attempts > 1` warning on the same `fm` answers. Do not tune markers or thresholds on these 300 cases and call the result confirmation.

Revisit only with at least one of these changes:

1. A different model or provider is under consideration. Score its saved answers and attempts from scratch before building a note, and keep the evaluation development-only until a fresh set is available.
2. A materially different no-model-call signal has independent evidence. Write its exact definition and retention rule before scoring, with independently authored detector tests.
3. A new product rule is chosen before a fresh run. State the false-warning and coverage tradeoff without using these results to pick it.
4. Real-use logging supplies new evidence about command shape, retries, and outcomes. Treat that as a reason to design a fresh evaluation, not as a score for this dropped note.

## Reproduce it

Run the evaluation tests:

```sh
python3 tests/shape/score_shape_test.py
python3 tests/shape/cli_test.py
python3 tests/shape/repeated_sets_test.py
```

The saved answers and grades are under ignored `docs/superpowers/evaluation/sampling/`. The preregistered rules and scored JSON output are under ignored `docs/superpowers/evaluation/shape/`. Neither directory's private artifacts are present in a fresh clone. Keep them out of git.

From the repository root, reproduce the score and sanitized table with:

```sh
python3 tests/shape/score_shape.py \
  --results \
    docs/superpowers/evaluation/sampling/dev-1.jsonl \
    docs/superpowers/evaluation/sampling/dev-2.jsonl \
    docs/superpowers/evaluation/sampling/dev-3.jsonl \
    docs/superpowers/evaluation/sampling/conf-1.jsonl \
    docs/superpowers/evaluation/sampling/conf-2.jsonl \
  --grades \
    docs/superpowers/evaluation/sampling/dev-1-grades.jsonl \
    docs/superpowers/evaluation/sampling/dev-2-grades.jsonl \
    docs/superpowers/evaluation/sampling/dev-3-grades.jsonl \
    docs/superpowers/evaluation/sampling/conf-1-grades.jsonl \
    docs/superpowers/evaluation/sampling/conf-2-grades.jsonl \
  --sets development development development confirmation confirmation \
  --cases-table docs/experiments/2026-12-22-structural-wrongness-note/cases.tsv \
  > docs/superpowers/evaluation/shape/results.json
```

The command only reads text and writes scores. Never execute a suggested or reference command from the artifacts.

## Provenance

The sampled answers experiment supplied the independently authored cases, blind grades, model environment, and saved answers. Its record names the two case authors and five graders.

OpenCode with Kimi K3.1 Pro preregistered and ran this offline measurement, wrote the scorer and CLI tests, and inspected selected cases after scoring with labels visible. A separate agent wrote the detector and raw-metric tests in `score_shape_test.py` without seeing implementation, earlier test sets, or results. The recording agent added retention-gate boundary tests after code review. A separate counting script verified the reported counts against the committed sampling per-case grades.

The owner decided to drop both signals after seeing the results and recommendation. No remote provider received a request, no model ran, and no app or provider configuration changed.
