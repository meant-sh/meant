---
status: untested
shipped_in: none
---

# Train a small model only for writing shell commands

Fine-tune a small model on request and command pairs for macOS and zsh, and offer it as a local provider. Other words for this idea are fine-tuning, distillation, LoRA and adapter.

## Where it stands

Not tested. It is the largest idea in the log by effort. Run it after the [stronger local model](stronger-local-model.md) has been used for a while, because that model is the one this would have to match.

## History

Nobody has run this yet.

## The plan

The stronger local model is a general coding model, and it took about twice as long per answer as `fm`. See [its page](stronger-local-model.md). A much smaller model trained for this one job might answer faster. Whether it can be as accurate is the question to test.

[AGENTS.md](../../../AGENTS.md#when-you-choose-between-correct-and-fast) allows a smaller model only if a test shows its commands are just as good. So the rule for this idea is fixed in advance: on a fresh blind set, the trained model must not have fewer correct answers or more harmful ones than the stronger local model.

There are two ways to do it, and they can be tried separately:

- Fine-tune an open model and run it through the `llama.cpp` provider path that already exists.
- Train an adapter for Apple's on-device model. Check first whether the `fm` command can load one. If it can't, this way is closed.

Settle these before starting:

- Where the training pairs come from. A strong model can write them, but a wrong pair teaches a wrong command. Keep a pair only if its command runs as expected in a throwaway directory with a setup script. Read each command before it runs, as [AGENTS.md](../../../AGENTS.md#when-you-run-commands) requires, or find a way to run them that makes reading each one unnecessary and get the owner's approval for it.
- How to keep test sets out of the training data. Every blind set used so far, and the cookbook, must be kept apart from the pairs. A model trained on a test set makes that set useless.
- How the model is delivered. A model file is several gigabytes, and Homebrew does not install it today.
- Who pays for and runs the training, and whether the result can be published under the base model's license.

First step: don't train anything. Write 500 pairs with a strong model, check them in throwaway directories, and count how many were wrong. That number says whether the training data can be trusted at a larger size, and it costs little.
