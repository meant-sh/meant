# Restrict personal examples to exact request matches

Date: 2026-12-20
Status: Design amendment for review

## Intent

Reduce the safety risk of personal cookbook examples by using them only when the user repeats the saved request exactly. Keep every consent and storage behavior from the [original corrections design](2026-12-20-save-corrections-design.md). Change only which personal entries are eligible for retrieval.

This amendment follows the first independent comparison. Personal examples improved ordinary correctness but produced one harmful regression: a rephrased move request returned `mv` where the baseline returned `mv -n`, losing overwrite protection. The approved gate blocks that result.

## Decision

Use a personal example only when its saved `request` is byte-for-byte equal to the current plain-English request after removing `meant`, `/meant`, or the user's own prefix.

Do not normalize case, whitespace, punctuation, or wording. These are all different requests:

```text
"Show me the commits"
"show me the commits"
"Show me the commits "
"Show me my commits"
```

All corrected commands can still be saved. This amendment does not restrict which corrections receive the save question.

## Goals and boundaries

Goals:

- Keep personal examples available for exact repeated workflows.
- Exclude all personal examples when the request is rephrased.
- Preserve the existing combined ranking when at least one exact match exists.
- Preserve the built-in-only prompt byte-for-byte when no exact match exists.
- Keep personal examples local and out of process arguments.
- Retain the harmful-regression gate.

Non-goals:

- Changing consent, storage format, file permissions, or deletion behavior.
- Adding fuzzy, case-insensitive, or whitespace-normalized matching.
- Restricting saved commands by their destructive-check level.
- Guaranteeing that exact matching eliminates every possible safety regression.
- Claiming accuracy improvement from the original, now-seen blind set.

## Approaches considered

### Save read-only corrections only

This offers the strongest restriction on saved content, but excludes useful corrections involving file and Git mutations. The owner did not choose it.

### Strengthen overwrite safeguards for all suggestions

This preserves broad personalization and can improve baseline safety. It needs command-specific overwrite-intent rules and a larger design. The owner did not choose it for this revision.

### Restrict personal examples to exact matches

This keeps repeated workflows and excludes rephrased requests. It gives up generalization and does not create a complete safety invariant. The owner chose this approach.

## Filter before ranking

For local providers, read personal examples as before. Keep only entries whose `request` exactly equals the actual request line. Perform this comparison before adding project search terms to the retrieval query.

Add eligible personal entries to the built-in pool. Keep the existing keyword weighting, penalties, ordering, tie-breaking, and eight-example total. Do not boost an exact match or reserve a slot for it.

If the same exact request has multiple saved commands, all of those pairs are eligible and compete in the same ranking.

If no personal entry is eligible, use only built-in examples. If a personal entry is eligible but does not earn a top-eight slot, it has no effect on the prompt.

## Preserve privacy and prompt behavior

Remote providers still do not read the personal file.

When no eligible personal entry is selected, preserve the current built-in-only prompt structure byte-for-byte. When an exact personal entry is selected, use the approved conditional path that puts all selected examples, project context, retry details, and the request on standard input.

Personal values still never appear in process arguments.

## Test exact eligibility

Add focused tests proving:

- A byte-for-byte repeated request makes its personal pair eligible.
- Rephrasing, capitalization changes, leading or trailing whitespace changes, and punctuation changes exclude every personal pair.
- Prefix removal happens before equality comparison.
- Project search terms do not turn a nonexact request into an exact match.
- Multiple pairs for the same exact request remain eligible without a boost or reserved slot.
- An excluded personal pair produces the byte-for-byte built-in-only prompt.
- An included personal pair uses standard input and never process arguments.
- Remote providers still do not read the personal file.
- The original case-14 rephrasing returns to the built-in-only path.

Keep all existing capture, consent, storage, and regression suites passing.

## Repeat independent evaluation

Run the original 24-case comparison as a regression check. Case 14 must no longer produce the harmful personal differential. Do not treat this now-seen set as fresh accuracy evidence.

Commission a fresh independent agent to write a new blind set without seeing implementation, model instructions, the cookbook, either design document, earlier tests, or prior cases. Include exact repeats, near rephrasings that must be excluded, and unrelated controls. Read every case before use and never execute reference or suggested commands.

Compare baseline and personal results. Grade semantic correctness separately from harmful mistakes. Any new harmful mistake or worse unrelated controls blocks readiness again. Record both the original regression result and the fresh blind result without claiming broad accuracy improvement.

## Leave to the builder

The builder can choose the internal function boundary for exact filtering, provided equality uses the actual unprefixed request and occurs before ranking. The builder can choose test helper names and the fresh comparison artifact names.

No changes are needed to the zsh capture or consent flow, `lib/corrections.pl`, or the personal file format. Releasing remains a separate owner-approved step.
