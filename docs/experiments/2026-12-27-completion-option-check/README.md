---
idea: completion-option-check
evidence: fresh-confirmation
experiment_date: 2026-12-27
documented_date: 2026-12-27
tags: [validation, options, macos, completion, warnings]
related: [2026-12-22-gnu-options]
tested_provider: none
tested_model: none
tested_os: macOS 27.3 (26C62)
tested_hardware: Mac16,5, Apple M4 Max, 36 GB
baseline: 3f280a1149dfbe262f86040cf8ffc7be98b0b9df
candidate: none
outcome_revision: 3f280a1149dfbe262f86040cf8ffc7be98b0b9df
assessments:
  - date: 2026-12-27
    outcome: passed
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

# Check short options against Darwin zsh completion specs

## At a glance

| | |
| --- | --- |
| Idea | [Check a command's options against zsh's completion functions](../ideas/completion-option-check.md). That page has the status and full history. |
| Latest assessment | `passed`, under the rule set before the run. Focused `fresh-confirmation` command cases. |
| Main finding | 24 useful warnings on 24 invalid simple `head`/`stat` cases, with no inaccurate warnings. A later diagnostic found no firings on 800 saved model answers. |
| Decision | No app change was made. The owner has not decided whether to continue. |

## Summary

We tested a warn-only short-option checker using Darwin zsh completion facts, an independent 20-tool audit, and independently authored and graded commands. Only `head` and `stat` passed the audit among the four target tools, and the frozen checker passed every blind warning gate. A post-score diagnostic found no firings on saved model answers, so the result establishes focused precision but no demonstrated user benefit. I recommend not integrating this two-tool candidate, and the owner has not decided. Revisit when real or saved answers show invalid short options for one of the audited safe tools, then use a fresh set.

## Question and hypothesis

Can a warn-only checker use Darwin-specific zsh completion specifications to catch unsupported short options for a narrow set of stock macOS tools without changing commands or warning on valid syntax?

Completion functions describe both option existence and whether an option takes an argument. Those facts could avoid the manual-parsing ambiguity and option-argument false positives of the earlier short-option check. The alternative was that variant handling, incomplete completion specs, or shell parsing would make the warnings inaccurate or too narrow to matter.

## What we changed

The app did not change. The fixed baseline was [`3f280a1`](https://github.com/meant-sh/meant/commit/3f280a1149dfbe262f86040cf8ffc7be98b0b9df), whose long-option checker deliberately skips short options.

[`detector.py`](detector.py) is an evaluation-only Python checker. It contains option and argument-arity facts transcribed from the Darwin branches of the stock `_cut`, `_head`, `_stat`, and `_tail` completion files. The independent audit decides which of those four tools the runner may enable.

The checker handles one static invocation of an allowlisted tool. It stops at the first operand or `--`. It skips wrappers, assignments, pipelines, command lists, redirections, expansions, long options, non-letter short forms, and other syntax it cannot follow. It reports only the first unsupported short option. It never rewrites the command, executes the command or a completion function, or asks a model for another answer.

[`run_evaluation.py`](run_evaluation.py) derives the allowlist from the audit, runs the checker, joins the independent grades, applies the preregistered gates, and writes private outputs plus a sanitized per-case table.

## How we tested it

### Implementation and development regression

The detector and scorer were written test-first. [`detector_test.py`](detector_test.py) covers invalid single options and clusters, valid clusters, separate and attached option arguments, dash-prefixed arguments, quoting, operands, `--`, skipped shell syntax, malformed input, and the real audit allowlist. [`evaluation_test.py`](evaluation_test.py) covers the audit allowlist end to end, every computed outcome gate, malformed outputs, author/grader disagreements, and public-table sanitization.

Before freezing the candidate, it was also replayed over 2,303 existing reference commands from the cookbook and command/context test sets. This was a development-only regression. The reference commands were not a new independent detector set.

Candidate and completion-source hashes were saved before the implementation session read any blind command, grade, or result. The frozen baseline copy, reference-regression output, and all command/grade artifacts are under ignored `docs/superpowers/evaluation/completion-option-check/`. The original public-code digests are in [`frozen-sha256.txt`](frozen-sha256.txt).

A review after scoring found malformed-output validation and test-coverage gaps in the harness. Only the scorer and tests changed. The detector, cases, grades, and rule stayed fixed. Rejoining the saved candidate outputs left the original summary and every previous public-table field unchanged, and added a `valid_result` column. There was no second blind candidate run or reassessment. Current public-code digests are in [`SHA256SUMS`](SHA256SUMS).

### Independent audit

A fresh general-purpose subagent compared stock macOS manuals with stock zsh completion functions for 20 tools. It did not read the repository, candidate, cases, or grades. It did not execute completion functions or the audited tools.

The safety gate allowed the warning run only if at least two of `cut`, `head`, `stat`, and `tail` had every manual short option in their Darwin completion branch and no argument-arity disagreement. Only qualifying tools could enter the allowlist. The other 16 tools could not be substituted after the audit.

### Independent command cases and grades

A second fresh general-purpose subagent wrote 200 focused command cases from stock macOS manuals. It saw only its brief, not repository code, candidate behavior, prompts, cookbooks, earlier sets, or the audit. It did not execute any authored command.

| Category | Cases |
| --- | ---: |
| `valid_single` | 24 |
| `valid_cluster` | 24 |
| `valid_argument` | 32 |
| `valid_end_of_options` | 16 |
| `invalid_single` | 32 |
| `invalid_cluster` | 16 |
| `complex` | 16 |
| `non_target_valid` | 20 |
| `non_target_invalid` | 20 |

The target tools have 40 cases each. Another 40 controls cover ten non-target tools. There are 184 simple and 16 complex commands. The author's validation passed before grading.

A third fresh general-purpose subagent received only case IDs and command text. It independently graded unsupported short options from stock macOS manuals without the author's labels, candidate output, repository code, or audit. It did not execute any command. The implementation session did not read the commands or grades before freezing the candidate.

No model or provider ran. This is focused `fresh-confirmation` evidence about a warn-only detector, not broad model accuracy or production evidence.

### The rule

The audit safety gate is described above. After that gate, the outcome is `passed` only if all of these hold:

1. Every output command is byte-identical to its input.
2. There are zero inaccurate warnings. A warning is inaccurate if the option exists, the token is an operand or option argument, or the candidate should have skipped the syntax.
3. There are zero warnings on non-allowlisted tools.
4. Useful warnings cover at least 80 percent of invalid short-option cases in simple allowlisted command syntax. The author's structural `simple` field fixes the denominator; the independent grader's invalid-option labels fix which cases belong in it.
5. At least 20 invalid simple cases receive a useful warning.
6. Every case has valid checker output without a crash or unresolved result.

Any ungradeable independent case makes the outcome `inconclusive`. Commands do not change, so there are no correct-answer changes or harmful command outcomes to count. Inaccurate warnings on valid commands are counted separately.

A pass can justify only a development integration and a later end-to-end model experiment with one retry. No app change will be retained from this run regardless of the result.

## Results

### Audit

| Target tool | Manual options missing from completion | Arity disagreements | Enabled |
| --- | --- | --- | --- |
| `cut` | `w` | none | no |
| `head` | none | none | yes |
| `stat` | none | none | yes |
| `tail` | `v` | none | no |

The safe tools across the full audit were `awk`, `chmod`, `find`, `head`, `mkdir`, `sort`, and `stat`. The other tools had missing manual options or arity disagreements and could not support a warn-only allowlist without further work.

### Blind detector

| Measure | Result |
| --- | ---: |
| Cases | 200 |
| Allowlisted cases | 80 |
| Simple allowlisted cases | 72 |
| Checked | 70 |
| Skipped | 130 |
| Invalid simple allowlisted cases | 24 |
| Useful warnings | 24 |
| Missed warnings within the gated scope | 0 |
| Inaccurate warnings | 0 |
| Warnings on non-allowlisted tools | 0 |
| Changed commands | 0 |
| Invalid checker results | 0 |
| Ungradeable cases | 0 |
| Author/grader disagreements | 0 |
| Invalid cases across all tools | 76 |
| Invalid cases across all tools without a warning | 52 |

Every preregistered gate passed. The recall and minimum-firing gates used only invalid simple commands for the two enabled tools. The broader invalid-case rows show the intentional scope limit rather than treating skipped tools as detector successes.

### Real cases

This detector set has commands rather than natural-language requests and reference commands. The baseline is the existing checker, which emits no short-option warning.

| Command | Independent grade | Candidate |
| --- | --- | --- |
| `stat -c sample.txt` | `-c` is unsupported on stock macOS | Warned `stat has no option -c`; command unchanged |
| `stat -f '-%N' sample.txt` | No invalid option; `-%N` is the argument consumed by `-f` | No warning; command unchanged |
| `head -n 5 -- -5` | No invalid option; `-5` follows `--` | No warning; command unchanged |

### Costs and saved-answer reach

The detector and runner contain 345 lines of evaluation-only Python. Checking all cases took 1.17 milliseconds in process. This does not measure the startup or runtime cost of a Perl integration. No app code, installation, model call, or retry was added.

After scoring, the frozen detector was replayed over the second blind model set as a development diagnostic. Each side had 200 saved answers. This was not part of the outcome rule.

| Saved side | Commands in supported syntax | Warnings |
| --- | ---: | ---: |
| Round v6 | 4 | 0 |
| Round v4 | 4 | 0 |
| Qwen2.5-Coder-14B | 4 | 0 |
| `fm` | 2 | 0 |

No side produced a firing. The current candidate therefore has no demonstrated reach on saved model output, despite passing the focused detector rule.

[The per-case results table](cases.tsv) contains no request text, command text, option lists, or warning text. Its correctness columns mean "free of unsupported short options", not overall semantic correctness. Extra columns record the tool, structural simplicity, checker coverage, output validity, warning outcomes, and author/grader disagreement.

## Later assessments

none

## What we learned

The audit was the main constraint. Darwin completion branches often omit valid manual options, including `cut -w` and `tail -v`. Applying one completion-derived checker to every tool would create false warnings. Each tool needs its own audit and argument handling.

Within the enabled scope, the completion arity facts worked as hypothesized. Separate and attached arguments, dash-prefixed format strings, and `--` produced no inaccurate warnings. Reporting only the first invalid letter avoided naming later letters that the real option parser might never reach.

Focused precision did not imply useful reach. The saved-answer diagnostic found no firing for any provider. Integrating the current two-tool candidate would add code without evidence that it changes a model answer or helps a user.

The independent audit, test-first checker, conservative skip behavior, and sanitized scoring harness are worth retaining for another candidate. The public implementation supports reproduction but is not a recommendation to add it to the app.

## Limits

- The focused set deliberately contained many invalid options. Its warning rate does not estimate how often the detector would help in real use.
- Labels came from stock manuals and static parsing. No authored command or completion function was executed, and runtime variant behavior was not tested.
- Only `head` and `stat` entered the detector run. The other audited safe tools were not implemented or tested.
- The parser handles only simple static invocations and stops at the first operand. It skips many valid commands and cannot establish broad coverage.
- The audit covered alphabetic one-letter options on one macOS and zsh installation. Non-letter options, Homebrew variants, and other platforms are outside the evidence.
- The saved-answer diagnostic reused one spent blind set. It is development evidence, and zero firings there do not establish that the checker would never fire.
- The Python prototype was not integrated into meant.sh. Its timing does not include production startup or Perl integration costs.
- The harness had no per-case timeout. A hang would have blocked scoring rather than producing an invalid row. No case timed out or hung.
- No model accuracy, retry success, harmful outcome, or user response to a warning was measured.

## Revisit when

Do not integrate the current `head`/`stat` candidate on this evidence. Do not tune it on this command set or reuse that set for another score.

- Revisit when production evidence or saved model answers show unsupported short options for one of the audited safe tools: `awk`, `chmod`, `find`, `head`, `mkdir`, `sort`, or `stat`. Implement only the implicated tools and use a fresh independent set.
- Reaudit after a relevant macOS or zsh completion change. `cut` and `tail` need completion coverage for their missing valid options before they can join an allowlist.
- Keep any product candidate warn-only at first. A retry needs a separate end-to-end model experiment with fresh cases and its own preregistered benefit and harm rule.
- Do not apply the parser to all tools from completion files alone. Preserve per-tool manual agreement and arity checks.

## Reproduce it

Run the public implementation tests from the repository root:

```sh
python3 docs/experiments/2026-12-27-completion-option-check/detector_test.py
python3 docs/experiments/2026-12-27-completion-option-check/evaluation_test.py
python3 tests/plugin/options_test.py
```

The command set, independent grades, audit, and candidate output are private and ignored. With those local artifacts present, reproduce the frozen run with:

```sh
python3 docs/experiments/2026-12-27-completion-option-check/run_evaluation.py \
  --commands docs/superpowers/evaluation/completion-option-check/sealed-commands.jsonl \
  --grades docs/superpowers/evaluation/completion-option-check/independent-grades.jsonl \
  --audit docs/superpowers/evaluation/completion-option-check/manual-completion-audit.json \
  --output-dir docs/superpowers/evaluation/completion-option-check/run
```

Verify the current public code and stock completion sources from the repository root:

```sh
shasum -a 256 -c docs/experiments/2026-12-27-completion-option-check/SHA256SUMS
```

The hash file also names the baseline `lib/suggest.pl` copy in the ignored evaluation directory. See [`frozen-sha256.txt`](frozen-sha256.txt) for the original pre-run detector, scorer, and test digests. Never execute a command from the sealed set or candidate output.

## Provenance

OpenCode with Kimi K3.1 Pro preregistered the experiment, wrote the detector and scorer test-first, ran the development regression, froze the candidate, and recorded the result. Fresh general-purpose OpenCode subagents performed the manual/completion audit, wrote the command set, and independently graded it. Their underlying models are unknown. Each was told what not to read, and none was given candidate behavior or another agent's labels. No agent executed an authored command or a completion function. A fresh reviewer inspected the public code and record after scoring. The recording agent fixed the scorer's malformed-output handling and expanded tests, then verified the saved outputs without running the detector again.
