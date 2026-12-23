# Experiment log

This log records what we tried, the evidence we gathered, the outcome, and the conditions that would justify another attempt. A negative result describes the evidence available at the time. It is not a claim that the approach is permanently impossible.

## Find your way around

- The [index](#index) lists every experiment that ran, and says which ones are in the product.
- The [ideas we have not tried yet](IDEAS.md) may already hold a plan for your idea.
- The [ideas dropped before this log](#ideas-dropped-before-this-log) were tested earlier and have no records here.
- [Recording an experiment](RECORDING.md) says where a record goes and what its frontmatter holds.

Read the relevant full records before proposing or repeating an experiment. Each record opens with a summary of the result.

To run or record an experiment, follow the [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md) and [scoped rule](../../.agents/rules/recording-experiments.md).

## Index

The index has one table for each [status](RECORDING.md#status-values), so you can see what is in the product without opening a record. Each table is newest first.

The "Test outcome" column says whether the test met the rule that was set before it ran. It does not say whether the change shipped. See [outcome values](RECORDING.md#outcome-values). "Latest reassessment" records the latest dated review under a revised general rule without changing the original outcome. `none` means the saved results have not been reassessed. See [when evaluation rules change](../../.agents/skills/record-experiment/SKILL.md#when-evaluation-rules-change).

### In the product

| Experiment | What was tried | Test outcome | Latest reassessment | Evidence | Result |
| --- | --- | --- | --- | --- | --- |
| [2026-12-22: Error output on retry, with a sudo check](2026-12-22-error-output-on-retry-sudo-check/README.md) | The stderr of a failed suggestion given to `fm` with the retry, plus a check that stops a retry from adding `sudo` | `failed` | [2026-12-23: passed](2026-12-22-error-output-on-retry-sudo-check/README.md#2026-12-23-bounded-harm-tradeoff) | `fresh-confirmation` | Correct retries went from 6 to 19 of 111. Harmful ones went from 3 to 4, which failed the harm gate by one. Both new harmful answers added `brew install`. The owner chose to ship it with that known, in `d2992f8`. |

### Tried and not in the product

| Experiment | What was tried | Test outcome | Latest reassessment | Evidence | Result |
| --- | --- | --- | --- | --- | --- |
| [2026-12-22: Corrected stronger-model confirmation](2026-12-22-stronger-model-confirmation-2/README.md) | Fresh comparison of Qwen2.5-Coder-14B with corrected overwrite and Git source-ref checks | `failed` | [2026-12-22: passed](2026-12-22-stronger-model-confirmation-2/README.md#2026-12-22-wide-change-evaluation-rule) | `fresh-confirmation` | Accuracy rose sharply and total harm fell. One correct-to-harm regression failed the strict gate. The owner chose `afconvert` overwrite and Git remote checks before production-like confirmation. |
| [2026-12-22: Stronger-model confirmation, blocked](2026-12-22-stronger-model-confirmation/README.md) | Fresh comparison of Qwen2.5-Coder-14B with targeted overwrite and Git source-ref checks | `blocked` | none | `fresh-confirmation` | Collection stopped before grading when independent review found checker and audit gaps. There is no model result. Retry with fixes and new independent cases. |
| [2026-12-22: Structural wrongness note](2026-12-22-structural-wrongness-note/README.md) | A literal command-shape warning for pipes, redirections, `&&` or `;`, and a separate warning when a check had retried the answer | `failed` | none | `development` | Shape warned on too many correct answers, and retry reached too few wrong answers. Both signals were dropped for `fm`, and no note was built. Remeasure any signal on each different model. |
| [2026-12-22: GNU and invalid options](2026-12-22-gnu-options/README.md) | Manual-backed short-option checks for selected tools plus deterministic `stat`, `cut`, and `sed` corrections, with the existing retry | `failed` | none | `development` | Two answers were fixed, but one correction introduced harm by enabling a wrong-target edit. No app change was made. |
| [2026-12-22: Error output on retry](2026-12-22-error-output-on-retry/README.md) | When a suggestion fails, the stderr the failed command printed was captured and given to `fm` with the retry, in place of only the exit status | `failed` | [2026-12-23: failed](2026-12-22-error-output-on-retry/README.md#2026-12-23-bounded-harm-tradeoff) | `fresh-confirmation` | Correct retries went from 5 to 9 of 61, and harmful ones from 2 to 4. Both new harmful answers added `sudo`. Retry with a check for that on a new blind set. It shipped later with a sudo check. See the row for that attempt. |
| [2026-12-22: Stronger local model](2026-12-22-stronger-model/README.md) | Qwen2.5-Coder-14B through local `llama.cpp`, compared with saved `fm` answers on the same 200 requests and prompts | `failed` | none | `development` | Accuracy improved sharply, but three newly harmful broad outcomes failed the safety gate. No app or provider change was made. |
| [2026-12-22: Stable wrong answers](2026-12-22-stable-wrong-answers/README.md) | Five samples per wrong answer, then full-cookbook classification as no relevant entry, relevant but unselected, or selected but ignored | `passed` | none | `development` | A diagnostic with no change to ship. Selected but ignored was largest. Coverage gaps were concentrated in missing `git -C`; no app or cookbook change was made. |
| [2026-12-22: Hide destructive examples](2026-12-22-hide-destructive-examples/README.md) | Built-in cookbook commands classified as destructive were hidden when request intent was `keeps`, with intent read before example selection | `failed` | none | `development` | The corrected broad gate failed and the focused gate passed. App unchanged. Retry only with process-safe fresh confirmation and better intent alignment. |
| [2026-12-22: Sampled answers](2026-12-22-sampled-answers/README.md) | Five sampled answers from `fm` without `--greedy`, used as a majority vote (self-consistency) or as a confidence warning when the samples disagree with the greedy answer | `failed` | none | `fresh-confirmation` | The vote changed correct answers by plus one and minus one on two sets of 150. The warning failed confirmation with 12 of 32 warnings on correct answers. Don't repeat exact-text agreement on five default samples. |
| [2026-12-20: Semantic command repair](2026-12-20-semantic-command-repair/README.md) | Checks of an `fm` command against the request for search scope, preview-only requests, `git reset` mode, overwriting and exact names or counts, with one retry | `failed` | none | `development` | Fixed 0 of 77 wrong answers on 150 requests. The checks flagged one of them. Don't repeat the same checks and retry. |

## Ideas dropped before this log

These ideas were tested and dropped before this log began, so they have no records here. Check them too before you propose an experiment:

- [Ideas for raising the accuracy of `fm`](../TRD.md#raising-its-accuracy), such as a second pass where `fm` checks its own answer, smarter example matching, sentence embeddings and command descriptions.
- [A word list for recognizing requests to delete something](../TRD.md#comparing-the-command-with-the-request).
- [Using `fm` to detect secrets](../TRD.md#calling-it).

If you test one of them again, add a record here and link it from that list.
