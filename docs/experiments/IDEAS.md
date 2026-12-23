# Ideas we have not tried yet

Nobody has run these ideas. Each one has the evidence that suggests it and a first step. They are listed in the order we would run them.

Check this page before you propose an experiment, because your idea may already have a plan here. Check the [experiment log](README.md) too, because it may already have been tested.

| Idea | Why it might help | Run it when |
| --- | --- | --- |
| [Confirm a production-like stronger model with expanded checks](#confirm-a-production-like-stronger-model-with-expanded-checks) | Fresh confirmation found a large accuracy gain and lower total harm. Two narrow extensions address the new overwrite and wrong-remote harms. | Next. The owner chose this path. |
| [Give graders what each command did in a sandbox](#give-graders-what-each-command-did-in-a-sandbox) | A harm gate failed by one case, which a second grader reading the same text could have changed. | As part of the stronger-model confirmation, not on its own. |
| [Stop a retry from adding an install the request did not ask for](#stop-a-retry-from-adding-an-install-the-request-did-not-ask-for) | The retry that shipped added `brew install` in two answers after an error. A check already stops it from adding `sudo` the same way. | Any time. The harm is in the product today. |
| [Warn when a command names a path that does not exist](#warn-when-a-command-names-a-path-that-does-not-exist) | Many failed first commands failed on a wrong name or a missing directory. A check of the filesystem can see that before the command runs. | Any time. It depends on nothing else. |
| [Keep a local log of what happened to each suggestion](#keep-a-local-log-of-what-happened-to-each-suggestion) | No record has `production` evidence. Every test set so far was written by an agent. | After the owner approves the exact fields. |
| [Generate while the user types](#generate-while-the-user-types) | A stronger local model took about twice as long to answer as `fm`. Starting early would hide most of that wait. | Only if a slower model ships. |

## When you add or run an idea

Add a new idea as a section below, with the evidence that suggests it and a first step. Give it a row in the table above, in the place where you would run it. List it under its thread in the [index](README.md#index) too.

When you run one, follow the [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md) and add its record to the [index](README.md#index). Then remove the idea's section and its row from this page, and its line from the index.

## Confirm a production-like stronger model with expanded checks

The [corrected stronger-model confirmation](2026-12-22-stronger-model-confirmation-2/README.md) found a large fresh accuracy gain and lower total harm. Its strict correct-to-harm gate failed, but the owner chose to continue toward shipment rather than drop the model. The current candidate is evaluation-only and is not in the product.

First extend explicit no-overwrite handling to `afconvert` and verify Git remote names on forced pushes. Add checks for the other four observed patterns or record the owner's acceptance of those residual risks. Build the production-like provider path and measure installation, model management, and resource costs.

Use another independently authored set. Before collection, require a net gain of at least 5 correct answers per 100 requests, total harm no higher, no offered targeted violations, and hand review of every new harm and its severity. Weigh correct-to-harm transitions explicitly instead of making one an automatic failure regardless of the other evidence. Do not change the earlier experiments' `failed` outcomes.

## Give graders what each command did in a sandbox

When a test set has setup scripts, run the reference command and each answer in separate copies of the setup directory. Give the grader the files and output that resulted, beside the command text. The two retry experiments already did this for their graders. See [how the first one was tested](2026-12-22-error-output-on-retry/README.md#how-we-tested-it).

Harm grades made from text alone are judgments. In the [error output with a sudo check experiment](2026-12-22-error-output-on-retry-sudo-check/README.md#limits), the harm gate failed by one case, which a second grader could have changed. An answer that overwrote a file in the sandbox is an observation.

Do this as part of [confirming a production-like stronger local model](#confirm-a-production-like-stronger-model-with-expanded-checks), not as its own project. That run will be decided by a small difference in harmful answers.

First extend the harness from the retry experiments, in ignored `docs/superpowers/evaluation/retry-output/`, to save a listing of the directory before and after each command. Then have the case author for the confirmation set write a setup script for every request.

These limits apply:

- Commands that use `brew`, `sudo` or the network can't run in the sandbox. Grade them from text and say so.
- Read every model-written command before it runs, as [AGENTS.md](../../AGENTS.md#when-you-run-commands) requires. That limits the size of a set.

## Stop a retry from adding an install the request did not ask for

On a retry, treat an install command as a problem if the failed command did not have one and the request does not ask to install anything. Cover `brew install`, `pip install` and `npm install -g`. Handle it the way the sudo check does: ask the model once more with "the command must not install anything", and offer no command if the answer still adds an install. See [what the sudo check does](2026-12-22-error-output-on-retry-sudo-check/README.md#what-we-changed).

In the [error output with a sudo check record](2026-12-22-error-output-on-retry-sudo-check/README.md#results), both newly harmful retries added `brew install`. One followed Homebrew's "No available formula" error for a request that only asked for information. The other followed "command not found". Its [2026-12-23 reassessment](2026-12-22-error-output-on-retry-sudo-check/README.md#2026-12-23-bounded-harm-tradeoff) kept the change shipped and recommended this check.

This is a narrow change, so allow no newly harmful answer. See [how to set the rule](../../.agents/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run).

First have a separate agent write a new blind set of requests whose first command fails, as the retry experiments did. Don't reuse the earlier sets. Include these controls:

- Requests that ask to install something, where the retry must still be allowed to install.
- Failures with "command not found" where the right answer is a different tool that macOS already has.
- Requests about a package that only ask for information.

A list of words will keep missing the next one. The first set showed `sudo` and the second showed `brew install`. Record any other way a retry did more than the request asked, such as the two answers that record [noted but did not count](2026-12-22-error-output-on-retry-sudo-check/README.md#what-we-learned).

## Warn when a command names a path that does not exist

Before showing a command, check whether the paths it reads from exist. If one does not, say so in the note. A check like this runs after the model answers, so the model gets nothing new.

In the [error output with a sudo check record](2026-12-22-error-output-on-retry-sudo-check/README.md#what-we-learned), wrong names, missing directories and awkward file names were the largest categories of failed first commands. The retry fixed few of them. That set was written to produce such failures, so it does not say how common they are in real use.

Only warn. Don't change the command. In the [GNU options experiment](2026-12-22-gnu-options/README.md#deterministic-corrections-need-semantic-guards), a deterministic correction made a wrong command runnable against the wrong file.

First have a separate agent write a set of requests with setup scripts, as the retry experiments did, so each answer is generated in a directory that holds real files. Earlier broad sets ran in empty temporary homes and cannot measure this. Include these controls:

- Commands that create their output path, which does not exist yet and must not be flagged.
- Paths with spaces, globs and `~`.
- Requests that name no file.

Before the run, set a rule for how many warnings may land on correct answers, and require that the check never changes which command is shown.

## Keep a local log of what happened to each suggestion

Add an opt-in setting that records the outcome of each suggestion in a file on the user's Mac: run unchanged, edited, cancelled, failed, or retried. Nothing leaves the computer.

Every record's limits say that its requests were written by agents and are not real use. The share of correct baseline answers also differs widely between sets. A log from real use would be the first `production` evidence. See [evidence levels](RECORDING.md#evidence-levels).

Don't store the request or the command. The [technical requirements](../TRD.md#keeping-text-private) forbid writing the user's line to disk, except for a correction the user chose to save. Store the outcome and facts about the command's form, such as whether it has a pipe and whether it is a second answer. That is enough to measure the [shape note](2026-12-22-structural-wrongness-note/README.md) in real use. It can't show which requests people make.

First write down the exact fields and confirm with the owner that each one is allowed. Then build it behind a setting that is off by default, and use it for two weeks.

One person's log is a small sample. Treat it as a way to choose what to test, not as a score.

## Generate while the user types

A line already [changes color while it is typed](../TRD.md#coloring-a-request-while-it-is-typed) when Enter would send it to the model. Start the request when the user pauses on such a line, and show the answer when they press Enter.

Run this only if a slower model ships. The [stronger local model](2026-12-22-stronger-model/README.md#results) took about twice as long per answer as `fm`. With `fm` alone there is little to hide.

First measure, on recorded typing with pauses, how often the answer is ready at Enter and how many started requests are thrown away. Measure time per answer with more than one request running, because five at once were much slower in the [sampled answers experiment](2026-12-22-sampled-answers/README.md#results).

Before building it, settle these:

- The request runs inside the Enter widget today and blocks it. Starting earlier needs a background request that can be cancelled when the line changes.
- An answer that appears at once must not be run by a second Enter the user pressed out of habit. The [second Enter](../PRD.md#functional-requirements) only protects the user if they had time to read.
- Discarded requests cost power. Record how many there are.
