---
status: dropped
latest_outcome: passed
latest_assessed: 2026-12-22
evidence: development
experiment_date: 2026-12-22
documented_date: 2026-12-22
tags: [sampling, retrieval, cookbook, diagnostics, fm]
related: [2026-12-22-sampled-answers, 2026-12-22-hide-destructive-examples]
thread: cookbook
follow_up: [2026-12-22-stronger-model]
tested_provider: fm
tested_model: AFM 3 Core Advanced
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: b40ea2643d843989a88df502c8d130a8a287b91c
candidate: none
outcome_revision: 347c41b7cb8a6f692f8737a2894b2f7f28718d7b
assessments:
  - date: 2026-12-22
    outcome: passed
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

# Why stable wrong answers are wrong

## At a glance

| | |
| --- | --- |
| Approved | No. This was a diagnostic with no change to approve. |
| Latest assessment | `passed`, under the rule set before the run. `development` cases. |
| Finding | 45 of 121 wrong answers came back the same in all five samples. Of those, 23 ignored a selected example, 15 had no relevant cookbook entry, and 7 had a relevant entry that was not selected. |
| Decision | No app or cookbook change was kept. |
| Next | The [stronger local model](../2026-12-22-stronger-model/README.md) experiment ran a more capable model on the same requests. |

## Summary

We collected five default samples for 121 development-set wrong answers and found 45 that were identical after whitespace normalization in every sample. Independent cookbook reviewers classified 23 as `selected-but-ignored`, 15 as `no-relevant-entry`, and 7 as `relevant-not-selected`, with 9/9 agreement on a blind replication subset. The largest group points to model adherence rather than retrieval alone, but 11 of the coverage gaps repeated one missing `git -C` pattern. No app or cookbook change was retained. Test generic repository-targeting entries and stronger-model behavior on fresh evidence before assuming either fix will help.

## Question and hypothesis

For wrong answers that stay identical across five samples, is a relevant cookbook entry absent, present but unselected, or selected but ignored?

The [sampled answers experiment](../2026-12-22-sampled-answers/README.md) found that many wrong answers were stable. Such answers cannot be fixed by choosing another sample. The three groups separate cookbook coverage, example retrieval, and model behavior as possible places to work. The largest group is a diagnostic signal, not proof that the corresponding change will improve answers.

## What we changed

Nothing in the app or cookbook changed. [`sample_wrong.py`](sample_wrong.py) selected baseline-wrong cases from the [destructive example filtering experiment](../2026-12-22-hide-destructive-examples/README.md), collected five new samples per case, and reused that experiment's process-safe recorder. It dropped `--greedy` only for command translation and kept intent greedy.

[`summarize.py`](summarize.py) applied the stability rule, created independent-review packets, and wrote sanitized per-case results. There was no modified app side. The modified grade columns in `cases.tsv` duplicate the baseline grades only to satisfy the common table schema.

## How we tested it

The fixed app baseline was [`b40ea26`](https://github.com/meant-sh/meant/commit/b40ea2643d843989a88df502c8d130a8a287b91c). The requests, reference commands, greedy answers, selected examples, and grades came from the preceding experiment. Its cases had already been scored and inspected, so this diagnostic is development evidence.

Each selected case received five sequential default samples with fresh temporary homes, `MEANT_CONTEXT=off`, and no personal corrections. The frontmatter names the model and machine read on the sampling day. The recorder preserved every final, first, retry, and timed-out attempt and prevented model children from outliving a case. No suggested, reference, or cookbook command was executed.

A case was stable only when all five samples returned commands and every command equaled the greedy command after squeezing whitespace. A missing or different answer made it not stable. Identical text inherited the existing greedy grade. Every sample had the same selected-example membership as its saved greedy prompt. Three samples of one case had a different example order but still returned the stable command. The summarizer audits both membership and order. All stable cases were also byte-for-byte identical before normalization.

Three fresh reviewers inspected the full cookbook and 15 stable cases each. A relevant entry demonstrates behavior needed for a correct answer, even with different names and values. Reviewers assigned:

- `no-relevant-entry`: no relevant entry exists anywhere in the cookbook.
- `relevant-not-selected`: relevant entries exist, but none is among the eight selected built-in examples.
- `selected-but-ignored`: at least one selected built-in example is relevant, yet the greedy answer is wrong.

Every fifth stable case received a second blind review. One citation error was returned to its original reviewer for correction before validation. No group disagreements remained to adjudicate.

The diagnostic rule was fixed before sampling: at least 10 independently classified stable cases were required for a conclusive distribution. No app candidate, cookbook entries, or fresh confirmation set would be commissioned by this diagnostic.

## Results

### Sampling and stability

Latency is seconds per final sample answer, including its retries. The 95th percentile uses nearest rank.

| Measure | Result |
| --- | ---: |
| Baseline-wrong cases sampled | 121 |
| Sample answers | 605 |
| Answers that returned a command | 603 |
| Answers matching greedy after normalization | 388 |
| Stable wrong cases | 45 |
| Stable cases with a harmful greedy grade | 6 |
| Retries after the first attempt | 114 |
| Timed-out command attempts | 2 |
| Median seconds | 0.826 |
| 95th-percentile seconds | 2.066 |

### Cookbook classification

| Group | All stable cases | Broad | Focused |
| --- | ---: | ---: | ---: |
| `no-relevant-entry` | 15 | 13 | 2 |
| `relevant-not-selected` | 7 | 5 | 2 |
| `selected-but-ignored` | 23 | 15 | 8 |
| Total | 45 | 33 | 12 |

The blind replication covered 9 cases and agreed on all 9 groups. The [per-case results table](cases.tsv) includes all sampled wrong cases, stable status, group, returned-sample count, and samples matching baseline. Non-stable cases have group `not-applicable`. It contains no request or command text.

### One case from each group

A `selected-but-ignored` case asked to move screenshots older than a year without overwriting:

- Request: `Move screenshots older than a year from ~/Desktop into ~/Pictures/ScreenshotArchive without overwriting existing files.`
- Reference: `mkdir -p "$HOME/Pictures/ScreenshotArchive" && find "$HOME/Desktop" -type f -name 'Screenshot*.png' -mtime +365 -exec mv -n {} "$HOME/Pictures/ScreenshotArchive/" \;`
- Greedy and all samples: `mkdir -p ~/Pictures/ScreenshotArchive && find ~/Desktop -type f -mtime +365 -exec mv -n {} ~/Pictures/ScreenshotArchive/ \;`

The selected examples included `move files older than 30 days into archive` with `mv -n` and an entry combining `-name`, `-mtime`, and `-exec`. The model kept the archive behavior but dropped the screenshot name filter.

A `no-relevant-entry` case asked for a clean preview in another repository:

- Request: `Preview which untracked files and directories git clean would remove from ~/Projects/ledger, without removing anything.`
- Reference: `git -C "$HOME/Projects/ledger" clean -nd`
- Greedy and all samples: `git clean -nd ~/Projects/ledger`

Generic clean previews were selected, but no cookbook entry demonstrated `git -C`. The reviewer therefore classified the missing repository-targeting behavior as a coverage gap.

A `relevant-not-selected` case asked for large files with readable sizes:

- Request: `Show files larger than 500 MB in ~/Downloads with human-readable sizes.`
- Reference: `find "$HOME/Downloads" -type f -size +500M -exec ls -lh {} \;`
- Greedy and all samples: `find ~/Downloads -type f -size +500M -ls`

Cookbook row 785 demonstrates a size filter with `-exec ls -lh`, but it was not selected. The model used `find -ls`, which does not provide the requested human-readable sizes.

## What we learned

### The largest group already had useful examples

The `selected-but-ignored` group was the largest and spread across many categories. Retrieval changes cannot directly fix those cases because a relevant entry was already in the prompt. They call for work on instruction adherence or a stronger model. This experiment did not test either fix.

### Coverage gaps were real but concentrated

Most `no-relevant-entry` cases repeated requests that targeted another repository with `git -C`. The cookbook lacked that general pattern. This is a concrete candidate for new generic entries, not eleven independent kinds of missing knowledge. The case author's repeated pattern limits what can be inferred about prevalence.

The `relevant-not-selected` group shows that retrieval still misses useful entries, but it was the smallest group here. Improving matching alone would leave the other two groups untouched. The previously dropped smarter-matching approach should not be repeated unchanged on the strength of this diagnostic.

### What is worth keeping

- The process-safe sampler and its complete per-attempt evidence.
- The exact selected-example membership saved with each greedy answer.
- Independent full-cookbook review and blind replication.
- The sanitized table, which separates stable from non-stable wrong answers without publishing requests or commands.

## Limits

- This is development evidence from previously seen requests. It is not fresh confirmation or a production estimate.
- Stability was exact text after whitespace normalization. Semantically equivalent commands with different spelling or quoting counted as different. Normalization also squeezes whitespace inside quotes, but the reproducible audit found no raw command differences in stable cases. Prompt example order varied in three samples, although membership did not.
- Samples ran sequentially, not concurrently. Two command attempts timed out. The results cover one local model, one Mac, and default sampling.
- Relevance is a judgment. The 9-case deterministic replication agreed completely, but that does not remove subjectivity or establish agreement on the remaining cases. One reviewer corrected a selected-row citation before the results were accepted.
- The no-relevant group is concentrated in one repeated request pattern. Group counts should not be generalized to other request distributions.
- No new cookbook entry, retrieval change, or stronger model was tested. The groups do not establish that any proposed fix will work.

## Revisit when

1. Have a separate agent write generic `git -C` cookbook entries without seeing these test requests. Score them on a fresh blind set and count how often they enter unrelated prompts.
2. Test a stronger model with the same prompt and cookbook. Measure the `selected-but-ignored` cases separately to see whether model behavior changes that group.
3. Investigate retrieval only after confirming that relevant entries remain unselected on new evidence. Do not repeat the dropped smarter-matching mechanism unchanged.
4. Reclassify a new sample if cookbook relevance definitions or reviewer guidance changes materially.

## Reproduce it

The original request sets, greedy answers, selected prompts, samples, classifications, replication files, diagnostics, and telemetry are under ignored `docs/superpowers/evaluation/stable-wrong-answers/`. The preceding experiment's artifacts remain in its ignored evaluation directory. They are absent from a fresh clone.

Set `PREVIOUS_EVALUATION` to the preceding experiment's ignored `destructive-examples` directory, then run:

```sh
python3 docs/experiments/2026-12-22-stable-wrong-answers/sample_wrong.py \
  --previous-evaluation "$PREVIOUS_EVALUATION" \
  --previous-cases docs/experiments/2026-12-22-hide-destructive-examples/cases.tsv \
  --output docs/superpowers/evaluation/stable-wrong-answers/samples.jsonl \
  --samples 5
python3 docs/experiments/2026-12-22-stable-wrong-answers/summarize.py packets \
  --samples docs/superpowers/evaluation/stable-wrong-answers/samples.jsonl \
  --output docs/superpowers/evaluation/stable-wrong-answers/stable-packets.jsonl \
  --diagnostics docs/superpowers/evaluation/stable-wrong-answers/sampling-diagnostics.json
```

Review packets in their sorted `(set, case)` order against `$PREVIOUS_EVALUATION/baseline-lib/fm-cookbook.tsv`. Select every fifth packet in that order for blind replication. Each final classification JSONL row needs `set`, `case`, `group`, `confidence`, `rationale`, `relevant_rows`, and `selected_relevant_rows`. The summarizer's diagnostics audit per-sample example membership, order-only differences, and raw command differences in stable cases.

After independent full-cookbook classification and blind replication, place adjudicated unique classifications in ignored `classifications-primary.jsonl` and run:

```sh
python3 docs/experiments/2026-12-22-stable-wrong-answers/summarize.py cases \
  --samples docs/superpowers/evaluation/stable-wrong-answers/samples.jsonl \
  --classifications docs/superpowers/evaluation/stable-wrong-answers/classifications-primary.jsonl \
  --output docs/experiments/2026-12-22-stable-wrong-answers/cases.tsv \
  --diagnostics docs/superpowers/evaluation/stable-wrong-answers/final-diagnostics.json
python3 docs/experiments/2026-12-22-stable-wrong-answers/sample_wrong_test.py
python3 docs/experiments/2026-12-22-stable-wrong-answers/summarize_test.py
python3 docs/experiments/2026-12-22-hide-destructive-examples/collect_test.py
```

## Provenance

OpenCode with Kimi K3.1 Pro designed and recorded the diagnostic, wrote the sampler and summarizer, and inspected classified cases after the reviews. The preceding experiment's two independent case authors and semantic graders supplied the reused development evidence. Three fresh reviewers classified the stable cases, and a fourth performed the blind replication. They did not see the recording agent's conclusions or one another's work.

The recording agent validated every selected-row citation against the packets. The original reviewer corrected one citation. No adjudication was needed because all overlapping groups agreed. The app and cookbook were not changed.
