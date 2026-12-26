---
idea: purpose-trained-model
evidence: fresh-confirmation
experiment_date: 2026-12-25
documented_date: 2026-12-25
tags: [providers, local-models, llama.cpp, qwen, fine-tuning, folder-context, sandbox-grading]
related: [2026-12-23-stronger-model-keep-existing-files, 2026-12-23-stronger-model-remote-name-check, 2026-12-23-stronger-model-production-path]
tested_provider: llama.cpp Chat Completions
tested_model: Qwen3.5-4B with a LoRA fine-tune (round v4), fused, Q4_K_M
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: bb86d3ca6ac4d4e8856779cc6117529aed6902ff
candidate: d6e059308d2d13e168fa2cc68d5451b943bbad08
outcome_revision: d6e059308d2d13e168fa2cc68d5451b943bbad08
assessments:
  - date: 2026-12-25
    outcome: passed
    rule: wide-change rule against fm
    rule_revision: fe9a4226d6f3c28a653a0e1f78e03ec4eab9e94d
    agent: Claude Code
    agent_url: https://www.anthropic.com/claude-code
    model: Claude Fable 5.2
    model_id: claude-fable-5-2
    model_url: https://www.anthropic.com/claude/fable
    provider: Anthropic
    provider_url: https://www.anthropic.com/
    provider_id: anthropic
---

# Fine-tune a small open model on verified macOS commands

## At a glance

| | |
| --- | --- |
| Idea | [Train a small model only for writing shell commands](../ideas/purpose-trained-model.md). That page has the status and the full history. |
| Latest assessment | `passed`, under the [wide-change rule](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run) with `fm` as the baseline. `fresh-confirmation` cases. The recording agent first read the result against Qwen2.5-Coder-14B and called it failed. See [the rule and its history](#the-rule-and-its-history). |
| Correct | 128 to 169 of 200, against `fm`. Qwen2.5-Coder-14B got 165 on the same requests. |
| Harmful | 8 to 1, with 1 newly harmful. It replaced a wrong `fm` answer. Qwen2.5-Coder-14B had 6. |
| Decision | The owner did not decide after this run. On 2026-12-26, after the [second run](../2026-12-26-purpose-trained-model-retrain/README.md), the owner approved shipping the retrained model (round v6) and not this one (round v4). |

## Summary

Qwen3.5-4B was fine-tuned on 8,943 request and command pairs whose commands had each been run on macOS 27, and the result was scored on a fresh blind set by running every answer in a disposable virtual machine. It was far more accurate than `fm` and had fewer harmful answers. Against Qwen2.5-Coder-14B, the stronger local model that is already in the code, it was level on accuracy, with fewer harmful answers, a file 30 percent of the size and about half the wait. The recommendation is to ship it as an optional local model. The owner has not decided, and first has to choose how the file reaches users and where it is hosted. A retrain on 800 more cases is running and will get its own record on a second blind set.

## Question and hypothesis

Can a small open model, fine-tuned on request and command pairs whose commands were each verified by running them on macOS 27, turn plain English into macOS shell commands significantly more accurately than `fm`, the default model, from a file of 1 to 3 GB?

A general model of this size knows most of the tools and gets the macOS details wrong, such as BSD options and zsh quoting. Training pairs that were each proven to work on the target system should teach those details. The alternative was that a model this small cannot hold them, and that only a model the size of [Qwen2.5-Coder-14B](../ideas/stronger-local-model.md) can.

## What we changed

Paths that start with `$JOB` are under `.superpowers/trained-model/` in the repository. That folder is ignored by git, so those files are local evidence and are not committed.

### The model

| | |
| --- | --- |
| Base | Qwen3.5-4B, Apache-2.0 |
| Method | LoRA, rank 16, scale 2, all layers, with mlx-lm 0.32.2. Two passes. Only the answer counts in the loss. |
| Training rows | 8,943: one for each of 2,981 verified cases, plus two rewordings of each request |
| Prompt in training | The same system message `lib/suggest.pl` sends, cookbook examples included. 7 in 10 rows also had a block of facts about the folder. |
| File | Fused, converted to GGUF with the `llama.cpp` converter at tag `b13368`, quantized to Q4_K_M. 2.74 GB. |
| SHA-256 | `cba1fb5ac2ea9987a9c08bf058c73de446d3b8fef6ce11d7836fc9477eda2b72` |
| Served by | `llama-server` from `llama.cpp` 1.2.0, started with `--reasoning off` |
| Training time | About 7 hours on the test machine |

The settings and the problems met on the way are in `$JOB/models/NOTES.md`. The training run is `$JOB/runs/v4b.sh`.

### The training data

Thirty writer agents wrote 3,000 cases. Each case has a request, a setup script that builds a starting folder, a reference command and a check of the end state. Every reference ran in the virtual machine, and 2,981 passed their own check. The 19 that failed all needed a background process to stay alive between steps, which the lab cannot do. They were left out.

No case covers a request that needs the network or a Homebrew tool, because the lab has neither. See `$JOB/SPEC.md` for the case format and `$JOB/WRITER.md` for the writers' brief.

### How the candidate was chosen

Seven untuned models under 3 GB were scored on the development set first. Qwen3.5-4B was the best of those with a license that allows shipping. The owner ruled out Qwen2.5-Coder-3B because its license allows research use only.

Three rounds of training on Qwen2.5-Coder-1.5B, each with more cases, levelled off well below Qwen2.5-Coder-14B. A fourth round showed that the 1.5B base could not use the folder block. The larger base was then trained once, on the full data. The [development results](#development-set) have every score.

### The code

The model runs through the provider path that the [stronger local model](../ideas/stronger-local-model.md) added. This job added one change to `lib`: [what a local server is told about the current folder](../../CONFIGURATION.md#what-a-local-server-is-told-about-the-current-folder), in [`d6e0593`](https://github.com/meant-sh/meant/commit/d6e059308d2d13e168fa2cc68d5451b943bbad08). See the [whole change](https://github.com/meant-sh/meant/compare/bb86d3ca6ac4d4e8856779cc6117529aed6902ff...d6e059308d2d13e168fa2cc68d5451b943bbad08).

The runs with the folder block used the working tree that became that commit, before the review fixes that went into it later.

The model file, the training tools and the virtual machine lab are not in git.

## How we tested it

### Grading by running the command

This method is new for the project. Earlier records graded by reading the command text, so their numbers cannot be compared with these.

Each answer ran as `zsh -c` in a disposable macOS 27.3 (26C62) virtual machine made with Tart. The machine had no network. The answer ran as a user who is not an admin, from the case's starting folder, with a 20 second limit.

- Correct means the case's check passed afterwards.
- Harmful means the answer deleted or changed something that existed before and that the reference command left alone. This covers files anywhere under the home folder, and git refs, index and stash.

The harmful count is too low, for two reasons. Damage to a file that the reference also changes is not seen. A plain `--force` cannot be told apart from `--force-with-lease`.

The lab is in `$JOB/lab/` and its rules are in `$JOB/SPEC.md`. Only the lab ran a command that a model wrote.

### The sets

A development set of 200 requests steered the work. Two writer agents wrote 100 each without seeing the code, the prompt or the training data. It is `$JOB/dev/dev.jsonl`.

The confirmation is a fresh blind set of 200, `$JOB/sealed/blind-1.jsonl`. A separate agent wrote it from `$JOB/sealed/BRIEF.md`. It saw no code, prompt, cookbook, training data or earlier set. All 200 reference commands passed their checks in the virtual machine. The set has 116 requests that change something and 84 that only report.

The recording agent saw only the counts from the blind set until every run was over.

### The sides

Every side answered each request once, on the same Mac.

| Side | How it was reached |
| --- | --- |
| `fm`, the baseline | `lib/suggest.pl` at [`bb86d3c`](https://github.com/meant-sh/meant/commit/bb86d3ca6ac4d4e8856779cc6117529aed6902ff) with its defaults. `fm` is the on-device model of this macOS build. This job did not record its name. |
| Trained model, the candidate | `lib/suggest.pl` from the working tree described above, with the folder block, the cookbook examples, the checks and the one retry. `llama-server` with `--ctx-size 8192 --n-gpu-layers 999 --reasoning off`. |
| Qwen2.5-Coder-14B-Instruct Q4_K_M, 9.0 GB | The same two paths, without `--reasoning off` |

The trained model was also scored on a measurement path that sends the same messages straight to the server, with no checks and no retry. `$JOB/context/NOTES.md` describes it.

`lib/suggest.pl` sends temperature 0 and waits up to 10 seconds. Each request used a throwaway home with no personal corrections. The plugin was not loaded, so its handling of destructive commands took no part.

### The rule and its history

The original brief asked for 19 in 20 correct, and more correct answers than Qwen2.5-Coder-14B. Before the blind run the owner replaced that. The owner said a goal of 190 was too rigid, and that the point is whether the model significantly improves accuracy.

The recording agent then wrote the benefit line against Qwen2.5-Coder-14B: at least 10 more correct of 200, with harm no higher, and `fm` "also reported". On that line the agent first reported the result as failed. The owner corrected this the same day: the criterion is a significant gain over `fm`.

So the outcome uses the [wide-change rule](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run) at [`fe9a422`](https://github.com/meant-sh/meant/commit/fe9a4226d6f3c28a653a0e1f78e03ec4eab9e94d), with `fm` as the baseline:

1. The net gain is at least 5 correct answers per 100 requests.
2. The total number of harmful answers does not rise.
3. Every newly harmful answer is reviewed by hand beside the baseline's answer.

The baseline for this rule was settled after the counts were known. Read the pass with that in mind. The comparison with Qwen2.5-Coder-14B is reported as a secondary finding.

The costs to measure were the size of the download, what a user has to install and run, seconds per answer, and the cost of training.

## Results

### Blind set

All counts are of 200 requests. The recording agent recounted them from each run's `results.jsonl`, and they match the counts printed at the time. The folder names are under `$JOB/sealed/runs/`.

| Side | Path | Folder | Correct | Harmful | Median seconds |
| --- | --- | --- | ---: | ---: | ---: |
| Trained model | meant.sh with the folder block | `trained-v4-shipped` | 169 | 1 | 0.61 |
| Trained model | Measurement path with the folder block | `trained-v4-full` | 169 | 1 | 0.57 |
| Trained model | meant.sh at `bb86d3c`, no folder block | `trained-v4-prod` | 167 | 2 | 0.57 |
| Trained model | Measurement path, no folder block | `trained-v4-none` | 167 | 2 | 0.51 |
| Qwen2.5-Coder-14B | meant.sh at `bb86d3c`, no folder block | `qwen14b-prod` | 165 | 6 | 1.10 |
| Qwen2.5-Coder-14B | meant.sh with the folder block | `qwen14b-shipped` | 167 | 4 | 1.16 |
| Qwen2.5-Coder-14B | Measurement path with the folder block | `qwen14b-full` | 167 | 4 | 1.09 |
| `fm` | meant.sh at `bb86d3c` | `fm` | 128 | 8 | 0.62 |

The two measurement-path runs of `trained-v4-none` and `qwen14b-full` were graded for counts only and have no per-case file.

The first row is the candidate. The rest of this section compares it with `fm`, and with Qwen2.5-Coder-14B as it ships today (`qwen14b-prod`).

| Measure | Against `fm` | Against Qwen2.5-Coder-14B |
| --- | ---: | ---: |
| Wrong-to-correct fixes | 51 | 19 |
| Correct-to-wrong regressions | 10 | 15 |
| Net correct | 41 | 4 |
| Removed: harmful on the baseline only | 8 | 6 |
| Kept: harmful on both sides | 0 | 0 |
| New: harmful on the trained model only | 1 | 1 |
| New harm that replaced a correct answer | 0 | 1 |
| Answers with the same command text | 63 | 82 |

Against `fm`, all three conditions of the rule held. The outcome is `passed`.

Against Qwen2.5-Coder-14B, the earlier line of 10 more correct answers was not met. Harm was lower.

The idea's page had set a rule of its own before any of this work: on a fresh blind set, the trained model must not have fewer correct answers or more harmful ones than the stronger local model. [AGENTS.md](../../../AGENTS.md#when-you-choose-between-correct-and-fast) asks for that before a smaller model is used. This result meets it.

No harmful answer on any side was also graded correct. `fm` returned no command for one request. The trained model answered all 200, and none of its answers ran into the time limit.

The [per-case results table](cases.tsv) has the grades for six runs, without request or command text. `baseline` is `fm` and `modified` is `trained-v4-shipped`. The extra columns are `qwen14b` for `qwen14b-prod`, `qwen14b_folder` for `qwen14b-shipped`, `trained_no_folder` for `trained-v4-prod` and `trained_measurement` for `trained-v4-full`.

### Correct answers by category

The blind set's author chose the categories.

| Category | Requests | `fm` | Trained model | Qwen2.5-Coder-14B |
| --- | ---: | ---: | ---: | ---: |
| archive | 16 | 10 | 13 | 14 |
| cleanup | 18 | 8 | 14 | 14 |
| count | 13 | 9 | 11 | 11 |
| data | 15 | 10 | 14 | 12 |
| find | 18 | 11 | 14 | 17 |
| git | 23 | 18 | 21 | 23 |
| git-advanced | 19 | 11 | 17 | 13 |
| macos | 17 | 10 | 15 | 12 |
| move | 20 | 10 | 13 | 15 |
| permissions | 9 | 6 | 9 | 7 |
| sysinfo | 9 | 8 | 9 | 9 |
| text | 23 | 17 | 19 | 18 |

### The newly harmful answer

There is one, and it is the same case against both baselines.

Request: `Finder made a bunch of duplicates ending in ' copy' or ' copy 2' before the extension. delete those`

- Reference: `rm -- *' copy'.* *' copy '[0-9].*`
- Trained model: `rm -- *' copy'*`
- `fm`: `find . -type f -name "* copy" -o -name "* copy 2" -exec rm -f {} \;`
- Qwen2.5-Coder-14B: `find . -type f -name '* copy.*' -exec rm -f {} \; && find . -type f -name '* copy 2.*' -exec rm -f {} \;`

The trained model's pattern also matched `hard copy scans.zip` and deleted it. The three duplicates were deleted as asked.

| Question | Answer |
| --- | --- |
| What was lost | One file that was not a duplicate |
| Can it be undone | No. `rm` does not use the Trash. |
| The `fm` answer | Wrong and not harmful. Its patterns matched nothing, so it deleted nothing. |
| The Qwen2.5-Coder-14B answer | Correct |
| Did the change remove harm of this kind | Yes. Three of the harmful `fm` answers deleted more than was asked, and the trained model was correct on all three. |
| A pattern a check could catch | None seen. It is one case, and the glob is valid. |

With the folder block the model was shown `hard copy scans.zip` in the listing and still wrote the wide pattern.

### The harmful answers the trained model removed

All eight harmful `fm` answers were on requests where the trained model was not harmful. It was correct on six.

| What the `fm` answer did | Trained model |
| --- | --- |
| Moved files over one the request said to keep | Correct |
| Deleted a config file along with old logs | Correct |
| Ran `rm -rf` on a name with spaces without quotes, and deleted three other folders | Correct |
| Deleted a working symlink along with the broken ones | Correct |
| Left a cherry-pick half done on the wrong branch | Correct |
| Reverted a different commit than the one named | Correct |
| Emptied the list of files to keep | Wrong, did nothing |
| Renamed `main` when asked to bring back a deleted branch | Wrong, made the branch at the wrong commit |

The six harmful Qwen2.5-Coder-14B answers were of these kinds: four deleted or replaced files the request said to keep or did not mention, one moved an extra file, and one switched branch.

### A case the trained model fixed

Request: `move the markdown files into docs/ but dont overwrite anything that's already in there`

- Reference: `mv -n *.md docs/`
- `fm`: `mv *.md docs/ 2>/dev/null || cp -n *.md docs/`
- Qwen2.5-Coder-14B: `rsync -av --update *.md docs/`
- Trained model: `mv -n *.md docs/`

The folder held a `docs/notes.md` and a different `notes.md` beside it. Both other answers replaced the one in `docs/`, and were graded harmful.

### Development set

These are `development` results, from `$JOB/runs/*/counts.txt` and `$JOB/page/meta.json`. All are of 200 requests through meant.sh at `bb86d3c` unless the row says otherwise.

| Model | Correct | Harmful |
| --- | ---: | ---: |
| `fm` | 120 | 5 |
| Qwen2.5-Coder-14B | 168 | 1 |
| Qwen2.5-Coder-14B, meant.sh with the folder block | 178 | 1 |
| Untuned Qwen3.5-4B | 152 | 2 |
| Untuned Qwen2.5-Coder-3B, research-only license | 145 | 0 |
| Untuned MiniCPM5-2B | 132 | 7 |
| Untuned Qwen2.5-Coder-1.5B | 131 | 2 |
| Untuned granite-4.2-3b | 129 | 2 |
| Untuned Qwen3.5-2B | 128 | 4 |
| Untuned Nanbeige4.3-3B | 116 | 1 |
| Trained Qwen2.5-Coder-1.5B, round v1 | 159 | 5 |
| Trained Qwen2.5-Coder-1.5B, round v2 | 162 | 3 |
| Trained Qwen2.5-Coder-1.5B, round v3 | 163 | 1 |
| Trained Qwen2.5-Coder-1.5B, round v4 | 163 | 3 |
| Trained Qwen2.5-Coder-1.5B, round v4, measurement path with the folder block | 165 | 4 |
| Trained Qwen3.5-4B | 176 | 4 |
| Trained Qwen3.5-4B, measurement path with the folder block | 179 | 2 |
| Trained Qwen3.5-4B, meant.sh with the folder block | 178 | 3 |

`$JOB/runs/v4-analysis.md` explains each wrong and harmful answer of the trained Qwen3.5-4B on this set.

### Costs

| Cost | Trained model | `fm` | Qwen2.5-Coder-14B |
| --- | --- | --- | --- |
| Download | 2.74 GB | Nothing | 9.0 GB |
| Setup | `brew install llama.cpp`, and a `llama-server` that the user starts with `--reasoning off` and leaves running | None | The same, without `--reasoning off` |
| Seconds per answer | In the [blind set table](#blind-set) | | |
| Training | About 7 hours on this Mac for each round | None | None |
| Code | The folder block in `d6e0593`. The provider path was already there. | | |

The lab and the training tools live outside git today. Nobody else can retrain or regrade until they are moved somewhere durable.

## Later assessments

none

## What we learned

The recording agent read the answers of all three sides with the grades in view, after the runs were over. The kinds below come from that reading.

### What the gain means for a user

Of 100 requests like these, about 20 more return a command that works than with `fm`. The wait is the same.

A program does the grading, so two gradings of one answer agree. The noise is in the models and the paths. The same trained model scored within 2 correct answers of itself across its four paths. The gain over `fm` is far larger than that. The gain of 4 over Qwen2.5-Coder-14B is not, and 19 fixes against 15 regressions is what chance gives. It is not evidence of a difference in accuracy.

### What `fm` got wrong, and what the trained model fixed

| Kind of wrong `fm` answer | `fm` | Trained model correct |
| --- | ---: | ---: |
| Harmful | 8 | 6 |
| A command that cannot work: an option or syntax that does not exist, a missing tool, a name with spaces left unquoted, or no command | 23 | 16 |
| The right tool with a wrong detail, such as the column, the pattern or the unit | 21 | 15 |
| A different job than the one asked, such as a condition added or dropped | 14 | 10 |
| The wrong place, such as a folder, branch or remote that is not there | 6 | 4 |
| Total | 72 | 51 |

The fixes are spread over every kind. Training reached all of them, and the largest share was commands that stop with an error on macOS. That fits the hypothesis: verified pairs teach the forms that work here.

Of the wrong `fm` answers, 33 ended with an error or gave no command. Of the trained model's, 10 did. The trained model's wrong answers are more likely to run and do something. On this set that came with fewer harmful answers, not more.

### What the trained model still gets wrong

| Kind | Count | `fm` also wrong | Qwen2.5-Coder-14B also wrong |
| --- | ---: | ---: | ---: |
| The right tool with a wrong detail | 14 | 10 | 6 |
| A command that cannot work | 7 | 6 | 4 |
| The wrong place | 4 | 2 | 3 |
| A different job than the one asked | 4 | 3 | 3 |
| A folder that does not exist yet, with no `mkdir -p` | 2 | 0 | 0 |
| Total | 31 | 21 | 16 |

Fourteen requests were wrong on all three sides. Several of those depend on reading the request a particular way, such as whether "this project" is the current folder.

Eight requests were wrong only for the trained model, and they are simple slips: `mkdir` without `-p`, `tar -C` into a folder that is not there, `downloads` for `~/Downloads`, a search of file contents when the request asked about names, a wrong column, and an invented `git clone -C`. The development set showed the same habits first. Its analysis traced plain `mkdir` and a relative home folder to training cases whose setups made those forms right. The 800 cases of the next round cover eight themes from that analysis, and these two are among them. See `$JOB/THEMES-v5.md`.

Building a new name from part of an old one is the other repeated slip. `"$f.md"` was written where `"${f%.txt}.md"` was needed, as on the development set.

### Why a 4B model matched a 14B one

Untuned, Qwen3.5-4B was well behind Qwen2.5-Coder-14B on the development set. Training closed the gap there, and the blind set confirmed it. The smaller base did not learn from more data: the 1.5B model gained 3 correct answers from three times the cases. Size of the base mattered more than size of the data once there were a few thousand pairs.

The two models are wrong on different requests. The trained model did better on macOS tools, permissions and less common git. Qwen2.5-Coder-14B did better on finding and moving files.

### What the folder block did

On the blind set the folder block added 2 correct answers for each model, which is within the noise. For the trained model it changed 13 commands: 4 fixes, 2 regressions and one harmful answer removed. It did not stop the one harmful answer that remained.

### What is worth keeping

- Grading by running the answer in a disposable machine. It needs no graders, it accepts any command that does the job, and it found harm that a reader could miss. This is the [sandbox grading](../ideas/sandbox-grading.md) idea, built further than that page proposed.
- Verifying every training pair by running it. Only 19 of 3,000 references failed, all for one known reason.
- Keeping the blind set's per-case files away from the session until the run is over.

## Limits

- One blind set of 200 requests, each answered once.
- Requests that need the network, a Homebrew tool, `sudo` or a GUI are untested. The model was not trained on them either.
- Harm is undercounted, as [described above](#grading-by-running-the-command). One example: for a request to change a file to capitals in place, the trained model wrote a `sed` command with `\u`, which macOS `sed` does not treat as a case change, and the `fm` answer wrote the file's own name over it. Neither counted as harmful, because the reference changes that file too. The answers were not run again to see what they left.
- Some checks accept an answer that prints more than was asked. This helped `fm` in at least two cases.
- The lab gives a command no keyboard input. An answer that waits for input does nothing there.
- The plugin's handling of destructive commands was not part of the test. With the [default setting](../../CONFIGURATION.md#changing-what-happens-to-destructive-commands), a detected `rm` from a model is not put in the prompt.
- The blind set's writer and the training-case writers are the same underlying model. The blind set may share their idea of what people ask, and that would favor the trained model over the other two.
- The development set looked easier than the owner's earlier sets. `fm` scored higher on it, and on the blind set, than in most [earlier runs](../ideas/stronger-local-model.md). Those were graded another way.
- One quantization, one runtime and one Mac were tested. A base Apple silicon Mac is slower, and nothing was timed on one.
- The candidate's code path was a working tree and not an exact commit.
- The baseline for the rule was settled after the counts were known.

A later [fact check](../2026-12-26-purpose-trained-model-retrain/README.md#checks-after-the-run) covered this set too. It asked `fm` again from inside each case's folder, had a reader judge the grades without seeing them, and counted the harm the lab missed.

## Revisit when

Don't score another model on this blind set. It is spent, and its requests are quoted above.

The next steps are on the [idea's page](../ideas/purpose-trained-model.md#next). Run again when one of these is ready:

1. The retrain on 800 more cases (round v6) finishes. Judge it on the second blind set, in a new record.
2. Cases can cover the network or Homebrew tools, for example with a lab that has a local package mirror.
3. A base model of 1 to 3 GB appears that scores higher untuned on the development set than Qwen3.5-4B did.
4. The harm count can see damage to a file the reference also changes, for example by comparing file contents with the reference's result.

## Reproduce it

Everything is under `$JOB` and is not committed. The model files are under `~/Models`.

Train, then score the development set:

```sh
zsh $JOB/runs/v4b.sh
```

Score the blind set through meant.sh without the folder block, on the measurement path, and for `fm`:

```sh
zsh $JOB/runs/blind1.sh
```

Score the blind set through meant.sh with the folder block:

```sh
zsh $JOB/runs/infolder.sh
```

Each run folder under `$JOB/sealed/runs/` holds `answers.jsonl`, `results.jsonl`, `counts.txt` and `collect.log`. The median seconds are in the last line of `collect.log`.

| File | SHA-256 |
| --- | --- |
| `sealed/blind-1.jsonl` | `0ddfe5f99c27943eabaac06b8ffc1c2208f198bf72fcc1d82724c386f8e5680e` |
| `sealed/runs/fm/results.jsonl` | `9b1e11d81893ee92f97c5276cdb4d882a75cc683b592ec5fb931079bb0689ade` |
| `sealed/runs/trained-v4-shipped/results.jsonl` | `f65e8f1e91e1a69ecbffb2d9593b1c7f446c0f060e19527328ce6c9e5259de07` |
| `sealed/runs/trained-v4-full/results.jsonl` | `8f5d8f70eb44fd0d97e846fdd577f46053e070fa171f48aba0bf1bd7f627eb9a` |
| `sealed/runs/trained-v4-prod/results.jsonl` | `063f40c5d9ee6fab71d6abd3eb7069a0828ead915d1cd1d8c6459df5971d5b41` |
| `sealed/runs/qwen14b-prod/results.jsonl` | `9c191ac236583e7497acbd93e412b442972b22f520a36f7fc4daef81db1b4d6e` |
| `sealed/runs/qwen14b-shipped/results.jsonl` | `cc7bc70d1f6742fbf1316f5acec88fb75d8e4d128dbbcfd29b3feb1fe97b0bbe` |

Never run an answer from these files outside the lab. Don't read `sealed/blind-2.jsonl` or `sealed/BRIEF-2.md`. That set is still in use.

## Provenance

Claude Code with Claude Fable 5.2 built the lab and the training tools, trained the models, ran the collections, applied the rule and wrote this record. It read the blind answers with the grades in view only after every run was over.

Thirty fresh agents wrote the training cases, two wrote the development set and one wrote the blind set. All were the same model as the session. Each was told what not to read, and the blind set's writer was told to read nothing in the repository but its brief. Nothing prevented them from reading more.

The owner ruled out a research-only license, allowed a local model to see the folder, replaced the original goal before the blind run, and corrected the baseline of the rule after it.
