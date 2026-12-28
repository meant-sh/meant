---
status: testing
shipped_in: none
---

# Check a command's options against zsh's completion functions

zsh ships completion functions that list the options of thousands of tools, including short options such as `-n`. Use those lists to warn when a suggested command has an option the tool does not have. Other words for this idea are `_arguments`, `compdef` and short-option check.

## Where it stands

One focused `fresh-confirmation` run passed every warning gate for `head` and `stat`. The independent audit excluded `cut` and `tail`, and a post-score diagnostic found no firings on 800 saved model answers. No app change was made, and the owner has not decided whether to continue.

## History

- 2026-12-27. [Run](../2026-12-27-completion-option-check/README.md), on 200 independently authored and graded commands. The `head`/`stat` candidate gave 24 useful warnings on 24 invalid simple allowlisted cases, with no inaccurate warnings, and passed its rule. A later diagnostic found no firings on 800 saved model answers. The recommendation is not to integrate this candidate; the owner has not decided.

## Models and agents

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-27 | Run | [Check short options against Darwin zsh completion specs](../2026-12-27-completion-option-check/README.md) | `passed` | none | none | [OpenCode](https://opencode.ai/) | [Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro) | [Together AI](https://www.together.ai/) |

## Next

Do not integrate the current `head`/`stat` candidate on this evidence. Revisit when production evidence or saved model answers show unsupported short options for an audited safe tool, or when a macOS or zsh completion change justifies a new audit. See [Revisit when](../2026-12-27-completion-option-check/README.md#revisit-when).

The [option check](../../TRD.md#checking-options) still skips short options. The [GNU options experiment](../2026-12-22-gnu-options/README.md) and its [revisit conditions](../2026-12-22-gnu-options/README.md#revisit-when) still apply:

- Don't correct anything. Only warn, or test one model retry in a separate experiment.
- Have a separate agent write valid-command controls, and count warnings on them.
- Don't apply one parser to every tool unchanged.
- Keep stock Apple manual paths, establish Darwin rather than GNU coverage, and never execute a completion function or suggested command to obtain the option list.
