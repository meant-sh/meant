---
status: rejected
shipped_in: none
---

# Check the command against the request and retry

Check an `fm` command against the request for search scope, preview-only requests, `git reset` mode, overwriting and exact names or counts, and ask `fm` once more when a check finds a problem.

## Where it stands

Rejected. The checks flagged almost none of the wrong answers. Don't repeat the same checks and retry.

## History

- 2026-12-20. [Run](../2026-12-20-semantic-command-repair/README.md) on 150 new requests, of which the baseline got 77 wrong. The change fixed none of them, and the checks flagged one. It failed the rule set before the run. The change was removed and the comparison harness was kept.

## Try again when

See [Revisit when](../2026-12-20-semantic-command-repair/README.md#revisit-when) in the run's record.
