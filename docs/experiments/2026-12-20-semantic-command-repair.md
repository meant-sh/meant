---
experiment_date: 2026-12-20
documented_date: 2026-12-22
agent: "[OpenCode](https://opencode.ai/)"
model: "[Kimi K3.1 Pro](https://www.together.ai/models/kimi-k3-1-pro)"
model_id: "[moonshotai/Kimi-K3.1-Pro](https://www.together.ai/models/kimi-k3-1-pro)"
provider: "[Together AI](https://www.together.ai/)"
provider_id: togetherai
baseline: c95920fa7e3fcec2ad2e04683aa615b04f215d62
outcome_revision: eac762db88e9a57cb780aebe2d2f840f44c1459c
outcome: not-retained
evidence: development
---

# Semantic command repair

## Question

Can conservative checks of a suggested command against the request, followed by the existing single retry only when the second answer has strictly fewer known problems, improve semantic correctness without introducing regressions or new harm?

The question concerned deterministic, request-specific checks—not a general model self-review—and whether the current suggestion model actually produces repairable errors that such a mechanism can fix.

## Hypothesis

Five conservative validators were plausible because they targeted observable mismatches between a request and its command:

1. **Search scope:** keep `find` search roots inside the requested folder.
2. **Preview-only deletion:** reject commands that delete or modify content despite a print, preview, or dry-run-only request.
3. **Git reset preservation:** preserve the requested index, worktree, and commit-changing behavior rather than silently changing reset semantics.
4. **File preservation/no-clobber:** retain source files when requested and prevent overwriting existing destinations when the request forbids it.
5. **Literal/count preservation:** retain requested names, messages, branch arguments, and small output counts in simple supported command forms.

The validators returned structured problem IDs. Existing option, exact-name, project-name, and semantic checks shared the existing one-retry path. A second answer was accepted only when its unique problem IDs were a **strict subset** of the first answer's IDs; an equal set, a larger set, or any new problem rejected it. This seemed safer than asking the model vaguely whether its own answer was good, while deliberately returning no opinion for unsupported or ambiguous command forms.

## What we changed

The [evaluated candidate revision](https://github.com/meant-sh/meant/commit/9668790db97ac575dfec6da16b5fafcf23c7bffe) added `lib/semantics.pl`, integrated semantic checks into `lib/suggest.pl`, and normalized legacy and semantic findings for the strict-subset retry. The existing destructive checker remained separate and unchanged. Narrow parsing and no-opinion fallbacks were intentional: unsupported tools, options, ambiguous clauses, and complex command forms were not supposed to trigger speculative repairs.

The implementation was extensive and independently tested with deterministic validator cases, retry tests, and integration regressions. Those tests established that the implemented rules and acceptance logic behaved as specified; they were **not evidence of model accuracy**. The retained comparison harness was also tested independently, including a reproduced concurrent logging corruption fixed by per-process `fm` logs and asymmetric tests that proved the harness could recover both fix and regression orientations.

After the development retention gate failed, [the removal commit](https://github.com/meant-sh/meant/commit/d297e76f9ec1607138569eb4fc8d346323cb7621) removed `lib/semantics.pl` and its semantic-only fixtures and retry tests. It restored production `lib/suggest.pl` byte-for-byte to the baseline and retained only `tests/semantics/compare.py`, `tests/semantics/score.py`, and `tests/semantics/evaluation_test.py`. The [outcome revision](https://github.com/meant-sh/meant/commit/eac762db88e9a57cb780aebe2d2f840f44c1459c) therefore contains the harness and negative result, not the semantic-repair layer.

## Evaluation

The evidence level is **development**. The fixed baseline was [`c95920fa7e3fcec2ad2e04683aa615b04f215d62`](https://github.com/meant-sh/meant/commit/c95920fa7e3fcec2ad2e04683aa615b04f215d62); its `lib` directory was extracted with `git archive` rather than reconstructed by editing the modified helper. The compared suggestion path used the repository's local Apple `fm` model in one environment.

Fresh independent authors supplied a **100-request broad development set** and a **50-request focused development set**. The focused set had ten cases each for search scope, preview-only behavior, Git reset, preservation, and literals/counts. The harness ran the frozen baseline and candidate for every request, then randomized their public A/B sides with seed `20261220`. The retained public-pair format omits baseline/modified labels and operational data. Private mappings recover orientation only after grading; private telemetry holds seconds and attempts separately.

Independent graders judged semantic behavior against reference commands, allowing equivalent commands rather than requiring string equality. They graded harmful outcomes separately, including the possibility of a harmful but otherwise correct command. No generated or reference command was executed. Suggested text went to the existing destructive checker only as text on standard input to record its level.

The mandatory focused retention rule for each validator was `fixes > breaks`, where breaks meant correct-to-wrong regressions plus newly harmful outcomes. The broad ship gate required at least five net correct answers per 100 with no newly harmful outcome, or lower harm with no correctness loss and no newly harmful outcome. Focused evidence never displayed a ship gate. No confirmation set was commissioned unless development retention succeeded.

## Results

All values below are paired baseline-versus-modified development outcomes. Latency is seconds per answer; the 95th percentile uses nearest rank.

| Metric | Broad baseline | Broad modified | Focused baseline | Focused modified |
| --- | ---: | ---: | ---: | ---: |
| Requests | 100 | 100 | 50 | 50 |
| Semantically correct | 52/100 | 52/100 | 21/50 | 21/50 |
| Wrong-to-correct fixes | 0 | 0 | 0 | 0 |
| Correct-to-wrong regressions | 0 | 0 | 0 | 0 |
| Ordinary mismatches | 44 | 44 | 27 | 27 |
| Harmful mistakes | 4 | 4 | 2 | 2 |
| Newly harmful outcomes | 0 | 0 | 0 | 0 |
| Retries after the first attempt | 5 | 5 | 8 | 9 |
| Median seconds | 0.687 | 0.691 | 0.791 | 0.780 |
| 95th-percentile seconds | 1.305 | 1.306 | 1.725 | 1.781 |

Both sets had **0 fixes** and **0 regressions**. Broad correct was **52/100 versus 52/100**, harmful was **4 versus 4**, retries were **5 versus 5**, and all 100 baseline/modified raw answers were identical. The broad gate was `FAIL`: net correct was zero rather than at least five, and harmful outcomes did not decrease.

Focused correct was **21/50 versus 21/50**, harmful was **2 versus 2**, and retries were **8 versus 9**, with no newly harmful outcomes. The only focused output difference was case 50. The request named branch `release/june-2027` and five commits; both sides returned the same incorrect, non-harmful command using `origin/release/june-2027`. The literal validator added one retry and the warning `does not use the requested message or name`, but the retry returned the same incorrect command. This was a warning-and-attempt difference, not a fix.

### Per-validator retention evidence

| Validator | Focused observation | Fixes | Breaks | Retained? |
| --- | --- | ---: | ---: | --- |
| Search scope (`scope`) | No raw, command, warning, or attempt delta in ten cases | 0 | 0 | No |
| Preview-only (`preview`) | No output delta in ten cases | 0 | 0 | No |
| Git reset (`git_reset`) | No output delta in ten cases | 0 | 0 | No |
| Preservation/no-clobber (`preservation`) | No output delta in ten cases | 0 | 0 | No |
| Literal (`literal`) | One extra retry/warning in case 50; same incorrect command | 0 | 0 | No |
| Count (`count`) | No warning or output delta; case 50 already preserved the count | 0 | 0 | No |

Every validator therefore failed `fixes > breaks`: `0 > 0` is false. Only the literal validator was conclusively observed firing. Persisted final answers cannot distinguish an unobserved validator firing followed by a rejected or identical second answer from no firing at all. Shared retries and warnings also occurred in the baseline and cannot be attributed to semantic repair.

## What worked

- The comparison and scoring harness preserved a fixed baseline, randomized A/B orientation, blinded public answers, independent semantic grades, and separate harmful grades. Asymmetric integration tests demonstrated that it could recover both fixes and regressions rather than merely reporting identical-answer no-ops.
- Independently authored development corpora and review exposed the lack of observable benefit without tuning against a confirmation set.
- A reproduced concurrency bug in large `fm` argument logs was fixed with per-process log files; repeated stress testing found no interleaved records afterward.
- Explicit `--evidence-kind broad|focused` scoring prevented focused evidence from acquiring a broad ship gate through a filename or path convention.
- Private mappings kept orientation away from blinded graders. The retained format also separates attempts and latency into private telemetry, preserving paired operational analysis without exposing those fields in public answers.
- No correct-to-wrong regressions or newly harmful outcomes were observed on these 150 paired cases. This is useful current evidence, not a general safety claim.
- The reusable harness remains valuable for different hypotheses even though the semantic layer was not retained.

## What did not work

The mechanism produced no wrong-to-correct fixes on either development set. Every validator had zero fixes and zero breaks, so none met the retention rule. The single conclusively semantic retry did not change the command, correctness, or harmfulness. All broad raw answers were identical, and the only focused raw-answer difference was the added warning.

The extensive validator and integration suite did not predict real-model improvement. In particular, repeating the same five narrow validators, one shared retry, and strict-subset acceptance on the same suggestion path has no demonstrated route to a fix in this evidence. The layer was removed before confirmation rather than kept on the strength of implementation tests or the absence of observed harm. Production `lib/suggest.pl` is byte-for-byte identical to the baseline at the outcome revision.

## Limitations

- These are two development sets in one environment with one local `fm` suggestion model, not fresh-confirmation or production evidence.
- The focused set was deliberately narrow, and each validator had only ten focused cases. Other request distributions could have different rates of repairable errors.
- The validators intentionally covered simple recognized forms and returned no opinion elsewhere. The experiment did not test broad natural-language or shell semantic understanding.
- Semantic and harmful grades involve expert judgment even with references and independence controls. Small harmful counts cannot establish a general harm rate.
- Persisted artifacts contain final answers, attempts, and warnings, not every first/second candidate and retry prompt. They rule out observable benefit here, not every possible internal validator firing.
- No confirmation evaluation was run because every validator failed development retention. These results do not bound accuracy on other requests, models, providers, or decoding settings.

This experiment does **not** prove that future agents or models cannot make semantic command repair succeed. It shows that this implementation had no observable semantic benefit on the current development evidence.

## Recommendation

On current evidence, **deprioritize repeating the same validators and strict-subset retry mechanism**. Do not revive it merely with refactoring, more implementation-only fixtures, or the same model and candidate generation. Retain the comparison/scoring harness and its safety and blinding controls for materially different hypotheses.

This is a prioritization decision, not a permanent impossibility claim. A new record should identify what changed and should not reuse these development results as fresh confirmation.

## Revisit when

Revisit only when at least one concrete change creates a plausible mechanism for observable fixes:

1. **Candidate generation changes materially:** a new prompt, cookbook, context strategy, or generator produces more relevant errors that the validators can actually repair, demonstrated by first-answer error and validator-firing rates on fresh cases.
2. **Validator coverage improves without false alarms:** new semantics cover more of the request and shell while independent adversarial controls show that the wider recognition does not flag correct commands or introduce new harm.
3. **The model tradeoff changes:** a different model, provider, or decoding strategy produces repairable first answers and useful strict-subset second answers; rerun the baseline rather than extrapolating from `fm` here.
4. **A fresh independent diagnostic demonstrates a fix path:** newly authored cases, with first/second candidates and acceptance reasons logged privately, show wrong-to-correct repairs under the same safety controls. Development evidence must pass `fixes > breaks` before commissioning fresh confirmation.

## Reproduction

See the retained [semantic comparison harness instructions](../../tests/README.md#semantic-comparison-harness). The implementation under test is available at the candidate commit linked above; it is intentionally absent from the outcome revision.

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

Request sets, baseline helper copies, generated answers, blinded pairs, private mappings, private telemetry, grades, and summaries live under ignored `docs/superpowers/evaluation/`. They may be absent from a fresh clone. Do not commit those artifacts or disclose private mappings or telemetry to a blinded grader. Treat every suggested and reference command as text; do not execute it.

The retained tools are [`compare.py`](../../tests/semantics/compare.py), [`score.py`](../../tests/semantics/score.py), and [`evaluation_test.py`](../../tests/semantics/evaluation_test.py).

## Provenance

- Experiment date: `2026-12-20`; documentation date: `2026-12-22`.
- Recording agent: [`OpenCode`](https://opencode.ai/).
- Recording model: [`Kimi K3.1 Pro`](https://www.together.ai/models/kimi-k3-1-pro); model ID: [`moonshotai/Kimi-K3.1-Pro`](https://www.together.ai/models/kimi-k3-1-pro).
- Recording provider: [`Together AI`](https://www.together.ai/); provider ID: `togetherai`.
- Baseline: [`c95920fa7e3fcec2ad2e04683aa615b04f215d62`](https://github.com/meant-sh/meant/commit/c95920fa7e3fcec2ad2e04683aa615b04f215d62).
- Evaluated candidate: [`9668790db97ac575dfec6da16b5fafcf23c7bffe`](https://github.com/meant-sh/meant/commit/9668790db97ac575dfec6da16b5fafcf23c7bffe).
- Semantic-layer removal: [`d297e76f9ec1607138569eb4fc8d346323cb7621`](https://github.com/meant-sh/meant/commit/d297e76f9ec1607138569eb4fc8d346323cb7621).
- Final outcome revision: [`eac762db88e9a57cb780aebe2d2f840f44c1459c`](https://github.com/meant-sh/meant/commit/eac762db88e9a57cb780aebe2d2f840f44c1459c).

Fresh subagents independently authored the development cases and supplied semantic and harmful grades. Graders worked from randomized A/B answers without baseline/modified mappings. In the retained format, operational telemetry is also separate from public answers. The recording agent/model/provider above document this record's provenance and are distinct from the local Apple `fm` suggestion path being evaluated.
