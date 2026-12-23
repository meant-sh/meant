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

Each row is one run or one later assessment of a run. The tested model wrote the commands that were measured, and the tested provider is how meant.sh reached it. The coding agent ran the work and judged the results, using its own model and provider.

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22 | Run | [Semantic command repair](../2026-12-20-semantic-command-repair/README.md) | `failed` | AFM 3 Core Advanced | `fm` | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |

## Try again when

See [Revisit when](../2026-12-20-semantic-command-repair/README.md#revisit-when) in the run's record.
