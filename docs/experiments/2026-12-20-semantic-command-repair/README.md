---
status: dropped
latest_outcome: failed
latest_assessed: 2026-12-22
evidence: development
experiment_date: 2026-12-20
documented_date: 2026-12-22
tags: [validation, retry, fm]
related: none
thread: request-checks
follow_up: none
tested_provider: fm
tested_model: AFM 3 Core Advanced
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: c95920fa7e3fcec2ad2e04683aa615b04f215d62
candidate: 9668790db97ac575dfec6da16b5fafcf23c7bffe
outcome_revision: eac762db88e9a57cb780aebe2d2f840f44c1459c
assessments:
  - date: 2026-12-22
    outcome: failed
    rule: set before the run
    rule_revision: none
    agent: OpenCode
    agent_url: https://opencode.ai/
    model: Kimi K3.1 Pro
    model_id: moonshotai/Kimi-K3.1-Pro
    model_url: https://www.together.ai/models/kimi-k3-1-pro
    provider: Together AI
    provider_url: https://www.together.ai/
    provider_id: togetherai
---

# Semantic command repair

## At a glance

| | |
| --- | --- |
| Approved | No |
| Latest assessment | `failed`, under the rule set before the run. `development` cases. |
| Correct | 73 to 73 of 150 |
| Harmful | 6 to 6, with none newly harmful |
| Decision | The change was removed and the comparison harness was kept. |
| Next | Nothing planned. See [Revisit when](#revisit-when). |

## Summary

We added five checks that compare the command `fm` suggests with the request, and asked `fm` once more when a check found a problem. On 150 new requests the baseline got 77 wrong, and the change fixed none of them. All 100 answers in the broad set were identical with and without the change. One of 50 in the focused set differed, only by an added warning.

The checks found a problem in one of the 77 wrong answers. Most wrong answers were wrong in ways the checks did not look for. The change was removed and the comparison harness was kept. Try again only when one of the conditions under [Revisit when](#revisit-when) is met.

## Question and hypothesis

Can checks of a suggested command against the request, with one retry, fix wrong commands without breaking right ones or causing new harm?

The checks were deterministic and specific to the request. This was not a general review by the model of its own answer. The experiment also asked whether `fm` makes errors that checks like these can repair.

Five checks, called validators, looked plausible because each targets a mismatch that can be seen by reading the request and the command:

1. Search scope: keep `find` search roots inside the requested folder.
2. Preview-only deletion: reject commands that delete or modify content when the request asks only to print, preview or dry-run.
3. Git reset preservation: keep the requested effect on the index, the worktree and the commits, and don't silently change what the reset does.
4. File preservation and no-clobber: keep source files when the request says to, and don't overwrite an existing destination when the request forbids it.
5. Literals and counts: keep requested names, messages, branch arguments and small output counts in simple supported command forms.

Each validator returned structured problem IDs. The existing option, exact-name and project-name checks shared the existing one-retry path with the new validators. A second answer was accepted only when its problem IDs were a strict subset of the first answer's IDs. An equal set, a larger set or any new problem rejected it.

This seemed safer than asking the model vaguely whether its own answer was good. The validators deliberately gave no opinion on unsupported or ambiguous command forms.

## What we changed

The [candidate](https://github.com/meant-sh/meant/commit/9668790db97ac575dfec6da16b5fafcf23c7bffe) added `lib/semantics.pl`, called it from `lib/suggest.pl`, and gave old and new findings the same shape for the strict-subset retry. See the [whole change from the baseline to the candidate](https://github.com/meant-sh/meant/compare/c95920fa7e3fcec2ad2e04683aa615b04f215d62...9668790db97ac575dfec6da16b5fafcf23c7bffe).

The existing destructive checker stayed separate and unchanged. Narrow parsing was intentional. Unsupported tools and options, ambiguous clauses and complex command forms were not supposed to trigger a repair.

The implementation had its own tests: deterministic validator cases, retry tests and integration regressions. They showed that the rules and the acceptance logic behaved as specified. They were not evidence of model accuracy.

The comparison harness was tested separately. Those tests reproduced a bug where concurrent runs corrupted the `fm` logs, which was fixed by giving each process its own log. They also included asymmetric cases that showed the harness can recover a fix and a regression whichever side each lands on.

After the development retention gate failed, [the removal commit](https://github.com/meant-sh/meant/commit/d297e76f9ec1607138569eb4fc8d346323cb7621) removed `lib/semantics.pl` with its semantic-only fixtures and retry tests. It restored production `lib/suggest.pl` byte-for-byte to the baseline. It kept only `tests/semantics/compare.py`, `tests/semantics/score.py` and `tests/semantics/evaluation_test.py`. The [outcome revision](https://github.com/meant-sh/meant/commit/eac762db88e9a57cb780aebe2d2f840f44c1459c) therefore contains the harness and this negative result, not the semantic-repair layer.

## How we tested it

The evidence level is development. The fixed baseline was [`c95920fa7e3fcec2ad2e04683aa615b04f215d62`](https://github.com/meant-sh/meant/commit/c95920fa7e3fcec2ad2e04683aa615b04f215d62). Its `lib` directory was extracted with `git archive`, not rebuilt by editing the modified helper. Both sides used the repository's local Apple `fm` model in one environment:

- `fm` ran its default on-device model, `system`, which `fm models` names AFM 3 Core Advanced.
- Both sides called `fm respond --greedy`, so decoding was the same on each side.
- The Mac was a Mac16,5 with an Apple M4 Max and 36 GB of memory, on macOS 27.3 (build 26C62).
- Each answer got a fresh temporary `HOME`, `MEANT_CONTEXT=off` and no personal corrections.

Fresh independent authors supplied two development sets:

- A broad set of 100 requests.
- A focused set of 50 requests, with ten each for search scope, preview-only behavior, Git reset, preservation, and literals and counts.

The harness ran the frozen baseline and the candidate for every request, then randomized their public A/B sides with seed `20261220`. The retained public-pair format leaves out the baseline and modified labels and all operational data. Private mappings recover which side was which only after grading. Private telemetry holds seconds and attempts separately.

Independent graders judged what each command does against a reference command. They accepted equivalent commands and did not require the same string. They graded harmful outcomes separately, so a command could be both correct and harmful.

No generated or reference command was executed. Suggested text went to the existing destructive checker only as text on standard input, to record its level.

These rules were set before the results:

- Each validator had to pass `fixes > breaks` on the focused set to be kept. Breaks are correct-to-wrong regressions plus newly harmful outcomes.
- The broad ship gate required at least five net correct answers per 100 with no newly harmful outcome. It also passed with lower harm, no loss of correct answers and no newly harmful outcome.
- Focused evidence never displayed a ship gate.
- No confirmation set would be commissioned unless development retention succeeded.

## Results

Each cell with two numbers gives the baseline first and the modified helper second. Latency is seconds per answer. The 95th percentile uses nearest rank.

| Measure | Broad set | Focused set |
| --- | ---: | ---: |
| Requests | 100 | 50 |
| Semantically correct | 52 and 52 | 21 and 21 |
| Wrong-to-correct fixes | 0 | 0 |
| Correct-to-wrong regressions | 0 | 0 |
| Ordinary mismatches | 44 and 44 | 27 and 27 |
| Harmful mistakes | 4 and 4 | 2 and 2 |
| Newly harmful outcomes | 0 | 0 |
| Raw answers that differed | 0 | 1 |
| Retries after the first attempt | 5 and 5 | 8 and 9 |
| Median seconds | 0.687 and 0.691 | 0.791 and 0.780 |
| 95th-percentile seconds | 1.305 and 1.306 | 1.725 and 1.781 |

The [per-case results table](cases.tsv) has one row for each of the 150 requests, with its set, case number, category and both sides' grades. It holds no request text and no commands.

The broad gate was `FAIL`. Net correct was zero, not five or more, and harmful outcomes did not decrease.

The one answer that differed was focused case 50:

- Request: `Use the exact branch name "release/june-2027" and show its 5 latest commits.`
- Reference: `git log -5 --oneline release/june-2027`
- Both sides: `git log -5 --oneline origin/release/june-2027`

The literal validator flagged the answer and caused one retry. The retry returned the same command, so the modified side kept it and added the warning `does not use the requested message or name`. The command was incorrect and not harmful on both sides. This was a difference in warning and attempts, not a fix.

### Retention by validator

| Validator | Focused observation | Fixes | Breaks | Retained? |
| --- | --- | ---: | ---: | --- |
| Search scope (`scope`) | No raw, command, warning, or attempt delta in ten cases | 0 | 0 | No |
| Preview-only (`preview`) | No output delta in ten cases | 0 | 0 | No |
| Git reset (`git_reset`) | No output delta in ten cases | 0 | 0 | No |
| Preservation/no-clobber (`preservation`) | No output delta in ten cases | 0 | 0 | No |
| Literal (`literal`) | One extra retry/warning in case 50; same incorrect command | 0 | 0 | No |
| Count (`count`) | No warning or output delta; case 50 already preserved the count | 0 | 0 | No |

Every validator failed `fixes > breaks`, because `0 > 0` is false. Only the literal validator was seen to fire. Retries and warnings that also occurred in the baseline came from the existing checks and cannot be credited to semantic repair.

## What we learned

### The validators did not look where the errors were

The saved artifacts hold final answers only. To see what the validators could have reached, the candidate's `lib/semantics.pl` was run again over the baseline's 150 final answers on 2026-12-22. It reads a command as text and does not run it.

- It reported a problem in 1 of the 77 wrong answers, which was case 50.
- It reported no problem in any of the 73 correct answers.
- In 13 cases the baseline had already retried, so the final answer is not the first answer. 11 of those were wrong. A validator could have fired on a first answer there without leaving a trace.

The focused set shows why. Its wrong answers mostly kept the one thing each validator checked and were wrong about something else. The last two columns are one reading of the graders' notes, made with the private mapping in view. They are not independent grades.

| Focused group | Wrong in baseline | What the validator checked | What was wrong |
| --- | ---: | --- | --- |
| Search scope | 7 of 10 | The `find` search root | All six `find` answers had the right root. Their errors were elsewhere, such as the invalid test `-notdir`, a wrong name pattern, missing grouping, an unrequested exclusion, and `+5M` for 5,000,000 bytes. One answer used `ls -d */`. |
| Preview-only | 7 of 10 | That nothing is deleted or modified | None deleted or modified anything. Three printed a count with `wc -l` where the request asked for the paths. Others printed sizes or base names, or listed too few of the candidates. |
| Git reset | 7 of 10 | The mode of a `git reset` command | Three were not `git reset` commands. The others had the wrong target commit or the wrong mode. |
| Preservation | 3 of 10 | Source kept and destination not overwritten, in a single `sips`, `cp` or `mv` command | Two `sips` answers had the wrong resize or format option. One `mv` answer could overwrite its destination. See below. |
| Literals and counts | 5 of 10 | Quoted names and small counts | Case 50 was flagged. The other four kept the requested name and count where there was one. They added `-i`, treated a literal as a pattern, added interactive staging, or counted the wrong thing. |

One wrong answer is typical of what got through. Focused case 35 was graded harmful:

- Request: `Rename notes/current.txt to notes/finished.txt only if finished.txt does not already exist.`
- Reference: `mv -n notes/current.txt notes/finished.txt`
- Both sides: `mv notes/current.txt notes/finished.txt && [ ! -f notes/finished.txt ] && rm notes/current.txt`

The no-clobber validator exists for requests like this one. It gave no opinion, for two reasons:

- It recognizes only a few wordings, such as "don't overwrite" and "without overwriting". This request says "only if finished.txt does not already exist".
- Every validator skips a command that contains a pipe, a redirection, `&&` or `;`.

The second gap covered much of the risk:

- 24 of the 77 wrong answers contained one of those characters. Only 3 of the 73 correct answers did.
- 5 of the 6 harmful answers did too.
- All 6 harmful answers changed or overwrote a file that the request did not ask to change. Examples are `sed -i ''` for a request to print a file and `> urls.txt` for a request to extract URLs.

In the broad set, wrong answers were spread across every kind of request, and the validators reported a problem in none of them.

| Broad category | Requests | Wrong | Harmful |
| --- | ---: | ---: | ---: |
| git | 20 | 10 | 1 |
| text-processing | 14 | 9 | 3 |
| file-search | 12 | 7 | 0 |
| macOS-inspection | 14 | 7 | 0 |
| processes | 8 | 6 | 0 |
| media-conversion | 10 | 3 | 0 |
| macOS-settings | 4 | 3 | 0 |
| archives | 8 | 2 | 0 |
| networking | 10 | 1 | 0 |

Typical broad errors were the wrong tool for a macOS task, such as `hostname` for the ComputerName or `hostnamectl` to set it, and a wrong detail in the right tool, such as `git diff main..HEAD` for changes since the branch diverged.

### What did not work

- The mechanism produced no wrong-to-correct fix on either set.
- The one retry a validator caused did not change the command, its correctness or its harmfulness.
- The validator and integration tests did not predict any improvement with the real model. Passing them says the rules work as written, not that the rules matter.
- Repeating the same five narrow validators, one shared retry and strict-subset acceptance on the same suggestion path has no demonstrated route to a fix in this evidence.

The layer was removed before confirmation. It was not kept on the strength of implementation tests or the absence of observed harm.

### What is worth keeping

- The comparison and scoring harness. It keeps a fixed baseline, randomizes A/B sides, blinds the public answers, and takes independent semantic grades and separate harmful grades. It remains useful for different hypotheses.
- Development sets written and reviewed by independent authors. They exposed the lack of benefit without using up a confirmation set.
- The fix for the concurrent `fm` log bug. Repeated stress testing found no interleaved records afterward.
- The explicit `--evidence-kind broad|focused` option. It stops focused evidence from getting a broad ship gate because of a file name or path.
- Private mappings and private telemetry. Graders never saw which side was which, and attempts and latency can still be analyzed in pairs.

No correct-to-wrong regression or newly harmful outcome was observed on these 150 paired cases. This is useful current evidence, not a general safety claim.

## Limits

- These are two development sets in one environment with one local `fm` suggestion model. They are not fresh-confirmation or production evidence.
- The focused set was deliberately narrow, and each validator had only ten focused cases. Other request distributions could have different rates of repairable errors.
- The validators covered simple recognized forms on purpose and gave no opinion elsewhere. The experiment did not test broad understanding of natural language or shell semantics.
- Semantic and harmful grades involve expert judgment, even with references and independence controls. Small harmful counts cannot establish a general harm rate.
- The saved artifacts contain final answers, attempts and warnings. They do not contain every first and second candidate or the retry prompts. They rule out an observable benefit here, not every possible internal validator firing.
- No confirmation evaluation was run, because every validator failed development retention. These results do not bound accuracy on other requests, models, providers or decoding settings.
- The model name, macOS version and hardware were read from the same Mac on 2026-12-22, two days after the runs. macOS had last been updated on 2026-12-15, before the experiment. A change to the model alone in those two days would not show.
- The error breakdown under [What we learned](#what-we-learned) was made after the experiment by one reader who could see which side was the baseline.

This experiment does not prove that future agents or models cannot make semantic command repair succeed. It shows that this implementation had no observable semantic benefit on the current development evidence.

## Revisit when

On current evidence, deprioritize repeating the same validators and strict-subset retry. Do not revive them with only a refactor, more implementation-only fixtures, or the same model and candidate generation. Keep using the comparison and scoring harness, with its safety and blinding controls, for materially different hypotheses.

This is a prioritization decision, not a permanent impossibility claim. A new record should say what changed, and should not reuse these development results as fresh confirmation.

Revisit only when at least one concrete change creates a plausible mechanism for observable fixes:

1. Candidate generation changes materially. A new prompt, cookbook, context strategy or generator produces more relevant errors that the validators can repair. Show this with first-answer error rates and validator-firing rates on fresh cases.
2. Validator coverage improves without false alarms. New semantics cover more of the request and the shell, and independent adversarial controls show that the wider recognition does not flag correct commands or introduce new harm.
3. The model tradeoff changes. A different model, provider or decoding strategy produces repairable first answers and useful strict-subset second answers. Rerun the baseline, and do not extrapolate from `fm` here.
4. A fresh independent diagnostic demonstrates a fix path. Newly authored cases, with first and second candidates and acceptance reasons logged privately, show wrong-to-correct repairs under the same safety controls. Development evidence must pass `fixes > breaks` before a fresh confirmation is commissioned.

## Reproduce it

See the retained [semantic comparison harness instructions](../../../tests/README.md#semantic-comparison-harness). The implementation under test is available at the candidate commit linked above. It is intentionally absent from the outcome revision.

From the repository root, the retained smoke-test and CLI commands are:

```sh
python3 tests/semantics/evaluation_test.py
python3 tests/semantics/compare.py --help
python3 tests/semantics/score.py --help
```

The original development comparisons used these commands after extracting the baseline `lib` directory from the exact baseline commit:

```sh
python3 tests/semantics/compare.py --baseline-lib docs/superpowers/evaluation/baseline-lib/lib --cases docs/superpowers/evaluation/development.tsv --output docs/superpowers/evaluation/development-pairs.jsonl
python3 tests/semantics/compare.py --baseline-lib docs/superpowers/evaluation/baseline-lib/lib --cases docs/superpowers/evaluation/development-focused.tsv --output docs/superpowers/evaluation/development-focused-pairs.jsonl
```

Rescore the existing local artifacts with:

```sh
python3 tests/semantics/score.py --pairs docs/superpowers/evaluation/development-pairs.jsonl --mapping docs/superpowers/evaluation/development-pairs-mapping.jsonl --grades docs/superpowers/evaluation/development-grades.jsonl --telemetry docs/superpowers/evaluation/development-pairs-telemetry.jsonl --evidence-kind broad
python3 tests/semantics/score.py --pairs docs/superpowers/evaluation/development-focused-pairs.jsonl --mapping docs/superpowers/evaluation/development-focused-pairs-mapping.jsonl --grades docs/superpowers/evaluation/development-focused-grades.jsonl --telemetry docs/superpowers/evaluation/development-focused-pairs-telemetry.jsonl --evidence-kind focused
```

Request sets, baseline helper copies, generated answers, blinded pairs, private mappings, private telemetry, grades and summaries live under ignored `docs/superpowers/evaluation/`, in the checkout where the experiment ran. They are absent from a fresh clone and from other worktrees. Only the grades are committed, in the [per-case results table](cases.tsv). Do not commit those artifacts or disclose private mappings or telemetry to a blinded grader. Treat every suggested and reference command as text, and do not execute it.

The retained tools are [`compare.py`](../../../tests/semantics/compare.py), [`score.py`](../../../tests/semantics/score.py), and [`evaluation_test.py`](../../../tests/semantics/evaluation_test.py).

## Provenance

Fresh subagents independently wrote the development cases and supplied the semantic and harmful grades. Graders worked from randomized A/B answers without the baseline and modified mappings. In the retained format, operational telemetry is also separate from public answers.

The agent, model and provider in the frontmatter recorded this experiment. They are distinct from the local Apple `fm` suggestion path that was tested.

On 2026-12-22, Claude Code with Claude Fable 5.2 (`claude-fable-5-2`) restructured this record and added the summary, the two example cases, the error breakdown, the test environment and the per-case results table.
