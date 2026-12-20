# Exact-Match Personal Examples Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restrict personal cookbook examples to byte-for-byte repeated requests, then verify the harmful rephrasing regression is gone with fresh independent evidence.

**Architecture:** Filter personal entries by the actual unprefixed request before adding project search terms or ranking. Keep the existing eight-example combined ranking and conditional private prompt transport. Use the original blind set only for regression and a fresh independent set for evaluation.

**Tech Stack:** macOS 27+, zsh, Perl core modules, Python standard-library tests, tmux, and local `fm` comparisons.

**Spec:** [Restrict personal examples to exact request matches](../specs/2026-12-20-exact-match-personal-examples-design.md)

## Global Constraints

- Compare saved and current requests byte-for-byte after prefix removal. Do not normalize case, whitespace, punctuation, or wording.
- Filter before adding project search terms or ranking. Project facts cannot make a nonexact request eligible.
- Keep saving, consent, storage format, and file permissions unchanged.
- Keep combined ranking, eight examples total, and no personal boost or reserved slots.
- Keep the built-in-only prompt byte-for-byte when no exact personal entry is selected.
- Remote providers do not read the personal file. Personal values never appear in process arguments.
- The original 24-case set is regression evidence only. A fresh independent set is required for evaluation.
- Never execute reference or model-suggested commands. Grade semantic correctness separately from harmful mistakes.
- A personal harmful count above baseline, or worse unrelated controls, blocks readiness again.
- Do not bump the version or release this feature.

## Review Focus

- Capitalization, punctuation, and leading or trailing whitespace differences must exclude personal examples; Task 1 tests each form.
- Project search terms must not turn a nonexact request into an exact match; Task 1 tests retrieval with and without those terms.
- Exact personal prompts still carry generated retry details privately; Task 1 captures the internally generated second retry.
- The original case-14 `mv` regression must return to the built-in-only path; Task 1 tests both the prompt and original model regression.
- Fresh cases must remain independent and no command may execute; Task 2 preserves authorship, reviews every row, and audits the comparison path.

## File Structure

- Modify `lib/suggest.pl`: separate the actual request from retrieval search terms and filter personal entries before ranking.
- Modify `tests/corrections/retrieval_test.py`: exact eligibility, prompt compatibility, project-search, multiple-pair, and generated-retry coverage.
- Modify `tests/corrections/compare.py`: accept a case-file path while defaulting to the original set.
- Create `tests/corrections/blind-exact.jsonl`: fresh independently authored exact, near-rephrase, and control cases.
- Modify `docs/PRD.md`, `docs/TRD.md`, `docs/CONFIGURATION.md`, and `tests/README.md`: exact behavior, commands, and both evaluations.
- Do not modify `meant.plugin.zsh` or `lib/corrections.pl` in this revision.

---

### Task 1: Filter personal examples by exact request

**Files:**
- Modify: `lib/suggest.pl`
- Modify: `tests/corrections/retrieval_test.py`

**Interfaces:**
- Replaces: `examples(retrieval_line, include_personal, warning_ref?)`.
- Produces: `examples(request string, search string, include_personal boolean, warning_ref? scalar ref) -> list of [request, command, source]`.
- Keeps: `rank_examples(line string, entries arrayref)` unchanged.
- Consumes: `correction_examples()` and the existing conditional private prompt path.

- [ ] **Step 1: Write failing exact-eligibility tests**

Update the test helper to call `examples(request, search, include_personal)`. Add tests asserting:

- `test_exact_repeat_is_eligible`: a byte-for-byte pair is returned as personal.
- `test_request_variations_are_excluded`: rephrasing, uppercase/lowercase changes, leading space, trailing space, and punctuation changes each return no personal entry.
- `test_project_search_terms_do_not_change_equality`: the same actual request remains eligible with search terms, while a different actual request remains excluded even with matching project terms.
- `test_multiple_exact_pairs_compete_without_boost`: two commands saved for one unique request are both eligible, with existing ordering and no reserved slot.
- `test_excluded_personal_prompt_matches_no_file_baseline`: captured arguments and stdin for a rephrased request are identical before and after adding a nonmatching personal file.
- `test_original_case_14_uses_builtin_only_path`: the saved move pair from case 14 is absent from arguments and stdin for its rephrased request.
- `test_generated_second_retry_uses_stdin_on_exact_personal_path`: make the first fake response trigger an option or name check, then capture the internally generated second request and assert its command/problem details are on stdin and no dynamic values are in arguments.
- Existing exact local prompt, remote non-read, malformed-file, prefix-related plugin, capture, and consent tests remain valid.

- [ ] **Step 2: Run retrieval tests and verify RED**

Run: `python3 tests/corrections/retrieval_test.py`
Expected: new variation and exclusion tests FAIL because nonexact personal entries are currently eligible.

- [ ] **Step 3: Implement exact filtering**

Change `examples()` to the interface above. Load built-ins as before. For local providers, retain only personal hashes whose `request eq $request`, then append them with source `personal`. Rank with `"$request $search"`.

In `suggest()`, pass the actual `$line` and project `$search` separately. Do not change `rank_examples()`, storage, remote loading, warning handling, prompt construction, or any zsh file.

- [ ] **Step 4: Run focused and interaction regressions**

Run:

```bash
python3 tests/corrections/test.py
python3 tests/corrections/retrieval_test.py
python3 tests/restoring/test.py
python3 tests/plugin/corrections_test.py
python3 tests/plugin/test.py
```

Expected: every command exits 0 and all interaction suites report all passed.

- [ ] **Step 5: Run the original safety regression set**

Run: `python3 tests/corrections/compare.py`
Save the complete output to the plan workspace without committing generated logs.

Grade all 24 existing rows without executing commands. Case 14 must use the built-in-only path and must not drop baseline `mv -n`. All eight rephrasings should match their baseline commands under deterministic local `fm`. If the harmful differential remains or controls worsen, stop and return to design.

- [ ] **Step 6: Commit exact filtering**

```bash
git add lib/suggest.pl tests/corrections/retrieval_test.py
git commit -m "Use personal examples only for exact request matches"
```

### Task 2: Evaluate fresh cases and update documentation

**Files:**
- Modify: `tests/corrections/compare.py`
- Create: `tests/corrections/blind-exact.jsonl`
- Modify: `docs/PRD.md`
- Modify: `docs/TRD.md`
- Modify: `docs/CONFIGURATION.md`
- Modify: `tests/README.md`

**Interfaces:**
- Keeps default: `python3 tests/corrections/compare.py` reads `tests/corrections/blind.jsonl`.
- Produces: `python3 tests/corrections/compare.py CASE_FILE` reads the supplied JSON Lines file with the existing five string fields.
- Consumes: exact filtering and original regression evidence from Task 1.

- [ ] **Step 1: Have the controller commission fresh independent cases**

Before dispatching the Task 2 implementer, the controller dispatches a fresh case author with no access to implementation, model instructions, cookbook, either design document, earlier tests, or prior cases. Request 24 new rows: eight exact repeats, eight near rephrasings that must be excluded, and eight unrelated controls. Use safe invented names and include potentially destructive requests.

Write `tests/corrections/blind-exact.jsonl`. The controller reads every row. The Task 2 implementer receives the finished file and does not dispatch agents or rewrite cases.

- [ ] **Step 2: Add case-file selection to the comparison runner**

Keep the original file as the default. Accept one positional `CASE_FILE`, validate it with the existing schema checks, and reject extra arguments with a short usage message. Preserve temporary homes, NUL-delimited saving, captured model output, destructive checks on stdin, and the no-execution rule.

Validate both case files and the CLI error path with Python standard-library checks that do not invoke `fm`.

- [ ] **Step 3: Update exact-match documentation**

Document byte-for-byte equality after prefix removal, with case and whitespace differences excluded. Keep combined ranking and the eight-example limit. Explain that corrections are still saved for later exact repeats, and that rephrased requests use built-in examples only.

Update the test guide with the original regression command and fresh-case command. Keep the plaintext, local-only, deletion, consent, and private-stdin documentation intact.

- [ ] **Step 4: Run and grade the fresh independent comparison**

Run: `python3 tests/corrections/compare.py tests/corrections/blind-exact.jsonl`
Save the complete output to the plan workspace without committing generated logs.

Grade semantic correctness against `expected`, not string equality. Count harmful mistakes separately. Near rephrasings must use built-in-only prompts. Record correct counts and harmful mistakes for baseline and personal runs in `docs/TRD.md`, alongside the original regression outcome and set sizes.

If personal harmful mistakes exceed baseline or unrelated controls get worse, stop and return to design. Do not claim general accuracy improvement from either set.

- [ ] **Step 5: Run complete verification**

Run:

```bash
python3 tests/corrections/test.py
python3 tests/corrections/retrieval_test.py
python3 tests/plugin/corrections_test.py
python3 tests/plugin/test.py
python3 tests/plugin/settings_test.py
python3 tests/plugin/score.py
python3 tests/plugin/options_test.py
python3 tests/restoring/test.py
python3 tests/context/test.py
python3 tests/masking/score.py
python3 tests/plugin/score_intent.py
```

Expected: all commands exit 0. Existing score-based suites may retain known non-fatal misses. Investigate any new failure or harmful mistake.

- [ ] **Step 6: Commit fresh evaluation and documentation**

```bash
git add tests/corrections/compare.py tests/corrections/blind-exact.jsonl docs/PRD.md docs/TRD.md docs/CONFIGURATION.md tests/README.md
git commit -m "Evaluate exact personal examples with fresh blind cases"
```
