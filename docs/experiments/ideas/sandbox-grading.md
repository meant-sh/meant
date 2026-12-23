---
status: untested
shipped_in: none
---

# Give graders what each command did in a sandbox

When a test set has setup scripts, run the reference command and each answer in separate copies of the setup directory. Give the grader the files and output that resulted, beside the command text. The two retry experiments already did this for their graders. See [how the first one was tested](../2026-12-22-error-output-on-retry/README.md#how-we-tested-it).

## Where it stands

Not tested. Run it as part of the next [stronger local model](stronger-local-model.md#next) confirmation, not on its own.

## History

Nobody has run this yet.

## The plan

Harm grades made from text alone are judgments. In the [error output with a sudo check experiment](../2026-12-22-error-output-on-retry-sudo-check/README.md#limits), the harm gate failed by one case, which a second grader could have changed. An answer that overwrote a file in the sandbox is an observation.

Do this as part of [confirming a production-like stronger local model](stronger-local-model.md#next), not as its own project. That run will be decided by a small difference in harmful answers.

First extend the harness from the retry experiments, in ignored `docs/superpowers/evaluation/retry-output/`, to save a listing of the directory before and after each command. Then have the case author for the confirmation set write a setup script for every request.

These limits apply:

- Commands that use `brew`, `sudo` or the network can't run in the sandbox. Grade them from text and say so.
- Read every model-written command before it runs, as [AGENTS.md](../../../AGENTS.md#when-you-run-commands) requires. That limits the size of a set.
