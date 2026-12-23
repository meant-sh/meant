---
status: untested
shipped_in: none
---

# Keep a local log of what happened to each suggestion

Add an opt-in setting that records the outcome of each suggestion in a file on the user's Mac: run unchanged, edited, cancelled, failed, or retried. Nothing leaves the computer.

## Where it stands

Not tested. Run it after the owner approves the exact fields.

## History

Nobody has run this yet.

## The plan

Every record's limits say that its requests were written by agents and are not real use. The share of correct baseline answers also differs widely between sets. A log from real use would be the first `production` evidence. See [evidence levels](../RECORDING.md#evidence-levels).

Don't store the request or the command. The [technical requirements](../../TRD.md#keeping-text-private) forbid writing the user's line to disk, except for a correction the user chose to save. Store the outcome and facts about the command's form, such as whether it has a pipe and whether it is a second answer. That is enough to measure the [shape note](../2026-12-22-structural-wrongness-note/README.md) in real use. It can't show which requests people make.

First write down the exact fields and confirm with the owner that each one is allowed. Then build it behind a setting that is off by default, and use it for two weeks.

One person's log is a small sample. Treat it as a way to choose what to test, not as a score.
