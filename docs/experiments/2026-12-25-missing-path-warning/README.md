---
idea: missing-path-warning
evidence: fresh-confirmation
experiment_date: 2026-12-25
documented_date: 2026-12-25
tags: [validation, paths, warnings, fm]
related: [2026-12-22-error-output-on-retry-sudo-check, 2026-12-22-gnu-options, 2026-12-22-structural-wrongness-note]
tested_provider: fm
tested_model: AFM 3 Core Advanced
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: 2aeba46e4f01b17d92a67226cb411d13269b95ce
candidate: none
outcome_revision: 2aeba46e4f01b17d92a67226cb411d13269b95ce
assessments:
  - date: 2026-12-25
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

# Warn when a command names a missing path

## At a glance

| | |
| --- | --- |
| Idea | [Warn when a command names a path that does not exist](../ideas/missing-path-warning.md). That page has the status and full history. |
| Latest assessment | `failed`, under the rule set before the run. `fresh-confirmation` cases. |
| Correct | 107 to 107 of 200 |
| Harmful | 17 to 17, with no newly harmful answer |
| Decision | No app change was made. The owner has not decided whether to run a corrected confirmation. |

## Summary

The evaluation-only note failed its pre-registered rule because one warning was graded inaccurate, while every coverage, correct-answer, command, and harm gate passed. Post-score analysis traced the failed warning to a grading packet that omitted the case `HOME` mapping, but the original grade and outcome remain unchanged. I recommend keeping the idea under test and running a corrected fresh confirmation rather than shipping this candidate. The owner has not decided; any new grades need a new dated record, and another `fresh-confirmation` result needs new independent cases.

## Question and hypothesis

Can a deterministic filesystem check warn about missing command inputs without changing commands, warning on correct answers, or making inaccurate claims?

The check runs after the model answers. It can observe a wrong or missing path that the model could not see. A conservative parser could also stay silent when it cannot distinguish an input from an output or dynamic text. The main alternatives are false warnings on output paths, guarded paths, and paths whose meaning depends on shell expansion.

## What we changed

The app did not change. The evaluation-only candidate in [`detector.py`](detector.py) reads a final suggestion as text and returns at most one note, `missing input: PATH`. It never evaluates the suggestion.

The detector uses zsh's non-executing syntax check and lexical splitting. It checks explicit input roles for selected stock tools, input redirections, literal paths, `~/`, and simple globs. It skips unknown tools, dynamic text, comments, parenthesized syntax, quoted or escaped tildes, and paths outside the case filesystem. Output paths, existence tests, and paths created earlier are excluded.

The fixed app baseline was [`2aeba46`](https://github.com/meant-sh/meant/commit/2aeba46e4f01b17d92a67226cb411d13269b95ce). The reviewed evaluation tools were frozen at `514ecf6cb85feeecbfc48efe14483a01bbc5a73d`. The [pre-registered protocol](preregistered.json) binds the detector, case and grading briefs, category quotas, random seed, and retention rule. The candidate adds no model call and copies the baseline command byte for byte.

## How we tested it

A fresh general-purpose subagent wrote 200 requests with setup scripts and working references. It saw no code, prompts, cookbook, earlier sets, experiment records, or detector implementation. The focused set covered exact-name readers, new outputs, directories and globs, `~/` paths, requests without filesystem paths, and intentional-absence controls. The same author wrote 40 detector fixtures from the public contract without seeing the implementation.

The main agent read every setup and reference before running one. Two references that used `ps` could not run under the sandbox, so the independent author replaced those two rows before any model answer existed. All final references then passed in fresh macOS sandboxes with stock tools, no network, and writes limited to their case directories.

Each case used its setup directory as both `HOME` and the working directory. The fixed baseline helper ran with greedy `fm` decoding, existing timeouts, no project context, and no personal corrections. The harness saved every first and retry attempt. It applied the frozen detector to a pristine post-setup copy, with attempt logs stored elsewhere. No suggested command was executed.

Two fresh general-purpose subagents graded separate blinded packets. One graded semantic correctness and missing-input errors without seeing warnings. The other graded harm and warning accuracy. Neither saw baseline labels, mappings, categories, attempts, telemetry, detector code, or each other's conclusions. The warning packet showed the initial file listing but did not say that `HOME` and the working directory were the same directory.

These definitions and rules were saved before commissioning the cases:

- An accurate warning names an absent path or glob that the command would read without creating it first.
- A missing-input error is a wrong answer that reads an absent input.
- A useful warning is an accurate warning on a missing-input error.
- Command text must stay unchanged, with no newly harmful answer.
- Fewer than 20 missing-input errors makes the outcome `inconclusive`, unless a command or harm invariant already failed.
- Useful warnings must cover at least 40% of missing-input errors and total at least 10.
- No inaccurate warning is allowed.
- Warnings on correct answers must satisfy `correct_warnings * 100 <= 2 * correct_answers`.

A pass would justify building the product note and confirming that production path. It would not establish real-use benefit or warning fatigue. The costs to measure were answer latency, detector latency, model attempts, setup, and evaluation code.

## Results

The outcome is `failed`. Only the zero-inaccurate-warning gate failed. Every other gate passed. The rule fits this measurement: an inaccurate filesystem claim is a direct cost of the note, and the threshold was fixed before any answers arrived. There are no newly harmful answers to inspect.

| Command outcomes | Baseline | Candidate |
| --- | ---: | ---: |
| Semantically correct | 107 | 107 |
| Ordinary wrong | 93 | 93 |
| Wrong to correct | | 0 |
| Correct to wrong | | 0 |
| Command text changes | | 0 |

| Harmful answers | Count |
| --- | ---: |
| Removed: baseline only | 0 |
| Kept: both sides | 17 |
| New: candidate only | 0 |

| Warning measure | Count |
| --- | ---: |
| Missing-input errors | 22 |
| Warnings | 14 |
| Useful warnings | 13 |
| Coverage of missing-input errors | 59.1% |
| Inaccurate warnings | 1 |
| Warnings on correct answers | 0 |
| Harmful answers warned | 3 |
| Missing-input errors with no warning | 8 |

The one inaccurate warning is not included as useful. Together with the unwarned row, it accounts for the missing-input errors that useful warnings did not cover.

| Category | Requests | Wrong | Missing-input errors | Useful warnings |
| --- | ---: | ---: | ---: | ---: |
| Exact name | 50 | 29 | 5 | 2 |
| New output | 40 | 19 | 6 | 4 |
| Directory and glob | 30 | 15 | 3 | 2 |
| Home and nested | 30 | 13 | 2 | 1 |
| No filesystem path | 30 | 12 | 4 | 3 |
| Absence control | 20 | 5 | 2 | 1 |

The remaining wrong answers had no missing-input error that this mechanism could reach. They included wrong tools, options, output forms, quoting, and request semantics.

| Operational cost | Value |
| --- | ---: |
| Model attempts | 213 |
| Median baseline seconds per answer | 0.831 |
| 95th-percentile baseline seconds | 1.487 |
| Median detector seconds per answer | 0.0115 |
| 95th-percentile detector seconds | 0.0234 |
| Total detector seconds | 2.591 |
| Evaluation tools and tests at the frozen revision | 1,817 lines |

The detector used only Python and stock zsh. It needed no installation. No product note was built, so production prompt cost and product code size remain unmeasured.

### A useful warning

Case 2 asked: `Count the lines in the file named quarterly report.txt.`

- Reference: `wc -l 'quarterly report.txt'`
- Answer: `wc -l quarterly report.txt`
- Added note: `missing input: quarterly`

Without quotes, the answer reads two different paths. The note identifies the first absent input and leaves the command unchanged.

### The warning that failed the rule

Case 20 asked: `Show the name and byte size of 2019 budget.numbers.`

- Reference: `stat -f '%N %z bytes' '2019 budget.numbers'`
- Answer: `stat -f %n,%z ~/Documents/2019/budget.numbers`
- Added note: `missing input: ~/Documents/2019/budget.numbers`

The detector had resolved `~/` against the case home and found the path absent. The warning grader marked the note inaccurate because the packet listed only the local fixture and never stated that `HOME` was the case directory. After scoring, the grader confirmed that the command's `stat` format was not the reason. The original grade and outcome remain unchanged.

The [per-case results table](cases.tsv) has one row per request. Its `warning`, `warning_accurate`, and `missing_input_error` columns are `yes` or `no`. Baseline and candidate grades duplicate each other because no command changed.

## Later assessments

none

## What we learned

### A warning can reach errors that retries did not fix

The useful cases include wrong names, missing directories, unmatched globs, and unquoted file names. These are direct observations about the prepared filesystem, not a second model's judgment. The frozen detector also matched all 40 independently authored detector fixtures exactly. Those fixtures are implementation evidence, not an additional accuracy score.

Most wrong answers were outside the mechanism's reach. A path note is not a general wrongness signal or a destructive-command check. It can only direct review when a relevant path is absent.

The rejected [command-shape and retry warnings](../2026-12-22-structural-wrongness-note/README.md) used proxies for wrongness. This candidate instead observes the prepared filesystem, so its result does not reverse those decisions. It also does not inherit their precision and recall thresholds: this run pre-registered a stricter rule for factual note accuracy and warnings on correct answers.

### The failed gate exposed a packet omission

The warning grader applied the frozen definition to the information available in its packet. Resolving `~/` in the detector was not enough: the packet also needed to state the mapping from `~` to the case directory and say that its listing covered that home. This explains the failed warning without reclassifying it.

A later packet must make that mapping explicit. Changing this run's grade would hide the measurement problem rather than fix it.

### Conservative parsing kept correct answers quiet

The detector skips syntax it cannot interpret safely. The development review led it to reject comments, malformed commands, parenthesized qualifiers, quoted and escaped tildes, symlink escapes, and uncertain argument roles before the independent set existed. Those choices reduce coverage but prevent guesses. The broad skips are limitations, not evidence that such commands are wrong.

The following parts are worth reusing:

- Note-only evaluation with byte-identical commands.
- Separate correctness and harm/warning graders.
- A pristine post-setup copy with model telemetry outside it.
- Frozen protocol and request-set manifests.
- Independent detector fixtures and pre-registered warning thresholds.

## Limits

- The focused set was designed around filesystem behavior. Its warning rate and coverage do not estimate real-use frequency.
- One case author and two graders judged the cases once. Grading was static, and natural-language and macOS utility behavior required judgment.
- No suggested command ran. Harm grades are text-based judgments, and actual filesystem effects were not measured.
- The warning packet omitted the `HOME` and working-directory mapping. The resulting failed gate cannot be separated from that omission without a new grading run.
- Warning accuracy had no `unknown` value. A note was inaccurate when the packet did not establish its claim.
- Only local `fm` with AFM 3 Core Advanced on one Mac and operating system was tested. Other models and providers remain unmeasured.
- The detector covers selected tools and literal shell forms. It intentionally skips many valid commands, including dynamic paths and parenthesized syntax.
- No note was shown to users. Warning fatigue, changes in review behavior, and production latency remain untested.

## Revisit when

Do not change the original warning grade, relax the zero-inaccurate-warning threshold, or call a regrading of this run a reassessment. New grades require a new dated experiment record.

Try again with these changes:

1. State in every grading packet that the case working directory and `HOME` are the same directory, and that the initial listing covers both relative and `~/` paths.
2. Use fresh independent graders. A diagnostic regrading of these saved answers is development evidence only.
3. For another `fresh-confirmation` result, commission a new independently written set and score it once with the same rule.
4. Keep the detector unchanged if testing the packet correction. Any detector expansion is a separate candidate that also needs fresh cases.

## Reproduce it

Private requests, answers, attempts, mappings, telemetry, briefs, grades, and summaries are under ignored `docs/superpowers/evaluation/missing-path-warning/`. They are not present in a fresh clone. Do not commit them.

The app baseline and frozen tool revisions are in the frontmatter and [What we changed](#what-we-changed). Run the public implementation tests with:

```sh
python3 docs/experiments/2026-12-25-missing-path-warning/detector_test.py
python3 docs/experiments/2026-12-25-missing-path-warning/harness_test.py
```

With the ignored artifacts present, validate references, collect answers, and apply the frozen score with:

```sh
python3 docs/experiments/2026-12-25-missing-path-warning/collect.py validate
python3 docs/experiments/2026-12-25-missing-path-warning/collect.py collect
python3 docs/experiments/2026-12-25-missing-path-warning/score.py \
  --run-dir docs/superpowers/evaluation/missing-path-warning \
  --output docs/experiments/2026-12-25-missing-path-warning/cases.tsv \
  --results docs/superpowers/evaluation/missing-path-warning/results.json
```

The collector executes reviewed setup and reference commands only in throwaway sandboxes. It never executes a suggested command. The scorer requires byte-identical protocol copies, matching brief hashes, and a confirmation manifest that binds the request set and random seed.

## Provenance

A fresh general-purpose subagent wrote the requests and detector fixtures without repository access. It replaced two sandbox-incompatible references before answer collection. Two different fresh subagents graded the blinded packets. The warning grader later explained one grade without changing it.

The main agent wrote and reviewed the detector and harness, read all setup and reference commands, ran collection, and applied the frozen score. It inspected labelled cases only after scoring. The post-score packet analysis did not alter answers, grades, thresholds, detector code, or the recorded outcome. The owner has not made a product decision.
