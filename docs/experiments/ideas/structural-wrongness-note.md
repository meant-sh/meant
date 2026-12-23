---
status: rejected
shipped_in: none
---

# Warn on command shape or on a retried answer

Show a note beside an answer that is likely wrong, using two signals that need no model call: a literal command-shape warning for pipes, redirections, `&&` or `;`, and a warning when a check had retried the answer.

## Where it stands

Rejected for `fm`. Shape warned on too many correct answers, and retry reached too few wrong ones. No note was built. Remeasure any signal on each different model.

## History

- 2026-12-22. [Run](../2026-12-22-structural-wrongness-note/README.md) on 300 saved `fm` answers, 89 of them wrong. The shape warning put 40 of its 74 warnings on wrong answers. The retry warning put 11 of 15 on wrong answers and reached 11 of the 89. Both failed the rule set before the run.
- 2026-12-22. The owner accepted the recommendation to drop both signals for `fm`.

## Models and agents

Each row is one run or one later assessment. The tested model wrote the commands that were measured. The agent ran the work and judged the results.

| Date | Step | Model tested | Agent, model and provider | Outcome |
| --- | --- | --- | --- | --- |
| 2026-12-22 | [Structural wrongness note](../2026-12-22-structural-wrongness-note/README.md) | AFM 3 Core Advanced, through `fm` | Ran and assessed by OpenCode with Kimi K3.1 Pro, hosted by Together AI | `failed` |

## Try again when

See [Revisit when](../2026-12-22-structural-wrongness-note/README.md#revisit-when) in the run's record.
