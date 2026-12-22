---
experiment_date: unknown
documented_date: unknown
agent: unknown
model: unknown
model_id: unknown
provider: unknown
provider_id: unknown
baseline: unknown
outcome_revision: unknown
outcome: unknown
evidence: unknown
---

# Experiment title

- Recording agent: Agent name or `unknown`.
- Recording model: Model name and model ID, or `unknown`.
- Recording provider: Provider name and provider ID, or `unknown`.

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

Keep YAML frontmatter values plain. GitHub does not render Markdown links inside frontmatter. Put clickable provenance in the recording bullets below the title. Link the agent, model name, model ID, and provider to stable official pages when available. Keep exact names and IDs as link text. If no stable official page is available, keep the exact plain value.

```markdown
- Recording agent: [OpenCode](https://opencode.ai/).
- Recording model: [`Kimi K3.1 Pro`](https://www.together.ai/models/kimi-k3-1-pro); model ID: [`moonshotai/Kimi-K3.1-Pro`](https://www.together.ai/models/kimi-k3-1-pro).
- Recording provider: [`Together AI`](https://www.together.ai/); provider ID: `togetherai`.
```

For an Anthropic model such as [Opus 4.6](https://www.anthropic.com/claude/opus), link the model name and model ID to the official model page.

Record the exact agent, model name and ID, provider name and ID, experiment and documentation dates, and baseline, candidate, and outcome revisions. Note any subagent independence requirements, what information was withheld from authors or graders, and use `unknown` for unavailable provenance.
