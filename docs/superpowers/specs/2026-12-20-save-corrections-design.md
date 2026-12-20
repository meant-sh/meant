# Save corrected commands as personal cookbook examples

Date: 2026-12-20
Status: Design for review

## Intent

Let people teach meant.sh from the changes they make to a model suggestion before running it. With their consent, save the original request and corrected command on their Mac. Use that pair as another cookbook example when a local model answers future requests.

This is prompt retrieval, not model training. Saved examples do not change `fm` or any other model.

## Decisions from the discussion

The owner made these decisions:

- In v1, only editing or replacing a suggestion before it runs counts as a correction.
- Store corrections locally in plaintext.
- Rank personal and built-in examples together. Do not reserve prompt slots for personal examples.

The following details are proposals from the design discussion. They still need approval with this document:

- Cover model suggestions only, not local typo fixes.
- Ask after a corrected command finishes with exit status 0.
- Save only the request and corrected command.
- Leave example management to a documented file in v1.
- Never give personal examples to a remote provider in v1.

## Goals and boundaries

Goals:

- Require explicit consent for each saved correction.
- Show the request and corrected command before saving them.
- Preserve the existing confirmation and destructive-command checks.
- Keep corrections available across terminals and upgrades.
- Let users inspect and delete their personal examples without special tools.
- Keep a storage failure from changing whether or how a command runs.
- Keep personal examples out of requests to remote providers.

Non-goals for v1:

- Capturing typo fixes, canceled edits, post-run replacements, or retries after failure.
- Saving a command that was not run or that returned a nonzero exit status.
- Adding a corrections manager to `meant settings`.
- Encrypting, syncing, uploading, or sharing corrections.
- Masking values in saved examples.
- Adding an always-save setting.
- Changing the built-in cookbook after installation.

Anti-goals:

- Collecting corrections silently.
- Treating consent to save one pair as consent to save future pairs.
- Sending personal examples to a remote provider.
- Bypassing the existing second Enter or destructive-command confirmation.
- Losing existing corrections when two shells save at the same time.
- Claiming that exit status 0 proves a command fulfilled the request.

## Capture a correction

The capture logic belongs in [meant.plugin.zsh](../../../meant.plugin.zsh), around the existing `suggested` state and `_meant_precmd` hook.

A correction is eligible only when all of these are true:

1. The original source is `fm`, not `typo`.
2. The user changes the displayed suggestion or replaces it entirely.
3. The final command differs from the displayed suggestion.
4. The final command runs under the existing safety checks.
5. The command returns exit status 0.

Compare the final command with the original displayed suggestion, not with an edited version that was offered again. This matters when editing adds history expansion or produces a destructive command that needs another confirmation.

Preserve the original request and displayed suggestion separately from `_meant_suggestion`. The current code can overwrite `_meant_suggestion` when it offers an edited command again.

Strip `meant`, `/meant`, or the user's own prefix from the saved request. Save the plain-English request that the model was asked to answer.

Do not save the rejected suggestion, command output, exit status, current directory, project facts, environment variables, or shell history.

If an edit turns the line into another request instead of a command that runs, do not capture it. If the user edits a suggestion and then restores its original text, do not capture it.

## Ask for consent after success

Wait until `_meant_precmd` receives exit status 0 for the corrected command. At the next empty prompt, show both complete fields and ask:

```text
Save this correction for future suggestions? y/N
  show recent commits in my work repo
  → git -C ~/work log --oneline -5
```

Wrap long fields instead of truncating them. Render control characters visibly. The user must be able to review everything that will be saved.

The keys work as follows:

- `y` saves the pair, dismisses the question, and reports whether saving worked.
- Enter, `n`, or Esc discards the pending pair and dismisses the question.
- Any other printable key discards the pending pair, dismisses the question, and inserts that key normally.

Discard keys queued before the question appears. An early `y` typed while the command was running must not count as consent. Do not discard keys after the question is visible.

The save question takes precedence over the existing retry question, but a successful corrected command should not produce a retry question anyway. Dismissing the save question must leave an ordinary prompt. Saving never runs the command again.

If saving fails, show a short error without repeating the values. The command has already run and must not be affected.

## Store the examples

Store personal examples at:

```text
~/.local/share/meant/corrections.jsonl
```

Use JSON Lines because requests and commands can contain tabs, quotes, backslashes, and Unicode. Each line contains one object:

```json
{"request":"show recent commits in my work repo","command":"git -C ~/work log --oneline -5"}
```

The values remain plaintext. JSON escaping only preserves the file format.

A small Perl helper should own reading and writing. Perl core modules are already available to [lib/suggest.pl](../../../lib/suggest.pl). Pass values to the helper on standard input, never in command-line arguments.

Storage rules:

- Create the `meant` directory with mode 0700 and the file with mode 0600.
- Apply those permissions when saving to an existing personal file.
- Refuse symbolic links and non-regular files for the personal file.
- Use a lock so concurrent shells cannot lose or interleave entries.
- Write a temporary file in the same directory and rename it over the original. A failed write leaves the previous file intact.
- Preserve valid existing entries and append the new pair.
- Store an identical request-and-command pair only once. Keep a different correction for the same request as a separate entry.
- Do not silently prune old entries.

Deleting the file removes all personal examples from future prompts. Saving a later correction recreates it. Users can edit the JSON Lines file directly in v1.

An unreadable or malformed personal file must not stop built-in suggestions. Ignore malformed rows when reading. Show a short note that personal examples are unavailable, without printing their contents. Fail a new save rather than overwriting a malformed file.

## Rank all examples together

Extend `examples()` in [lib/suggest.pl](../../../lib/suggest.pl) to load built-in and personal entries into one pool before calculating keyword counts and scores.

Keep the current retrieval behavior:

- Search with the request and the existing local project search terms.
- Use the same keyword weighting and unrelated-word penalty.
- Return eight examples in total.
- Keep the existing ordering and tie-breaking behavior.
- Format each selected example as `request -> command` in the model input.

Do not boost personal entries or reserve slots for them. A personal example appears only when its score earns one of the eight places.

Run the existing option, name, syntax, and destructive-command checks on every resulting suggestion. A command that came from a personal example receives no special trust.

## Keep personal values out of process arguments

The current `fm` integration passes cookbook examples and project context through the `-i` argument. Command arguments can appear in `ps`, so personal examples must not use that path.

When no personal example is selected, keep the current prompt structure unchanged.

When at least one personal example is selected:

- Put all eight selected examples, project context, and the request on standard input.
- Use clear labels to separate the examples, project context, and actual request.
- Keep only fixed, nonsensitive instructions in `-i`. Fixed text can explain the input labels.
- Include any retry command and problem description on standard input as well.
- Keep personal values out of process arguments, including storage-helper and model arguments.

This keeps built-in-only behavior stable and gives the model one consistent example format whenever personal examples participate. The independent accuracy tests must cover this prompt structure.

## Keep personal examples local

`fm` is currently local, so it can receive personal examples. The remote-provider path must not read the personal file at all. It continues to use only the built-in cookbook.

This changes the privacy boundary in the [product requirements](../../PRD.md). Update that document to permit explicitly saved personal examples for local providers while keeping them out of remote providers. The [technical requirements](../../TRD.md) should describe the storage and retrieval rules.

The [configuration guide](../../CONFIGURATION.md) should explain:

- Which edits can produce a save question.
- That only successful corrected commands produce the question.
- What the file contains and where it lives.
- That values are plaintext and can include secrets or private names.
- How to inspect or delete the file.
- That local models can receive the examples and remote providers cannot.

Do not add telemetry, synchronization, or a remote-sharing setting.

## Handle failures without changing commands

A save happens only after the corrected command has finished. A missing directory, permission problem, lock failure, malformed file, or full disk can therefore produce an error note, but cannot block or rerun that command.

If personal examples cannot be loaded, continue with the built-in cookbook. A personal-file problem must not turn a working request into a model failure.

Do not include personal values in error messages or process arguments.

## Test the behavior and the privacy boundary

Add automated coverage for:

- A one-character edit and a full replacement.
- An edit that is offered again after history expansion or a destructive-command check.
- Unedited suggestions, typo fixes, cancellations, failed commands, and retries producing no save question.
- Only `y` saving, with Enter, `n`, Esc, and unrelated typing discarding the pair.
- Queued typeahead not granting consent.
- Prefix removal and exact request-and-command storage.
- Quotes, tabs, backslashes, Unicode, and control-character display.
- Directory and file permissions, symbolic-link refusal, malformed input, and write failures.
- Concurrent saves preserving both entries.
- Duplicate pairs and different commands for the same request.
- Combined ranking, the eight-example limit, and no reserved personal slots.
- Local providers receiving a highly ranked personal example.
- Selected personal examples causing all examples, project context, retries, and the request to use standard input.
- Personal values never appearing in model or storage-helper process arguments.
- The existing prompt structure remaining unchanged when no personal example is selected.
- Remote providers neither reading nor sending personal examples.
- Personal-file read failures falling back to built-in examples.
- Normal prompt behavior after either answer to the save question.

Follow the testing rule in [AGENTS.md](../../../AGENTS.md): have a separate agent write new behavioral cases without seeing the implementation, prompt, or earlier test sets. Compare built-in-only and combined retrieval on those cases. Count harmful command mistakes separately from ordinary mistakes. Do not use capture or storage unit tests as evidence that suggestion accuracy improved.

## Leave these choices to the builder

The builder can choose function names and whether the storage helper is standalone or loaded by [lib/suggest.pl](../../../lib/suggest.pl). The builder can also choose the lock and temporary-file implementation, provided it uses available Perl core modules and meets the rules above.

The builder can adapt the note layout to terminal width, provided both fields remain fully reviewable and the consent keys behave as specified.

Implementation should update the [test guide](../../../tests/README.md) with the new test commands. Releasing a version remains a separate step that needs the owner's approval.
