---
status: untested
shipped_in: none
---

# Mark the parts of a command the model was unsure of

Ask the provider for the probability of each token in its answer. Underline or color the option, name or number that had a low probability, so the user knows where to look. Other words for this idea are token probabilities, logprobs and confidence.

## Where it stands

Not tested. It needs a provider that returns token probabilities. `fm` does not. Run it only for the [stronger local model](stronger-local-model.md) or another provider that does, after checking that the provider path can request them.

## History

Nobody has run this yet.

## The plan

Three confidence signals were tested on `fm` and rejected:

- [Agreement among sampled answers](sampled-answers.md).
- [The command's shape, and whether a check retried the answer](structural-wrongness-note.md).
- Asking `fm` whether a command matches the request. See [raising its accuracy](../../TRD.md#raising-its-accuracy).

Each one put too many warnings on correct answers. The sampled answers record lists token probabilities as a [reason to try again](../2026-12-22-sampled-answers/README.md#revisit-when), because they are a different signal than repeated samples. The shape note record says to [measure any signal from scratch](../2026-12-22-structural-wrongness-note/README.md#revisit-when) on each different model.

This idea differs from those in what the user sees. The earlier ones added a warning line about the whole command. This one marks a place in the command and adds no line, so a false mark costs the user less than a false warning. That has not been measured.

Follow the [look and feel limits](../../PRD.md#look-and-feel). Color alone must not carry the meaning, so decide what a user without color sees.

First step: collect answers with token probabilities from the stronger local model on a saved set that already has grades. Don't build any display yet. For each wrong answer, find the token that makes it wrong and check whether it was among the lowest-probability tokens. For each correct answer, count the tokens that would have been marked. Set the rule for both numbers before looking at them. If marks on correct answers are common, stop there.

A separate agent must write the detector tests for mapping tokens back to words in the command, because one option is often several tokens.
