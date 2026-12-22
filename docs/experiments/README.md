# Experiment log

This log records what we tried, the evidence we gathered, the outcome, and the conditions that would justify another attempt. A negative result describes the evidence available at the time; it is not a claim that the approach is permanently impossible.

## Recording policy

- Create one record per hypothesis, named `YYYY-MM-DD-short-hypothesis.md`. Use the experiment date, not the date the record was written, and add new rows at the top of the index so it stays newest first.
- Copy [the template](TEMPLATE.md). Keep every required metadata key and section, replacing prompts with evidence rather than deleting headings.
- Use one outcome: `retained`, `not-retained`, `inconclusive`, or `blocked`.
- Identify the evidence level: `exploratory`, `development`, `fresh-confirmation`, or `production`. Do not present development evidence as confirmation or production evidence.
- Include all required metadata keys: `experiment_date`, `documented_date`, `agent`, `model`, `model_id`, `provider`, `provider_id`, `baseline`, `outcome_revision`, `outcome`, and `evidence`. Use literal `unknown` when provenance is unavailable; do not guess.
- Include these sections: Question, Hypothesis, What we changed, Evaluation, Results, What worked, What did not work, Limitations, Recommendation, Revisit when, Reproduction, and Provenance.
- Link the exact baseline, candidate when applicable, and outcome commits, plus durable evaluation instructions or evidence. Keep generated outputs, private mappings, grades, and telemetry out of git unless they have explicitly been approved for publication.
- Report sample sizes and baseline-versus-variant results. Grade harmful outcomes separately from ordinary semantic mismatches, including harmful outcomes that are otherwise semantically correct.
- State the retention rule before interpreting the result. Distinguish fixes, regressions, newly harmful outcomes, retries, and operational costs.
- Avoid unsupported general claims. Say what the current sets, environment, and model establish, what they cannot establish, and the concrete technical or model-capability changes that would justify revisiting the hypothesis.

## Index

| Experiment | Outcome | Evidence | Recommendation |
| --- | --- | --- | --- |
| [2026-12-20: Semantic command repair](2026-12-20-semantic-command-repair.md) | `not-retained` | `development` | deprioritize the same mechanism; revisit with materially better repair or candidate generation |
