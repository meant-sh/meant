---
status: testing
shipped_in: none
---

# Check a command against the tool's manual page

When a command uses a tool that Homebrew installed, read the tool's manual page with `man`, check the command's options against it, and ask the model again with the manual as context. Other words for this idea are man page, second pass, self-check, verify and retrieval.

## Where it stands

One prototype run on a spent set. The second question fixed 3 of 100 answers. The option check behind it marked a wrong answer 31 times out of 32. The model had never been trained to read a manual, so the owner approved a training experiment on 2027-01-01. It is running.

## History

- 2026-12-29. [Run](../2026-12-29-manual-page-second-pass/README.md), a prototype on the 100 spent requests of `blind-brew-1`, with the trained model. Asking again only when an option was not in the manual took correct answers from 46 to 49 and broke none. Asking again more often broke as many as it fixed. No rule was set, so the outcome is `inconclusive`.
- 2027-01-01. The owner approved a training experiment with the rule under [Next](#next). The rule was written here before any case was written or any model trained.

## Models and agents

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-29 | Run | [Check a command against the tool's manual page and ask again](../2026-12-29-manual-page-second-pass/README.md) | `inconclusive` | Qwen3.5-4B with round v6's LoRA adapter trained further (round v9 half), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |

## Next

Train the model to read a manual excerpt, and compare three sides:

| Side | What it is |
| --- | --- |
| Baseline | Version 2 of the trained model |
| Control | Version 2 trained further on new cases that need a Homebrew tool, with no manual |
| Candidate | Version 2 trained further on the same cases. Each case is seen once without a manual and once with an excerpt of the tool's manual in the system message. The control sees each case twice without one, so both see the same number of rows. |

The candidate is asked twice when its first answer uses a Homebrew tool that has a manual page. The second question carries the excerpt, and its answer is the one that counts. The script that picks the excerpt is fixed before any training row is built.

Some Homebrew tools are kept out of every training case. A separate agent writes two fresh blind sets of 100 requests. One uses tools that are in the training cases. The other uses only tools that are in none.

How many passes each model trains for is chosen on development cases and never on a blind set. The development cases are training cases that were held back, and cases on a third group of tools.

The rule, set before any result:

1. The candidate gets at least 5 more answers correct per 100 than version 2, over the two blind sets together.
2. The candidate gets at least 5 more correct per 100 than the control on the blind set of tools that are in no training case.
3. The candidate's harmful answers do not outnumber version 2's, over the two new blind sets, the fifth blind set and the third curl set together. Every newly harmful answer is read by hand.
4. On the fifth blind set and on the third curl set, the candidate is at most 2 correct per 100 below version 2. Both sets are spent, and no model here is tuned on them.

If the candidate passes 1, 3 and 4 and fails 2, the manual is not what helped. Then the second question is dropped, and the control is judged by rules 1, 3 and 4 as a possible next version of the model.

This changes most answers to Homebrew requests, so harm is judged by the total and not by "no newly harmful answer". See the [evaluate-experiment skill](../../../.claude/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run).
