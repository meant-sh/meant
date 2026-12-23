# Recording an experiment

This page says where a record goes and what to write in its frontmatter and its per-case results table. The [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md) has the steps for running and recording an experiment. The [scoped rule](../../.agents/rules/recording-experiments.md) applies to every record.

## When you add a record

Each experiment has its own directory, named `YYYY-MM-DD-short-hypothesis` after the day it ran. The record is the `README.md` inside it, so GitHub shows the record when you open the directory. Other committed files for the experiment go in the same directory, such as its per-case results.

For a new experiment, copy the [template directory](TEMPLATE/README.md):

```sh
cp -R docs/experiments/TEMPLATE docs/experiments/YYYY-MM-DD-short-hypothesis
```

For a reattempt, add another dated directory and link earlier attempts. Set `follow_up` in the earlier record to the new directory.

## When you update the index

The [index](README.md#index) groups records by [status](#status-values). `approved` and `shipped` records go under "Approved for the product". `dropped` records go under "Tried and not approved". After you add a record:

1. Add its row at the top of the table for its status, so each table stays newest first. For an `approved` or `shipped` record, end the last cell with whether the change is in the code yet, and the commit if it is. Put its thread in the "Thread" column.
2. If the record came from an idea under [not tested yet](README.md#not-tested-yet), remove that row and the idea's section in the [ideas we have not tried yet](IDEAS.md).
3. If the work continues, say so at the end of the row's last cell.

If a record's status changes later, move its row to the other table. When an `approved` change is built, update the end of its last cell. After a reassessment, put its date, outcome and a link to its dated subsection in the row's "Test" cell.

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
| `thread` | The thread the experiment belongs to. A thread is a line of work on one question, and the [index](README.md#index) shows it in the "Thread" column. Use one of the [thread names](#thread-names). |
| `follow_up` | Where this work continued: directory names of the later records that built on this one, or the `IDEAS.md#...` anchor of an untested idea. Write `none` when nothing continues it. A `dropped` record with `none` here is a dead end for now. One with a follow-up is still being pursued. |
| `tested_provider` | The provider whose answers were measured, such as `fm`. |
| `tested_model` | The exact model behind that provider. For `fm`, use the name that `fm models` prints beside `system`, such as `AFM 3 Core Advanced`. For a remote provider, use the model ID. |
| `tested_os` | The operating system the tested provider ran on, with its build, such as `macOS 27.3 (26C62)`. `sw_vers` prints both. Write `none` for a remote provider. |
| `tested_hardware` | The machine a local model ran on: model identifier, chip and memory, such as `Mac16,5, Apple M4 Max, 36 GB`. `sysctl -n hw.model machdep.cpu.brand_string hw.memsize` prints them. Write `none` for a remote provider. |
| `baseline` | The full commit hash the change was compared against. |
| `candidate` | The full commit hash of the change that was tested, or `none`. |
| `outcome_revision` | The full commit hash where the status landed, such as the commit that shipped the change or the one that removed it. For an `approved` change that is not built yet, use the commit that recorded the approval. |
| `agent`, `agent_url` | The coding agent that ran and recorded the original experiment. A later reassessment names its own agent under `reassessments`. |
| `model`, `model_id`, `model_url` | The model that agent used. This is not the model that was tested. |
| `provider`, `provider_url`, `provider_id` | Where that agent's model was hosted. |
| `reassessments` | A list with one entry for each reassessment, oldest first, or `none`. See [when you record a reassessment](#when-you-record-a-reassessment). |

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

### When you record a reassessment

A reassessment can be made by a different coding agent, model and provider than the original experiment. Add one entry to the `reassessments` list for each reassessment. Put new entries at the end, and never change or remove an earlier entry. The last entry is the latest reassessment.

The keys at the top level of the frontmatter always describe the original experiment. The same key names inside an entry describe that reassessment.

| Key in an entry | What to write |
| --- | --- |
| `date` | The day of the reassessment, as `YYYY-MM-DD`. Use the same date in the heading of its subsection under "Reassessments". |
| `outcome` | The reassessment's outcome: `passed`, `failed` or `inconclusive`. The top-level `outcome` stays as it was. |
| `rule` | A short name for the general rule that was applied, such as `bounded-harm tradeoff`. |
| `rule_revision` | The full commit hash of the revision that defines that rule. |
| `agent`, `agent_url` | The coding agent that made the reassessment. |
| `model`, `model_id`, `model_url` | The model that agent used. |
| `provider`, `provider_url`, `provider_id` | Where that agent's model was hosted. |

An entry has no `tested_` keys. A reassessment reuses the saved answers and grades, so the tested provider, model, operating system and hardware are the ones at the top level. A new model run needs a new record.

```yaml
reassessments:
  - date: 2026-12-23
    outcome: passed
    rule: bounded-harm tradeoff
    rule_revision: a223db32c6a3e495b078f4a7e285e70ad8ec68f2
    agent: OpenCode
    agent_url: https://opencode.ai/
    model: Kimi K3.1 Pro
    model_id: moonshotai/Kimi-K3.1-Pro
    model_url: https://www.together.ai/models/kimi-k3-1-pro
    provider: Together AI
    provider_url: https://www.together.ai/
    provider_id: togetherai
```

Keep the reasoning in the dated subsection of the record: the evidence, the rationale, the recommendation and the owner's decision. Don't repeat the agent, model or provider there.

### Thread names

| `thread` | Name in the index | What it covers |
| --- | --- | --- |
| `retry` | Retry | What happens when a suggested command fails and the user asks again. |
| `stronger-model` | Stronger model | Using a more capable model than `fm` to write commands. |
| `request-checks` | Request checks | Checks that compare a command with the request or with what the system supports. |
| `wrongness-warnings` | Warnings | Signals for warning the user that an answer is likely wrong. |
| `cookbook` | Cookbook | Which cookbook examples the model is shown, and whether it follows them. |
| `real-use` | Real use | Evidence from real use, not from test sets written by an agent. |

If no thread fits, add a row here.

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

Status and outcome answer different questions. Status says whether the owner approved the change for the product, and whether it is built yet. Outcome says what the test found. They usually agree, but not always. The owner can approve a change whose test failed, and a change that passed can be removed later.

### Status values

- `approved`: the owner approved the change for the product, and it is not in the code yet. The experiment may have tested an evaluation-only candidate that still has to be built.
- `shipped`: the owner approved the change, and it is in the code at the outcome revision.
- `dropped`: the experiment ran, and the owner did not approve a change from it. This includes a diagnostic that had no change to approve. A dropped change can still be pursued. Its `follow_up` key says where.
- `untested`: nobody has run it. An idea with this status has no record. It has a section in the [ideas we have not tried yet](IDEAS.md).

When the status and the outcome disagree, say why in the record's summary. For example, write that the owner chose to ship the change although the harm gate failed.

When an approved change is built, set its status to `shipped` and update `outcome_revision`. Set a status to `approved` or `shipped` only after the owner has said so. A decision to keep working toward shipping is not an approval.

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
