# Recording an experiment

This page says where things go in the [experiment log](README.md) and what to write in them. The [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md) has the steps for running and recording an experiment. The [scoped rule](../../.agents/rules/recording-experiments.md) applies to every page in the log.

## How the log is organized

The log has two kinds of page:

- An idea page, in `ideas/`. An idea is one change we could make to the product. Its page holds the status, a dated history and what comes next. There is one page for each idea, whether or not it has been tested.
- A run record, in a directory named `YYYY-MM-DD-short-hypothesis` after the day the run happened. It holds the evidence for one test run: what was changed, how it was tested, the results and what we learned.

Status belongs to the idea. A run record has no status. It links to its idea, and the idea's history links back to it.

## When you add an idea

1. Copy the [idea template](ideas/TEMPLATE.md) to `ideas/short-name.md`.
2. Set `status` to one of the [idea status values](#idea-status-values). A new idea is `untested`.
3. Add a row for it to the [index](README.md#index), under its status.

## When you add a run

Each run has its own directory. The record is the `README.md` inside it, so GitHub shows the record when you open the directory. Other committed files for the run go in the same directory, such as its per-case results.

1. Copy the [template directory](TEMPLATE/README.md):

   ```sh
   cp -R docs/experiments/TEMPLATE docs/experiments/YYYY-MM-DD-short-hypothesis
   ```

2. Set `idea` in the frontmatter to the idea's page. If the idea has no page yet, [add one](#when-you-add-an-idea).
3. Add a line for the run to the History of the idea's page, with a link to the record, the main counts and whether the run met its rule.
4. Add a row for the run to the "Models and agents" table on the idea's page. Each value has its own column. Copy the tested model and provider, and the agent, model and provider, from the record's frontmatter. See the [idea template](ideas/TEMPLATE.md).
5. Update the idea's "Where it stands" and "Next" sections.

For a reattempt, add another dated directory for the same idea. Don't replace the earlier record.

## When the owner decides

1. Add a dated line to the History of the idea's page that says what the owner decided.
2. Set the idea's `status`. Set `shipped_in` to the full commit hash when the change is in the code, and `none` until then.
3. Move the idea's row in the [index](README.md#index) to the table for its new status, and rewrite its last cell.

Set a status to `approved`, `shipped` or `rejected` only after the owner has said so. A decision to keep working toward shipping is not an approval. The idea stays `testing`.

## When you update the index

The [index](README.md#index) has one table for each group of statuses. Each idea has one row, with a link to its page.

- Write the "What it is" cell with the words someone proposing the same idea would search for.
- Keep "Rejected" newest first, by the date of the decision.
- Keep "Not tested yet" in the order we would run the ideas.

After a new run or a later assessment, rewrite the idea's last cell if where it stands has changed.

## When you fill in the frontmatter

Each run record starts with YAML frontmatter. Fill every key. Write `unknown` instead of guessing, and `none` where a key does not apply.

| Key | What to write |
| --- | --- |
| `idea` | The file name of the idea's page in `ideas/`, without `.md`, such as `stronger-local-model`. |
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
| `outcome_revision` | The full commit hash where this run's change landed or was removed. Write the baseline hash when nothing changed. |
| `assessments` | A list with one entry for each time the results were assessed, oldest first. See [when you record an assessment](#when-you-record-an-assessment). |

### When you record an assessment

An assessment applies a rule to the experiment's results and gives an outcome. Every record has at least one, made when the experiment was recorded. If evaluation rules change later, the same saved results can be assessed again under the revised rule. A different coding agent, model and provider can make each assessment.

Add one entry to the `assessments` list for each assessment. Put new entries at the end, and never change or remove an earlier entry. No entry is the final word. The last entry is the latest assessment, and the earlier ones stay as its history.

| Key in an entry | What to write |
| --- | --- |
| `date` | The day of the assessment, as `YYYY-MM-DD`. For a later assessment, use the same date in the heading of its subsection under "Later assessments". |
| `outcome` | One of the [outcome values](#outcome-values). |
| `rule` | For the first assessment, `set before the run`. For a later one, a short name for the general rule that was applied, such as `bounded-harm tradeoff`. |
| `rule_revision` | The full commit hash of the revision that defines a general rule. Write `none` for a rule that was set before the run, because the record's "How we tested it" section states it. |
| `agent`, `agent_url` | The coding agent that made the assessment. For the first entry, this is the agent that ran and recorded the experiment. |
| `model`, `model_id`, `model_url` | The model that agent used. This is not the model that was tested. |
| `provider`, `provider_url`, `provider_id` | Where that agent's model was hosted. |

An entry has no `tested_` keys. Every assessment uses the same saved answers and grades, so the tested provider, model, operating system and hardware are at the top level. A new model run needs a new record.

Use bare URLs of stable official pages for `agent_url`, `model_url` and `provider_url`. GitHub auto-links bare URLs in frontmatter. Keep exact names and IDs plain. Use one `model_url` for the model name and model ID. Set a URL key to `unknown` when no stable official page is available. Don't add a second Markdown section for metadata or links.

For an Anthropic model such as Opus 4.6, use `model_url: https://www.anthropic.com/claude/opus`.

This record was assessed twice, by different agents:

```yaml
assessments:
  - date: 2026-12-22
    outcome: failed
    rule: set before the run
    rule_revision: none
    agent: Claude Code
    agent_url: https://www.anthropic.com/claude-code
    model: Claude Fable 5.2
    model_id: claude-fable-5-2
    model_url: https://www.anthropic.com/claude/fable
    provider: Anthropic
    provider_url: https://www.anthropic.com/
    provider_id: anthropic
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

Keep the reasoning for a later assessment in its dated subsection of the record: the evidence, the rationale, the recommendation and the owner's decision. Don't repeat the agent, model or provider there.

Add a line for the assessment to the History of the idea's page, with the rule, the outcome, and the agent and model that made it. Add a row for it to the page's "Models and agents" table too.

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

Status and outcome answer different questions. An idea's status says whether the owner approved the change for the product, and whether it is built yet. An outcome says what one assessment of one run found. They usually agree, but not always. The owner can approve a change whose run failed its rule, and a change that passed can be removed later.

When the status and the latest outcome disagree, say why on the idea's page. For example, write that the owner chose to ship the change although the harm rule failed.

### Idea status values

- `untested`: nobody has run it. Listed under "Not tested yet".
- `testing`: it has at least one run, and the owner has not approved or rejected it. Listed under "Still being tested".
- `approved`: the owner approved the change for the product, and it is not in the code yet. Listed under "Approved for the product".
- `shipped`: the owner approved the change, and it is in the code at the commit in `shipped_in`. Listed under "Approved for the product".
- `rejected`: it was tested, and the owner did not approve it on that evidence. Listed under "Rejected". A rejected idea can be tried again when one of its revisit conditions is met.

If a shipped change is removed later, set the idea's status to `rejected`, set `shipped_in` to `none`, and add a line to its History. Don't change any outcome.

A diagnostic that has no change to approve is not an idea. Record it as a run of the idea it informs.

### Outcome values

- `passed`: the result met the rule that the assessment applied.
- `failed`: the result did not meet that rule.
- `inconclusive`: the evidence could not decide either way.
- `blocked`: something stopped the experiment before it gave a result, such as a failed safety gate or a missing tool. Only a first assessment can be `blocked`.

### Evidence levels

- `exploratory`: an informal look, without a retention rule or independently written cases.
- `development`: independently written cases that were used while the change was being worked on. They can show that a change does not help. They cannot confirm that it does.
- `fresh-confirmation`: new independently written cases that nobody working on the change has seen, scored once.
- `production`: results from real use.
