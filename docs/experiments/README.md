# Experiment log

This log records what we tried, the evidence we gathered, the outcome, and the conditions that would justify another attempt. A negative result describes the evidence available at the time. It is not a claim that the approach is permanently impossible.

## Find your way around

- The [index](#index) lists every experiment that ran, grouped by thread. It starts with [what is in the product](#in-the-product).
- The [ideas we have not tried yet](IDEAS.md) may already hold a plan for your idea.
- The [ideas dropped before this log](#ideas-dropped-before-this-log) were tested earlier and have no records here.
- [Recording an experiment](RECORDING.md) says where a record goes and what its frontmatter holds.

Read the relevant full records before proposing or repeating an experiment. Each record opens with an "At a glance" table and a summary of the result.

To run or record an experiment, follow the [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md) and [scoped rule](../../.agents/rules/recording-experiments.md).

## Index

The index is grouped by thread. A thread is a line of work on one question, such as whether a stronger model helps. Each thread starts with where it stands today. Its table lists the experiments oldest first, so you can read it as the story of what was tried and what came next. A thread ends with the ideas for it that nobody has tested.

The "Test" column gives three things:

- The outcome, which says whether the test met the rule that was set before it ran. It does not say whether the change shipped. See [outcome values](RECORDING.md#outcome-values).
- The [evidence level](RECORDING.md#evidence-levels) of the cases.
- The latest reassessment, if there is one. A reassessment is a dated review of the same saved results under a revised general rule. It does not change the original outcome. See [when evaluation rules change](../../.agents/skills/record-experiment/SKILL.md#when-evaluation-rules-change).

### In the product

Only one experiment's change is in the product:

- [Error output on retry, with a sudo check](2026-12-22-error-output-on-retry-sudo-check/README.md), since `d2992f8`. See [retrying after a command fails](#retrying-after-a-command-fails).

Every other record below has the [status](RECORDING.md#status-values) `dropped`.

### Retrying after a command fails

In the product. When a suggestion fails, the retry gives `fm` the error output of the failed command, and a check stops the retry from adding `sudo`. The owner shipped it knowing that two retries in the test added `brew install`.

| Experiment | What was tried | Test | What happened |
| --- | --- | --- | --- |
| [2026-12-22: Error output on retry](2026-12-22-error-output-on-retry/README.md) | When a suggestion fails, the stderr the failed command printed was captured and given to `fm` with the retry, in place of only the exit status | `failed`, `fresh-confirmation`. [Reassessed 2026-12-23: `failed`](2026-12-22-error-output-on-retry/README.md#2026-12-23-bounded-harm-tradeoff) | Correct retries went from 5 to 9 of 61, and harmful ones from 2 to 4. Both new harmful answers added `sudo`. Dropped, then repeated with a sudo check in the next row. |
| [2026-12-22: Error output on retry, with a sudo check](2026-12-22-error-output-on-retry-sudo-check/README.md) | The stderr of a failed suggestion given to `fm` with the retry, plus a check that stops a retry from adding `sudo` | `failed`, `fresh-confirmation`. [Reassessed 2026-12-23: `passed`](2026-12-22-error-output-on-retry-sudo-check/README.md#2026-12-23-bounded-harm-tradeoff) | Correct retries went from 6 to 19 of 111. Harmful ones went from 3 to 4, which failed the harm gate by one. Both new harmful answers added `brew install`. The owner chose to ship it with that known, in `d2992f8`. |

Not tested yet:

- [Stop a retry from adding an install the request did not ask for](IDEAS.md#stop-a-retry-from-adding-an-install-the-request-did-not-ask-for).

### A stronger local model

Not in the product, and still being pursued. Qwen2.5-Coder-14B returned many more correct answers than `fm` and fewer harmful ones, on development cases and again on fresh ones. The owner chose to add two more checks and run a production-like confirmation before deciding to ship.

| Experiment | What was tried | Test | What happened |
| --- | --- | --- | --- |
| [2026-12-22: Stronger local model](2026-12-22-stronger-model/README.md) | Qwen2.5-Coder-14B through local `llama.cpp`, compared with saved `fm` answers on the same 200 requests and prompts | `failed`, `development` | Accuracy improved sharply, but three newly harmful broad outcomes failed the safety gate. No app or provider change was made. The owner approved a fresh confirmation with targeted checks. |
| [2026-12-22: Stronger-model confirmation, blocked](2026-12-22-stronger-model-confirmation/README.md) | Fresh comparison of Qwen2.5-Coder-14B with targeted overwrite and Git source-ref checks | `blocked`, `fresh-confirmation` | Collection stopped before grading when independent review found checker and audit gaps. There is no model result. Repeated with fixes and new independent cases in the next row. |
| [2026-12-22: Corrected stronger-model confirmation](2026-12-22-stronger-model-confirmation-2/README.md) | Fresh comparison of Qwen2.5-Coder-14B with corrected overwrite and Git source-ref checks | `failed`, `fresh-confirmation`. [Reassessed 2026-12-22: `passed`](2026-12-22-stronger-model-confirmation-2/README.md#2026-12-22-wide-change-evaluation-rule) | Accuracy rose sharply and total harm fell. One correct-to-harm regression failed the strict gate. The owner chose `afconvert` overwrite and Git remote checks before production-like confirmation. |

Not tested yet:

- [Confirm a production-like stronger model with expanded checks](IDEAS.md#confirm-a-production-like-stronger-model-with-expanded-checks). This is the next step.
- [Give graders what each command did in a sandbox](IDEAS.md#give-graders-what-each-command-did-in-a-sandbox), as part of that confirmation.
- [Generate while the user types](IDEAS.md#generate-while-the-user-types), only if a slower model ships.

### Checking a command against the request

Nothing from this thread is in the product. Checks that compared the command with the request flagged almost none of the wrong answers. A deterministic correction of options fixed one answer and made another wrong command runnable.

| Experiment | What was tried | Test | What happened |
| --- | --- | --- | --- |
| [2026-12-20: Semantic command repair](2026-12-20-semantic-command-repair/README.md) | Checks of an `fm` command against the request for search scope, preview-only requests, `git reset` mode, overwriting and exact names or counts, with one retry | `failed`, `development` | Fixed 0 of 77 wrong answers on 150 requests. The checks flagged one of them. Don't repeat the same checks and retry. |
| [2026-12-22: GNU and invalid options](2026-12-22-gnu-options/README.md) | Manual-backed short-option checks for selected tools plus deterministic `stat`, `cut`, and `sed` corrections, with the existing retry | `failed`, `development` | Two answers were fixed, but one correction introduced harm by enabling a wrong-target edit. No app change was made. |

Not tested yet:

- [Warn when a command names a path that does not exist](IDEAS.md#warn-when-a-command-names-a-path-that-does-not-exist).

### Warning about answers that are likely wrong

Nothing from this thread is in the product. Three signals were measured as a warning on `fm` answers: disagreement between sampled answers, command shape, and whether a check had retried the answer. Each one warned on too many correct answers or reached too few wrong ones.

| Experiment | What was tried | Test | What happened |
| --- | --- | --- | --- |
| [2026-12-22: Sampled answers](2026-12-22-sampled-answers/README.md) | Five sampled answers from `fm` without `--greedy`, used as a majority vote (self-consistency) or as a confidence warning when the samples disagree with the greedy answer | `failed`, `fresh-confirmation` | The vote changed correct answers by plus one and minus one on two sets of 150. The warning failed confirmation with 12 of 32 warnings on correct answers. Don't repeat exact-text agreement on five default samples. |
| [2026-12-22: Structural wrongness note](2026-12-22-structural-wrongness-note/README.md) | A literal command-shape warning for pipes, redirections, `&&` or `;`, and a separate warning when a check had retried the answer | `failed`, `development` | Shape warned on too many correct answers, and retry reached too few wrong answers. Both signals were dropped for `fm`, and no note was built. Remeasure any signal on each different model. |

### Cookbook examples

Nothing from this thread is in the product. Hiding destructive examples did not raise accuracy. A diagnostic then found that the largest group of stable wrong answers had a useful example in the prompt and ignored it, which led to the [stronger local model](#a-stronger-local-model) thread.

| Experiment | What was tried | Test | What happened |
| --- | --- | --- | --- |
| [2026-12-22: Hide destructive examples](2026-12-22-hide-destructive-examples/README.md) | Built-in cookbook commands classified as destructive were hidden when request intent was `keeps`, with intent read before example selection | `failed`, `development` | The corrected broad gate failed and the focused gate passed. App unchanged. Retry only with process-safe fresh confirmation and better intent alignment. |
| [2026-12-22: Stable wrong answers](2026-12-22-stable-wrong-answers/README.md) | Five samples per wrong answer, then full-cookbook classification as no relevant entry, relevant but unselected, or selected but ignored | `passed`, `development` | A diagnostic with no change to ship. Selected but ignored was largest. Coverage gaps were concentrated in missing `git -C`; no app or cookbook change was made. |

### Evidence from real use

No experiment has run in this thread. Every test set so far was written by an agent.

Not tested yet:

- [Keep a local log of what happened to each suggestion](IDEAS.md#keep-a-local-log-of-what-happened-to-each-suggestion).

## Ideas dropped before this log

These ideas were tested and dropped before this log began, so they have no records here. Check them too before you propose an experiment:

- [Ideas for raising the accuracy of `fm`](../TRD.md#raising-its-accuracy), such as a second pass where `fm` checks its own answer, smarter example matching, sentence embeddings and command descriptions.
- [A word list for recognizing requests to delete something](../TRD.md#comparing-the-command-with-the-request).
- [Using `fm` to detect secrets](../TRD.md#calling-it).

If you test one of them again, add a record here and link it from that list.
