---
status: rejected
shipped_in: none
---

# Check the command against the request and retry

Check an `fm` command against the request for search scope, preview-only requests, `git reset` mode, overwriting and exact names or counts, and ask `fm` once more when a check finds a problem.

## Where it stands

Rejected. The checks flagged almost none of the wrong answers. Don't repeat the same checks and retry.

## History

- 2026-12-20. [Run](../2026-12-20-semantic-command-repair/README.md) on 150 new requests, of which the baseline got 77 wrong. The change fixed none of them, and the checks flagged one. It failed the rule set before the run. The change was removed and the comparison harness was kept.

## Models and agents

Each row is one run or one later assessment. The tested model wrote the commands that were measured. The agent ran the work and judged the results.

| Date | Step | Model tested | Agent, model and provider | Outcome |
| --- | --- | --- | --- | --- |
| 2026-12-22 | [Semantic command repair](../2026-12-20-semantic-command-repair/README.md) | AFM 3 Core Advanced, through `fm` | Ran and assessed by OpenCode with Kimi K3.1 Pro, hosted by Together AI | `failed` |

## Try again when

See [Revisit when](../2026-12-20-semantic-command-repair/README.md#revisit-when) in the run's record.
