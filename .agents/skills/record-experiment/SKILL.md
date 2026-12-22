---
name: record-experiment
description: Use when proposing, planning, repeating, running, reviewing, or recording experiments or explorations involving models, prompts, cookbooks, retrieval, matching, validation, accuracy, safety, or evaluation
---

# Record an experiment

## Overview

Start with the [experiment log](../../../docs/experiments/README.md). Preserve the evidence and provenance of each attempt in a durable record. Limit conclusions to the cases, revisions, environment, models, and providers tested.

The [scoped rule](../../rules/recording-experiments.md) applies to experiment records and the index.

## Quick reference

### Before proposing an experiment

1. Search the [index](../../../docs/experiments/README.md#index), then read relevant full records.
2. Identify what would change and link earlier attempts.
3. Do not repeat an unchanged `not-retained` mechanism unless a recorded revisit condition is satisfied.

### Before running

State the question, hypothesis, fixed baseline, evaluation, retention rule, and evidence level: `exploratory`, `development`, `fresh-confirmation`, or `production`. Set the retention rule before seeing results. When testing rules or prompts, use independently authored and blinded cases. Grade harmful outcomes separately from ordinary mismatches, including harmful outcomes that are otherwise semantically correct.

### When recording

1. Copy [the template](../../../docs/experiments/TEMPLATE.md) to `docs/experiments/YYYY-MM-DD-short-hypothesis.md`. Use the experiment date and create one record for each attempt at a hypothesis. Replace every prompt with evidence without deleting metadata keys or headings. For a reattempt, create a new record and link earlier attempts.
2. Fill every metadata key. Include experiment and documentation dates, exact agent, model name and ID, and provider name and ID. Add bare `agent_url`, `model_url`, and `provider_url` values for stable official pages when available. Use one `model_url` for the model name and model ID. GitHub auto-links bare URLs in frontmatter. Do not add a second Markdown metadata section for links. Include baseline, candidate when applicable, and outcome revisions. Set the evidence level and one outcome: `retained`, `not-retained`, `inconclusive`, or `blocked`.
3. Record sample sizes, baseline-versus-variant results, fixes, regressions, ordinary and harmful outcomes, newly harmful outcomes, retries, operational costs, what worked and did not, limitations, recommendation, concrete revisit conditions, reproduction, and provenance.
4. Link exact revisions and durable evaluation instructions or evidence. Use literal `unknown` instead of guessing. Keep generated outputs, private mappings, grades, and telemetry out of git unless explicitly approved for publication.

### Before finishing

Add the new record at the top of the index so it stays newest first. Check exact values and links. Distinguish development, fresh-confirmation, and production evidence. State what the current evidence does and does not establish. Do not make unsupported general or permanent impossibility claims.

## Common mistakes

| Mistake | Correction |
| --- | --- |
| Searching the repository or history before the log | Start with the index and relevant full records. |
| Replacing a prior record for a reattempt | Add a dated record and link the attempt chain. |
| Finishing with only a chat summary | Save the record and update the index before completion. |
| Treating development evidence as confirmation or a general result | Label the evidence level and scope the claim. |
| Guessing missing provenance | Enter `unknown`. |
