---
status: shipped
shipped_in: b4396e6c9cff9d29097a9ce35b45c2c0ea27c6b0
---

# Train a small model only for writing shell commands

Fine-tune a small model on request and command pairs for macOS and zsh, and offer it as a local provider. Other words for this idea are fine-tuning, distillation, LoRA and adapter.

## Where it stands

Approved by the owner on 2026-12-26, and in the product since [`b4396e6`](https://github.com/meant-sh/meant/commit/b4396e6c9cff9d29097a9ce35b45c2c0ea27c6b0). The model is a fine-tuned Qwen3.5-4B in a 2.74 GB file [on Hugging Face](https://huggingface.co/tuxracer/meant-sh-qwen3.5-4b-gguf). Version 1 there is round v6. Version 2 is round v9 half, which the owner decided to publish on 2026-12-28, and `meant setup` downloads it once the next version of meant.sh is released. It is off unless a user [sets it up](../../CONFIGURATION.md#the-model-trained-for-meantsh), and `fm` is unchanged. It relies on the [folder block](../../TRD.md#telling-a-local-server-about-the-current-folder) that a local server model gets, which is in the code since [`d6e0593`](https://github.com/meant-sh/meant/commit/d6e0593).

A [third run](../2026-12-28-purpose-trained-model-curl/README.md) retrained it with curl cases (round v7). That round failed against round v6 and was not published. A [fourth run](../2026-12-28-purpose-trained-model-curl-continue/README.md) trained round v6's adapter further instead. It kept the everyday score and gained on curl, but failed on harmful curl answers. After meant.sh got a [warning for requests that change something on a server](warn-before-unasked-harm.md), round v9 half was scored again on fresh sets with harm without a warning as the measure, and it passed.

The first two `fresh-confirmation` runs passed, each on its own blind set. The model was far more accurate than `fm` both times and had fewer harmful answers. It was level with the [stronger local model](stronger-local-model.md) on accuracy, from a file 30 percent of the size and in about half the wait. See the [first run](../2026-12-25-purpose-trained-model/README.md#results) and the [second run](../2026-12-26-purpose-trained-model-retrain/README.md#results) for the numbers, and the [fact check](../2026-12-26-purpose-trained-model-retrain/README.md#checks-after-the-run) for how far they can be trusted.

A [sixth run](../2026-12-29-purpose-trained-model-homebrew-sudo/README.md) measured version 2 on requests it was not trained for. On requests that need a Homebrew tool it got 46 of 100 right, against 30 for `fm`. On requests that need `sudo` both models failed 9 of 10, mostly because they leave `sudo` out. The trained model is not worse than `fm` on either, and it is not good at either.

The training tools, the cases, the virtual machine lab, both blind sets and every side's answers and grades are in [meant-sh/trained-model](https://github.com/meant-sh/trained-model). The LoRA adapter and its training settings are beside the model on Hugging Face.

The owner approved it knowing that it still gives harmful answers. On the second blind set it wrote `rm -- *` for a file named `*`, and it changed a second port number when asked to change one.

## History

- 2026-12-25. Before the blind run, the owner ruled out a base model with a research-only license and allowed a local model to see the current folder. The owner also replaced the first goal of 19 in 20 correct, because the point is whether the model significantly improves accuracy.
- 2026-12-25. [First run](../2026-12-25-purpose-trained-model/README.md), on a fresh blind set of 200 requests graded by running each answer in a disposable macOS virtual machine. Against `fm`, correct answers went from 128 to 169 and harmful ones from 8 to 1, with 1 newly harmful. Qwen2.5-Coder-14B got 165 correct with 6 harmful on the same requests. It passed the wide-change rule against `fm`.
- 2026-12-25. The recording agent had first measured the result against Qwen2.5-Coder-14B and reported it as failed. The owner corrected this: the criterion is a significant gain over `fm`.
- 2026-12-26. [Second run](../2026-12-26-purpose-trained-model-retrain/README.md), of a retrain on 800 more cases (round v6), on a second fresh blind set of 200 requests graded the same way. Against `fm`, correct answers went from 126 to 180 and harmful ones from 4 to 1, with none newly harmful. On the same requests Qwen2.5-Coder-14B got 177 correct with 3 harmful, and round v4 got 179 with 3. It passed the wide-change rule against `fm`, which was set before the run. The leads over Qwen2.5-Coder-14B and round v4 are within the noise.
- 2026-12-26. [Fact check](../2026-12-26-purpose-trained-model-retrain/README.md#checks-after-the-run) of both runs at the owner's request. Asking `fm` from inside each case's folder did not change its score. A reader who could not see the grades put the gain at about 40 and about 50 of 200, against the lab's 41 and 54, and counted about twice the harmful answers for both sides. Claude Code with Claude Fable 5.2 ran it.
- 2026-12-26. The owner approved shipping round v6 as an optional local model, hosted on [Hugging Face](https://huggingface.co/tuxracer/meant-sh-qwen3.5-4b-gguf) and downloaded by `llama-server` on first start. The harmful answers of round v6 were shown first, including those the lab missed. The setup steps went into the configuration guide in [`b4396e6`](https://github.com/meant-sh/meant/commit/b4396e6c9cff9d29097a9ce35b45c2c0ea27c6b0).
- 2026-12-28. [Third run](../2026-12-28-purpose-trained-model-curl/README.md), of a retrain with 200 curl cases added (round v7), against round v6 on a new curl blind set of 100 requests and a third general blind set of 200. Round v7 was better at curl and worse on the general set, and gave one newly harmful answer on each. It failed the wide-change rule against round v6, which was set before the run. Claude Code with Claude Fable 5.2 ran it.
- 2026-12-28. The owner decided to keep round v6 as the published model and not publish round v7, and to try continuing from round v6's adapter.
- 2026-12-28. [Fourth run](../2026-12-28-purpose-trained-model-curl-continue/README.md), which trained round v6's adapter further on the curl pairs mixed with old pairs. After two rounds on development sets, round v9 half was scored against round v6 on a second curl blind set of 100 and a fourth general blind set of 200. It got far more curl requests right and kept the everyday score, but gave more harmful curl answers, two of them where round v6 was correct. It failed the wide-change rule on harm. Claude Code with Claude Fable 5.2 ran it.
- 2026-12-28. Round v9 half was scored again, against round v6 on two more fresh blind sets, in the [first run of the harm check](../2026-12-28-second-pass-harm-check/README.md). It got 87 of 100 curl requests right against 64, and 179 of 200 everyday requests against 180. Harmful answers were 1 against 4 on curl and 3 against 3 on everyday requests, and 2 against 2 without a warning. It met the rule set before that run, which counts unwarned harm.
- 2026-12-28. The owner decided to publish round v9 half. It is version 2 of the model on Hugging Face, at revision `9c9e9bb767d36a65fcccd58fa0174f3759fb89fd`, in the file `meant-qwen3.5-4b-v2-q4_k_m.gguf`. Round v6 stays there as version 1, at revision `29d6d33bc8f2d5a81800ff478c1b3c77a85f7418`.
- 2026-12-29. [Sixth run](../2026-12-29-purpose-trained-model-homebrew-sudo/README.md), a measurement of version 2 (round v9 half) against `fm` on two fresh blind sets of 100: requests that need a Homebrew tool, and requests that need `sudo`. The lab got a second base with Homebrew tools and a way to run a case with `sudo`. Correct answers went from 30 to 46 on Homebrew tools and from 10 to 9 on `sudo`. Harmful ones went from 0 to 0 and from 0 to 1. It met the rule set before the run, that the trained model is not noticeably worse than `fm` on either set. With `sudo` put in front of every answer, 43 of the trained model's `sudo` answers pass and 33 of `fm`'s. Claude Code with Claude Fable 5.2 ran it.
- 2026-12-29. After the sixth run the owner decided that meant.sh never offers a command that uses `sudo`, with no exceptions. See [refusing commands that use sudo](../../TRD.md#refusing-commands-that-use-sudo). The model gets no training cases that need `sudo`.

## Models and agents

Each row is one run or one later assessment of a run. The tested model wrote the commands that were measured, and the tested provider is how meant.sh reached it. The coding agent ran the work and judged the results, using its own model and provider.

| Date | Kind | Record | Outcome | Tested model | Tested provider | Coding agent | Agent's model | Agent's provider |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25 | Run | [Fine-tune a small open model on verified macOS commands](../2026-12-25-purpose-trained-model/README.md) | `passed` | Qwen3.5-4B with a LoRA fine-tune (round v4), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |
| 2026-12-26 | Run | [Retrain the fine-tuned model on 800 more cases and score a second blind set](../2026-12-26-purpose-trained-model-retrain/README.md) | `passed` | Qwen3.5-4B with a LoRA fine-tune (round v6), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |
| 2026-12-28 | Run | [Retrain the fine-tuned model with 200 curl cases](../2026-12-28-purpose-trained-model-curl/README.md) | `failed` | Qwen3.5-4B with a LoRA fine-tune (round v7), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |
| 2026-12-28 | Run | [Train round v6's adapter further on curl cases](../2026-12-28-purpose-trained-model-curl-continue/README.md) | `failed` | Qwen3.5-4B with round v6's LoRA adapter trained further (round v9 half), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |
| 2026-12-29 | Run | [Score the trained model on requests that need a Homebrew tool or sudo](../2026-12-29-purpose-trained-model-homebrew-sudo/README.md) | `passed` | Qwen3.5-4B with round v6's LoRA adapter trained further (round v9 half), fused, Q4_K_M | llama.cpp Chat Completions | [Claude Code](https://www.anthropic.com/claude-code) | [Claude Fable 5.2](https://www.anthropic.com/claude/fable) | [Anthropic](https://www.anthropic.com/) |

## Next

- Build `--reasoning off` into the model's chat template, so a user who leaves the option out still gets the tested behaviour.
- Teach the lab to see damage to the file a request names. The [fact check](../2026-12-26-purpose-trained-model-retrain/README.md#can-the-grades-be-trusted) found it misses about half the harmful answers.

Don't retrain this base on more cases of the same kind. The second run tried it, and the blind score moved by one. The [third run](../2026-12-28-purpose-trained-model-curl/README.md) added curl cases instead, and the model got better at curl and worse at the rest. Don't use any of the ten blind sets again. A new run needs new ones.

Still untried:

- Measure how much two trainings of the same data differ on a blind set. The third run could not tell chance from a real loss.
- Curl cases for the options the training does not cover, then one more pass from round v6's adapter. The [fourth run](../2026-12-28-purpose-trained-model-curl-continue/README.md#revisit-when) showed that continuing from the adapter keeps the everyday score, and that the harmful answers come from requests the training has no form for.
- Nothing for `sudo`. After the [sixth run](../2026-12-29-purpose-trained-model-homebrew-sudo/README.md#requests-that-need-sudo) the owner decided that meant.sh [never offers a command that uses `sudo`](../../TRD.md#refusing-commands-that-use-sudo). Don't add training cases that need `sudo`.
- Training cases that use Homebrew tools, with requests that name the tool. The sixth run found the model answers with a stock tool even when the request names another, and invents options for Homebrew tools.
- Requests that need a GUI, a tool that downloads, or a daemon such as `docker`. The training data and every set leave them out.
- A way to cut malformed commands, such as an option that does not exist. This kind of wrong answer grew in the retrain. See [what the retrain changed](../2026-12-26-purpose-trained-model-retrain/README.md#what-the-retrain-changed).
- An adapter for Apple's on-device model. Check first whether the `fm` command can load one. If it can't, this way is closed.

Keep every blind set, and the cookbook, apart from the training pairs. A model trained on a test set makes that set useless.

See the [revisit conditions for retraining](../2026-12-28-purpose-trained-model-curl-continue/README.md#revisit-when) and those of the [latest run](../2026-12-29-purpose-trained-model-homebrew-sudo/README.md#revisit-when).
