---
status: rejected
shipped_in: none
---

# Vote among sampled answers, or warn when they disagree

Ask `fm` for five sampled answers without `--greedy`. Use them as a majority vote (self-consistency), or as a confidence warning when the samples disagree with the greedy answer.

## Where it stands

Rejected. The vote did not beat the greedy answer, and the warning failed on fresh cases. Don't repeat exact-text agreement on five default samples.

## History

- 2026-12-22. [Run](../2026-12-22-sampled-answers/README.md) on two sets of 150 requests. With the vote, correct answers went from 108 to 109 on the development set and from 103 to 102 on the confirmation set. The warning passed on the development set by one case, then failed on the confirmation set, where 12 of 32 warnings landed on correct answers. Neither use was added.

## Models and agents

Each row is one run or one later assessment of a run. The tested model wrote the commands that were measured, and the tested provider is how meant.sh reached it. The coding agent ran the work and judged the results, using its own model and provider.

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22 | Run | [Sampled answers: a vote and a disagreement warning](../2026-12-22-sampled-answers/README.md) | `failed` | AFM 3 Core Advanced | `fm` | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |

## Try again when

See [Revisit when](../2026-12-22-sampled-answers/README.md#revisit-when) in the run's record.
