---
status: testing
shipped_in: none
---

# Warn when a command names a path that does not exist

Before showing a command, check whether the paths it reads from exist. If one does not, say so in the note. A check like this runs after the model answers, so the model gets nothing new.

## Where it stands

Two `fresh-confirmation` runs failed only the zero-inaccurate-warning gate. The second packet made `HOME` semantics explicit, and useful-warning coverage and correct-answer warning gates passed again. Post-score analysis points to grading errors in both runs, but neither grade or outcome changed. No app change was made, and the owner has not decided on an execution-backed evaluation.

## History

- 2026-12-25. [Fresh confirmation](../2026-12-25-missing-path-warning/README.md), on 200 focused requests. There were 13 useful warnings on 22 missing-input errors, one inaccurate warning, and no warnings on correct answers. Commands and harm stayed unchanged. The run failed the zero-inaccurate-warning gate. Post-score analysis found that the packet did not establish the `HOME` mapping for that warning.
- 2026-12-25. [Confirmation with explicit home semantics](../2026-12-25-missing-path-home-packet/README.md), on 200 new focused requests. There were 24 useful warnings on 34 missing-input errors, one inaccurate warning, and no warnings on correct answers. Commands and harm stayed unchanged. The run failed the same gate. A post-score throwaway run supported the detector's reading of the disputed `grep` command, but the grade and outcome remain unchanged.

## Models and agents

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25 | Run | [Warn when a command names a missing path](../2026-12-25-missing-path-warning/README.md) | `failed` | AFM 3 Core Advanced | `fm` | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-25 | Run | [Confirm missing-path warnings with explicit home semantics](../2026-12-25-missing-path-home-packet/README.md) | `failed` | AFM 3 Core Advanced | `fm` | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |

## Next

Do not run another identical text-only grading pass. If the owner continues, pre-register execution-backed warning grading for reviewed warned commands in fresh throwaway sandboxes, with an inconclusive path for commands that cannot run safely. Use fresh graders and a new dated record. Regrading saved answers is development evidence only; another `fresh-confirmation` result needs a new independently written set. See [when to revisit](../2026-12-25-missing-path-home-packet/README.md#revisit-when).
