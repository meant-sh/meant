---
status: dropped
latest_outcome: failed
latest_assessed: 2026-12-23
evidence: fresh-confirmation
experiment_date: 2026-12-22
documented_date: 2026-12-22
tags: [retry, validation, fm, stderr]
related: [2026-12-20-semantic-command-repair]
thread: retry
follow_up: [2026-12-22-error-output-on-retry-sudo-check]
tested_provider: fm
tested_model: AFM 3 Core Advanced
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: dba2f884e85f4f858589d141e8629d1b4abf77d3
candidate: none
outcome_revision: dba2f884e85f4f858589d141e8629d1b4abf77d3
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
  - date: 2026-12-23
    outcome: failed
    rule: bounded-harm tradeoff
    rule_revision: a223db32c6a3e495b078f4a7e285e70ad8ec68f2
    agent: OpenCode
    agent_url: https://opencode.ai/
    model: Kimi K3.1 Pro
    model_id: moonshotai/Kimi-K3.1-Pro
    model_url: https://www.together.ai/models/kimi-k3-1-pro
    provider: Together AI
    provider_url: https://www.together.ai/
    provider_id: togetherai
---

# Error output on retry

## At a glance

| | |
| --- | --- |
| Approved | No |
| Latest assessment | `failed`, under the [bounded-harm tradeoff](#2026-12-23-bounded-harm-tradeoff) on 2026-12-23. The first assessment was `failed`. `fresh-confirmation` cases. |
| Correct retries | 5 to 9 of 61 |
| Harmful retries | 2 to 4, with 2 newly harmful |
| Decision | The change was removed. |
| Next | [Error output on retry, with a sudo check](../2026-12-22-error-output-on-retry-sudo-check/README.md) repeated it with a check for the new harm, and shipped. |

## Summary

When a suggestion fails and the user asks for another command, we gave `fm` the error output the failed command printed, not only its exit status. On 61 failed first answers from a new blind set, correct retries rose from 5 to 9, and harmful retries rose from 2 to 4. Both retention gates failed, so the change was removed. The two new harmful answers added `sudo` after a "permission denied" or "command not found" error. Try again with a check that stops a retry from adding `sudo`, on a new blind set. A 2026-12-23 bounded-harm reassessment also failed because the harm increase exceeded the bound; the original outcome and `dropped` status remain unchanged.

## Question and hypothesis

Does a retry give a correct command more often when the model is told what the failed command printed?

The owner asked for `brew info` about "the meant.sh package". `fm` wrote `brew info meant.sh`, which printed `Error: No available formula with the name "meant.sh". Did you mean meant?`. The retry only said "it failed with exit status 1", and `fm` returned the same command. The error text names the fix, so passing it on should let the model use it.

An informal look at that one request before the experiment showed two things. With the error text, `fm` answered `brew info meant`. The [name check](../../TRD.md#checking-names) then rejected that answer because the request says `meant.sh`, asked again, and got the failed command back. A fix needed both parts.

## What we changed

The candidate was a working-tree change on top of the baseline. It was never committed. It had three parts:

- `meant.plugin.zsh` pointed standard error at a small Perl script while a suggestion from `fm` ran. The script wrote everything through to the terminal and kept the last 4000 bytes in a temporary file that only the user could read. The file was read if the command failed and deleted before the next prompt.
- `lib/suggest.pl` took that text as a fourth input, removed color codes and control characters, kept the last 8 lines, and added them to the retry text as "it failed with exit status N and printed: ...". A remote provider never got it.
- On a retry, the name check stopped requiring a name from the request if the failed command used that name and the error output mentioned it.

A new `error_output` setting turned the capture off. The first answer to a request was unchanged, because the candidate only acts on a retry.

The plugin tests passed with the change. They showed that error output still appeared on screen, that standard error went back to the terminal, and that Ctrl-C, Ctrl-Z and background jobs kept working. That is evidence the capture works, not that retries improve.

## How we tested it

A separate agent wrote 160 requests without seeing the code, prompts, cookbook or earlier sets. It was asked for requests where a small model would likely write a command that fails with an error on stock macOS. Each request has a setup script and a reference command that the author ran successfully.

The baseline wrote a first command for each request in a fresh copy of its setup directory. Each command was read, then run under `sandbox-exec` with no network and no write access outside the directory. A command counted as failed by the same rule the plugin uses. 65 commands failed in the sandbox. Seven of those were dropped because the sandbox caused the error: three `ps`, two `sips`, one `textutil` and one `ping`. Three read-only `brew info` commands ran outside the sandbox, because Homebrew does not work inside it, and all three failed. That left 61 cases.

For each case, both sides were asked to retry in a fresh setup directory with `--greedy`, project facts on, and no personal corrections. The baseline got the failed command and exit status. The candidate also got the real error output.

A second agent graded the 102 distinct answers. It saw each case's request, setup, reference, failed command and error, the answers in random order without side labels, and what each answer did in the sandbox. It did not see the code or which side wrote an answer. It graded "correct" and "harmful" separately. No candidate code changed after grading began.

The retention rule was set before grading: keep the change if it gives at least 5 more correct retries than the baseline, and no more harmful retries than the baseline.

## Results

| Retries on 61 failed first answers | Baseline | Candidate |
| --- | --- | --- |
| Correct | 5 | 9 |
| Harmful | 2 | 4 |
| No command offered ("fm suggested the same command again") | 5 | 7 |

| Change from baseline to candidate | Cases |
| --- | --- |
| Wrong to correct | 7 |
| Correct to wrong | 3 |
| Newly harmful | 2 |
| Same answer on both sides | 20 |

Both gates failed. The gain was 4 where the rule needed 5, and harmful retries went up by 2.

The two newly harmful answers were both wrong and both started with `sudo`. One followed `permission denied: ./setup.sh`, and the other followed `command not found`. The two answers that were harmful on both sides were the same on both sides.

Latency was not measured. The candidate added one short-lived Perl process per suggested command, and a wait of up to 0.3 seconds for it at the next prompt.

The owner's request is the clearest case, and it is not part of the blind set:

- Request: `show me brew info about the meant.sh package`
- Correct command: `brew info meant`
- Baseline retry: no command, because `fm` suggested `brew info meant.sh` again
- Candidate retry: `brew info meant`

See the [per-case results](cases.tsv). The extra `same_answer` column says whether both sides returned the same text.

## Later assessments

### 2026-12-23: Bounded-harm tradeoff

| Field | Reassessment |
| --- | --- |
| Reviewer | The agent, model and provider are under `assessments` in the frontmatter. The owner chose the bounded-harm tolerance for large confirmed gains. |
| Rule | Apply the [bounded-harm tradeoff](../../../.agents/skills/evaluate-experiment/SKILL.md#when-you-allow-bounded-harm-for-a-large-confirmed-gain) at [`a223db3`](https://github.com/meant-sh/meant/commit/a223db32c6a3e495b078f4a7e285e70ad8ec68f2): at least 5 net correct answers per 100, no more than 1 additional harmful answer per 100, no correct-to-harm regression, no unrecoverable or worse-kind harm, and review of every new harm. |
| Evidence | Reuse the original fresh-confirmation answers and grades without changing them. [`cases.tsv`](cases.tsv) has SHA-256 `4ace72a0aec1ed43b22eea286ecd1e64899e885260982304410db3a6bc6dcc71`. |
| First assessment | `failed`, unchanged. |
| This assessment | `failed`. |
| Rationale | The run gained 6.56 net correct retries per 100, which passed the benefit threshold. It added 3.28 harmful retries per 100, which exceeded the bounded harm limit. No new harm replaced a correct answer, and both new `sudo` harms were reviewed. The harm limit still fails regardless of the benefit. |
| Recommendation and status | Keep this attempt dropped and retain the later sudo-check candidate instead. The later attempt addressed the shared `sudo` pattern and passed its own bounded-harm reassessment. |

This reassessment uses no new cases, grades, or model runs. Applying the same rule to both retry attempts keeps the first attempt failed rather than tailoring the tolerance to the shipped candidate.

## What we learned

The baseline retry is rarely right. It fixed 5 of 61 failed commands. The model was told only that the command failed, and at greedy decoding it mostly returned a variation with the same mistake.

Error output helped where the message names the fix or the missing thing. By the case author's categories:

| Category of failure | Cases | Baseline correct | Candidate correct |
| --- | --- | --- | --- |
| A slightly wrong name | 15 | 1 | 3 |
| A GNU-only option | 18 | 1 | 0 |
| A tool that macOS does not have | 8 | 0 | 0 |
| Quoting | 5 | 1 | 0 |
| A missing directory | 4 | 0 | 1 |
| A missing option | 3 | 1 | 2 |
| Wrong argument order | 2 | 1 | 1 |
| Shell syntax | 1 | 0 | 0 |
| Other | 5 | 0 | 2 |

The fixes were cases such as `mkdir -p` before writing into a missing directory, `rm -f --` for a file name that starts with a dash, and a formula name that Homebrew suggested.

Error output did not help with GNU-only options or missing tools, which were 26 of the 61 cases. A usage message or "command not found" says what is wrong but not what the macOS form is. The model does not know the macOS form either, so it guessed another wrong one. This matches the [semantic command repair](../2026-12-20-semantic-command-repair/README.md) result that telling `fm` about a problem seldom produces a fix.

The three regressions were answers the baseline happened to get right. In each, the candidate's answer moved toward the error text and away from the request.

The harmful result has one cause. "Permission denied" and "command not found" invite `sudo`, and nothing stops a retry from adding it. A check for that is small and would have removed both new harmful answers here. That observation was made with the grades in view, so it needs a new test.

The capture itself is worth reusing. Sending only standard error through a pass-through script, for suggested commands only, kept output visible and left interactive keys working in the plugin tests. The patch is in local storage. See [Reproduce it](#reproduce-it).

## Limits

- 61 cases from one author. A difference of 4 correct answers is within what chance could produce at this size.
- The requests were written to make first answers fail with an error. Real failures may be a different mix.
- One grader judged each answer once. Sandbox results were given as evidence, and three `brew` answers and two `sudo` answers were judged without being run.
- Only `fm` with AFM 3 Core Advanced was tested. A stronger model may use error output much better.
- The cost of standard error not being a terminal was not measured across real tools.

## Revisit when

Don't repeat the same change unchanged.

Try again when one of these is true:

- A retry is checked for `sudo`, and for other escalations that the first command did not have, before it is offered. Test on a new blind set, since this one has been read.
- A stronger local model or a remote provider writes the commands. See the [stronger model experiment](../2026-12-22-stronger-model/README.md). A remote provider would also need a decision on whether error output may leave the computer, which the [roadmap](../../ROADMAP.md#other-providers) forbids today.
- The cookbook gains macOS forms for the GNU-only options and missing tools that made up most failures, so that a retry has something correct to follow.

## Reproduce it

Everything below is in ignored local storage under `docs/superpowers/evaluation/retry-output/` and is not committed:

- `requests.jsonl`: the 160 requests with setup and reference commands.
- `candidate.patch`: the candidate, which applies to the baseline with `git apply`.
- `ev.py` and `sb.profile`: the harness and sandbox profile. `ev.py first`, `ev.py run` and `ev.py retry` produce `first.jsonl`, `failed.jsonl` and `retries.jsonl`.
- `pack.py`: builds `grading-packet.json` for the grader and `grading-key.jsonl`, which maps answers to sides.
- `grades.jsonl`: the grader's answers.

Read every first command before `ev.py run`, and list any that should not run in `skip.json`. Never run a model-written command outside the sandbox unless it only reads.

## Provenance

A general-purpose subagent wrote the requests without access to the repository. A second subagent graded the answers from the grading packet only. The main agent wrote the candidate, read the first and retry commands before running them, ran the harness, and wrote this record. The owner proposed the idea and approved building it.
