---
description: Use when proposing, planning, repeating, running, reviewing, or recording experiments and explorations, or editing docs/experiments Markdown records and the experiment index
globs: 'docs/experiments/**/*.md'
alwaysApply: false
paths:
  - 'docs/experiments/**/*.md'
---

# Recording experiments

- Before proposing or repeating an experiment, use the [record-experiment skill](../skills/record-experiment/SKILL.md) and check [prior records](../../docs/experiments/README.md#index).
- Before completing an experiment or exploration, add a dated record in its own directory, copied from [the template](../../docs/experiments/TEMPLATE/README.md), and update [the index](../../docs/experiments/README.md#index). Include agent, model, and provider provenance and concrete revisit conditions. Name the provider and model that were tested separately from the ones that recorded the experiment.
- Before you set a retention rule, judge results, or recommend shipping or dropping a change, use the [evaluate-experiment skill](../skills/evaluate-experiment/SKILL.md).
- Start each record with the "At a glance" table and a summary of the result, and explain why the result came out as it did.
- Keep the detailed workflow in the skill, the record format in the template, and the frontmatter keys in [recording an experiment](../../docs/experiments/RECORDING.md#when-you-fill-in-the-frontmatter). Do not duplicate any of them in documentation prose.
