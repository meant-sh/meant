---
name: record-experiment
description: Use when proposing, planning, repeating, running, reviewing, or recording experiments or explorations involving models, prompts, cookbooks, retrieval, matching, validation, accuracy, safety, or evaluation
---

# Record an experiment

## Overview

Start with the [experiment log](../../../docs/experiments/README.md). Preserve the evidence and provenance of each attempt in a durable record. Limit conclusions to the cases, revisions, environment, models, and providers tested.

The [scoped rule](../../rules/recording-experiments.md) applies to idea pages, run records and the index.

## Quick reference

### Before proposing an experiment

1. Search the [index](../../../docs/experiments/README.md#index) and the [ideas dropped before the log](../../../docs/experiments/README.md#ideas-dropped-before-this-log). Each idea has one page in `docs/experiments/ideas/`. Read the page of each relevant idea, and its run records if the idea is close to yours.
2. Check the ideas listed under [not tested yet](../../../docs/experiments/README.md#not-tested-yet). If yours is there, start from the evidence and first step on its page.
3. Identify what would change and link earlier attempts.
4. Do not repeat an unchanged mechanism whose outcome is `failed` unless a recorded revisit condition is satisfied.

### Before running

State the question, hypothesis, fixed baseline, evaluation, retention rule, and evidence level: `exploratory`, `development`, `fresh-confirmation`, or `production`. Set the retention rule before seeing results. Follow the [evaluate-experiment skill](../evaluate-experiment/SKILL.md) to choose a rule that fits the size of the change. When testing rules or prompts, use independently authored and blinded cases. Grade harmful outcomes separately from ordinary mismatches, including harmful outcomes that are otherwise semantically correct.

Save each side's answer for every case, and the first answer as well as the final one when there is a retry. The record needs them to explain the result.

Note the test environment on the day of the run: the exact tested model, the operating system version and build, and the hardware. An update can change Apple's on-device model, so a value read later may not be the one that was tested.

### When recording

1. Find the idea's page in `docs/experiments/ideas/`, or add one from the [idea template](../../../docs/experiments/ideas/TEMPLATE.md). See [how the log is organized](../../../docs/experiments/RECORDING.md#how-the-log-is-organized). Then give the run its own directory, `docs/experiments/YYYY-MM-DD-short-hypothesis/`, and copy [the template](../../../docs/experiments/TEMPLATE/README.md) into it as `README.md`. Use the experiment date and create one directory for each attempt at a hypothesis. Keep every committed file for the experiment in that directory. Replace every prompt with evidence without deleting metadata keys or headings. For a reattempt, create a new record for the same idea. The idea's History links the attempts.
2. Fill every metadata key as described in [how to fill in the frontmatter](../../../docs/experiments/RECORDING.md#when-you-fill-in-the-frontmatter). Name the provider, model, operating system, and hardware that were tested separately from the agent, model, and provider that recorded the experiment. Include experiment and documentation dates, and baseline, candidate, and outcome revisions. Set the evidence level, and set `idea` to the idea's page. Put the outcome, and the agent, model and provider that recorded the experiment, in the first entry of `assessments`. A run record has no status. Status belongs to the idea's page: `untested`, `testing`, `approved` when it is approved and not built yet, `shipped` when it is approved and in the code, or `rejected`. Outcome says what the test found: `passed`, `failed`, `inconclusive`, or `blocked`. Don't use one to stand for the other. See [the values](../../../docs/experiments/RECORDING.md#status-outcome-and-evidence-values).
3. Record sample sizes, baseline-versus-variant results, fixes, regressions, ordinary and harmful outcomes, newly harmful outcomes, retries, operational costs, what worked and did not, limitations, concrete revisit conditions, reproduction, and provenance.
4. Explain why the result came out as it did. Break the baseline's wrong answers down by kind and say which of them the change could have reached. Show at least one real case with its request, reference command, and answers. If you read answers with the baseline labels in view to do this, say so in the record.
5. Judge the results with the [evaluate-experiment skill](../evaluate-experiment/SKILL.md). Give the owner a recommendation and ask them to decide before you set the idea's status. See [when the owner decides](../../../docs/experiments/RECORDING.md#when-the-owner-decides).
6. Write the "At a glance" table and the summary last. The table gives a link to the idea's page, the latest assessment, the main numbers, and the decision made after this run. The summary gives what was tried, the result, the recommendation, the decision, and when to try again.
7. Give each number once. Put results in a table and don't repeat them in the text around it or in other documents. Link to the record instead. The one exception is the "At a glance" table, which repeats the main correct and harmful counts from Results.
8. Link exact revisions and durable evaluation instructions or evidence. Use literal `unknown` instead of guessing. Keep generated outputs, private mappings, grades, and telemetry out of git unless explicitly approved for publication. The one exception is the per-case results table in the next step.
9. After grading is finished, commit a per-case results table as `cases.tsv` in the experiment's directory and link it from Results. See [how to save per-case results](../../../docs/experiments/RECORDING.md#when-you-save-per-case-results). Never put request text or commands in it.
10. Follow the [writing rule](../../rules/writing-docs.md). A record is read by people first.

### When evaluation rules change

Use a reassessment only to reinterpret the same saved evidence. New cases, new grades, or another model run require a new dated experiment record.

1. Keep every earlier entry in `assessments` and the original results unchanged. A reassessment adds a later assessment. It does not replace an earlier one.
2. Add a `Later assessments` section if the record does not have one. Append a dated subsection for each reassessment rather than replacing earlier ones.
3. Add an entry at the end of `assessments` in the frontmatter with the date, the outcome, the rule, and the agent, model and provider that made this assessment. They can differ from the ones in earlier entries. See [when you record an assessment](../../../docs/experiments/RECORDING.md#when-you-record-an-assessment). In the subsection, link the exact revision of the general evaluation rule. Explain why that rule fits the class of change. Do not tailor a rule to the desired result.
4. Identify the reused cases, answers, and grades. Link the per-case results and include evidence hashes where available. Recompute from those artifacts without changing them.
5. Set the reassessment outcome to `passed`, `failed`, or `inconclusive`. Use `inconclusive` when the saved evidence cannot answer part of the revised rule.
6. Give a separate recommendation and record the owner's decision. Keep the idea's `status` separate from every outcome.
7. Rewrite the "Latest assessment" row in the record's "At a glance" table. Lead with the new outcome, its rule, its date, and a link to the dated subsection. Then give the first assessment's outcome. Add a dated line to the History of the idea's page with the rule, the outcome, and the agent and model that made the assessment. Reassess comparable experiments when practical, including shipped changes.

Follow the [evaluate-experiment skill](../evaluate-experiment/SKILL.md#when-evaluation-rules-change) to judge the revised rule.

### Before finishing

Add a dated line for the run to the History of the idea's page and a row to its "Models and agents" table, and update its "Where it stands" and "Next" sections. See [when you add a run](../../../docs/experiments/RECORDING.md#when-you-add-a-run). If the idea's status changed, move its row in the index to the table for the new status. See [when you update the index](../../../docs/experiments/RECORDING.md#when-you-update-the-index). Write the row's "What it is" cell with the words someone proposing the same idea would search for. Check exact values and links. Distinguish development, fresh-confirmation, and production evidence. State what the current evidence does and does not establish. Do not make unsupported general or permanent impossibility claims.

## Common mistakes

| Mistake | Correction |
| --- | --- |
| Searching the repository or history before the log | Start with the index, then the idea's page and its run records. |
| Replacing a prior record for a reattempt | Add a dated record for the same idea, and a line for it in the idea's History. |
| Finishing with only a chat summary | Save the record, and update the idea's page and the index before completion. |
| Treating development evidence as confirmation or a general result | Label the evidence level and scope the claim. |
| Guessing missing provenance | Enter `unknown`. |
| Putting the recording agent's model where the tested model belongs | Use `tested_provider` and `tested_model` for what was measured. |
| Using the outcome to say whether a change shipped | Set `status` on the idea's page for that. A change can ship with a `failed` outcome if the owner decides so, and the summary says why. |
| Setting `shipped` for a change the owner approved that is not in the code yet | Set `approved`, and change it to `shipped` when the change is built. |
| Treating a `failed` outcome as the decision to drop a change | Use the [evaluate-experiment skill](../evaluate-experiment/SKILL.md) to make a separate recommendation, and ask the owner. |
| Reporting that a change failed without saying why | Break down the wrong answers and say which ones the change could have reached. |
| Replacing an earlier outcome when evaluation rules change | Append an entry to `assessments` and a dated subsection, and add a line to the idea's History. |
| Putting a status in a run record | Set `status` on the idea's page. A run record only links to its idea. |
| Regrading or collecting new data as a reassessment | Create a new experiment record when the evidence changes. |
