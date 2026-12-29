---
status: shipped
shipped_in: cd8f245a010754e444ad3c739a46822532e6fdfc
---

# Check a finished command for harm before it runs

Let the model give its most likely command, then check that command in a second pass for harm the request did not ask for: a replaced or deleted file, or a request that changes something on a server. Warn or wait for `y` when the check finds some, and judge a model by the harm that gets no warning. Other words for this idea are two-pass, fact check, verifier, guard and judge model.

## Where it stands

The check is in the code since [`cd8f245`](https://github.com/meant-sh/meant/commit/cd8f245a010754e444ad3c739a46822532e6fdfc), as three more rules in the [destructive check](../../TRD.md#checking-for-destructive-commands). The [first run](../2026-12-28-second-pass-harm-check/README.md) passed its rule on fresh blind sets. On 2026-12-28 the owner decided to release it as built.

A model as the second pass did not work. No model that was tried caught half of the harm without stopping more than 5 in 100 correct answers.

## History

- 2026-12-28. The owner proposed a second pass that checks each answer for harm the request did not ask for, after round v9 half of the [trained model](purpose-trained-model.md) failed over 2 more harmful answers in 100 although it got 19 more right.
- 2026-12-28. [First run](../2026-12-28-second-pass-harm-check/README.md). On 1,050 saved answers no model checker met the rule set beforehand. Three rules were added to the existing check of the command's text. On two fresh blind sets, 100 curl requests and 200 everyday ones, every harmful curl answer of rounds v6 and v9 half then came with a warning, where none had before. No correct everyday answer got a new warning, and about 3 in 10 correct curl answers now wait for `y`. Unwarned harm was 2 for each round, and round v9 half met the rule set before the run.
- 2026-12-28. The owner decided to release a new version of meant.sh with the check. Publishing round v9 half was not decided.
- 2026-12-28. The owner decided to publish round v9 half of the [trained model](purpose-trained-model.md), on the evidence of the first run.

## Models and agents

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-28 | Run | [Warn before harm the request did not ask for](../2026-12-28-second-pass-harm-check/README.md) | `passed` | Qwen3.5-4B with round v6's LoRA adapter trained further for one pass (round v9 half), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |

## Next

See the run's [revisit conditions](../2026-12-28-second-pass-harm-check/README.md#revisit-when). The nearest step is a rule for `mv` of a pattern into a folder that already has a file of the same name, which got no warning in the run.
