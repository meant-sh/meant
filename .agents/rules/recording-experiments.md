---
description: Use when proposing, planning, repeating, running, reviewing, or recording experiments and explorations with major changes, or editing docs/experiments Markdown idea pages, run records and the experiment index. Not for building an ordinary feature
globs: 'docs/experiments/**/*.md'
alwaysApply: false
paths:
  - 'docs/experiments/**/*.md'
---

# Recording experiments

The experiment log is for experiments with major changes, such as a different model or a new way to check or retry answers. Don't add an idea page or a run record for an ordinary feature the owner asked for, such as a new way to type a request. Put that feature's rule and any score in the [technical requirements](../../docs/TRD.md).

For an experiment with a major change:

- Before proposing or repeating an experiment, use the [record-experiment skill](../skills/record-experiment/SKILL.md) and check [prior ideas and their records](../../docs/experiments/README.md#index).
- Before completing an experiment or exploration, add a dated record in its own directory, copied from [the template](../../docs/experiments/TEMPLATE/README.md), add a dated line for it to the History of its idea's page in `docs/experiments/ideas/`, and update [the index](../../docs/experiments/README.md#index) if the idea's status changed. Include agent, model, and provider provenance and concrete revisit conditions. Name the provider and model that were tested separately from the ones that recorded the experiment.
- Before you set a retention rule, judge results, or recommend shipping or dropping a change, use the [evaluate-experiment skill](../skills/evaluate-experiment/SKILL.md).
- Start each record with the "At a glance" table and a summary of the result, and explain why the result came out as it did.
- Keep the detailed workflow in the skill, the record format in the template, the idea page format in the [idea template](../../docs/experiments/ideas/TEMPLATE.md), and the frontmatter keys in [recording an experiment](../../docs/experiments/RECORDING.md#when-you-fill-in-the-frontmatter). Do not duplicate any of them in documentation prose.
