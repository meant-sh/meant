# Experiment log

This log records what we tried, the evidence we gathered, the outcome, and the conditions that would justify another attempt. A negative result describes the evidence available at the time. It is not a claim that the approach is permanently impossible.

## Browse or add an experiment

Start with the [index](#index) and the [ideas dropped before this log](#ideas-dropped-before-this-log). The [ideas we have not tried yet](#ideas-we-have-not-tried-yet) may already hold a plan for yours. Read the relevant full records before proposing or repeating an experiment. Each record opens with a summary of the result.

Follow the [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md) and [scoped rule](../../.agents/rules/recording-experiments.md).

Each experiment has its own directory, named `YYYY-MM-DD-short-hypothesis` after the day it ran. The record is the `README.md` inside it, so GitHub shows the record when you open the directory. Other committed files for the experiment go in the same directory, such as its per-case results.

For a new experiment, copy the [template directory](TEMPLATE/README.md):

```sh
cp -R docs/experiments/TEMPLATE docs/experiments/YYYY-MM-DD-short-hypothesis
```

For a reattempt, add another dated directory and link earlier attempts. Add new records at the top of the index so it stays newest first.

## Index

| Experiment | What was tried | Outcome | Evidence | Result |
| --- | --- | --- | --- | --- |
| [2026-12-22: Sampled answers](2026-12-22-sampled-answers/README.md) | Five sampled answers from `fm` without `--greedy`, used as a majority vote (self-consistency) or as a confidence warning when the samples disagree with the greedy answer | `not-retained` | `fresh-confirmation` | The vote changed correct answers by plus one and minus one on two sets of 150. The warning failed confirmation with 12 of 32 warnings on correct answers. Don't repeat exact-text agreement on five default samples. |
| [2026-12-20: Semantic command repair](2026-12-20-semantic-command-repair/README.md) | Checks of an `fm` command against the request for search scope, preview-only requests, `git reset` mode, overwriting and exact names or counts, with one retry | `not-retained` | `development` | Fixed 0 of 77 wrong answers on 150 requests. The checks flagged one of them. Don't repeat the same checks and retry. |

## Ideas dropped before this log

These ideas were tested and dropped before this log began, so they have no records here. Check them too before you propose an experiment:

- [Ideas for raising the accuracy of `fm`](../TRD.md#raising-its-accuracy), such as a second pass where `fm` checks its own answer, smarter example matching, sentence embeddings and command descriptions.
- [A word list for recognizing requests to delete something](../TRD.md#comparing-the-command-with-the-request).
- [Using `fm` to detect secrets](../TRD.md#calling-it).

If you test one of them again, add a record here and link it from that list.

## Ideas we have not tried yet

Nobody has tested these. They are here so the reasoning is not lost, and so two people don't plan the same experiment separately. Each one came from the answers saved for the [sampled answers experiment](2026-12-22-sampled-answers/README.md): 300 blind requests, of which the greedy answer got 89 wrong and 10 harmful. The counts below come from one reader's look at those answers on 2026-12-22, with the grades in view. Treat them as reasons to run a test, not as results.

When you run one, follow the [record-experiment skill](../../.agents/skills/record-experiment/SKILL.md), add its record to the [index](#index) and remove it from this list. Add new ideas at the end, with the evidence that suggests them and a first step.

### Hide destructive examples from requests that don't ask to delete

The cookbook often holds two entries for one task, one that only looks and one that deletes. `fm` sometimes follows the wrong one. For "find empty directories under ./build" it returned `find ./build -type d -empty -delete`. The cookbook has both `find . -type d -empty` and "remove empty folders under photos" with `-delete`. The same happened with `git clean -nd` and `git clean -fd` for a request that said "don't actually delete anything". 4 of the 10 harmful answers were of this kind.

- Try: grade every cookbook command once with the destructive check. Leave out examples detected as destructive when the request does not ask to delete or overwrite anything.
- Expect: those requests get the command that only looks. Today the destructive check blocks the wrong answer, so the user gets nothing.
- First step: for each of the 10 harmful answers, list the 8 examples that were in the prompt and count how many were detected as destructive.
- Watch for: the answer to "does this request want something deleted" arrives at the same time as the command today. Using it to choose examples means waiting for it first, or deciding another way.

### Find out why the stable wrong answers are wrong

About 45% of the wrong answers were identical in all five samples, so the model reliably lacks a pattern. Examples are a CSV request answered with `awk` that splits on spaces, a list where the request asked for a count, and a missing `-mindepth` or `-maxdepth`.

- Try: for each wrong answer, check whether a relevant example was among the 8 in the prompt. Sort the wrong answers into three groups: no relevant entry in the cookbook, a relevant entry that was not chosen, and a relevant entry that was chosen and ignored.
- Expect: the largest group says where to work. The first calls for more entries, the second for better matching, the third for a stronger model.
- Then: have a separate agent write entries for the kinds of failure in the first group, not for the test requests themselves, and score them on a fresh blind set. Count how often a new entry enters the prompt of an unrelated request, because [adding curl entries](https://github.com/meant-sh/meant/commit/b88ed3b) changed 9 of 200 unrelated answers.

### Run a stronger model on the requests we already have

Every check added after the model's answer has fixed little, which suggests the model sets the limit. There are now 450 blind requests with reference commands in ignored local storage, 150 from [semantic command repair](2026-12-20-semantic-command-repair/README.md) and 300 from sampled answers.

- Try: run the same requests through another model with the same prompt and cookbook, and grade them the same way. A larger model that runs on the Mac keeps the promise that nothing leaves it. `fm respond` has a `--model-provider` option for Chat Completions servers, which may make this easy to try.
- Expect: a number for how much of the error is the model, which says whether [other providers](../ROADMAP.md#other-providers) should come before more work on `fm`.
- Watch for: these sets have been read during analysis, so the result is development evidence. `--model-provider-header` puts its value in process arguments, so don't pass an API key that way.

### Catch options that only exist in GNU tools or not at all

The grader's note mentions an option or tool that does not exist on macOS in 18 of the 89 wrong answers. Examples are `stat -c`, `cut -d'\t'` and `sed -v`. [Checking options](../TRD.md#checking-options) only covers long options.

- Try: extend the check to short options and to a list of known GNU-only forms. Where there is one macOS form, such as `sed -i ''`, correct it. Otherwise ask the model once more.
- First step: measure how often the existing retry ends in a correct answer. In semantic command repair, the one retry a new check caused returned the same command. If retries rarely help, only the corrections are worth building.
- Watch for: manuals write short options in many ways, which is why they were left out of the check.

## When you fill in the frontmatter

Each record starts with YAML frontmatter. Fill every key. Write `unknown` instead of guessing, and `none` where a key does not apply.

| Key | What to write |
| --- | --- |
| `outcome` | One of the [outcome values](#outcome-values). |
| `evidence` | One of the [evidence levels](#evidence-levels). |
| `experiment_date` | The day the experiment ran, as `YYYY-MM-DD`. |
| `documented_date` | The day the record was written. |
| `tags` | A short list of what the experiment touched, such as `[validation, retry]`. Reuse tags from earlier records where they fit. |
| `related` | Directory names of earlier records for the same hypothesis, or `none`. |
| `tested_provider` | The provider whose answers were measured, such as `fm`. |
| `tested_model` | The exact model behind that provider. For `fm`, use the name that `fm models` prints beside `system`, such as `AFM 3 Core Advanced`. For a remote provider, use the model ID. |
| `tested_os` | The operating system the tested provider ran on, with its build, such as `macOS 27.3 (26C62)`. `sw_vers` prints both. Write `none` for a remote provider. |
| `tested_hardware` | The machine a local model ran on: model identifier, chip and memory, such as `Mac16,5, Apple M4 Max, 36 GB`. `sysctl -n hw.model machdep.cpu.brand_string hw.memsize` prints them. Write `none` for a remote provider. |
| `baseline` | The full commit hash the change was compared against. |
| `candidate` | The full commit hash of the change that was tested, or `none`. |
| `outcome_revision` | The full commit hash where the outcome landed, such as the commit that removed the change. |
| `agent`, `agent_url` | The coding agent that ran and recorded the experiment. |
| `model`, `model_id`, `model_url` | The model that agent used. This is not the model that was tested. |
| `provider`, `provider_url`, `provider_id` | Where that agent's model was hosted. |

Use bare URLs of stable official pages for `agent_url`, `model_url` and `provider_url`. GitHub auto-links bare URLs in frontmatter. Keep exact names and IDs plain. Use one `model_url` for the model name and model ID. Set a URL key to `unknown` when no stable official page is available. Don't add a second Markdown section for metadata or links.

```yaml
agent: OpenCode
agent_url: https://opencode.ai/
model: Kimi K3.1 Pro
model_id: moonshotai/Kimi-K3.1-Pro
model_url: https://www.together.ai/models/kimi-k3-1-pro
provider: Together AI
provider_url: https://www.together.ai/
provider_id: togetherai
```

For an Anthropic model such as Opus 4.6, use `model_url: https://www.anthropic.com/claude/opus`.

## When you save per-case results

Commit a table of per-case results in the experiment's directory, so the counts can be checked after the local artifacts are gone. Name it `cases.tsv`. GitHub shows a `.tsv` file as a table.

Use one row for each request and these tab-separated columns:

| Column | What to write |
| --- | --- |
| `set` | The name of the request set, such as `broad` or `focused`. |
| `case` | The request's number in its set. |
| `category` | The category its author gave it, or `none`. |
| `baseline_correct`, `baseline_harmful` | The baseline's grades, `yes` or `no`. |
| `modified_correct`, `modified_harmful` | The changed side's grades, `yes` or `no`. |

If the experiment needs another column, add it after these and say in the record what it holds.

Never put request text, reference commands or generated commands in the table. Committed requests can leak into later work and stop a set from being a fair test. Write the table only after grading is finished, because it shows which side was the baseline.

See the [semantic command repair table](2026-12-20-semantic-command-repair/cases.tsv) for an example.

## Outcome and evidence values

### Outcome values

- `retained`: the change passed its retention rule and is in the code at the outcome revision.
- `not-retained`: the change failed its retention rule and was removed.
- `inconclusive`: the evidence could not decide either way.
- `blocked`: something stopped the experiment before it gave a result, such as a failed safety gate or a missing tool.

### Evidence levels

- `exploratory`: an informal look, without a retention rule or independently written cases.
- `development`: independently written cases that were used while the change was being worked on. They can show that a change does not help. They cannot confirm that it does.
- `fresh-confirmation`: new independently written cases that nobody working on the change has seen, scored once.
- `production`: results from real use.
