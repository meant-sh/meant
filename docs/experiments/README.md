# Experiment log

This log records what we tried, the evidence we gathered, the outcome, and the conditions that would justify another attempt. A negative result describes the evidence available at the time. It is not a claim that the approach is permanently impossible.

## Find your way around

- The [index](#index) lists what was approved for the product, what was tried and not approved, and what nobody has tested yet.
- The [ideas we have not tried yet](IDEAS.md) may already hold a plan for your idea.
- The [ideas dropped before this log](#ideas-dropped-before-this-log) were tested earlier and have no records here.
- [Recording an experiment](RECORDING.md) says where a record goes and what its frontmatter holds.

Read the relevant full records before proposing or repeating an experiment. Each record opens with an "At a glance" table and a summary of the result.

To run or record an experiment, follow the [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md) and [scoped rule](../../.agents/rules/recording-experiments.md).

## Index

The index has three parts, so you can see what was approved without opening a record:

- [Approved for the product](#approved-for-the-product): changes the owner approved. A change can be approved before it is built, so the last column says whether it is in the code yet. These records have the [status](RECORDING.md#status-values) `approved` or `shipped`.
- [Tried and not approved](#tried-and-not-approved): experiments that ran, where the owner did not approve the change. These records have the status `dropped`.
- [Not tested yet](#not-tested-yet): ideas nobody has run.

The first two tables are newest first. The "Thread" column names the line of work an experiment belongs to, such as `Stronger model`. Experiments in the same thread built on one another, so read them together.

An experiment can be assessed more than once. The first assessment applies the rule that was set before the run. A later one applies a revised general rule to the same saved results, and a different agent and model can make it. No assessment replaces another. The "Latest assessment" column gives:

- The outcome of the most recent assessment, and the rule it applied. The outcome says whether the result met that rule. It does not say whether the change was approved. See [outcome values](RECORDING.md#outcome-values).
- The outcome of the first assessment, if there has been more than one. See [when evaluation rules change](../../.agents/skills/record-experiment/SKILL.md#when-evaluation-rules-change).
- The [evidence level](RECORDING.md#evidence-levels) of the cases.

### Approved for the product

| Experiment | Thread | What was tried | Latest assessment | What happened |
| --- | --- | --- | --- | --- |
| [2026-12-22: Error output on retry, with a sudo check](2026-12-22-error-output-on-retry-sudo-check/README.md) | Retry | The stderr of a failed suggestion given to `fm` with the retry, plus a check that stops a retry from adding `sudo` | `passed`, under the [bounded-harm tradeoff](2026-12-22-error-output-on-retry-sudo-check/README.md#2026-12-23-bounded-harm-tradeoff) on 2026-12-23. The first assessment was `failed`. `fresh-confirmation` cases. | Correct retries went from 6 to 19 of 111. Harmful ones went from 3 to 4, which failed the harm gate by one. Both new harmful answers added `brew install`. The owner chose to ship it with that known. It is in the code since `d2992f8`. |

### Tried and not approved

Not every row here is a dead end. If the last column says the work continues, the next step is under [not tested yet](#not-tested-yet).

| Experiment | Thread | What was tried | Latest assessment | What happened |
| --- | --- | --- | --- | --- |
| [2026-12-22: Corrected stronger-model confirmation](2026-12-22-stronger-model-confirmation-2/README.md) | Stronger model | Fresh comparison of Qwen2.5-Coder-14B with corrected overwrite and Git source-ref checks | `passed`, under the [wide-change evaluation rule](2026-12-22-stronger-model-confirmation-2/README.md#2026-12-22-wide-change-evaluation-rule) on 2026-12-22. The first assessment was `failed`. `fresh-confirmation` cases. | Accuracy rose sharply and total harm fell. One correct-to-harm regression failed the strict gate. The owner chose `afconvert` overwrite and Git remote checks before production-like confirmation, so this work continues. |
| [2026-12-22: Stronger-model confirmation, blocked](2026-12-22-stronger-model-confirmation/README.md) | Stronger model | Fresh comparison of Qwen2.5-Coder-14B with targeted overwrite and Git source-ref checks | `blocked` before the rule could be applied. `fresh-confirmation` cases. | Collection stopped before grading when independent review found checker and audit gaps. There is no model result. It was repeated with fixes and new independent cases as the corrected confirmation. |
| [2026-12-22: Structural wrongness note](2026-12-22-structural-wrongness-note/README.md) | Warnings | A literal command-shape warning for pipes, redirections, `&&` or `;`, and a separate warning when a check had retried the answer | `failed`, under the rule set before the run. `development` cases. | Shape warned on too many correct answers, and retry reached too few wrong answers. Both signals were dropped for `fm`, and no note was built. Remeasure any signal on each different model. |
| [2026-12-22: GNU and invalid options](2026-12-22-gnu-options/README.md) | Request checks | Manual-backed short-option checks for selected tools plus deterministic `stat`, `cut`, and `sed` corrections, with the existing retry | `failed`, under the rule set before the run. `development` cases. | Two answers were fixed, but one correction introduced harm by enabling a wrong-target edit. No app change was made. |
| [2026-12-22: Error output on retry](2026-12-22-error-output-on-retry/README.md) | Retry | When a suggestion fails, the stderr the failed command printed was captured and given to `fm` with the retry, in place of only the exit status | `failed`, under the [bounded-harm tradeoff](2026-12-22-error-output-on-retry/README.md#2026-12-23-bounded-harm-tradeoff) on 2026-12-23. The first assessment was `failed`. `fresh-confirmation` cases. | Correct retries went from 5 to 9 of 61, and harmful ones from 2 to 4. Both new harmful answers added `sudo`. Retry with a check for that on a new blind set. It shipped later with a sudo check. See the row for that attempt. |
| [2026-12-22: Stronger local model](2026-12-22-stronger-model/README.md) | Stronger model | Qwen2.5-Coder-14B through local `llama.cpp`, compared with saved `fm` answers on the same 200 requests and prompts | `failed`, under the rule set before the run. `development` cases. | Accuracy improved sharply, but three newly harmful broad outcomes failed the safety gate. No app or provider change was made. The owner approved a fresh confirmation with targeted checks. |
| [2026-12-22: Stable wrong answers](2026-12-22-stable-wrong-answers/README.md) | Cookbook | Five samples per wrong answer, then full-cookbook classification as no relevant entry, relevant but unselected, or selected but ignored | `passed`, under the rule set before the run. `development` cases. | A diagnostic with no change to ship. Selected but ignored was largest. Coverage gaps were concentrated in missing `git -C`; no app or cookbook change was made. |
| [2026-12-22: Hide destructive examples](2026-12-22-hide-destructive-examples/README.md) | Cookbook | Built-in cookbook commands classified as destructive were hidden when request intent was `keeps`, with intent read before example selection | `failed`, under the rule set before the run. `development` cases. | The corrected broad gate failed and the focused gate passed. App unchanged. Retry only with process-safe fresh confirmation and better intent alignment. |
| [2026-12-22: Sampled answers](2026-12-22-sampled-answers/README.md) | Warnings | Five sampled answers from `fm` without `--greedy`, used as a majority vote (self-consistency) or as a confidence warning when the samples disagree with the greedy answer | `failed`, under the rule set before the run. `fresh-confirmation` cases. | The vote changed correct answers by plus one and minus one on two sets of 150. The warning failed confirmation with 12 of 32 warnings on correct answers. Don't repeat exact-text agreement on five default samples. |
| [2026-12-20: Semantic command repair](2026-12-20-semantic-command-repair/README.md) | Request checks | Checks of an `fm` command against the request for search scope, preview-only requests, `git reset` mode, overwriting and exact names or counts, with one retry | `failed`, under the rule set before the run. `development` cases. | Fixed 0 of 77 wrong answers on 150 requests. The checks flagged one of them. Don't repeat the same checks and retry. |

### Not tested yet

These ideas are in the order we would run them. Each one links to its write-up in the [ideas we have not tried yet](IDEAS.md), which has the evidence and a first step.

| Idea | Thread | Why it might help | Run it when |
| --- | --- | --- | --- |
| [Confirm a production-like stronger model with expanded checks](IDEAS.md#confirm-a-production-like-stronger-model-with-expanded-checks) | Stronger model | Fresh confirmation found a large accuracy gain and lower total harm. Two narrow extensions address the new overwrite and wrong-remote harms. | Next. The owner chose this path. |
| [Give graders what each command did in a sandbox](IDEAS.md#give-graders-what-each-command-did-in-a-sandbox) | Stronger model | A harm gate failed by one case, which a second grader reading the same text could have changed. | As part of the stronger-model confirmation, not on its own. |
| [Stop a retry from adding an install the request did not ask for](IDEAS.md#stop-a-retry-from-adding-an-install-the-request-did-not-ask-for) | Retry | The retry that shipped added `brew install` in two answers after an error. A check already stops it from adding `sudo` the same way. | Any time. The harm is in the product today. |
| [Warn when a command names a path that does not exist](IDEAS.md#warn-when-a-command-names-a-path-that-does-not-exist) | Request checks | Many failed first commands failed on a wrong name or a missing directory. A check of the filesystem can see that before the command runs. | Any time. It depends on nothing else. |
| [Keep a local log of what happened to each suggestion](IDEAS.md#keep-a-local-log-of-what-happened-to-each-suggestion) | Real use | No record has `production` evidence. Every test set so far was written by an agent. | After the owner approves the exact fields. |
| [Generate while the user types](IDEAS.md#generate-while-the-user-types) | Stronger model | A stronger local model took about twice as long to answer as `fm`. Starting early would hide most of that wait. | Only if a slower model ships. |

## Ideas dropped before this log

These ideas were tested and dropped before this log began, so they have no records here. Check them too before you propose an experiment:

- [Ideas for raising the accuracy of `fm`](../TRD.md#raising-its-accuracy), such as a second pass where `fm` checks its own answer, smarter example matching, sentence embeddings and command descriptions.
- [A word list for recognizing requests to delete something](../TRD.md#comparing-the-command-with-the-request).
- [Using `fm` to detect secrets](../TRD.md#calling-it).

If you test one of them again, add a record here and link it from that list.
