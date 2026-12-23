---
status: rejected
shipped_in: none
---

# Hide destructive examples from non-destructive requests

Hide built-in cookbook commands classified as destructive when the request's intent is `keeps`, with intent read before example selection.

## Where it stands

Rejected. Correct and harmful answers each moved by one on development cases, which confirms nothing. No app change was kept.

## History

- 2026-12-22. [Run](../2026-12-22-hide-destructive-examples/README.md) on 200 requests. Correct answers went from 79 to 80, and harmful ones from 16 to 15, with none newly harmful. The broad rule failed and the focused rule passed, so the run failed overall. No app change was kept.

## Models and agents

Each row is one run or one later assessment of a run. The tested model wrote the commands that were measured, and the tested provider is how meant.sh reached it. The coding agent ran the work and judged the results, using its own model and provider.

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22 | Run | [Hide destructive examples from non-destructive requests](../2026-12-22-hide-destructive-examples/README.md) | `failed` | AFM 3 Core Advanced | `fm` | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |

## Try again when

See [Revisit when](../2026-12-22-hide-destructive-examples/README.md#revisit-when) in the run's record.
