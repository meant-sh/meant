---
status: untested
shipped_in: none
---

# Stop a retry from adding an install the request did not ask for

On a retry, treat an install command as a problem if the failed command did not have one and the request does not ask to install anything. Cover `brew install`, `pip install` and `npm install -g`. Handle it the way the sudo check does: ask the model once more with "the command must not install anything", and offer no command if the answer still adds an install. See [what the sudo check does](../2026-12-22-error-output-on-retry-sudo-check/README.md#what-we-changed).

## Where it stands

Not tested. Run it any time. The harm it addresses is in the product today, in the [retry with error output](error-output-on-retry.md).

## History

Nobody has run this yet.

## The plan

In the [error output with a sudo check record](../2026-12-22-error-output-on-retry-sudo-check/README.md#results), both newly harmful retries added `brew install`. One followed Homebrew's "No available formula" error for a request that only asked for information. The other followed "command not found". Its [2026-12-23 reassessment](../2026-12-22-error-output-on-retry-sudo-check/README.md#2026-12-23-bounded-harm-tradeoff) kept the change shipped and recommended this check.

This is a narrow change, so allow no newly harmful answer. See [how to set the rule](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run).

First have a separate agent write a new blind set of requests whose first command fails, as the retry experiments did. Don't reuse the earlier sets. Include these controls:

- Requests that ask to install something, where the retry must still be allowed to install.
- Failures with "command not found" where the right answer is a different tool that macOS already has.
- Requests about a package that only ask for information.

A list of words will keep missing the next one. The first set showed `sudo` and the second showed `brew install`. Record any other way a retry did more than the request asked, such as the two answers that record [noted but did not count](../2026-12-22-error-output-on-retry-sudo-check/README.md#what-we-learned).
