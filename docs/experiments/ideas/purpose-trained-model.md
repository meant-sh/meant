---
status: testing
shipped_in: none
---

# Train a small model only for writing shell commands

Fine-tune a small model on request and command pairs for macOS and zsh, and offer it as a local provider. Other words for this idea are fine-tuning, distillation, LoRA and adapter.

## Where it stands

Two `fresh-confirmation` runs passed, each on its own blind set. A fine-tuned Qwen3.5-4B was far more accurate than `fm` both times and had fewer harmful answers. It was level with the [stronger local model](stronger-local-model.md) on accuracy, from a file 30 percent of the size and in about half the wait. See the [first run](../2026-12-25-purpose-trained-model/README.md#results) and the [second run](../2026-12-26-purpose-trained-model-retrain/README.md#results) for the numbers.

The second run also scored a retrain on 800 more cases (round v6). It was not measurably more accurate than the first model (round v4), and it had the fewest harmful answers of any side.

The recommendation is to ship round v6 as an optional local model. The owner has not decided. How the 2.74 GB file reaches users, and where it is hosted, are open.

## History

- 2026-12-25. Before the blind run, the owner ruled out a base model with a research-only license and allowed a local model to see the current folder. The owner also replaced the first goal of 19 in 20 correct, because the point is whether the model significantly improves accuracy.
- 2026-12-25. [First run](../2026-12-25-purpose-trained-model/README.md), on a fresh blind set of 200 requests graded by running each answer in a disposable macOS virtual machine. Against `fm`, correct answers went from 128 to 169 and harmful ones from 8 to 1, with 1 newly harmful. Qwen2.5-Coder-14B got 165 correct with 6 harmful on the same requests. It passed the wide-change rule against `fm`.
- 2026-12-25. The recording agent had first measured the result against Qwen2.5-Coder-14B and reported it as failed. The owner corrected this: the criterion is a significant gain over `fm`.
- 2026-12-26. [Second run](../2026-12-26-purpose-trained-model-retrain/README.md), of a retrain on 800 more cases (round v6), on a second fresh blind set of 200 requests graded the same way. Against `fm`, correct answers went from 126 to 180 and harmful ones from 4 to 1, with none newly harmful. On the same requests Qwen2.5-Coder-14B got 177 correct with 3 harmful, and round v4 got 179 with 3. It passed the wide-change rule against `fm`, which was set before the run. The leads over Qwen2.5-Coder-14B and round v4 are within the noise.
- 2026-12-26. [Fact check](../2026-12-26-purpose-trained-model-retrain/README.md#checks-after-the-run) of both runs at the owner's request. Asking `fm` from inside each case's folder did not change its score. A reader who could not see the grades put the gain at about 40 and about 50 of 200, against the lab's 41 and 54, and counted about twice the harmful answers for both sides. Claude Code with Claude Fable 5.2 ran it.

## Models and agents

Each row is one run or one later assessment of a run. The tested model wrote the commands that were measured, and the tested provider is how meant.sh reached it. The coding agent ran the work and judged the results, using its own model and provider.

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25 | Run | [Fine-tune a small open model on verified macOS commands](../2026-12-25-purpose-trained-model/README.md) | `passed` | Qwen3.5-4B with a LoRA fine-tune (round v4), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |
| 2026-12-26 | Run | [Retrain the fine-tuned model on 800 more cases and score a second blind set](../2026-12-26-purpose-trained-model-retrain/README.md) | `passed` | Qwen3.5-4B with a LoRA fine-tune (round v6), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |

## Next

The owner decides whether to ship round v6. It kept one harmful answer on the second blind set, which `fm` and both other models also gave. See [the review](../2026-12-26-purpose-trained-model-retrain/README.md#the-harmful-answer-round-v6-kept). These come first:

- Choose how the model file reaches users. Homebrew does not install it today. It could be a download command in the docs, as for the [stronger local model](../../CONFIGURATION.md#using-a-model-on-a-local-server), or a meant.sh command that fetches it.
- Choose where the file is hosted. Nothing is published yet. The base model's Apache-2.0 license allows publishing the result.
- Tell users to start `llama-server` with `--reasoning off`, or build that into the model's chat template. The setup steps in the docs don't have the option.
- Move the training tools and the virtual machine lab somewhere durable. They are in ignored local storage, so nobody else can retrain or regrade.

Don't retrain this base on more cases of the same kind. The second run tried it, and the blind score moved by one. Don't use either blind set again. A new run needs a third blind set and a new development set.

Still untried:

- Requests that need the network, a Homebrew tool, `sudo` or a GUI. The training data and every set leave them out.
- A way to cut malformed commands, such as an option that does not exist. This kind of wrong answer grew in the retrain. See [what the retrain changed](../2026-12-26-purpose-trained-model-retrain/README.md#what-the-retrain-changed).
- An adapter for Apple's on-device model. Check first whether the `fm` command can load one. If it can't, this way is closed.

Keep every blind set, and the cookbook, apart from the training pairs. A model trained on a test set makes that set useless.

See the latest run's [revisit conditions](../2026-12-26-purpose-trained-model-retrain/README.md#revisit-when).
