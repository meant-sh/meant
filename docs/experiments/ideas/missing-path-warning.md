---
status: untested
shipped_in: none
---

# Warn when a command names a path that does not exist

Before showing a command, check whether the paths it reads from exist. If one does not, say so in the note. A check like this runs after the model answers, so the model gets nothing new.

## Where it stands

Not tested. Run it any time. It depends on nothing else.

## History

Nobody has run this yet.

## The plan

In the [error output with a sudo check record](../2026-12-22-error-output-on-retry-sudo-check/README.md#what-we-learned), wrong names, missing directories and awkward file names were the largest categories of failed first commands. The retry fixed few of them. That set was written to produce such failures, so it does not say how common they are in real use.

Only warn. Don't change the command. In the [GNU options experiment](../2026-12-22-gnu-options/README.md#deterministic-corrections-need-semantic-guards), a deterministic correction made a wrong command runnable against the wrong file.

First have a separate agent write a set of requests with setup scripts, as the retry experiments did, so each answer is generated in a directory that holds real files. Earlier broad sets ran in empty temporary homes and cannot measure this. Include these controls:

- Commands that create their output path, which does not exist yet and must not be flagged.
- Paths with spaces, globs and `~`.
- Requests that name no file.

Before the run, set a rule for how many warnings may land on correct answers, and require that the check never changes which command is shown.
