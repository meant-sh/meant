---
status: untested
shipped_in: none
---

# Limit a model-written command's writes to the current folder

Run each command the model wrote inside a macOS sandbox that refuses writes outside the current folder. The command text stays exactly as shown. The note under the suggestion says that writes are limited to this folder. Other words for this idea are containment, `sandbox-exec` and blast radius.

## Where it stands

Not tested. Run it any time. First check that `sandbox-exec` still works on the supported macOS versions, because Apple marks it as deprecated.

## History

Nobody has run this yet.

## The plan

The [destructive check](../../TRD.md#checking-for-destructive-commands) only stops a command it recognizes. Some harmful answers get past it. For "delete all node_modules folders under here", `fm` returned a command that deleted them across all of `~/Development`. See [how accurate it is](../../TRD.md#how-accurate-it-is). A write limit would have stopped that command without recognizing it.

This idea does not reduce harm inside the current folder, and it does not reduce harm over the network. The two forced pushes that the owner accepted for the [stronger local model](stronger-local-model.md) would still go through.

Settle these before building it:

- Whether `sandbox-exec` with a custom profile works on macOS 27, and how much time it adds to each command.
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
