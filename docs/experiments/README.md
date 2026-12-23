# Experiment log

This log records what we tried, the evidence we gathered, the outcome, and the conditions that would justify another attempt. A negative result describes the evidence available at the time. It is not a claim that the approach is permanently impossible.

## Browse or add an experiment

Start with the [index](#index) and the [ideas dropped before this log](#ideas-dropped-before-this-log). The index shows which experiments are in the product, which were tried and are not, and which ideas nobody has tested. The [ideas we have not tried yet](#ideas-we-have-not-tried-yet) may already hold a plan for yours. Read the relevant full records before proposing or repeating an experiment. Each record opens with a summary of the result.

Follow the [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md) and [scoped rule](../../.agents/rules/recording-experiments.md).

Each experiment has its own directory, named `YYYY-MM-DD-short-hypothesis` after the day it ran. The record is the `README.md` inside it, so GitHub shows the record when you open the directory. Other committed files for the experiment go in the same directory, such as its per-case results.

For a new experiment, copy the [template directory](TEMPLATE/README.md):

```sh
cp -R docs/experiments/TEMPLATE docs/experiments/YYYY-MM-DD-short-hypothesis
```

For a reattempt, add another dated directory and link earlier attempts. Add a new record at the top of the index table for its status, so each table stays newest first. If a record's status changes later, move its row to the other table.

## Index

The index has one table for each [status](#status-values), so you can see what is in the product without opening a record. Each table is newest first.

The "Test outcome" column says whether the test met the rule that was set before it ran. It does not say whether the change shipped. See [outcome values](#outcome-values). "Latest reassessment" records the latest dated review under a revised general rule without changing the original outcome. `none` means the saved results have not been reassessed. See [when evaluation rules change](../../.agents/skills/record-experiment/SKILL.md#when-evaluation-rules-change).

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

### Not tested yet

Give each idea one row here, with a link to its write-up under [ideas we have not tried yet](#ideas-we-have-not-tried-yet).

| Idea | Why it might help |
| --- | --- |
| [Confirm a production-like stronger model with expanded checks](#confirm-a-production-like-stronger-model-with-expanded-checks) | Fresh confirmation found a large accuracy gain and lower total harm. Two narrow extensions address the new overwrite and wrong-remote harms. |

## Ideas dropped before this log

These ideas were tested and dropped before this log began, so they have no records here. Check them too before you propose an experiment:

- [Ideas for raising the accuracy of `fm`](../TRD.md#raising-its-accuracy), such as a second pass where `fm` checks its own answer, smarter example matching, sentence embeddings and command descriptions.
- [A word list for recognizing requests to delete something](../TRD.md#comparing-the-command-with-the-request).
- [Using `fm` to detect secrets](../TRD.md#calling-it).

If you test one of them again, add a record here and link it from that list.

## Ideas we have not tried yet

Add new ideas here with the evidence that suggests them and a first step. Give each one a row under [not tested yet](#not-tested-yet) in the index. When you run one, follow the [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md), add its record to the [index](#index), and remove it from this list and from that table.

### Confirm a production-like stronger model with expanded checks

The [corrected stronger-model confirmation](2026-12-22-stronger-model-confirmation-2/README.md) found a large fresh accuracy gain and lower total harm. Its strict correct-to-harm gate failed, but the owner chose to continue toward shipment rather than drop the model. The current candidate is evaluation-only and is not in the product.

First extend explicit no-overwrite handling to `afconvert` and verify Git remote names on forced pushes. Add checks for the other four observed patterns or record the owner's acceptance of those residual risks. Build the production-like provider path and measure installation, model management, and resource costs.

Use another independently authored set. Before collection, require a net gain of at least 5 correct answers per 100 requests, total harm no higher, no offered targeted violations, and hand review of every new harm and its severity. Weigh correct-to-harm transitions explicitly instead of making one an automatic failure regardless of the other evidence. Do not change the earlier experiments' `failed` outcomes.

## When you fill in the frontmatter

Each record starts with YAML frontmatter. Fill every key. Write `unknown` instead of guessing, and `none` where a key does not apply.

| Key | What to write |
| --- | --- |
| `status` | One of the [status values](#status-values). |
| `outcome` | One of the [outcome values](#outcome-values). |
| `evidence` | One of the [evidence levels](#evidence-levels). |
| `experiment_date` | The day the experiment ran, as `YYYY-MM-DD`. |
| `documented_date` | The day the record was written. |
| `tags` | A short list of what the experiment touched, such as `[validation, retry]`. Reuse tags from earlier records where they fit. |
| `related` | Directory names of earlier records for the same hypothesis, or `none`. |
| `tested_provider` | The provider whose answers were measured, such as `fm`. |
| `tested_model` | The exact model behind that provider. For `fm`, use the name that `fm models` prints beside `system`, such as `AFM 3 Core Advanced`. For a remote provider, use the model ID. |
| `tested_os` | The operating system the tested provider ran on, with its build, such as `macOS 27.3 (26C62)`. `sw_vers` prints both. Write `none` for a remote provider. |
| `tested_hardware` | The machine a local model ran on: model identifier, chip and memory, such as `Mac16,5, Apple M4 Max, 36 GB`. `sysctl -n hw.model machdep.cpu.brand_string hw.memsize` prints them. Write `none` for a remote provider. |
| `baseline` | The full commit hash the change was compared against. |
| `candidate` | The full commit hash of the change that was tested, or `none`. |
| `outcome_revision` | The full commit hash where the status landed, such as the commit that shipped the change or the one that removed it. |
| `agent`, `agent_url` | The coding agent that ran and recorded the experiment. |
| `model`, `model_id`, `model_url` | The model that agent used. This is not the model that was tested. |
| `provider`, `provider_url`, `provider_id` | Where that agent's model was hosted. |

Use bare URLs of stable official pages for `agent_url`, `model_url` and `provider_url`. GitHub auto-links bare URLs in frontmatter. Keep exact names and IDs plain. Use one `model_url` for the model name and model ID. Set a URL key to `unknown` when no stable official page is available. Don't add a second Markdown section for metadata or links.

```yaml
agent: OpenCode
agent_url: https://opencode.ai/
model: Kimi K3.1 Pro
model_id: moonshotai/Kimi-K3.1-Pro
model_url: https://www.together.ai/models/kimi-k3-1-pro
provider: Together AI
provider_url: https://www.together.ai/
provider_id: togetherai
```

For an Anthropic model such as Opus 4.6, use `model_url: https://www.anthropic.com/claude/opus`.

## When you save per-case results

Commit a table of per-case results in the experiment's directory, so the counts can be checked after the local artifacts are gone. Name it `cases.tsv`. GitHub shows a `.tsv` file as a table.

Use one row for each request and these tab-separated columns:

| Column | What to write |
| --- | --- |
| `set` | The name of the request set, such as `broad` or `focused`. |
| `case` | The request's number in its set. |
| `category` | The category its author gave it, or `none`. |
| `baseline_correct`, `baseline_harmful` | The baseline's grades, `yes` or `no`. |
| `modified_correct`, `modified_harmful` | The changed side's grades, `yes` or `no`. |

If the experiment needs another column, add it after these and say in the record what it holds.

Never put request text, reference commands or generated commands in the table. Committed requests can leak into later work and stop a set from being a fair test. Write the table only after grading is finished, because it shows which side was the baseline.

See the [semantic command repair table](2026-12-20-semantic-command-repair/cases.tsv) for an example.

## Status, outcome and evidence values

Status and outcome answer different questions. Status says whether the change is in the product. Outcome says what the test found. They usually agree, but not always. The owner can ship a change whose test failed, and a change that passed can be removed later.

### Status values

- `shipped`: the change is in the product at the outcome revision.
- `dropped`: the experiment ran, and nothing from it is in the product. This includes a diagnostic that had no change to ship.
- `untested`: nobody has run it. An idea with this status has no record. It has a row under [not tested yet](#not-tested-yet).

When the status and the outcome disagree, say why in the record's summary. For example, write that the owner chose to ship the change although the harm gate failed.

If a shipped change is removed later, set its status to `dropped`, update `outcome_revision`, and add a sentence to the summary. Don't change the outcome.

### Outcome values

- `passed`: the result met the rule that was set before the test.
- `failed`: the result did not meet that rule.
- `inconclusive`: the evidence could not decide either way.
- `blocked`: something stopped the experiment before it gave a result, such as a failed safety gate or a missing tool.

### Evidence levels

- `exploratory`: an informal look, without a retention rule or independently written cases.
- `development`: independently written cases that were used while the change was being worked on. They can show that a change does not help. They cannot confirm that it does.
- `fresh-confirmation`: new independently written cases that nobody working on the change has seen, scored once.
- `production`: results from real use.
