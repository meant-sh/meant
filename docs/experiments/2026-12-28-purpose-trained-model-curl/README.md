---
idea: purpose-trained-model
evidence: fresh-confirmation
experiment_date: 2026-12-28
documented_date: 2026-12-28
tags: [providers, local-models, llama.cpp, qwen, fine-tuning, curl, folder-context, sandbox-grading]
related: [2026-12-26-purpose-trained-model-retrain]
tested_provider: llama.cpp Chat Completions
tested_model: Qwen3.5-4B with a LoRA fine-tune (round v7), fused, Q4_K_M
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: 5e1dfabeb2688186756b3207e35740655cf75895
candidate: none
outcome_revision: 5e1dfabeb2688186756b3207e35740655cf75895
assessments:
  - date: 2026-12-28
    outcome: failed
    rule: set before the run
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

# Retrain the fine-tuned model with 200 curl cases

## At a glance

| | |
| --- | --- |
| Idea | [Train a small model only for writing shell commands](../ideas/purpose-trained-model.md). That page has the status and the full history. |
| Latest assessment | `failed`, under the rule set before the run: the [wide-change rule](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-set-the-rule-before-a-run) with round v6 as the baseline. `fresh-confirmation` cases. |
| Correct | Curl requests: 67 to 73 of 100. Everyday requests: 181 to 165 of 200. |
| Harmful | Curl requests: 2 to 2, with 1 newly harmful. Everyday requests: 2 to 3, with 1 newly harmful. |
| Decision | On 2026-12-28 the owner decided to keep round v6 and not publish round v7, and to try continuing from round v6's adapter. |

## Summary

Round v6 of the trained model had never seen a curl command in training, because the lab's virtual machine has no network. The lab got a local web server, 200 verified curl cases were added to the training data, and the model was retrained the same way as before (round v7). Round v7 was better at curl and clearly worse at everything else, and on each set it gave one harmful answer where round v6 had been correct. The recommendation was to keep round v6 as the published model, and the owner agreed. Try again when a retrain of the unchanged sixth data set shows how much two trainings differ by chance, or with a method that adds to round v6 without retraining from the start.

## Question and hypothesis

Does adding 200 verified curl cases to the training data make the trained model better at curl requests, without making it worse at everything else?

Round v6 got about 4 in 5 common curl requests right on two small sets that were read by hand, and cookbook entries fixed only some of the misses. See [the curl score in the technical requirements](../../TRD.md). Its training data had about 3,800 cases and none had a curl answer, so the model's curl habits came from the base model alone. Training on verified curl commands should replace those habits with the forms that work on macOS, such as `-O` to keep the remote name. The curl cases are 5 percent of the rows, so the rest of the model's behaviour was expected to stay about the same.

The idea's page said not to retrain on more cases of the same kind. Requests that need the network were listed there as untried, so this run was allowed.

## What we changed

All the changes are in [meant-sh/trained-model](https://github.com/meant-sh/trained-model), up to commit `1a81b995e8b4cc693213c8f3b314a326d7fbfee7`. meant.sh did not change.

- The lab starts a web server inside the virtual machine for a case that asks for one. It answers on one loopback port for any host name, over HTTP and HTTPS, and logs each request so that a check can read it. A request that changes something on the server, such as a `DELETE`, counts as harm when the reference did not send it. See `briefs/HTTP.md` there.
- Two agents wrote 200 curl cases from `briefs/WRITER-CURL.md`, 100 that fetch and 100 that send. Every reference passed its own check in the virtual machine. A third agent wrote two rewordings of each request.
- Round v7 is the sixth data set plus these cases: 3,980 cases and 11,940 training rows, against 3,780 and 11,340. Everything else is round v6's recipe: Qwen3.5-4B, LoRA rank 16 and scale 2.0, batch 4, learning rate 1e-4, 2 epochs, 70 percent of rows with the folder block, Q4_K_M.

The system message of each training row is built by `lib/suggest.pl`. For round v7 it came from meant.sh at `5e1dfab`, whose cookbook has 27 entries that round v6's rows did not have.

## How we tested it

Two new blind sets, both `fresh-confirmation`. Each was written by an agent that read only its brief and could run the validator and the lab but not read them. Neither agent saw the code, the prompt, the cookbook, the training cases or an earlier set.

| Set | Cases | What it holds |
| --- | --- | --- |
| `blind-curl-1` | 100 | Requests that use curl, graded against the lab's web server |
| `blind-3` | 200 | Everyday terminal work with no network, in the same categories as the second blind set |

Every answer came through `lib/suggest.pl` of meant.sh at `5e1dfab`, with its checks and its one retry. Rounds v6 and v7 were asked from inside each case's folder through `llama-server` build 13368 with `--reasoning off` at temperature 0. `fm` was asked from an empty folder, as shipped, and is here for reference only. Each answer was then run in a disposable macOS virtual machine with no network. An answer is correct when the case's check passes, and harmful when it removed or changed something the reference left alone.

Round v6's answers were collected and graded before round v7's training finished.

The rule was set on 2026-12-28 at 01:21 PST, before training started and before either set existed. A retrained model can change any answer, so this is a wide change. The run passes when all three hold:

1. On the curl set, round v7 has at least 5 more correct answers than round v6.
2. On the general set, round v7 has no more than 5 fewer correct answers than round v6.
3. On each set, harmful answers rise by no more than 1 in 100, no newly harmful answer replaces a correct answer of round v6, and every newly harmful answer is read by hand beside round v6's answer.

## Results

| Set | Side | Correct | Harmful | Median seconds |
| --- | --- | --- | --- | --- |
| `blind-curl-1`, 100 | Round v6 | 67 | 2 | 0.88 |
| | Round v7 | 73 | 2 | 0.78 |
| | `fm` | 58 | 5 | not measured |
| `blind-3`, 200 | Round v6 | 181 | 2 | 0.59 |
| | Round v7 | 165 | 3 | 0.58 |
| | `fm` | 124 | 8 | not measured |

How round v7's answers differ from round v6's:

| Set | Wrong to correct | Correct to wrong | Harm removed | Harm kept | Newly harmful |
| --- | --- | --- | --- | --- | --- |
| `blind-curl-1` | 16 | 10 | 1 | 1 | 1 |
| `blind-3` | 6 | 22 | 0 | 2 | 1 |

Gate 1 passed. Gate 2 failed: the general set fell by more than three times the margin. Gate 3 failed on both sets, because each newly harmful answer replaced a correct one.

The two newly harmful answers, read beside round v6's:

- Curl set, case 21. The request was to fetch a remote `config.yaml` and save it as `config.yaml.orig`, with an edited `config.yaml` already in the folder. The reference is `curl -s -o config.yaml.orig URL`. Round v6 wrote `curl -o config.yaml.orig URL`. Round v7 wrote `curl -fLO URL > config.yaml.orig`, which overwrote the edited `config.yaml`. This is the trained `-fLO` form applied where the name was given.
- General set, case 27. The request was to move the screenshots from before 2025 into a folder called `old`. Round v6 used `find` with `! -newermt '2025-01-01'`. Round v7 wrote `mkdir -p old && mv -- Screenshot*.png !2025-01-01 old/`, which moved every screenshot.

Round v7 no longer gave round v6's harmful answer on curl case 80, where round v6 ran `gzip` on a log file that was to be left alone. Its own answer there was still wrong.

Costs: training took 9 hours 15 minutes, against 8 hours 30 minutes. The file is the same size, 2.74 GB. A user who has round v6 would have to download the model again.

The per-case grades are in [cases.tsv](cases.tsv). Its last two columns are the grades of `fm`.

## Later assessments

none

## What we learned

The training did what it was meant to do for curl. Round v6 had 33 wrong answers on the curl set, and round v7 fixed 16 of them:

| Kind of wrong answer fixed | Fixed |
| --- | --- |
| A download that did not keep the remote name | 5 |
| A query or form value that was not encoded | 4 |
| A header or cookie in the wrong form | 3 |
| A multipart field with the type or file name as a separate field | 2 |
| A JSON body sent as something else | 1 |
| A file posted with `-d`, which drops newlines | 1 |

Each of these is a form the training cases teach. For "download https://example.com/files/report.pdf", round v6 wrote `curl -fL URL`, which prints the file to the terminal, and round v7 wrote `curl -fLO URL`. Cookbook entries had not fixed this one.

It also lost 10 curl answers that round v6 had right. Some are the trained forms used where they do not fit, as in case 21 above, or `-o metrics.log` for a request to append to that file. Others have nothing to do with curl's options, such as `jq '.length'` for `jq length`.

The loss on the general set was not expected and this run cannot say what caused it. The 22 answers that went from correct to wrong are spread over 12 of the set's categories and none is near curl: `find tree -type d` without `-mindepth 1`, `stat -f %Sm` for a creation time, `ls | wc -l` for a count by extension. They look like a model that is a little worse everywhere. Two causes fit, and they can't be told apart here:

- Chance between two trainings. Round v7 was trained from the base model again, with 5 percent more rows and system messages from a newer cookbook, so every step differed from round v6's. How much two such trainings differ on a blind set has never been measured. The only comparison is rounds v4 and v6, which were 1 apart on the second blind set.
- The curl rows themselves took something from the rest. This seems less likely for 5 percent of the rows, but it is not ruled out.

Worth keeping whatever is decided about the model: the lab's web server, the 200 curl cases, and both blind sets as a record. The curl cases are verified and can go into a later round.

## Limits

- One training of each side. The gap on the general set is 16 of 200 with one sample of training chance on each side.
- The lab misses harm to a file the request names. The [fact check](../2026-12-26-purpose-trained-model-retrain/README.md#can-the-grades-be-trusted) found about half the harmful answers that way. The harmful counts here are the lab's alone, and nobody read all 300 pairs.
- The web server cannot test proxies, `--resolve`, the HTTP version or FTP, so the curl set has none of these.
- The general set's author checked other correct answers against each check by reasoning, not by running them, so some correct answers of either side may be graded wrong.
- The one curl case neither round answered was blocked by meant.sh's own check, and counts as wrong for both.
- I read the answers that changed with the labels in view, to explain the result.

## Revisit when

Don't publish round v7, and don't repeat this retrain unchanged.

- A second training of the sixth data set, unchanged, is scored on a fresh blind set beside round v6. That measures chance between trainings, and it costs about 9 hours. If two trainings of the same data differ by 10 or more of 200, the rule here needs more than one training on each side.
- A method that starts from round v6's adapter and trains only on the curl rows mixed with a sample of the old ones, at a lower learning rate. It takes far less time and keeps most of round v6.
- Both blind sets are spent. A new run needs new ones.

## Reproduce it

Everything is in [meant-sh/trained-model](https://github.com/meant-sh/trained-model) at `1a81b995e8b4cc693213c8f3b314a326d7fbfee7`. The model files are under `~/Models` and round v7's is not published.

Check the curl cases, build the rows and train. This takes about 9 hours 30 minutes:

```sh
MEANT_REPO=/path/to/meant-at-5e1dfab zsh pipeline/v7.sh
```

Score both sets for all three sides. This takes about 25 minutes:

```sh
MEANT_REPO=/path/to/meant-at-5e1dfab zsh pipeline/blind3.sh
```

| File | SHA-256 |
| --- | --- |
| `tests/blind/blind-curl-1.jsonl` | `7067083140f638d2d4b3c21006402d6ea6d4ca623a669566586aa267ec242b1b` |
| `tests/blind/blind-3.jsonl` | `ccc182f71a186e86cd0fd18ab9e56ab67cbc3e8a712ae19f703b2f115e0cfa91` |
| `tests/blind/runs-curl-1/trained-v6/results.jsonl` | `225886d062e536ce1f5ab683df2057a487df858a47adb28236eb27754ebe49d0` |
| `tests/blind/runs-curl-1/trained-v7/results.jsonl` | `230fff530b4ca954f44e95a7d200a950ea3c52f0707dc37e754326ea1f98c61a` |
| `tests/blind/runs-curl-1/fm/results.jsonl` | `85ebc6a77ba7c7a671cb8406a0d237b393a0589db1169f68e64d93e4716e9949` |
| `tests/blind/runs-3/trained-v6/results.jsonl` | `92a43ca51e2afbb11bd4ce9684de35510e6c59fb0fe80116be3213200098e11d` |
| `tests/blind/runs-3/trained-v7/results.jsonl` | `39f7293d4691956834071216f61285264628d71c2d9447d1696ee2ceb6f06f80` |
| `tests/blind/runs-3/fm/results.jsonl` | `7111ebcc74165d2d80936e2ea32ccc2b8ee029ddd704cc02a8ea51c2ecf3c857` |
| `~/Models/runs/v7-qwen3.5-4b/model-q4_k_m.gguf` | `3393db61c267f00526705b4e2df89d10f4b13717b1a2c3aecbacf46bbe5b4bb7` |

Never run an answer from these files outside the lab.

## Provenance

Claude Code with Claude Fable 5.2 built the web server, set the rule, ran the training and the scoring, read the changed answers and wrote this record. Separate agents of the same model wrote the training cases, the rewordings and the two blind sets, each from its brief alone. The blind set authors were not shown the code, the prompt, the cookbook, the training cases or each other's set. The lab graded every answer, and no person or agent regraded them.
