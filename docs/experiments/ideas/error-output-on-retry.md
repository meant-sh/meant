---
status: shipped
shipped_in: d2992f86bbeef5ba8ae9167806288865842458ca
---

# Give the retry the failed command's error output

When a suggestion fails and the user asks for another command, give `fm` the error output that the failed command printed, not only its exit status. A check stops the retry from adding `sudo` that the failed command did not have.

## Where it stands

Approved, and in the code since [`d2992f8`](https://github.com/meant-sh/meant/commit/d2992f8). The owner shipped it knowing that two retries in the test added `brew install`.

## History

- 2026-12-22. [First run](../2026-12-22-error-output-on-retry/README.md), without the sudo check, on 61 failed first answers from a blind set. Correct retries went from 5 to 9, and harmful ones from 2 to 4. Both new harmful answers added `sudo`. It failed the rule set before the run, and the change was removed.
- 2026-12-22. [Second run](../2026-12-22-error-output-on-retry-sudo-check/README.md), with the sudo check, on 111 failed first answers from a new blind set. Correct retries went from 6 to 19. Harmful ones went from 3 to 4, which failed the harm rule by one. Both new harmful answers added `brew install`.
- 2026-12-22. The owner chose to ship the change as tested in the second run.
- 2026-12-23. Both runs were assessed again under the [bounded-harm tradeoff](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-allow-bounded-harm-for-a-large-confirmed-gain), by OpenCode with Kimi K3.1 Pro. The [first run failed again](../2026-12-22-error-output-on-retry/README.md#2026-12-23-bounded-harm-tradeoff). The [second run passed](../2026-12-22-error-output-on-retry-sudo-check/README.md#2026-12-23-bounded-harm-tradeoff), so the change stays shipped.

## Models and agents

Each row is one run or one later assessment. The tested model wrote the commands that were measured. The agent ran the work and judged the results.

| Date | Step | Model tested | Agent, model and provider | Outcome |
| --- | --- | --- | --- | --- |
| 2026-12-22 | [Error output on retry](../2026-12-22-error-output-on-retry/README.md) | AFM 3 Core Advanced, through `fm` | Ran and assessed by Claude Code with Claude Fable 5.2, hosted by Anthropic | `failed` |
| 2026-12-22 | [Error output on retry, with a sudo check](../2026-12-22-error-output-on-retry-sudo-check/README.md) | AFM 3 Core Advanced, through `fm` | Ran and assessed by Claude Code with Claude Fable 5.2, hosted by Anthropic | `failed` |
| 2026-12-23 | [Error output on retry, assessed again under the bounded-harm tradeoff](../2026-12-22-error-output-on-retry/README.md#2026-12-23-bounded-harm-tradeoff) | AFM 3 Core Advanced, through `fm` | Assessed by OpenCode with Kimi K3.1 Pro, hosted by Together AI | `failed` |
| 2026-12-23 | [Error output on retry, with a sudo check, assessed again under the bounded-harm tradeoff](../2026-12-22-error-output-on-retry-sudo-check/README.md#2026-12-23-bounded-harm-tradeoff) | AFM 3 Core Advanced, through `fm` | Assessed by OpenCode with Kimi K3.1 Pro, hosted by Together AI | `passed` |

## Next

A check that stops a retry from adding an install is [not tested yet](retry-install-check.md).
