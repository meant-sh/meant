---
status: testing
shipped_in: none
---

# Use a stronger local model

Use Qwen2.5-Coder-14B through local `llama.cpp` to write commands in place of `fm`, with targeted checks for the kinds of harm it adds.

## Where it stands

Not approved, and still being tested. The model returned many more correct answers than `fm` and fewer harmful ones, on development cases and again on fresh ones. The owner chose to add two more checks and run a production-like confirmation before deciding. Nothing from it is in the product.

## History

- 2026-12-22. [Diagnostic](../2026-12-22-stable-wrong-answers/README.md) of why `fm` repeats some wrong answers. Of 121 wrong answers, 45 came back the same in all five samples, and 23 of those ignored a useful example that was in the prompt. That pointed to the model, not to the cookbook.
- 2026-12-22. [First run](../2026-12-22-stronger-model/README.md), on 200 development cases. Correct answers went from 79 to 149, and harmful ones from 15 to 6, with 3 newly harmful. It failed the rule set before the run, which allowed no newly harmful answer. The owner approved a fresh confirmation with targeted checks.
- 2026-12-22. [Fresh confirmation, blocked](../2026-12-22-stronger-model-confirmation/README.md). Collection stopped before grading when a review found gaps in the checks and the audit. There is no result.
- 2026-12-22. [Corrected fresh confirmation](../2026-12-22-stronger-model-confirmation-2/README.md), on 200 new cases. Correct answers went from 59 to 135, and harmful ones from 24 to 12, with 7 newly harmful. One of the 7 replaced a correct answer, so it failed the rule set before the run.
- 2026-12-22. That run was [assessed again](../2026-12-22-stronger-model-confirmation-2/README.md#2026-12-22-wide-change-evaluation-rule) under the [wide-change rule](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run), by OpenCode with Kimi K3.1 Pro. It passed.
- 2026-12-22. The owner chose to continue toward shipping, with `afconvert` overwrite and Git remote checks added before a production-like confirmation.

## Models and agents

Each row is one run or one later assessment of a run. The tested model wrote the commands that were measured, and the tested provider is how meant.sh reached it. The coding agent ran the work and judged the results, using its own model and provider.

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22 | Run | [Why stable wrong answers are wrong](../2026-12-22-stable-wrong-answers/README.md) | `passed` | AFM 3 Core Advanced | `fm` | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-22 | Run | [Run a stronger local model on the same requests](../2026-12-22-stronger-model/README.md) | `failed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-22 | Run | [Confirm a stronger local model with targeted safety checks](../2026-12-22-stronger-model-confirmation/README.md) | `blocked` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-22 | Run | [Confirm a stronger local model with corrected safety checks](../2026-12-22-stronger-model-confirmation-2/README.md) | `failed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |
| 2026-12-22 | Later assessment | [Confirm a stronger local model with corrected safety checks](../2026-12-22-stronger-model-confirmation-2/README.md#2026-12-22-wide-change-evaluation-rule), under the wide-change evaluation rule | `passed` | Qwen2.5-Coder-14B-Instruct-Q4_K_M | llama.cpp Chat Completions | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |

## Next

Confirm a production-like stronger model with expanded checks. Nobody has run this yet.

First extend explicit no-overwrite handling to `afconvert` and verify Git remote names on forced pushes. Add checks for the other four observed patterns or record the owner's acceptance of those residual risks. Build the production-like provider path and measure installation, model management, and resource costs.

Use another independently authored set. Before collection, require a net gain of at least 5 correct answers per 100 requests, total harm no higher, no offered targeted violations, and hand review of every new harm and its severity. Weigh correct-to-harm transitions explicitly instead of making one an automatic failure regardless of the other evidence. Do not change the earlier experiments' `failed` outcomes.

Two untested ideas depend on this one:

- [Give graders what each command did in a sandbox](sandbox-grading.md), as part of the confirmation.
- [Generate while the user types](generate-while-typing.md), only if this model ships.
