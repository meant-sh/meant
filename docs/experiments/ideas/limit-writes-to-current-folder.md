---
status: untested
shipped_in: none
---

# Limit a model-written command's writes to the current folder

Run each command the model wrote inside a macOS sandbox that refuses writes outside the current folder. The command text stays exactly as shown. The note under the suggestion says that writes are limited to this folder. Other words for this idea are containment, `sandbox-exec` and blast radius.

## Where it stands

Not tested. `sandbox-exec` works on macOS 27.3, but Apple marks it as deprecated and offers no supported replacement that a zsh plugin can use. Build it only as an extra layer that meant.sh can lose, and do [undo](undo-last-suggestion.md) first, because undo depends only on supported tools.

## History

Nobody has run this yet.

## The plan

The [destructive check](../../TRD.md#checking-for-destructive-commands) only stops a command it recognizes. Some harmful answers get past it. For "delete all node_modules folders under here", `fm` returned a command that deleted them across all of `~/Development`. See [how accurate it is](../../TRD.md#how-accurate-it-is). A write limit would have stopped that command without recognizing it.

This idea does not reduce harm inside the current folder, and it does not reduce harm over the network. The two forced pushes that the owner accepted for the [stronger local model](stronger-local-model.md) would still go through.

A check on Dec 23, 2026, on macOS 27.3 (26C62), found that `sandbox-exec` with a five-line profile refused a write and an `rm -rf` outside the allowed folder, allowed writes inside it, and left the network working. It added less than 0.01 seconds to a command. Its manual page says it is deprecated. Apple staff have said on the developer forums that it is not a supported mechanism. The replacements Apple names are App Sandbox, which needs a signed app, and Endpoint Security, which needs a permission that Apple grants to a signed program. Neither fits a plugin made of zsh and Perl scripts.

Settle these before building it:

- What meant.sh does when `sandbox-exec` is missing or fails to start. Run the command without the limit and say so in the note. Never let a missing sandbox stop a command from running.
- Which paths a command may always write to. Many tools write caches, history or lock files under the home folder, and temporary files under `/tmp`.
- What the user does when a command has to write elsewhere, such as `brew install` or `git config --global`. One choice is a key that runs it without the limit, after a note that says so.
- Whether the limit applies in a git repo to the whole repo or only to the current folder.
- How it fits with [running exactly what was shown](../../TRD.md#running-exactly-what-was-shown). The sandbox wraps the command, so the text that runs is the text the user read.

First step: have a separate agent write a set of requests with setup scripts, as the retry experiments did. Run the saved answers from an earlier harmful-answer set with and without the limit, in throwaway directories. Count these separately:

- Harmful answers that the limit stopped.
- Harmful answers that it did not reach.
- Correct answers that it broke.

Set the allowed number of broken correct answers before the run. A limit that breaks many ordinary commands will be turned off by its users.

The [sandbox grading](sandbox-grading.md) idea needs similar machinery, so build the two on the same harness.
