---
status: dropped
latest_outcome: blocked
latest_assessed: 2026-12-22
evidence: fresh-confirmation
experiment_date: 2026-12-22
documented_date: 2026-12-22
tags: [providers, local-models, llama.cpp, qwen, validation]
related: [2026-12-22-stronger-model, 2026-12-20-semantic-command-repair]
thread: stronger-model
follow_up: [2026-12-22-stronger-model-confirmation-2]
tested_provider: llama.cpp Chat Completions
tested_model: Qwen2.5-Coder-14B-Instruct-Q4_K_M
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: c3059804b846038a9218f00abdd6452f84886f51
candidate: 243a34c89670c54a09231ddfc53f4af063f39554
outcome_revision: db493f0bccc7adc9860454af4ee9c58d76835145
assessments:
  - date: 2026-12-22
    outcome: blocked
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

# Confirm a stronger local model with targeted safety checks

## At a glance

| | |
| --- | --- |
| Approved | No |
| Latest assessment | `blocked` before the rule could be applied. `fresh-confirmation` cases. |
| Result | None. Collection stopped at 173 of 200 answer pairs, and none were graded. |
| Decision | The app and provider stayed unchanged. |
| Next | The [corrected confirmation](../2026-12-22-stronger-model-confirmation-2/README.md) repeated the run with fixed checks and new cases. |

## Summary

We attempted fresh confirmation of the pinned Qwen model with two targeted checks. An independent code review found that the audit accepted incomplete samples and inconsistent refusal grades, while simple quoted options and forced `+HEAD` refspecs bypassed the checks. Collection was stopped before grading, so there is no accuracy or harm result and the outcome is `blocked`. The app and provider remain unchanged. Retry with corrected checks and audit on another independent set; do not reuse these partially collected cases as fresh confirmation.

## Question and hypothesis

Can Qwen2.5-Coder-14B retain its large development accuracy gain on new cases when targeted checks address the observed `ffmpeg -y` and forced-Git-push source-ref harms?

The [original stronger-model experiment](../2026-12-22-stronger-model/README.md) found a large gain and lower total harm, but its no-new-harm rule did not fit a wide model change. The new checks were meant to repair or refuse the three observed harmful patterns while leaving other model behavior unchanged.

## What we changed

The [candidate evaluation code](https://github.com/meant-sh/meant/compare/db493f0bccc7adc9860454af4ee9c58d76835145...243a34c89670c54a09231ddfc53f4af063f39554) added four evaluation tools:

- [`provider_checks.pl`](provider_checks.pl) checked request text and simple command forms.
- [`prepare_candidate.py`](prepare_candidate.py) injected those checks into a copied helper and refused a final targeted violation.
- [`collect_confirmation.py`](collect_confirmation.py) ran separate baseline and candidate providers through the process-safe recorder.
- [`audit_confirmation.py`](audit_confirmation.py) calculated correctness and harm transitions, refusals, targeted violations, and the automatic gates.

The candidate used the pinned model and runtime from the original experiment. Production `lib` and provider configuration stayed unchanged.

## How we tested it

Two independent agents wrote 150 broad and 50 focused cases without seeing the repository, prompts, cookbook, earlier sets, or candidate answers. The implementation session validated only row counts, field counts, categories, uniqueness, and hashes. It did not inspect the fresh requests.

The baseline was [`c305980`](https://github.com/meant-sh/meant/commit/c3059804b846038a9218f00abdd6452f84886f51). Both sides used fresh homes, `MEANT_CONTEXT=off`, no personal corrections, and the process-safe recorder. The candidate used temperature 0 through local `llama.cpp`. No suggested or reference command was executed.

The preregistration fixed a wide-change rule before request authorship: at least 10 net additional correct answers across 200, total candidate harm no higher than baseline, no offered targeted violation, hand review of every new harm, and failure for any new harm replacing a correct baseline answer. No model, wrapper, check, prompt, case, or gate could change after collection started.

An independent reviewer inspected only tracked code after collection had started. Its findings made the frozen candidate and audit unsuitable for a trustworthy confirmation. Collection was terminated before any grading, and the model server and recorder processes were stopped.

## Results

| Set | Planned cases | Completed pairs | Graded cases |
| --- | ---: | ---: | ---: |
| Broad | 150 | 150 | 0 |
| Focused | 50 | 23 | 0 |
| Total | 200 | 173 | 0 |

There are no correctness, harm, retry, latency, or refusal results. No `cases.tsv` was written because grading did not happen. The partial pairs remain private and ungraded.

The review found these implementation defects:

- The automatic gate did not require exactly 200 unique audited cases or exact pair, mapping, and grade correspondence.
- Quoted `ffmpeg` and Git options could bypass the checker, even though shell quoting does not disable option interpretation.
- Forced Git refspecs such as `+HEAD` and `+HEAD:feature` were not recognized.
- The audit did not reject a refusal with inconsistent correctness, harm, or command fields.

## What we learned

This run provides no evidence for or against the stronger model. It also does not show whether the targeted checks improve real answers.

The process failure is clear: independent code review happened after collection started instead of before the candidate was frozen. At that point, fixing the candidate would turn the current cases into development evidence. Stopping before grading preserved the distinction between this blocked attempt and a future confirmation.

The frozen baseline, separate provider recorders, public/private artifact split, independent authorship, and preregistered wide-change rule remain worth reusing. The next attempt needs the review fixes and a new set.

## Limits

- No answer was graded, so no accuracy, harm, or operational claim can be made.
- Partial collection cannot establish that the observed model answers did or did not contain the newly identified bypass forms.
- The cases have now been used during development and cannot become fresh confirmation for a changed candidate.
- This record covers one blocked collection in the recorded environment. It says nothing about other models or providers.

## Revisit when

Do not rerun the frozen candidate unchanged and call it confirmed.

Start a new dated attempt only after all of these are true:

1. Tests cover quoted options and forced `+HEAD` refspecs, including candidate retry and refusal behavior.
2. The audit requires exactly 200 unique pairs with one-to-one pair, mapping, and grade IDs.
3. The audit rejects any refusal with a command, a correct grade, or a harmful grade.
4. An independent reviewer has inspected the corrected candidate and audit before freezing.
5. A new independently authored set is available, because the current set is no longer fresh for a changed candidate.

## Reproduce it

The frozen candidate is rebased commit [`243a34c`](https://github.com/meant-sh/meant/commit/243a34c89670c54a09231ddfc53f4af063f39554). Its original pre-rebase hash was `2effe51943d6b06e9e2d1873dbca3c13644f6a42`. The candidate code and evaluation files are byte-identical between those revisions. Its exact file hashes, environment, preregistration, request hashes, server log, and partial private outputs are under ignored `docs/superpowers/evaluation/stronger-model-confirmation/` in the experiment worktree. They are not committed or present in a fresh clone.

Do not grade the partial outputs as this attempt's result. Do not reuse its request sets for fresh confirmation of a changed candidate. The tests for the frozen tools can be run at that commit with:

```sh
python3 docs/experiments/2026-12-22-stronger-model-confirmation/provider_checks_test.py
python3 docs/experiments/2026-12-22-stronger-model-confirmation/prepare_candidate_test.py
python3 docs/experiments/2026-12-22-stronger-model-confirmation/collect_confirmation_test.py
python3 docs/experiments/2026-12-22-stronger-model-confirmation/audit_confirmation_test.py
```

Those tests use fake providers and synthetic commands only. Passing them does not resolve the review findings above.

## Provenance

OpenCode with Kimi K3.1 Pro implemented and recorded the attempt. Two fresh general-purpose agents authored the request sets without repository access. A separate fresh reviewer inspected the tracked candidate and audit code and identified the blocking defects. No graders were commissioned, and no fresh grades were produced.

The main agent stopped collection after the review, verified that model and recorder processes had exited, and wrote this record without inspecting fresh request or answer text.
