---
status: unknown
outcome: unknown
evidence: unknown
experiment_date: unknown
documented_date: unknown
tags: unknown
related: unknown
thread: unknown
follow_up: unknown
tested_provider: unknown
tested_model: unknown
tested_os: unknown
tested_hardware: unknown
baseline: unknown
candidate: unknown
outcome_revision: unknown
agent: unknown
agent_url: unknown
model: unknown
model_id: unknown
model_url: unknown
provider: unknown
provider_url: unknown
provider_id: unknown
---

# Experiment title

## Summary

Write this last, in five sentences or fewer. Say what was tried, what happened with the main numbers, what you recommended, what the owner decided, and when to try again. A reader who stops here should know the result.

## Question and hypothesis

What improvement was intended, and which observable problem was the experiment meant to change? Ask the question in one plain sentence.

Why was the proposed mechanism plausible? State the expected causal path from the change to the measured outcome, including important alternatives.

## What we changed

Describe the mechanism, scope, relevant commits, and what stayed unchanged. Link a comparison from the baseline to the candidate so the reader can see the whole change. Distinguish implementation correctness from evidence that the intended outcome improved.

## How we tested it

Record the datasets and sample sizes, how their authors were independent of the implementation, and whether cases were development or fresh confirmation. Describe blinding, randomization, baseline freezing, reference commands, semantic grading, and separate harmful grading. Include the model, provider, decoding settings, hardware or operating environment, and safety controls. State the retention rule before the results. See [how to set the rule](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run).

## Results

Report baseline versus variant with sample sizes: correct outcomes, wrong-to-correct fixes, correct-to-wrong regressions, ordinary mismatches, harmful mistakes, harmful mistakes the change removed, and newly harmful outcomes. Include retries, latency or other operational costs, and relevant raw-output differences. Preserve exact counts and identify the evidence level. Do not infer a general score.

Give each number once, in a table. Use the text around the table for what the table cannot show. Name failed retention gates.

Show at least one real case: the request, the reference command, and what each side returned.

Link the per-case results table. See [how to save per-case results](../RECORDING.md#when-you-save-per-case-results).

## Reassessments

For a new experiment, write `none`. If evaluation rules change later, replace this with dated reassessments. Do not change the original outcome. See [when evaluation rules change](../../../.agents/skills/record-experiment/SKILL.md#when-evaluation-rules-change).

## What we learned

Explain why the result came out this way. Break the baseline's wrong answers down by kind, and say which of them the change could have reached. This tells the next person where a fix could come from.

Which expected effects were absent or harmful? Explain observed no-ops, false alarms, regressions, or inconclusive measurements without overstating their scope.

Which parts of the implementation, evaluation process, safety controls, or outcomes are supported by the evidence and worth retaining? Say what should be reused.

## Limits

What can this evidence not establish? Cover dataset and grading limits, environment and model coverage, missing confirmation, observability gaps, and statistical uncertainty.

## Revisit when

Say what should not be repeated unchanged. Then list concrete technical, evidence, model-capability, provider, or decoding changes that would justify another attempt. A negative result is current evidence, not a permanent impossibility claim.

## Reproduce it

Provide the exact setup and commands, fixed revisions, dataset locations, and artifact-retention or privacy rules. Link durable instructions and identify ignored local artifacts without committing them.

## Provenance

Say who did what: who wrote the cases, who graded them, what was withheld from authors or graders, and who added anything to this record later. Keep all structured metadata in the frontmatter and do not repeat it here. See [how to fill in the frontmatter](../RECORDING.md#when-you-fill-in-the-frontmatter).
