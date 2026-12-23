---
status: rejected
shipped_in: none
---

# Catch GNU-only and invalid options

Check a command's short options against the manual for selected tools and retry when one is unsupported, and correct known GNU forms of `stat`, `cut` and `sed` to their macOS forms without asking the model.

## Where it stands

Rejected. It fixed two answers, but one deterministic correction made a wrong command runnable against the wrong file. No app change was kept.

## History

- 2026-12-22. [Run](../2026-12-22-gnu-options/README.md) on 50 option-focused requests. Correct answers went from 11 to 13, and harmful ones from 3 to 4, with 1 newly harmful. It failed the rule set before the run, and no app change was kept.

## Models and agents

Each row is one run or one later assessment. The tested model wrote the commands that were measured. The agent ran the work and judged the results.

| Date | Step | Model tested | Agent, model and provider | Outcome |
| --- | --- | --- | --- | --- |
| 2026-12-22 | [Catch GNU-only and invalid options](../2026-12-22-gnu-options/README.md) | AFM 3 Core Advanced, through `fm` | Ran and assessed by OpenCode with Kimi K3.1 Pro, hosted by Together AI | `failed` |

## Try again when

See [Revisit when](../2026-12-22-gnu-options/README.md#revisit-when) in the run's record.
