---
status: testing
shipped_in: none
---

# Check a command against the tool's manual page

When a command uses a tool that Homebrew installed, read the tool's manual page with `man`, check the command's options against it, and ask the model again with the manual as context. Other words for this idea are man page, second pass, self-check, verify and retrieval.

## Where it stands

One prototype run on a spent set. The second question fixed 3 of 100 answers. The option check behind it marked a wrong answer 31 times out of 32. The owner has not decided.

## History

- 2026-12-29. [Run](../2026-12-29-manual-page-second-pass/README.md), a prototype on the 100 spent requests of `blind-brew-1`, with the trained model. Asking again only when an option was not in the manual took correct answers from 46 to 49 and broke none. Asking again more often broke as many as it fixed. No rule was set, so the outcome is `inconclusive`.

## Models and agents

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-29 | Run | [Check a command against the tool's manual page and ask again](../2026-12-29-manual-page-second-pass/README.md) | `inconclusive` | Qwen3.5-4B with round v6's LoRA adapter trained further (round v9 half), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |

## Next

The recommendation is not to build the second question. Test the option check as a warning instead, on a fresh blind set of Homebrew requests. See [Revisit when](../2026-12-29-manual-page-second-pass/README.md#revisit-when).
