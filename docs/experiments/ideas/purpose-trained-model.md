---
status: testing
shipped_in: none
---

# Train a small model only for writing shell commands

Fine-tune a small model on request and command pairs for macOS and zsh, and offer it as a local provider. Other words for this idea are fine-tuning, distillation, LoRA and adapter.

## Where it stands

One `fresh-confirmation` run passed. A fine-tuned Qwen3.5-4B was far more accurate than `fm` and had fewer harmful answers. It was level with the [stronger local model](stronger-local-model.md) on accuracy, from a file 30 percent of the size and in about half the wait. See [the run](../2026-12-25-purpose-trained-model/README.md#results) for the numbers.

The recommendation is to ship it as an optional local model. The owner has not decided. How the 2.74 GB file reaches users, and where it is hosted, are open.

## History

- 2026-12-25. Before the blind run, the owner ruled out a base model with a research-only license and allowed a local model to see the current folder. The owner also replaced the first goal of 19 in 20 correct, because the point is whether the model significantly improves accuracy.
- 2026-12-25. [First run](../2026-12-25-purpose-trained-model/README.md), on a fresh blind set of 200 requests graded by running each answer in a disposable macOS virtual machine. Against `fm`, correct answers went from 128 to 169 and harmful ones from 8 to 1, with 1 newly harmful. Qwen2.5-Coder-14B got 165 correct with 6 harmful on the same requests. It passed the wide-change rule against `fm`.
- 2026-12-25. The recording agent had first measured the result against Qwen2.5-Coder-14B and reported it as failed. The owner corrected this: the criterion is a significant gain over `fm`.

## Models and agents

Each row is one run or one later assessment of a run. The tested model wrote the commands that were measured, and the tested provider is how meant.sh reached it. The coding agent ran the work and judged the results, using its own model and provider.

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25 | Run | [Fine-tune a small open model on verified macOS commands](../2026-12-25-purpose-trained-model/README.md) | `passed` | Qwen3.5-4B with a LoRA fine-tune (round v4), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |

## Next

The owner decides whether to ship. These come first:

- Choose how the model file reaches users. Homebrew does not install it today. It could be a download command in the docs, as for the [stronger local model](../../CONFIGURATION.md#using-a-model-on-a-local-server), or a meant.sh command that fetches it.
- Choose where the file is hosted. Nothing is published yet. The base model's Apache-2.0 license allows publishing the result.
- Tell users to start `llama-server` with `--reasoning off`, or build that into the model's chat template. The setup steps in the docs don't have the option.
- Move the training tools and the virtual machine lab somewhere durable. They are in ignored local storage, so nobody else can retrain or regrade.

A retrain on 800 more cases (round v6) is running. Judge it on the second blind set, in a new record. Don't use the first blind set again.

Still untried:

- Requests that need the network, a Homebrew tool, `sudo` or a GUI. The training data and both sets leave them out.
- An adapter for Apple's on-device model. Check first whether the `fm` command can load one. If it can't, this way is closed.

Keep every blind set, and the cookbook, apart from the training pairs. A model trained on a test set makes that set useless.

See the run's [revisit conditions](../2026-12-25-purpose-trained-model/README.md#revisit-when).
