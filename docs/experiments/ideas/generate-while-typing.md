---
status: untested
shipped_in: none
---

# Generate while the user types

A line already [changes color while it is typed](../../TRD.md#coloring-a-request-while-it-is-typed) when Enter would send it to the model. Start the request when the user pauses on such a line, and show the answer when they press Enter.

## Where it stands

Not tested. Run it only if a slower model ships, such as the [stronger local model](stronger-local-model.md).

## History

Nobody has run this yet.

## The plan

Run this only if a slower model ships. The [stronger local model](../2026-12-22-stronger-model/README.md#results) took about twice as long per answer as `fm`. With `fm` alone there is little to hide.

First measure, on recorded typing with pauses, how often the answer is ready at Enter and how many started requests are thrown away. Measure time per answer with more than one request running, because five at once were much slower in the [sampled answers experiment](../2026-12-22-sampled-answers/README.md#results).

Before building it, settle these:

- The request runs inside the Enter widget today and blocks it. Starting earlier needs a background request that can be cancelled when the line changes.
- An answer that appears at once must not be run by a second Enter the user pressed out of habit. The [second Enter](../../PRD.md#functional-requirements) only protects the user if they had time to read.
- Discarded requests cost power. Record how many there are.
