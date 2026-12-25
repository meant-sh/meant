---
status: testing
shipped_in: none
---

# Warn when a command names a path that does not exist

Before showing a command, check whether the paths it reads from exist. If one does not, say so in the note. A check like this runs after the model answers, so the model gets nothing new.

## Where it stands

One `fresh-confirmation` run failed its rule because one warning was graded inaccurate. The useful-warning coverage and correct-answer warning gates passed. No app change was made, and the owner has not decided whether to run a corrected confirmation.

## History

- 2026-12-25. [Fresh confirmation](../2026-12-25-missing-path-warning/README.md), on 200 focused requests. There were 13 useful warnings on 22 missing-input errors, one inaccurate warning, and no warnings on correct answers. Commands and harm stayed unchanged. The run failed the zero-inaccurate-warning gate. Post-score analysis found that the packet did not establish the `HOME` mapping for that warning.

## Models and agents

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25 | Run | [Warn when a command names a missing path](../2026-12-25-missing-path-warning/README.md) | `failed` | AFM 3 Core Advanced | `fm` | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |

## Next

Make the grading packet state that the case working directory and `HOME` are the same directory, and that its initial listing covers both relative and `~/` paths. Use fresh graders and a new dated record. A diagnostic regrading of the saved answers is development evidence only; another `fresh-confirmation` result needs a new independently written set. See [when to revisit](../2026-12-25-missing-path-warning/README.md#revisit-when).
