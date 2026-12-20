# Sensitive Correction Save Suppression Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Suppress the correction save question whenever the request or final command contains a credential or other value flagged by the existing masking detector.

**Architecture:** Extend the correction helper with a stdin-only sensitivity check that calls `mask()` on both fields. The zsh plugin offers the save question only for an exact `clear` result and silently clears pending state for sensitive input or any helper failure.

**Tech Stack:** macOS 27+, zsh, Perl core modules, Python standard-library tests, and tmux.

**Spec:** [Suppress sensitive correction saves](../specs/2026-12-20-sensitive-corrections-design.md)

## Global Constraints

- Check the complete unprefixed request and final corrected command after success and before the save question.
- Reuse `mask()` and its current rules. Do not add a second detector or change masking rules.
- Suppress the offer for recognized credentials, any placeholder-producing value, malformed input, or detector failure.
- Send both fields as two NUL-separated UTF-8 values on stdin. Never expose them in arguments, output, or errors.
- Skip the question quietly, clear both pending fields, and leave command execution and the next prompt unaffected.
- Existing saved examples remain untouched. Do not change retrieval or exact matching.
- Detection is best effort, not a guarantee of a secret-free file.
- Do not bump the version or release this change.

## Review Focus

- A recognized credential can occur in only one field; Task 1 tests request-only and command-only cases.
- Passwords and unusual values can produce placeholders without matching `@BLOCK`; Task 1 tests both detector outcomes.
- Missing word lists, malformed UTF-8, and helper failure must fail closed; Task 1 tests helper and real-zsh failure paths.
- Safe corrections must still work normally; Task 1 retains the existing save flow and tests the following command.
- Detector output must not leak values; Task 1 checks fixed stdout and stderr for sensitive fixtures.

## File Structure

- Modify `lib/corrections.pl`: load the existing detector and expose the sensitivity function and CLI mode.
- Modify `meant.plugin.zsh`: check pending fields before preparing or activating the consent question.
- Modify `tests/corrections/test.py`: direct detector interface and failure tests.
- Modify `tests/plugin/corrections_test.py`: real-zsh suppression and recovery tests.
- Modify `docs/PRD.md`, `docs/TRD.md`, and `docs/CONFIGURATION.md`: eligibility, fail-closed behavior, and best-effort limits.

---

### Task 1: Suppress sensitive correction save offers

**Files:**
- Modify: `lib/corrections.pl`
- Modify: `meant.plugin.zsh`
- Modify: `tests/corrections/test.py`
- Modify: `tests/plugin/corrections_test.py`
- Modify: `docs/PRD.md`
- Modify: `docs/TRD.md`
- Modify: `docs/CONFIGURATION.md`

**Interfaces:**
- Consumes: `mask(line string) -> (masked line or undef, values hashref)` from `lib/mask.pl`.
- Produces: `correction_is_sensitive(request string, command string) -> boolean`, true for either flagged field or any detection error.
- Produces CLI: `perl lib/corrections.pl --sensitive` reads the same two-field NUL-delimited input as `--save` and prints exactly `sensitive\n` or `clear\n`.
- Produces zsh: `_meant_correction_is_clear()` returns status 0 only when the helper prints exactly `clear`; all other outcomes return nonzero.
- Keeps: `--save`, storage, exact matching, and correction capture interfaces unchanged.

- [ ] **Step 1: Write failing helper sensitivity tests**

Extend `tests/corrections/test.py` with a helper that invokes `--sensitive` using bytes on stdin. Assert:

- `test_sensitive_safe_pair_is_clear`: an ordinary request and command print exactly `clear\n`.
- `test_sensitive_recognized_credential_in_each_field`: a fake recognized API key in the request with a safe command, then in the command with a safe request, prints `sensitive\n`.
- `test_sensitive_placeholder_value_in_each_field`: a password or unusual value handled by masking rather than `@BLOCK` in either field prints `sensitive\n`.
- `test_sensitive_invalid_input_fails_closed`: missing fields, extra fields, empty fields, and malformed UTF-8 print `sensitive\n`.
- `test_sensitive_missing_word_list_fails_closed`: run a controlled copy of the helper and `mask.pl` without `vocab.txt`; the result is `sensitive\n` and no original value is printed.
- `test_sensitive_check_does_not_touch_storage`: an existing personal file remains byte-for-byte unchanged after a sensitivity check.
- `test_sensitive_output_does_not_echo_values`: stdout and stderr contain neither sensitive fixture value.
- `test_save_interface_is_unchanged`: existing save round trips and errors retain their current behavior.

- [ ] **Step 2: Run helper tests and verify RED**

Run: `python3 tests/corrections/test.py`
Expected: new sensitivity tests FAIL because `--sensitive` is not supported; existing storage tests remain passing.

- [ ] **Step 3: Implement the shared detector interface**

Load `lib/mask.pl` from `lib/corrections.pl`. Implement `correction_is_sensitive()` with `eval` around both `mask()` calls. Return true if a masked line is undefined, its values hash is nonempty, decoding fails, or detection dies. Return false only when both fields are unmodified and have no placeholder values.

Extend `run_corrections()` to accept both `--save` and `--sensitive`. Reuse the two-field stdin decoding path. For sensitivity mode, print only the fixed conservative result. Invalid sensitivity input prints `sensitive\n`; keep existing `--save` error forms unchanged. Do not print masked text, placeholders, original values, or `$@`.

- [ ] **Step 4: Run helper and masking tests**

Run:

```bash
python3 tests/corrections/test.py
python3 tests/masking/score.py
```

Expected: all storage and sensitivity unit tests PASS; masking exits 0 with its established score report and no new misses.

- [ ] **Step 5: Write failing real-zsh suppression tests**

Extend `tests/plugin/corrections_test.py` with fake sensitive values and throwaway homes:

- A successful correction with a recognized credential in the request runs but shows no save question and creates no personal file.
- A successful correction with a recognized credential only in the final command does the same.
- A placeholder-producing password in either field suppresses the offer.
- After suppression, pending observer values are empty and the next ordinary command runs.
- A simulated `_meant_correction_is_clear()` failure suppresses the offer and creates no file.
- Existing safe corrections still display the question and save after deliberate `y`.
- No suppression path reruns the corrected command or changes existing destructive/typeahead/vi/plugin behavior.

- [ ] **Step 6: Run real-zsh tests and verify RED**

Run: `python3 tests/plugin/corrections_test.py`
Expected: new sensitive cases FAIL because the save question is currently offered.

- [ ] **Step 7: Gate the question and update documentation**

Implement `_meant_correction_is_clear()` using the pending fields as two NUL-separated values on stdin. Return success only for exact `clear` output. At the start of the pending-correction branch in `_meant_line_init()`, clear both pending variables and return to an ordinary prompt unless this function succeeds. Do this before `_meant_show_note()` and before consent keymap activation.

Document that both fields are checked, detected sensitive-looking corrections are skipped quietly, failures are conservative, existing saved examples are unaffected, and detection remains best effort.

- [ ] **Step 8: Run complete verification**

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

Expected: every command exits 0. Existing score suites retain known non-fatal misses. No model-written command is executed outside a reviewed throwaway directory.

- [ ] **Step 9: Commit the behavior and documentation**

```bash
git add lib/corrections.pl meant.plugin.zsh tests/corrections/test.py tests/plugin/corrections_test.py docs/PRD.md docs/TRD.md docs/CONFIGURATION.md
git commit -m "Skip saving corrections with sensitive-looking values"
```
