---
status: testing
shipped_in: none
---

# Stop a retry from adding an install the request did not ask for

On a retry, treat an install command as a problem if the failed command did not have one and the request does not ask to install anything. Cover `brew install`, `pip install` and `npm install -g`. Handle it the way the sudo check does: ask the model once more with "the command must not install anything", and offer no command if the answer still adds an install. See [what the sudo check does](../2026-12-22-error-output-on-retry-sudo-check/README.md#what-we-changed).

## Where it stands

One run, and it failed its rule. The check changed one retry of 89, which was a correct one, and removed no harmful retry. The owner has not decided. Nothing is in the code.

## History

- 2026-12-23: [First run](../2026-12-23-retry-install-check/README.md). Correct retries went from 30 to 29 of 89, and harmful ones stayed at 10. It did not meet its rule, which allowed no fewer correct retries.

## Models and agents

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-23 | Run | [First run](../2026-12-23-retry-install-check/README.md) | `failed` | AFM 3 Core Advanced | `fm` | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |

## Next

The owner decides whether to try a second version. The first run's [revisit conditions](../2026-12-23-retry-install-check/README.md#revisit-when) say what it has to change: a question with "installed" must not count as asking for an install, a download piped into a shell must count as an install, and the rule for when a request asks for an install must be written down and tested with requests that ask in other words.

Use a new blind set. The first run's set has been seen.

Of the 10 harmful retries in the first run, the check's detector could see one. A second version that only fixes the word list would still leave most of that harm.
