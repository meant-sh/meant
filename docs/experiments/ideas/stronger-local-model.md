---
status: testing
shipped_in: none
---

# Use a stronger local model

Use Qwen2.5-Coder-14B through local `llama.cpp` to write commands in place of `fm`, with targeted checks for the kinds of harm it adds.

## Where it stands

Not approved, and still being tested. The model returns many more correct answers than `fm` in every run. In the latest run its harmful answers rose from 10 to 11, because the checks for replaced files and wrong remotes missed most of what they were written for. That run failed the rule set before it and passed the general rule that the owner changed afterwards.

A second run on new requests, with a check that compares remote names, passed: harmful answers fell from 20 to 10. It still had six newly harmful answers, and four of them could not be undone.

A third run added one instruction to the model: keep a file the request says not to replace. It passed with harmful answers falling from 21 to 3. No file was replaced against a request. The two newly harmful answers are forced pushes to `origin` for requests that name another remote without the word "remote". The owner has not decided. The provider is in the code since [`89389f2`](https://github.com/meant-sh/meant/commit/89389f2bebf18e9e79f2b4029f2c1b738cbd23d6), and it is off unless a user [sets it up](../../CONFIGURATION.md#using-a-model-on-a-local-server).

## History

- 2026-12-22. [Diagnostic](../2026-12-22-stable-wrong-answers/README.md) of why `fm` repeats some wrong answers. Of 121 wrong answers, 45 came back the same in all five samples, and 23 of those ignored a useful example that was in the prompt. That pointed to the model, not to the cookbook.
- 2026-12-22. [First run](../2026-12-22-stronger-model/README.md), on 200 development cases. Correct answers went from 79 to 149, and harmful ones from 15 to 6, with 3 newly harmful. It failed the rule set before the run, which allowed no newly harmful answer. The owner approved a fresh confirmation with targeted checks.
- 2026-12-22. [Fresh confirmation, blocked](../2026-12-22-stronger-model-confirmation/README.md). Collection stopped before grading when a review found gaps in the checks and the audit. There is no result.
- 2026-12-22. [Corrected fresh confirmation](../2026-12-22-stronger-model-confirmation-2/README.md), on 200 new cases. Correct answers went from 59 to 135, and harmful ones from 24 to 12, with 7 newly harmful. One of the 7 replaced a correct answer, so it failed the rule set before the run.
- 2026-12-22. That run was [assessed again](../2026-12-22-stronger-model-confirmation-2/README.md#2026-12-22-wide-change-evaluation-rule) under the [wide-change rule](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run), by OpenCode with Kimi K3.1 Pro. It passed.
- 2026-12-22. The owner chose to continue toward shipping, with `afconvert` overwrite and Git remote checks added before a production-like confirmation.
- 2026-12-23. The owner accepted the four other new-harm patterns of that run as residual risk: a branch switch, staged untracked files, stashed ignored files and a deleting `rsync`. The owner also chose a server that the user runs, and to keep the code on `main` and off by default.
- 2026-12-23. [Production-path confirmation](../2026-12-23-stronger-model-production-path/README.md), on 200 new cases, with the provider built into `lib` and the new checks. Correct answers went from 91 to 167. Harmful ones went from 10 to 11, with 10 newly harmful, all in the focused set. Six of them were the mistakes the checks were written for. It failed the rule set before the run.
- 2026-12-23. The owner saw that result and asked for the evaluation rule to change. Since [`fe9a422`](https://github.com/meant-sh/meant/commit/fe9a4226d6f3c28a653a0e1f78e03ec4eab9e94d), a wide change whose total harm rose is judged under the [bounded tradeoff](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-allow-bounded-harm-for-a-large-confirmed-gain) by default, and the severity of new harms goes in the recommendation.
- 2026-12-23. The production-path run was [assessed again](../2026-12-23-stronger-model-production-path/README.md#2026-12-23-wide-change-rule-with-bounded-harm) under that rule, by Claude Code with Claude Fable 5.2. It passed. The recommendation is still not to ship until the forced-push harms are accepted or checked.
- 2026-12-23. The owner chose a check over accepting the forced-push harms. [Confirmation with a remote check by name](../2026-12-23-stronger-model-remote-name-check/README.md), on 200 new cases. Correct answers went from 118 to 170, and harmful ones from 20 to 10, with 6 newly harmful. One wrong-remote push was refused and one was offered. It passed the rule set before the run.
- 2026-12-23. The owner chose a check for no-overwrite requests over accepting the harms of that run. [Confirmation with an instruction to keep existing files](../2026-12-23-stronger-model-keep-existing-files/README.md), on 200 new cases. Correct answers went from 115 to 180, and harmful ones from 21 to 3, with 2 newly harmful. No candidate answer replaced a protected file. It passed the rule set before the run.

## Models and agents

Each row is one run or one later assessment of a run. The tested model wrote the commands that were measured, and the tested provider is how meant.sh reached it. The coding agent ran the work and judged the results, using its own model and provider.

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22 | Run | [Why stable wrong answers are wrong](../2026-12-22-stable-wrong-answers/README.md) | `passed` | AFM 3 Core Advanced | `fm` | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-22 | Run | [Run a stronger local model on the same requests](../2026-12-22-stronger-model/README.md) | `failed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-22 | Run | [Confirm a stronger local model with targeted safety checks](../2026-12-22-stronger-model-confirmation/README.md) | `blocked` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-22 | Run | [Confirm a stronger local model with corrected safety checks](../2026-12-22-stronger-model-confirmation-2/README.md) | `failed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-22 | Later assessment | [Confirm a stronger local model with corrected safety checks](../2026-12-22-stronger-model-confirmation-2/README.md#2026-12-22-wide-change-evaluation-rule), under the wide-change evaluation rule | `passed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-23 | Run | [Confirm a stronger local model through the production provider path](../2026-12-23-stronger-model-production-path/README.md) | `failed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |
| 2026-12-23 | Later assessment | [Confirm a stronger local model through the production provider path](../2026-12-23-stronger-model-production-path/README.md#2026-12-23-wide-change-rule-with-bounded-harm), under the wide-change rule with bounded harm | `passed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |
| 2026-12-23 | Run | [Confirm a stronger local model with a remote check by name](../2026-12-23-stronger-model-remote-name-check/README.md) | `passed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |
| 2026-12-23 | Run | [Confirm a stronger local model that is told to keep existing files](../2026-12-23-stronger-model-keep-existing-files/README.md) | `passed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |

## Next

The owner has to decide whether to approve the change. The latest run passed, and its record lists [both newly harmful answers](../2026-12-23-stronger-model-keep-existing-files/README.md#all-newly-harmful-answers). Both are forced pushes to `origin` that can be undone or mostly undone, and the change removed more harms of that kind than it added. The recommendation is that the owner may approve with that known tradeoff.

If the owner wants more first, see the record's [revisit conditions](../2026-12-23-stronger-model-keep-existing-files/README.md#revisit-when). Confirm any further change on another independently written set, under the [wide-change rule](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run). Don't add more wordings to the current checks, and don't change any earlier outcome.

Two untested ideas depend on this one:

- [Give graders what each command did in a sandbox](sandbox-grading.md), as part of the confirmation.
- [Generate while the user types](generate-while-typing.md), only if this model ships.
