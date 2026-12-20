# Personal Cookbook Corrections Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ask to save successful edits to model suggestions, then rank those request-and-command pairs with the built-in cookbook for local models.

**Architecture:** A Perl helper owns a user-only JSON Lines file and concurrent atomic saves. `lib/suggest.pl` combines personal and built-in entries before ranking and moves the whole prompt to standard input whenever a personal entry is selected. The zsh plugin preserves correction state across re-offers, asks at the next prompt, and saves only after explicit `y`.

**Tech Stack:** macOS 27+, zsh, Perl core modules, Python standard-library tests, tmux for real-zsh tests, `fm` for the final blind comparison.

**Spec:** [Save corrected commands as personal cookbook examples](../specs/2026-12-20-save-corrections-design.md)

## Global Constraints

- Keep the current prompt structure byte-for-byte when no personal example is selected.
- Never read `~/.local/share/meant/corrections.jsonl` on a remote-provider path.
- Never put personal values in process arguments. Use standard input for storage and, when needed, the complete `fm` prompt.
- Rank personal and built-in entries in one pool. Return eight examples total, with no boost or reserved slots.
- Capture only an edited or replaced `fm` suggestion that runs and returns exit status 0. Exclude typo fixes, cancellations, failures, and retries.
- Only `y` at the visible save question grants consent. Discard earlier typeahead.
- Create the personal directory as 0700 and file as 0600. Use plaintext JSON Lines, locking, and atomic replacement.
- Use Perl core modules and Python standard-library modules only. Do not add a dependency.
- Preserve all existing command checks and confirmations. A storage error cannot block or rerun a command.
- Do not run a model-written command as part of a test, except in a throwaway directory after reading it.
- Do not bump the version or release this feature in these tasks.

## Review Focus

- Retry details, project facts, and personal examples can leak through `fm -i`; Task 2 tests every argument and stdin payload on the personal path.
- A `y` typed before the save question appears can grant unintended consent; Task 4 tests queued typeahead.
- History expansion and destructive re-offers can overwrite the original suggestion; Task 3 tests the preserved request, original, and final command.
- Concurrent shells and malformed files can destroy saved examples; Task 1 tests parallel saves, symbolic links, and malformed input.
- Long values, control characters, vi mode, and cooperating plugins can make review or keys unreliable; Tasks 1 and 4 test storage and real-zsh behavior for these inputs.

## File Structure

- Create `lib/corrections.pl`: personal-file path, validated reads, locked atomic saves, and the `--save` stdin interface.
- Modify `lib/suggest.pl`: combined retrieval, local-only loading, personal warnings, and private prompt transport.
- Modify `meant.plugin.zsh`: correction capture, after-success state, consent display and keys, and saving through the helper.
- Modify `tests/plugin/fake-fm`: optional argument/stdin capture without changing its answers.
- Create `tests/corrections/test.py`: storage and concurrency tests.
- Create `tests/corrections/retrieval_test.py`: ranking, privacy, prompt-shape, and fallback tests.
- Create `tests/plugin/corrections_test.py`: real-zsh capture and consent tests.
- Create `tests/corrections/compare.py` and `tests/corrections/blind.jsonl`: independent local-model comparison cases and runner.
- Modify `docs/PRD.md`, `docs/TRD.md`, `docs/CONFIGURATION.md`, and `tests/README.md`: product rules, implementation details, user control, and test commands.

---

### Task 1: Store personal examples locally

**Files:**
- Create: `lib/corrections.pl`
- Create: `tests/corrections/test.py`

**Interfaces:**
- Produces: `correction_file() -> path string` for `$HOME/.local/share/meant/corrections.jsonl`.
- Produces: `correction_examples() -> (arrayref of {request, command}, warning string)`. Missing file returns `([], '')`; unreadable or malformed rows produce a short warning.
- Produces: `save_correction(request string, command string) -> (boolean, reason string)`.
- Produces CLI: `perl lib/corrections.pl --save` reads two nonempty, NUL-separated UTF-8 fields, request then command, on stdin and prints `ok` or `fail<TAB>reason`.

- [ ] **Step 1: Write failing storage tests**

Use `unittest` and a fresh temporary `HOME` per test. Invoke the CLI with the two NUL-separated fields on stdin and assert:

- `test_round_trip_and_permissions`: quotes, tabs, backslashes, newlines, and Unicode survive JSON encoding; directory mode is 0700 and file mode is 0600.
- `test_duplicates_and_distinct_corrections`: an identical pair is stored once, while the same request with a different command is retained.
- `test_concurrent_saves`: 20 simultaneous CLI saves leave 20 valid, distinct JSON rows.
- `test_symlink_and_malformed_file_fail_closed`: saving refuses a symbolic link or malformed file and leaves the existing target or bytes unchanged.
- `test_reader_skips_malformed_rows`: valid rows remain available and the warning is nonempty.
- `test_missing_file_reads_empty` and `test_invalid_save_input_fails` for missing fields, extra fields, and empty values.
- `test_errors_do_not_echo_personal_values`: an obstructed parent path fails without the request or command in stdout or stderr.

For direct reader tests, load the module with `require` and JSON-encode `correction_examples()` results. Keep all paths and environment overrides inside the temporary directory.

- [ ] **Step 2: Run the tests and verify the missing implementation fails**

Run: `python3 tests/corrections/test.py`
Expected: FAIL because `lib/corrections.pl` does not exist.

- [ ] **Step 3: Implement the storage module**

Implement the four interfaces above. Use `JSON::PP`, `Fcntl`, `File::Path`, and `File::Temp` or other core modules. Reject non-regular files and symbolic links. Lock a separate user-only lock file, reread while locked, write a same-directory temporary file, chmod it to 0600, and rename it over the personal file. Create the final directory as 0700 and apply 0700/0600 on saves.

Read valid JSON objects as strings only. Ignore malformed rows in `correction_examples()`, but make `save_correction()` fail rather than replace a malformed file. Return short errors without either field's contents. Do not prune entries.

- [ ] **Step 4: Run the storage tests**

Run: `python3 tests/corrections/test.py`
Expected: all tests PASS, including 20 concurrent saves.

- [ ] **Step 5: Commit the storage deliverable**

```bash
git add lib/corrections.pl tests/corrections/test.py
git commit -m "Store personal cookbook examples locally"
```

### Task 2: Rank examples and keep personal prompts private

**Files:**
- Modify: `lib/suggest.pl`
- Modify: `tests/plugin/fake-fm`
- Create: `tests/corrections/retrieval_test.py`

**Interfaces:**
- Consumes: `correction_examples()` from Task 1.
- Produces: `rank_examples(line string, entries arrayref) -> list of [request, command, source]`, with at most `$EXAMPLES` entries.
- Produces: `examples(line string, include_personal boolean) -> list of [request, command, source]`, where source is `built-in` or `personal`.
- Consumes by later tasks: personal examples remain available to local `suggest()` calls without any zsh-side file handling.

- [ ] **Step 1: Add test capture and write failing retrieval tests**

Add opt-in capture to `tests/plugin/fake-fm` with `MEANT_TEST_LOG`. For each invocation, write `$*` and stdin to separate files named with the process ID. Do not change its response rules.

In `retrieval_test.py`, use a temporary `HOME`, `MEANT_FM` pointing to the fake, and `MEANT_CONTEXT=off` except in the project-context test. Assert:

- `test_rank_limit_and_no_source_boost`: equal-scoring built-in entries retain their existing tie order and no personal slot is reserved; no result list exceeds eight.
- `test_personal_entry_can_win_by_score`: a closer personal request outranks a weaker built-in entry.
- `test_local_personal_prompt_uses_stdin`: a unique personal request and command appear on stdin and nowhere in any captured argument list.
- `test_all_selected_examples_move_together`: a selected built-in example also moves to stdin on the personal path.
- `test_builtin_only_prompt_is_unchanged`: before changing `suggest.pl`, capture and hardcode the exact `-i` and stdin values for `show me the last 5 commits`; the implementation must reproduce both byte-for-byte when no personal entry is selected.
- `test_remote_never_reads_or_sends_personal_examples`: a personal marker is absent from arguments, stdin, and warnings under `MEANT_TREAT_AS=remote`; repeat with a FIFO at the personal path and a subprocess timeout so opening it would fail the test.
- `test_retry_and_project_context_use_stdin_on_personal_path`: retry details and a temporary project's facts appear on stdin, not in arguments.
- `test_malformed_personal_file_falls_back`: the result is still `ok`, built-in examples remain usable, and the returned warning says personal examples are unavailable without printing file contents.
- `test_no_personal_file_has_no_warning`.

- [ ] **Step 2: Run the retrieval tests and verify failure**

Run: `python3 tests/corrections/retrieval_test.py`
Expected: FAIL because personal entries are not loaded and the personal stdin path does not exist.

- [ ] **Step 3: Implement combined ranking**

Load built-in rows as `[request, command, 'built-in']`. When `include_personal` is true, append validated personal rows as `[request, command, 'personal']` before keyword counts are calculated. Extract the current scoring into `rank_examples()` without changing weights, penalties, ordering, tie-breaking, or `$EXAMPLES = 8`.

Pass `!is_remote($PROVIDER)` to `examples()`. Keep the remote path from calling `correction_examples()` at all. Carry a personal-file read warning separately from model problems so it does not trigger a retry; append it to the user-facing warning field.

- [ ] **Step 4: Implement the two prompt transport paths**

If no selected entry has source `personal`, preserve the existing instructions and stdin construction exactly. If at least one does, put all selected examples, project context, the actual request, and any retry command/problem on stdin with fixed labels. Leave only fixed instructions and fixed label explanations in `-i`. Do not include personal values in the `fm` argument list. Keep the intent question limited to the actual request.

- [ ] **Step 5: Run focused and regression tests**

Run:

```bash
python3 tests/corrections/test.py
python3 tests/corrections/retrieval_test.py
python3 tests/restoring/test.py
python3 tests/plugin/test.py
```

Expected: all commands exit 0; the restoring suite still reports 0 failed and the plugin suite reports all passed.

- [ ] **Step 6: Commit retrieval and privacy behavior**

```bash
git add lib/suggest.pl tests/plugin/fake-fm tests/corrections/retrieval_test.py
git commit -m "Use personal examples without exposing them in process arguments"
```

### Task 3: Capture successful pre-run corrections

**Files:**
- Modify: `meant.plugin.zsh`
- Create: `tests/plugin/corrections_test.py`

**Interfaces:**
- Produces for Task 4: `_meant_pending_request` and `_meant_pending_command`, both strings. Empty strings mean no correction is waiting.
- Preserves privately: the original displayed suggestion and unprefixed request until the edited command either runs or is abandoned.

- [ ] **Step 1: Write failing real-zsh capture tests**

Reuse `Shell`, `check`, `failures`, and `tmux` from `tests/plugin/test.py`. Add a helper that prints the two pending variables after the corrected command finishes. Cover:

- A one-character edit and a full replacement store the final command and original plain-English request.
- `meant ` and a custom prefix are removed from the stored request.
- An unedited suggestion, a typo edit, Esc, an edit restored to the original text, and an edit that becomes another request leave both variables empty.
- A replacement that returns nonzero leaves both variables empty.
- A failed suggestion followed by retry leaves both variables empty.
- An edited destructive command followed by `y` stores the final re-offered command while retaining the original request and suggestion for comparison.
- A command changed by `!!` stores the expanded command that actually ran.

Use only fake-model responses and throwaway home directories.

- [ ] **Step 2: Run capture tests and verify failure**

Run: `python3 tests/plugin/corrections_test.py`
Expected: FAIL because the pending correction variables are not set.

- [ ] **Step 3: Implement correction state across the existing decision flow**

Keep candidate state separate from `_meant_suggestion` so `_meant_offer()` cannot overwrite the original. Capture only when `_meant_state == suggested` and `_meant_source == fm`. Strip the prefix with the existing prefix parser.

For an edit that is offered again, retain candidate state until `_meant_prepare_run()`. For an ordinary edited command that falls through classification, carry the candidate through `_meant_reset()` without making it eligible if classification starts a new request. Set `_meant_pending_request` and `_meant_pending_command` only when the final differing command is accepted to run.

Read `$?` first in `_meant_precmd()`. Clear the pending pair for every nonzero status and leave it available for Task 4 only after status 0. Clear candidate state on cancel, failure, or a new unrelated line. Never change `_meant_accept`, destructive checks, or the existing retry decisions.

- [ ] **Step 4: Run capture and existing plugin tests**

Run:

```bash
python3 tests/plugin/corrections_test.py
python3 tests/plugin/test.py
```

Expected: both suites report all passed. No test command escapes its temporary home.

- [ ] **Step 5: Commit correction capture**

```bash
git add meant.plugin.zsh tests/plugin/corrections_test.py
git commit -m "Remember successful edits to model suggestions"
```

### Task 4: Ask for consent and save the correction

**Files:**
- Modify: `meant.plugin.zsh`
- Modify: `tests/plugin/corrections_test.py`

**Interfaces:**
- Consumes: `_meant_pending_request` and `_meant_pending_command` from Task 3.
- Consumes: `perl lib/corrections.pl --save` from Task 1, with two NUL-separated fields on stdin and `ok` or `fail<TAB>reason` on stdout.
- Produces: a `correction` pending-keymap state. It never restores or reruns the previous command.

- [ ] **Step 1: Write failing consent tests**

Extend `corrections_test.py` with assertions that:

- After success, the complete unprefixed request and corrected command appear with `Save this correction for future suggestions? y/N`; nothing is written before an answer.
- `y` writes exactly the displayed JSON pair, reports success, and leaves an ordinary prompt.
- Enter, `n`, and Esc each discard the pair without creating the file.
- An unrelated printable key discards the pair and inserts that key into the empty prompt.
- A `y` queued while a `sleep`-based corrected command is still running does not save; a later deliberate `y` does.
- A nonzero command produces no save question.
- A long request and long corrected comment wrap without `…` truncation, so the entire pair can be reviewed.
- With `.local` obstructed by a regular file, `y` shows a short save error without repeating the values, and the next ordinary command still runs.
- Vi mode allows `y` to save and Esc to discard without breaking subsequent vi keys.
- When zsh-autosuggestions or zsh-syntax-highlighting is installed, a consent-and-save smoke test passes with plugins loaded both before and after meant.sh.

- [ ] **Step 2: Run consent tests and verify failure**

Run: `python3 tests/plugin/corrections_test.py`
Expected: FAIL because no save question appears.

- [ ] **Step 3: Implement the post-command save question**

At the next empty prompt, flush input queued before the question is visible. Add the `correction` state and show the exact request and command using visible control-character escaping and wrapping rather than `_meant_shorten()` truncation.

Bind `y` to a save function, Enter/`n`/Esc to discard, and let any other printable key discard and insert normally. On discard, clear both pending variables and restore the previous keymap. On save, send the request and command as two NUL-separated fields on stdin to `lib/corrections.pl --save`; zsh cannot store NUL inside either field, and neither value becomes an argument. Show `Correction saved` or `Correction not saved: reason`, clear the pair, and return to an ordinary prompt without accepting a line.

- [ ] **Step 4: Run consent and interaction regressions**

Run:

```bash
python3 tests/plugin/corrections_test.py
python3 tests/plugin/test.py
python3 tests/plugin/settings_test.py
```

Expected: every suite reports all passed.

- [ ] **Step 5: Commit the user-facing feature**

```bash
git add meant.plugin.zsh tests/plugin/corrections_test.py
git commit -m "Offer to save corrected commands"
```

### Task 5: Document and independently evaluate the feature

**Files:**
- Modify: `docs/PRD.md`
- Modify: `docs/TRD.md`
- Modify: `docs/CONFIGURATION.md`
- Modify: `tests/README.md`
- Create: `tests/corrections/compare.py`
- Create: `tests/corrections/blind.jsonl`

**Interfaces:**
- Consumes: all public behavior and test commands from Tasks 1 through 4.
- Produces: a reproducible built-in-only versus personal-example comparison that never executes suggested commands.

- [ ] **Step 1: Update product and user documentation**

In `docs/PRD.md`, add the correction and consent requirements and allow explicitly saved personal examples for local providers only. In `docs/TRD.md`, document the JSON Lines format, permissions, locking, combined ranking, eight-example limit, remote exclusion, and conditional stdin prompt path.

In `docs/CONFIGURATION.md`, add a section showing the save question, exact file path, plaintext warning, deletion instructions, successful-command requirement, and local/remote behavior. In `tests/README.md`, add the three automated test commands and the comparison command. Follow the existing documentation style and relative-link rules.

- [ ] **Step 2: Have an independent agent write blind cases**

Dispatch a fresh agent that has not seen the implementation, model instructions, cookbook, design document, or earlier test sets. Ask only for 24 macOS shell-command cases: eight exact repeats of a saved correction, eight rephrasings, and eight unrelated controls. Each JSON row must contain `saved_request`, `saved_command`, `request`, `expected`, and a short `note`; unrelated controls use empty saved fields. Include ordinary and potentially destructive requests, with safe invented names.

Do not show the agent this plan or the implementation. Read every case before using it. Do not execute its reference commands outside a reviewed throwaway directory.

- [ ] **Step 3: Implement the comparison runner**

For each case, invoke local `lib/suggest.pl` twice with `MEANT_CONTEXT=off`: once with an empty temporary `HOME`, and once after saving that row's nonempty pair through `corrections.pl --save`. Capture commands without running them. Print the request, expected command, baseline, personal result, and destructive-check level for both outputs. Count harmful mistakes separately from ordinary mismatches.

- [ ] **Step 4: Run and grade the blind comparison**

Run: `python3 tests/corrections/compare.py`

Grade semantic correctness against `expected`, not string equality. Record correct counts and harmful mistakes separately in the accuracy section of `docs/TRD.md`, with the date and the 24-case set size. A personal result that deletes files or throws away work when the baseline does not is a blocking regression. If harmful mistakes increase or unrelated controls get worse, stop and return to the design instead of claiming the feature is ready. Do not claim improved accuracy from unit tests or from this small set alone.

- [ ] **Step 5: Run the complete automated suite**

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

Expected: every command exits 0. Existing score-based suites may print their known non-fatal misses. Investigate every new test failure or harmful mistake before completion.

- [ ] **Step 6: Commit documentation and the blind evaluation assets**

```bash
git add docs/PRD.md docs/TRD.md docs/CONFIGURATION.md tests/README.md tests/corrections/compare.py tests/corrections/blind.jsonl
git commit -m "Document and evaluate personal cookbook examples"
```
