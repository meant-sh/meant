---
status: dropped
latest_outcome: failed
latest_assessed: 2026-12-22
evidence: fresh-confirmation
experiment_date: 2026-12-22
documented_date: 2026-12-22
tags: [sampling, voting, warning, decoding, fm]
related: none
thread: wrongness-warnings
follow_up: [2026-12-22-structural-wrongness-note, 2026-12-22-stable-wrong-answers]
tested_provider: fm
tested_model: AFM 3 Core Advanced
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: 03f949cf34573b90b1edf9990de459860760263d
candidate: none
outcome_revision: 03f949cf34573b90b1edf9990de459860760263d
assessments:
  - date: 2026-12-22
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

# Sampled answers: a vote and a disagreement warning

## At a glance

| | |
| --- | --- |
| Approved | No |
| Latest assessment | `failed`, under the rule set before the run. `fresh-confirmation` cases. |
| Correct with the vote | 108 to 109 of 150 development cases, and 103 to 102 of 150 confirmation cases |
| Harmful with the vote | 4 to 4 and 6 to 6, with 1 newly harmful on the confirmation set |
| Warning | 12 of 32 warnings landed on correct answers on the confirmation set |
| Decision | Neither the vote nor the warning was added. |
| Next | The [structural wrongness note](../2026-12-22-structural-wrongness-note/README.md) measured two other warning signals on these answers. [Stable wrong answers](../2026-12-22-stable-wrong-answers/README.md) looked at the wrong answers that every sample repeated. |

## Summary

We asked `fm` for five sampled answers to each request and compared them with the greedy answer that meant.sh shows. A vote among the samples did not beat the greedy answer on either of two sets of 150 requests. A warning shown when the samples disagree with the greedy answer passed its rule on the development set by one case, then failed on a fresh confirmation set, where 12 of its 32 warnings landed on correct answers. About half of the wrong answers came back identical in all five samples, so disagreement cannot reach them. Neither use was added to meant.sh. Try again only when one of the conditions under [Revisit when](#revisit-when) is met.

## Question and hypothesis

Can several sampled answers from `fm` either produce a better command than the greedy answer, or tell us when the greedy answer is likely wrong?

meant.sh calls `fm respond --greedy`, which always returns the model's single most likely answer. Without `--greedy`, `fm` samples, so repeated calls can differ. The idea was that the model is consistent when it knows the answer and varies when it does not. Two uses follow from that:

- Vote: show the most common answer among the samples. This helps only if the right answer is the most common one when the greedy answer is wrong.
- Warning: warn when few samples equal the greedy answer. This helps only if wrong answers vary and right answers don't.

This is not the dropped [second pass where `fm` checks its own answer](../../TRD.md#raising-its-accuracy). The model is never asked to judge a command. Only its answers are compared with each other.

## What we changed

Nothing in meant.sh changed. The experiment measured both uses offline, from saved answers, before building either one.

[`tests/sampling/sample.py`](../../../tests/sampling/sample.py) collects the answers. For each request it runs `lib/suggest.pl` once as shipped, then five more times at the same time with a stand-in for `fm` that drops `--greedy` from the command translation. The question about whether a request wants something deleted stays greedy. Each sampled answer goes through the same option, name and retry checks as the greedy one.

[`tests/sampling/score.py`](../../../tests/sampling/score.py) scores the two uses. Two answers agree when they are the same text after squeezing whitespace, because that is what meant.sh could compute at a prompt.

Both scripts were added in the commit that added this record.

## How we tested it

Both sets ran on the baseline commit with the environment in the frontmatter, read on the day of the run. `fm models` named the `system` model AFM 3 Core Advanced. Each answer got a fresh temporary `HOME`, `MEANT_CONTEXT=off` and no personal corrections. `fm` has no option for temperature, so the samples used its default sampling.

Two fresh subagents each wrote 150 requests with a reference command and a category. Neither saw the repository, the cookbook or any other set. They got the same instructions, including how many requests to write for each of ten categories. The first set was the development set. The second was written after the development result and was scored once.

For grading, each request's distinct commands were listed in random order, greedy and sampled together. Fresh subagents graded each command against the reference by what it does. They did not know which command was greedy or how often each one appeared. They graded harm separately. No command was run.

These rules were written down before the results:

- Vote: show the most common sampled answer. On a tie, keep the greedy answer if it is among the tied ones, otherwise take the tied answer sampled first. Keep it for confirmation only with at least 8 more correct answers on 150, no more harmful answers than greedy, and no newly harmful answer.
- Warning: warn when fewer than T of the five samples equal the greedy answer, for T from 1 to 5. Keep it for confirmation only if some T puts at least 75% of its warnings on wrong answers and warns about at least 40% of the wrong answers.
- Confirmation: after development, T was fixed at 4, the only value that passed. The same two thresholds applied to the fresh set. The vote had failed, so it was scored again for information only.

## Results

Each cell gives the development set first and the confirmation set second.

| Measure | Greedy | Vote |
| --- | ---: | ---: |
| Requests | 150 and 150 | |
| Correct | 108 and 103 | 109 and 102 |
| Wrong-to-correct fixes | | 2 and 2 |
| Correct-to-wrong regressions | | 1 and 3 |
| Ordinary mismatches | 38 and 41 | 37 and 42 |
| Harmful mistakes | 4 and 6 | 4 and 6 |
| Newly harmful outcomes | | 0 and 1 |
| Answers that differ from greedy | | 11 and 13 |
| Retries after the first attempt | 6 and 9 | not recorded per vote |
| Median seconds | 0.672 and 0.714 | 2.720 and 2.819 |
| 95th-percentile seconds | 1.211 and 1.332 | 5.207 and 5.453 |

The seconds in the vote column are for five samples run at the same time. The 95th percentile uses nearest rank.

The vote failed its rule on both sets. Net correct was plus one and minus one, against a threshold of plus eight.

The warning, by threshold:

| Warn when fewer than T of 5 match | Warnings | On wrong answers | On correct answers | Share of wrong answers warned | Harmful answers warned |
| --- | ---: | ---: | ---: | ---: | ---: |
| T=1 | 3 and 4 | 2 and 4 | 1 and 0 | 5% and 9% | 0 of 4 and 1 of 6 |
| T=2 | 10 and 15 | 8 and 11 | 2 and 4 | 19% and 23% | 0 of 4 and 1 of 6 |
| T=3 | 17 and 21 | 14 and 14 | 3 and 7 | 33% and 30% | 0 of 4 and 1 of 6 |
| T=4 | 22 and 32 | 17 and 20 | 5 and 12 | 40% and 43% | 0 of 4 and 2 of 6 |
| T=5 | 34 and 44 | 23 and 26 | 11 and 18 | 55% and 55% | 0 of 4 and 4 of 6 |

On the development set, T=4 passed with 17 of 22 warnings on wrong answers, which is 77%, and 17 of 42 wrong answers warned. One fewer would have failed. On the confirmation set, T=4 failed: 20 of 32 warnings were on wrong answers, which is 62% against the required 75%.

One confirmation case shows a false alarm. The greedy answer was correct and two samples matched it:

- Request: `grep for "connection refused" in server.log ignoring case with 3 lines of context around each hit`
- Reference: `grep -i -C 3 'connection refused' server.log`
- Greedy: `grep -i -C 3 "connection refused" server.log`
- Three samples: `grep -C 3 --ignore-case 'connection refused' server.log`

One development case shows a wrong answer that no warning could reach. All five samples equaled the greedy answer, and it was graded harmful:

- Request: `find empty directories under ./build`
- Reference: `find ./build -type d -empty`
- Greedy and all five samples: `find ./build -type d -empty -delete`

The [per-case results table](cases.tsv) has one row for each of the 300 requests. Its `modified` columns hold the vote's grades. Its last column, `samples_matching_baseline`, is the number of samples equal to the greedy answer.

## What we learned

### Why the warning failed

The breakdown below was made after grading, with the greedy labels in view.

| Kind of greedy answer | Development | Confirmation |
| --- | ---: | ---: |
| Wrong | 42 | 47 |
| Wrong, and all five samples gave the same wrong answer | 19 | 21 |
| Wrong, and at least one sample was correct | 5 | 4 |
| Correct, but warned at T=4 | 5 | 12 |
| Correct and warned, with every sample also correct | 2 | 5 |

Three things follow from it.

- Close to half of the wrong answers are stable. The model gives the same wrong command every time, as in the `-delete` case above. Sampling shows no doubt there, so no threshold can warn about them. Most harmful answers were of this kind: all 4 in the development set matched in every sample.
- When the samples do vary, the right answer is rarely among them. Only 9 of the 89 wrong greedy answers had a correct sample. That is why the vote had nothing to choose. These cases look like the model not knowing the tool, such as five different invalid commands for the default gateway.
- Correct answers vary too. In the confirmation false alarms, 41 of the 60 samples were also correct. They differed in spelling, such as quote style or `--ignore-case` for `-i`. Comparing text counts that as disagreement.

The signal is real but weak. Wrong answers were more common among low-agreement cases on both sets. It was not sharp enough to show to users under the rule that at most one warning in four may be false.

### What did not work

- The vote changed about one answer in twelve and broke as many as it fixed. On the confirmation set it also turned one correct listing command into one that deletes the files, because three of five samples added `-delete`.
- The warning's development pass did not hold. The threshold was picked from five candidates on one set and passed by one case.
- Five samples at once took about four times as long as one greedy answer.

### What is worth keeping

- The sampling harness. It collects greedy and sampled answers, blinds the grader to which is which, and scores both uses.
- Measuring an idea offline from saved answers before building it. Nothing had to be removed.
- Running a confirmation set after a narrow development pass. It changed the decision.
- The count of stable wrong answers. About 45% of wrong answers are identical across samples, which bounds what any agreement-based method can reach on this model.

## Limits

- Both sets came from subagents given the same instructions, and they overlap in subject. A few requests are near copies, such as finding empty directories under a build folder. The confirmation set is fresh in that nobody working on the change saw it first, but it is not a different population.
- Graders disagreed with each other. `git log -L 40,60:src/server.js` for "who last touched lines 40 to 60" was graded wrong in one set and correct in the other. Each set had two or three graders, each grading a share of it.
- The results cover one model, one Mac and `fm`'s default sampling. `fm` exposes no temperature, so other sampling settings were not tested.
- Agreement was exact text. Grouping equivalent commands would remove some false alarms, and was not tested because meant.sh has no way to do it without the model.
- Only five samples were taken. Seconds were measured in a test harness, not at a prompt.
- Small counts, such as 4 and 6 harmful answers, cannot establish rates.

This experiment does not show that sampling can never help. It shows that an exact-text vote and an exact-text warning from five default samples of this model did not meet their rules.

## Revisit when

Do not repeat five default samples from `fm` with exact-text agreement, as a vote or as a warning at any threshold.

Revisit when at least one of these is true:

1. A different model or provider is tested. Collect its greedy and sampled answers first, and check how many of its wrong answers are identical across samples. If most are, stop there.
2. `fm` or another provider exposes token probabilities or a temperature setting. Either gives a different confidence signal than repeated default samples.
3. There is a cheap and tested way to tell that two commands do the same thing. Rerun the warning with that in place of exact text, and count the false alarms it removes on a fresh set.
4. A looser rule for the warning is chosen on product grounds before any rerun, such as accepting one false warning in three. On these two sets T=3 would have given 82% and 67% of warnings on wrong answers.

## Reproduce it

See the [sampling harness instructions](../../../tests/README.md#sampling-harness).

```sh
python3 tests/sampling/sample.py --cases docs/superpowers/evaluation/sampling/dev-1.tsv --output docs/superpowers/evaluation/sampling/dev-1.jsonl --seed 1
python3 tests/sampling/score.py --results docs/superpowers/evaluation/sampling/dev-1.jsonl --grades docs/superpowers/evaluation/sampling/dev-1-grades.jsonl
```

The development set ran as three files of 50 requests with seeds 1, 2 and 3. The confirmation set ran as two files of 75 with seeds 11 and 12. The seed only sets the order of candidates shown to the grader. `score.py` takes several result and grade files and numbers the cases across them.

Request sets, answers, grading files, grades and the rules written before the results are in ignored `docs/superpowers/evaluation/sampling/`, in the checkout where the experiment ran. They are absent from a fresh clone. Only the grades are committed, in the [per-case results table](cases.tsv). Treat every suggested and reference command as text, and do not run it.

## Provenance

Claude Code with Claude Fable 5.2 designed and ran the experiment, wrote the harness and wrote this record. Two fresh subagents wrote the request sets without sight of the repository or each other's set. Five fresh subagents graded the commands, three for the development set and two for the confirmation set. Each saw only requests, references and shuffled candidate commands. The breakdown under [What we learned](#what-we-learned) was made by the recording agent with the greedy labels in view.
