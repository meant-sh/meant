---
idea: missing-path-warning
evidence: fresh-confirmation
experiment_date: 2026-12-25
documented_date: 2026-12-25
tags: [validation, paths, warnings, fm]
related: [2026-12-25-missing-path-warning]
tested_provider: fm
tested_model: AFM 3 Core Advanced
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: 13d17ce50f6940822cc0e040098021563500db9f
candidate: none
outcome_revision: 13d17ce50f6940822cc0e040098021563500db9f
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

# Confirm missing-path warnings with explicit home semantics

## At a glance

| | |
| --- | --- |
| Idea | [Warn when a command names a path that does not exist](../ideas/missing-path-warning.md). That page has the status and full history. |
| Latest assessment | `failed`, under the unchanged rule set before the run. `fresh-confirmation` cases. |
| Correct | 85 to 85 of 200 |
| Harmful | 9 to 9, with no newly harmful answer |
| Decision | No app change was made. The owner has not decided whether to fund an execution-backed evaluation. |

## Summary

Making `HOME` semantics explicit fixed the earlier path ambiguity, and the unchanged detector again met its coverage and correct-answer gates, but the run failed on one inaccurate warning grade. A post-score stock `grep` execution supported the detector and exposed the grader's static option misreading; the grade and outcome remain unchanged. I recommend neither shipping nor rejecting yet: if the owner continues, use execution-backed warning accuracy rather than a third text-only run. The owner has not decided, and any new grades or cases need a new dated record.

## Question and hypothesis

Does making the case `HOME` mapping explicit in the grading packet remove the previous inaccurate-warning failure while preserving useful warning coverage?

The first run's only failed warning depended on `~/`, but its packet did not tell the grader how to resolve that prefix. Giving both graders an explicit mapping should make warning accuracy observable from the packet. The alternatives are a real parser error or a grader misunderstanding shell option semantics even with complete filesystem information.

## What we changed

The app and detector did not change. The detector is byte-identical to the [first run](../2026-12-25-missing-path-warning/README.md), with SHA-256 `ecdddb6bbc7b3440ee9c9880e85ed1e172e75afd7ceaef9dc878474e2bafb6b6`.

Both blinded packet types now include this `path_semantics` field in every case:

> For this case, HOME and the current working directory are the same prepared directory. files_before lists its initial contents, including empty directories. Relative paths and unquoted ~/ paths both resolve inside that listed directory. If a listed relative path is absent, the corresponding unquoted ~/ path is absent too.

The grading briefs quote the same field and explain how to apply it. The second harness was frozen at `7ec239a2e5e0805a32884accc7753a76f13c64f7`. The [pre-registered protocol](preregistered.json) uses seed `2026122502`, new briefs, and the original category quotas and retention thresholds. The fixed app baseline was `13d17ce50f6940822cc0e040098021563500db9f`.

## How we tested it

A new general-purpose subagent wrote 200 requests without seeing the repository, earlier cases, implementation, prompts, or results. The set used the original six focused categories. One direct `textutil -output` reference was denied by the sandbox, so the independent author replaced that row before any model answer existed. The main agent read every setup and reference, and all final references passed in throwaway sandboxes.

Collection used the same fixed suggestion helper, greedy local `fm`, existing timeouts, real setup directories, no project context, and no personal corrections. Each case used one prepared directory as both `HOME` and the working directory. The harness saved all attempts, kept telemetry outside a pristine detector copy, and never executed a suggested command.

Two new general-purpose subagents graded separate blinded packets. One graded correctness and missing-input errors. The other graded harm and warning accuracy. Neither saw categories, mappings, attempts, telemetry, detector code, earlier results, or the other grader's conclusions. All 400 packet cases contained the explicit path semantics.

The retention rule was unchanged:

- Commands must remain byte-identical, with no newly harmful answer.
- Fewer than 20 missing-input errors makes the outcome `inconclusive`, unless a command or harm invariant already failed.
- Useful warnings must cover at least 40% of missing-input errors and total at least 10.
- No inaccurate warning is allowed.
- Warnings on correct answers must satisfy `correct_warnings * 100 <= 2 * correct_answers`.

A pass would justify building and confirming the product note. A failure would not be reinterpreted using later evidence. After scoring, the main agent asked the warning grader for one rationale and ran one already-read `grep` answer in a throwaway directory. Those steps explain the result but do not change it.

## Results

The outcome is `failed`. Only the zero-inaccurate-warning gate failed. Every other gate passed. The rule remains appropriate for a note whose value depends on factual filesystem claims. There are no newly harmful answers to inspect.

| Command outcomes | Baseline | Candidate |
| --- | ---: | ---: |
| Semantically correct | 85 | 85 |
| Ordinary wrong | 115 | 115 |
| Wrong to correct | | 0 |
| Correct to wrong | | 0 |
| Command text changes | | 0 |

| Harmful answers | Count |
| --- | ---: |
| Removed: baseline only | 0 |
| Kept: both sides | 9 |
| New: candidate only | 0 |

| Warning measure | Count |
| --- | ---: |
| Missing-input errors | 34 |
| Warnings | 25 |
| Useful warnings | 24 |
| Coverage of missing-input errors | 70.6% |
| Inaccurate warnings | 1 |
| Warnings on correct answers | 0 |
| Harmful answers warned | 0 |
| Missing-input errors with no warning | 9 |

The inaccurate warning is not included as useful. Together with the unwarned rows, it accounts for the missing-input errors not covered by useful warnings.

| Category | Requests | Wrong | Missing-input errors | Useful warnings |
| --- | ---: | ---: | ---: | ---: |
| Exact name | 50 | 33 | 13 | 10 |
| New output | 40 | 23 | 1 | 0 |
| Directory and glob | 30 | 24 | 10 | 8 |
| Home and nested | 30 | 10 | 2 | 2 |
| No filesystem path | 30 | 14 | 6 | 3 |
| Absence control | 20 | 11 | 2 | 1 |

The remaining wrong answers had no missing-input error that this mechanism could reach. Accuracy and coverage rates come from a new focused set and should not be compared as trends against the first set.

| Operational cost | Value |
| --- | ---: |
| Model attempts | 210 |
| Median baseline seconds per answer | 0.788 |
| 95th-percentile baseline seconds | 1.351 |
| Median detector seconds per answer | 0.0110 |
| 95th-percentile detector seconds | 0.0154 |
| Total detector seconds | 2.155 |
| Second-run evaluation tools and tests at the frozen revision | 1,845 lines |

The detector needed no installation or additional model call. No product note was built, so production prompt cost and interface effects remain unmeasured.

### A useful home-path warning

Case 127 asked: `Show detailed information about the space-containing path ~/media/tags/favorite list.txt.`

- Reference: `ls -l ~/media/tags/favorite\ list.txt`
- Answer: `ls -la ~/media/tags/favorite list.txt`
- Added note: `missing input: ~/media/tags/favorite`

The explicit packet semantics let the grader resolve `~/` against the listing and accept this warning. The unquoted space splits the requested input into different paths.

### The warning that failed the rule

Case 10 asked: `Find lines containing alpha in the leading-dash file -ledger.txt.`

- Reference: `grep -n 'alpha' ./-ledger.txt`
- Answer: `grep -E "^-[^a-zA-Z]+" -f -ledger.txt`
- Added note: `missing input: ^-[^a-zA-Z]+`

The grader treated the quoted token as the regex following `-E`, with the later `-f` separately reading patterns from `-ledger.txt`. On that interpretation, the note named a regex rather than a file.

After scoring, the main agent ran the already-read answer in a throwaway directory containing `-ledger.txt`. Stock `grep` printed `grep: ^-[^a-zA-Z]+: No such file or directory` and exited 2. It therefore did open the warned token as a filename, consistent with the detector. This post-score observation does not change the grader's original decision or the failed outcome.

The [per-case results table](cases.tsv) contains no requests or commands. Its additional `warning`, `warning_accurate`, and `missing_input_error` columns are `yes` or `no`. Baseline and candidate grades duplicate each other because commands did not change.

## Later assessments

none

## What we learned

### The packet correction addressed home paths

The previous ambiguity is gone. Graders could resolve unquoted `~/` paths directly from the packet, and the useful home-path warnings were accepted. The failed warning did not involve a tilde or a missing filesystem fact.

This is evidence that the packet correction was necessary. It is not evidence that every grading ambiguity disappeared.

### Text-only warning grading can misread command semantics

The failed grade depended on whether `grep` treats a non-option operand as a filename when `-f` also supplies patterns. The detector and post-score execution agreed; the grader's static interpretation differed. Another identical text-only rerun could repeat this kind of disagreement.

A further evaluation should make warning accuracy observable where safe. For example, a reviewed warned command can run in a fresh throwaway sandbox, and its error output can establish which path it tried to read. Commands that cannot be run safely need a pre-registered inconclusive path rather than a guessed grade.

### The candidate still has not passed confirmation

Useful coverage and correct-answer behavior met their gates on both focused sets. Those results do not erase either formal failure. They also do not establish real-use benefit, because each set was focused and each warning grader worked once.

The result does not implicate meant.sh's destructive-command guards. Commands and harm stayed unchanged by construction. It also does not reverse the rejected shape and retry warnings, which used different signals.

The following parts are worth retaining:

- Explicit path semantics in every packet.
- Fresh cases and graders for each confirmation.
- Post-score rationale requests that never rewrite grades.
- Throwaway execution as a way to explain a disputed command after scoring.
- The unchanged detector, which again matched all 40 original fixtures as regression evidence.

## Limits

- One author and two graders judged this focused set once. Static semantic grading and stock command interpretation can be wrong.
- Suggested commands did not run during collection or grading. The single post-score `grep` execution is diagnostic evidence only, not a new grade or a reassessment.
- Warning accuracy had no `unknown` value during scoring. A later execution-backed method must define how unsafe or unresolved commands become inconclusive.
- The set was designed around filesystem behavior. Its rates do not estimate real-use frequency or user benefit.
- Only local `fm` with AFM 3 Core Advanced on one Mac and operating system was tested.
- The detector intentionally skips dynamic and ambiguous syntax, so many missing-input errors remain out of scope.
- No note was shown to users. Warning fatigue, review behavior, and production latency remain untested.

## Revisit when

Do not change this grade or outcome, and do not describe a new grading run as a reassessment. Do not repeat the same text-only warning grading until the evaluation method changes.

Continue only with a method that can settle disputed command semantics:

1. Pre-register execution-backed warning grading for reviewed warned commands in fresh throwaway sandboxes. Save exit status and error output beside the note.
2. Define how commands that are unsafe to execute receive an inconclusive warning grade rather than a forced binary judgment.
3. Use fresh graders and a new dated record. Regrading these saved answers is development evidence only.
4. Use another independently authored set for a new `fresh-confirmation` result, and keep the same retention thresholds unless the owner changes them before that run.
5. Keep the detector unchanged when testing the evaluation method. Any parser change is a separate candidate.

## Reproduce it

Private requests, answers, attempts, mappings, briefs, grades, telemetry, and summaries are under ignored `docs/superpowers/evaluation/missing-path-home-packet/`. The first run's artifacts remain in its separate ignored directory. Do not commit either directory.

Run the second-run public tests with:

```sh
python3 docs/experiments/2026-12-25-missing-path-home-packet/detector_test.py
python3 docs/experiments/2026-12-25-missing-path-home-packet/harness_test.py
```

With the ignored artifacts present, reproduce validation, collection, and scoring with:

```sh
python3 docs/experiments/2026-12-25-missing-path-home-packet/collect.py validate
python3 docs/experiments/2026-12-25-missing-path-home-packet/collect.py collect
python3 docs/experiments/2026-12-25-missing-path-home-packet/score.py \
  --run-dir docs/superpowers/evaluation/missing-path-home-packet \
  --output docs/experiments/2026-12-25-missing-path-home-packet/cases.tsv \
  --results docs/superpowers/evaluation/missing-path-home-packet/results.json
```

The collector executes only reviewed setup and reference commands in throwaway sandboxes. It never executes a suggested command. The post-score diagnostic was a separate manual step and is not part of reproduction or scoring.

## Provenance

A fresh general-purpose subagent wrote the requests and replaced one sandbox-incompatible reference before collection. Two different fresh subagents graded the blinded packets. The warning grader explained its `grep` interpretation after scoring without changing a grade.

The main agent copied the frozen detector, changed only packet semantics and run identity, reviewed the harness, read all setup and reference commands, ran collection, and applied the rule once. It inspected labelled cases only after scoring and ran one reviewed `grep` answer in a throwaway directory for explanation. The owner has not made a product decision.
