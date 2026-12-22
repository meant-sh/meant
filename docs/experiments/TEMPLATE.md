---
experiment_date: unknown
documented_date: unknown
agent: unknown
agent_url: unknown
model: unknown
model_id: unknown
model_url: unknown
provider: unknown
provider_url: unknown
provider_id: unknown
baseline: unknown
outcome_revision: unknown
outcome: unknown
evidence: unknown
---

# Experiment title

## Question

What improvement was intended, and which observable problem was the experiment meant to change?

## Hypothesis

Why was the proposed mechanism plausible? State the expected causal path from the change to the measured outcome, including important alternatives.

## What we changed

Describe the mechanism, scope, relevant commits, and what stayed unchanged. Distinguish implementation correctness from evidence that the intended outcome improved.

## Evaluation

Record the datasets and sample sizes, how their authors were independent of the implementation, and whether cases were development or fresh confirmation. Describe blinding, randomization, baseline freezing, reference commands, semantic grading, and separate harmful grading. Include the model, provider, decoding settings, hardware or operating environment, safety controls, and exact commands. State the retention rule before the results.

## Results

Report baseline versus variant with sample sizes: correct outcomes, wrong-to-correct fixes, correct-to-wrong regressions, ordinary mismatches, harmful mistakes, and newly harmful outcomes. Include retries, latency or other operational costs, and relevant raw-output differences. Preserve exact counts and identify the evidence level; do not infer a general score.

## What worked

Which parts of the implementation, evaluation process, safety controls, or outcomes are supported by the evidence and worth retaining?

## What did not work

Which expected effects were absent or harmful? Name failed retention gates and explain observed no-ops, false alarms, regressions, or inconclusive measurements without overstating their scope.

## Limitations

What can this evidence not establish? Cover dataset and grading limits, environment and model coverage, missing confirmation, observability gaps, and statistical uncertainty.

## Recommendation

Give the present best judgment: retain, remove, block, or investigate further. Say what should be reused and what should not be repeated unchanged.

## Revisit when

List concrete technical, evidence, model-capability, provider, or decoding changes that would justify another attempt. A negative result is current evidence, not a permanent impossibility claim.

## Reproduction

Provide the exact setup and commands, fixed revisions, dataset locations, and artifact-retention or privacy rules. Link durable instructions and identify ignored local artifacts without committing them.

## Provenance

Keep all structured metadata in YAML frontmatter. Add bare `agent_url`, `model_url`, and `provider_url` values for stable official pages when available. GitHub auto-links bare URLs in frontmatter. Keep exact names and IDs plain. Use one `model_url` for the model name and model ID. Set a URL key to `unknown` when no stable official page is available. Do not repeat structured metadata in the Provenance section.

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

Use the Provenance section for narrative details such as subagent independence and information withheld from authors or graders.
