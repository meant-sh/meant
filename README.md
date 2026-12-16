# meant: product requirements

Dec 15, 2026 · @Derek

## Summary

meant is a zsh plugin that turns a typo or a plain-English request into the command you meant when you press Enter, in any terminal app.

Warp offers this behavior, but only inside its own terminal. Existing shell plugins need a hotkey or a prefix, and they miss most ambiguous input. meant works at the shell layer, so it behaves the same in Ghostty, iTerm2, Terminal.app, or over SSH.

The default model is Apple's on-device foundation model, reached through the `fm` command that ships with macOS 27. That means no API key, no network call, and shell history that stays on the machine. A hosted model is an opt-in second backend.

The target user is a developer on macOS who uses zsh and picked their terminal on purpose.

## Goals and non-goals

v1 succeeds if one prompt line accepts valid shell, a typo, or plain English with no mode switch, and valid commands feel exactly as fast as before.

**Goals**

- Work in any terminal emulator by living entirely in zsh.
- Accept valid shell, typos, and plain English on the same line, with no prefix or hotkey required.
- Never run a command the user has not seen.
- Add no perceptible delay to commands that are already valid.
- Work offline, with no account and no API key, by default.

**Non-goals for v1**

- A terminal emulator, or any feature that depends on one.
- An agent: no multi-step tasks, no file edits, no reading command output.
- A chat interface or command explanations.
- bash and fish support.
- Linux and Windows support. The on-device backend is macOS only.

## User experience

Every flow ends the same way: the corrected command sits in the prompt, and a second Enter runs it.

| Flow | You type | What happens on Enter |
| --- | --- | --- |
| Valid command | `git status` | Runs immediately. No visible difference from stock zsh. |
| Typo | `gti status` | The line becomes `git status`, cursor at the end. Fixed locally, no model call. |
| Plain English | `show the 10 largest files here` | A short "thinking" hint, then the line becomes the generated command. |
| Prose that starts with a real command | `find all files over 1GB` | Runs as typed and fails. The next prompt offers a one-key fix. |
| Forced translation | Anything, then the force key | Skips classification and sends the line to the model. |
| Bypass | A line starting with `\` | Runs as typed, always. |

Three behaviors hold across all flows:

- **Undo restores your text.** The standard zsh undo key brings back the original line after any replacement.
- **Replacements are visible.** A dim one-line note under the prompt shows what the line was before.
- **Failure is quiet.** If the model times out or returns nothing usable, the line runs as typed and zsh reports the error it always would have.

## Functional requirements

P0 items are the v1 release bar. P1 items ship in v1 if the milestone order holds. P2 items are deferred.

**P0**

1. Wrap the `accept-line` widget and classify the line before it runs.
2. Pass valid commands through using zsh built-ins only, with no process spawn.
3. Fix command-name typos locally by edit distance against known commands, aliases, and functions.
4. Send anything else to the model and replace the line with exactly one command.
5. Require a second Enter for every replaced line. No setting disables this.
6. Support the `fm` on-device backend with no configuration.
7. Validate model output before showing it: one line, parses under `zsh -n`, no control characters.
8. Time out after 3 seconds and fall back to running the line as typed.

**P1**

1. After a failed command, offer a one-key fix on the next prompt through a `precmd` hook.
2. A force key that sends the current line to the model regardless of classification.
3. A visible warning on destructive commands such as `rm -rf`, `dd`, `mkfs`, and `git push --force`.
4. An OpenAI-compatible hosted backend, off by default, configured in one file.
5. Secret redaction before any request leaves the machine.

**P2**

1. Detect prose that begins with a real command before it runs, without the fail-then-fix round trip.
2. bash and fish ports.
3. A long-lived helper process, if per-call startup proves too slow.
4. Explain mode: turn the command on the line into a sentence.
