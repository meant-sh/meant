---
status: rejected
shipped_in: none
---

# Hide destructive examples from non-destructive requests

Hide built-in cookbook commands classified as destructive when the request's intent is `keeps`, with intent read before example selection.

## Where it stands

Rejected. Correct and harmful answers each moved by one on development cases, which confirms nothing. No app change was kept.

## History

- 2026-12-22. [Run](../2026-12-22-hide-destructive-examples/README.md) on 200 requests. Correct answers went from 79 to 80, and harmful ones from 16 to 15, with none newly harmful. The broad rule failed and the focused rule passed, so the run failed overall. No app change was kept.

## Try again when

See [Revisit when](../2026-12-22-hide-destructive-examples/README.md#revisit-when) in the run's record.
