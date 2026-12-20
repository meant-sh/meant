# Suppress sensitive correction saves

Date: 2026-12-20
Status: Approved design amendment

## Intent

Do not offer to save a correction when the original request or final corrected command contains a credential or another value detected as sensitive by the existing masking code. This reduces the chance of adding secrets to the plaintext personal cookbook.

This amends the [personal corrections design](2026-12-20-save-corrections-design.md) and its [exact-match amendment](2026-12-20-exact-match-personal-examples-design.md).

## Approved behavior

After a corrected command succeeds and before the save question appears, inspect both fields that would be saved:

- The unprefixed original request.
- The complete final command.

Reuse `mask()` from `lib/mask.pl`. A field is sensitive when `mask()` returns an undefined masked line for a recognized credential or returns any placeholder values.

If either field is sensitive, clear the pending correction and show an ordinary prompt. Do not show the save question and do not write the personal file. The corrected command has already run and remains unaffected.

Skip the question quietly. Do not repeat either value in a warning or error.

If detection fails, including a missing word list or malformed input, treat the correction as sensitive. Fail closed without showing the question.

Detection remains best effort. False positives can suppress valid corrections, and missed secrets can still be saved. Do not claim that this guarantees a secret-free personal file.

## Goals and boundaries

Goals:

- Apply the same credential and sensitive-value rules used for remote providers.
- Check both saved fields before displaying consent.
- Keep values on stdin and out of process arguments.
- Preserve command execution, existing safety checks, and ordinary corrections.
- Make detection errors suppress saving.

Non-goals:

- Creating a second set of detection rules.
- Checking only recognized API-key formats.
- Redacting a correction and offering the redacted pair.
- Removing or filtering examples already saved in the personal file.
- Changing exact-match retrieval or remote-provider behavior.

## Approaches considered

### Reuse the complete existing detector

Check both fields with `mask()`, including recognized credentials and placeholder-producing values. This is the approved approach. It avoids duplicate rules and covers the user's full request.

### Check recognized API keys only

This produces fewer false positives but misses passwords and other sensitive-looking values. It does not meet the request.

### Build a separate correction detector

This allows correction-specific rules but duplicates security logic and lets the two paths drift apart. It is rejected for v1.

## Implementation boundary

Give the correction helper a sensitivity-check interface that accepts the request and command as two NUL-separated fields on stdin. It returns a fixed result such as `sensitive` or `clear`, without returning masked text or original values. Any error produces the conservative `sensitive` result.

Call this interface from the zsh plugin only when a successful correction is otherwise eligible for the save question. Clear both pending fields for a sensitive result. Do not add a model call or a save question.

Do not change `lib/mask.pl` detection rules, storage format, exact matching, or existing examples.

## Tests

Add coverage proving:

- A recognized API key in the request suppresses the question and file.
- A recognized API key in the corrected command suppresses the question and file.
- A password or unusual value that produces a placeholder in either field suppresses the question.
- Sensitivity in one field does not require sensitivity in the other.
- A safe correction still receives the question and can be saved.
- Detection failure fails closed.
- Neither field appears in detector process arguments, output, or errors.
- The corrected command still runs and the next ordinary prompt works.
- Existing capture, consent, storage, masking, retrieval, and interaction suites remain passing.

## Leave to the builder

The builder can place the sensitivity interface in `lib/corrections.pl` or another focused helper that loads `lib/mask.pl`. The builder can choose its fixed output tokens and zsh function names, provided both values use stdin and every failure is conservative.

Update the configuration guide to explain that detected sensitive-looking corrections do not produce a save offer and that detection is best effort. Releasing remains a separate owner-approved step.
