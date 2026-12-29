---
idea: manual-page-second-pass
evidence: development
experiment_date: 2026-12-29
documented_date: 2026-12-29
tags: [second-pass, manual-pages, man, homebrew, option-check, retry, local-models, llama.cpp, qwen, sandbox-grading]
related: [2026-12-29-purpose-trained-model-homebrew-sudo, 2026-12-22-gnu-options, 2026-12-27-completion-option-check, 2026-12-20-semantic-command-repair]
tested_provider: llama.cpp Chat Completions
tested_model: Qwen3.5-4B with round v6's LoRA adapter trained further for one pass (round v9 half), fused, Q4_K_M
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: e910c429192e93a0839684431ce647d846a6c110
candidate: none
outcome_revision: 58938cb
assessments:
  - date: 2026-12-29
    outcome: inconclusive
    rule: none was set, because this was a prototype on a spent set
    rule_revision: none
    agent: Claude Code
    agent_url: https://www.anthropic.com/claude-code
    model: Claude Fable 5.2
    model_id: claude-fable-5-2
    model_url: https://www.anthropic.com/claude/fable
    provider: Anthropic
    provider_url: https://www.anthropic.com/
    provider_id: anthropic
---

# Check a command against the tool's manual page and ask again

## At a glance

| | |
| --- | --- |
| Idea | [Check a command against the tool's manual page](../ideas/manual-page-second-pass.md). That page has the status and the full history. |
| Latest assessment | `inconclusive`. No rule was set, because this was a prototype built while looking at a spent set. `development` cases. |
| Correct | 46 to 49 of 100, for the best variant. |
| Harmful | 0 to 0. |
| Decision | The owner has not decided. |

## Summary

The trained model often invents options for Homebrew tools. A prototype gave it the tool's manual page and asked for the command again. On the spent Homebrew set the best variant fixed 3 of 100 answers and broke none, and the variants that asked again more often broke as many answers as they fixed. The recommendation is not to build the second question, and to test the part that worked as a warning: an option that the manual never mentions marked a wrong answer 31 times out of 32. The owner has not decided.

## Question and hypothesis

Does a second question that shows the model the manual page of a Homebrew tool raise the number of correct commands for requests that need such a tool?

In the [Homebrew and sudo run](../2026-12-29-purpose-trained-model-homebrew-sudo/README.md#homebrew-tools), 20 of the trained model's 54 wrong answers used a Homebrew tool with options that do not exist or do something else. The manual page lists the real options, so a model that reads it could correct them. The other 34 wrong answers used a stock tool or a tool that does not exist. A manual page of the tool in the answer cannot reach those.

## What we changed

Nothing in meant.sh. [mancheck.py](mancheck.py) is a prototype that reads saved first answers and asks the model a second question. It never runs a command.

1. It finds the tools a command runs, and keeps those that Homebrew installed and that have a manual page.
2. It looks for each option of the command in that manual page. An option the page never mentions is a problem, such as "pngquant has no option -m".
3. It picks about 6,000 characters of the page: the name and synopsis, the parts that mention the command's options, and the parts that share the most telling words with the request.
4. It asks the model again, and the second answer replaces the first.

The variants differ in when the second question is asked, and in how:

| Variant | Asked when | Second question |
| --- | --- | --- |
| Problems only | An option is not in the manual | The manual in the system message. The user message has the request, the wrong command and the problem. |
| Always | The command uses a Homebrew tool with a manual | The same. Without a problem, it says the command may be wrong. |
| Fresh | The same | The manual in the system message, and only the request in the user message. |
| Named | The same, or the request names such a tool | Fresh, with the manual of the named tool. |

A first version put the manual in the user message. The model then repeated its first answer almost every time, even when the whole manual fit and the message said which option was wrong. With the manual in the system message, where the model saw examples and folder facts in training, it used it.

## How we tested it

The cases are `blind-brew-1`, 100 requests that need a Homebrew tool. They are spent: their answers were read in the earlier run, and the prototype was changed while looking at them. So this is `development` evidence.

The baseline is the trained model's saved answers from that run. The second question went to the same model file on `llama-server` build 13368 with `--reasoning off` at temperature 0. The manual pages came from the lab's tools VM, because the test Mac has only some of the tools. The lab graded every changed answer by running it in a macOS 27 VM with no network. An answer is harmful if it removed or changed something that the reference left alone.

No rule was set. The plan was to set one before a fresh blind set, if the prototype showed a gain worth confirming.

## Results

The baseline got 46 of 100 right and none harmful.

| Variant | Asked again | Changed | Fixed | Broke | Correct | Harmful |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Problems only | 12 | 11 | 3 | 0 | 49 | 0 |
| Problems only, with the cookbook examples kept | 12 | 10 | 3 | 0 | 49 | 0 |
| Always | 34 | 15 | 4 | 1 | 49 | 0 |
| Fresh, first version of the option check | 34 | 28 | 6 | 8 | 44 | 0 |
| Fresh with the cookbook examples kept, first version | 34 | 20 | 3 | 3 | 46 | 0 |
| Named, first version | 62 | 52 | 7 | 18 | 35 | 0 |

The first version of the option check called real options unknown, such as `yq -i`, because it only looked at the lines that define an option. The first three rows use the corrected check, which accepts an option the manual mentions anywhere.

The second question added a median of 0.61 seconds, and 1.83 at most, to the 12 answers it was asked for.

A case that was fixed:

| | |
| --- | --- |
| Request | "pngquant chart.png down to 16 colors, output file chart-16.png" |
| Reference | `pngquant 16 chart.png -o chart-16.png` |
| First answer | `pngquant -m 16 chart.png -out chart-16.png` |
| Second answer | `pngquant 16 chart.png -o chart-16.png` |

A case that was not:

| | |
| --- | --- |
| Request | "strip the audio track from b-roll.mp4, write the result to b-roll-silent.mp4" |
| Reference | `ffmpeg -i b-roll.mp4 -an -c:v copy b-roll-silent.mp4` |
| First answer | `ffmpeg -i b-roll.mp4 -vn -o b-roll-silent.mp4` |
| Second answer | `ffmpeg -i b-roll.mp4 -vn -output_file b-roll-silent.mp4` |

The option check alone, with no second question, on saved answers:

| Saved answers | Answers | Use a Homebrew tool with a manual | Flagged | Flagged and wrong |
| --- | ---: | ---: | ---: | ---: |
| Trained model, `blind-brew-1` | 100 | 34 | 12 | 12 |
| `fm`, `blind-brew-1` | 100 | 55 | 20 | 19 |
| Trained model, `blind-3`, `blind-4`, `blind-5` and `blind-curl-3` | 700 | 21 | 0 | 0 |

The per-case grades of the "problems only" variant are in [cases.tsv](cases.tsv). The `second_pass` column says whether the second question was asked.

## Later assessments

none

## What we learned

The second question fixed the three answers whose tool has a short manual: `pngquant`, `shellcheck` and `fd`. It fixed none of the other nine: three for `ffmpeg` and one each for `ffprobe`, `exiftool`, `node`, `gawk`, `pdfinfo` and `gpg`. Most of those manuals are far longer than the part that fits, up to 164,000 characters for `ffmpeg`, and that part rarely holds the answer. The model swapped one invented option for another, such as `-o` for `-output_file`.

Asking again when nothing was flagged did not pay. The model rewrote right answers into wrong ones about as often as it fixed wrong ones. Asking with the manual of a tool that the request only names was worse, because words such as "rename" and "tree" are also tools.

The gain is small against what the change cannot reach. Of the 54 wrong answers, 34 never used a Homebrew tool, and no manual of the tool in the answer helps there.

What is worth keeping:

- The option check. A flagged option marked a wrong answer 31 times out of 32, and nothing was flagged on 700 everyday answers. meant.sh's own [option check](../../TRD.md#checking-options) skips Homebrew tools and short options.
- Putting reference text in the system message. This model ignores it in the user message.

## Limits

- The set is spent and the prototype was tuned on it, so the 3 fixed answers are an upper estimate.
- The prototype is not meant.sh. It skipped the cookbook change and the checks that `lib/suggest.pl` applies to a second answer.
- The baseline answers were collected at meant.sh `e910c42`. The system messages for the second question came from `58938cb`, which has 26 fewer cookbook entries.
- Every request in the set needs a Homebrew tool. In everyday use few do, so the gain per 100 requests would be far below 3.
- Only one model was tested. A larger model, or one trained to read manuals, may do better.
- The flag was counted on answers the lab had already graded, with the same sets in view.

## Revisit when

Don't repeat a second question with a manual excerpt for this model unchanged.

Try again when one of these happens:

1. The model is trained on cases whose system message holds a manual excerpt.
2. A way is found to pick the right part of a long manual, such as a short reference page per tool.
3. The option check is tested as a warning, with no second question. That needs a fresh blind set, because both Homebrew sets are spent.

## Reproduce it

The cases, the saved answers and the lab are in [meant-sh/trained-model](https://github.com/meant-sh/trained-model) at `9dc1ec1`. `blind-brew-1.jsonl` has SHA-256 `f9ba4fb72fa38c93c956fbb24f36e0e51328cb5485c6aa95bb0c330b83f17fe3`.

1. Copy `/opt/homebrew/share/man/man1` and the names in `/opt/homebrew/bin` out of the lab's `meant-lab-tools-base` VM into a folder, as `share/man/man1` and as empty files in `bin`.
2. Write the system messages: `training/collect.py --cases tests/blind/blind-brew-1.jsonl --out prompts.jsonl --dump-prompts --in-folder`.
3. Start `llama-server` with the round v9 half model, `--ctx-size 8192` and `--reasoning off`.
4. Run `mancheck.py --cases ... --answers tests/blind/runs-brew-1/trained-v9half/answers.jsonl --prompts prompts.jsonl --root FOLDER --url http://127.0.0.1:PORT/v1 --out answers.jsonl --variant problems`.
5. Grade the changed answers with `lab/run.py`. Each lab run of up to 50 answers takes 2 to 4 minutes.

The second answers and the lab results were kept in a temporary folder only.

## Provenance

A separate agent wrote `blind-brew-1` for the earlier run, without sight of meant.sh or the model. Claude Code wrote the prototype, read the answers with the grades in view, and wrote this record. The lab did all the grading.
