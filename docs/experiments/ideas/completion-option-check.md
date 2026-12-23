---
status: untested
shipped_in: none
---

# Check a command's options against zsh's completion functions

zsh ships completion functions that list the options of thousands of tools, including short options such as `-n`. Use those lists to warn when a suggested command has an option the tool does not have. Other words for this idea are `_arguments`, `compdef` and short-option check.

## Where it stands

Not tested. It is close to the rejected [GNU options](gnu-options.md) idea, so read that page's revisit conditions first. Run it only as a warning that never changes the command.

## History

Nobody has run this yet.

## The plan

The [option check](../../TRD.md#checking-options) in the product reads manual pages, and it skips short options because manuals write them in too many ways. The completion functions hold the same facts in a form meant for a program to read.

The [GNU options experiment](../2026-12-22-gnu-options/README.md) tried short-option checks from manuals with deterministic corrections. One correction made a wrong command runnable against the wrong file. Its [revisit conditions](../2026-12-22-gnu-options/README.md#revisit-when) apply here:

- Don't correct anything. Only warn, or ask the model once more as the long-option check does.
- Have a separate agent write valid-command controls, and count the warnings that land on them.
- Don't apply one parser to every tool unchanged.

Settle these before testing it:

- How to get a tool's options out of a completion function without drawing a menu. Some functions run the tool itself, such as `git`, to list subcommands. That costs time and must never run a command that changes anything.
- Which tools to cover. Completion functions for some tools describe the GNU version, not the one that comes with macOS. A warning from the wrong version would repeat the mistake this check is meant to catch.
- Whether Homebrew's completion functions are used. The manual lookup uses stock Apple paths only.

First step: for 20 common tools, compare the options a completion function lists with the options in the stock macOS manual page. If they disagree often, stop there. If they agree, score saved answers from an earlier graded set, and count warnings on correct and on wrong answers under a rule set before the count.
