---
status: shipped
shipped_in: f88e363756852763d4ffeb2537bfddc17b6818e9
---

# Keep a local log of what happened to each suggestion

Add an opt-in setting that records the outcome of each suggestion in a file on the user's Mac: run unchanged, edited, cancelled, failed, or retried. Nothing leaves the computer.

## Where it stands

Approved by the owner on 2026-12-30, and in the code since [`f88e363`](https://github.com/meant-sh/meant/commit/f88e363756852763d4ffeb2537bfddc17b6818e9). It is off unless the user turns it on. Nobody has collected or studied a log yet.

## History

- 2026-12-30. The owner asked for the log to be built, opt-in and with a row in `meant settings`. The owner chose to store the text of the request, the suggested command, the command that ran and the error output of a failed suggestion. The earlier plan stored no text. The reason for the change was a wrong `date -v+1d` suggestion that a log without text could not have explained.
- 2026-12-30. Built in [`f88e363`](https://github.com/meant-sh/meant/commit/f88e363756852763d4ffeb2537bfddc17b6818e9). No run was made, because the change collects evidence and has no score of its own.

## Next

The [technical requirements](../../TRD.md#keeping-an-outcome-log) list the fields and say how secrets are kept out of the file.

Use the log for two weeks, then read it. Every record's limits say that its requests were written by agents and are not real use, so this would be the first `production` evidence. See [evidence levels](../RECORDING.md#evidence-levels).

Record what the log shows as a run of the idea it informs. For example, it can measure the [shape note](../2026-12-22-structural-wrongness-note/README.md) in real use.

One person's log is a small sample. Treat it as a way to choose what to test, not as a score.
