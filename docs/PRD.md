# meant.sh: product requirements

Dec 15, 2026, updated Dec 16, 2026 · @Derek

This document says what meant.sh must do and for whom. See the [README](../README.md) for how to use it, [Configuration](CONFIGURATION.md) for its settings, and the [technical requirements](TRD.md) for how it works inside.

## Summary

meant.sh is a zsh plugin that turns a typo or a plain-English request into the command you meant when you press Enter, in any terminal app.

Warp offers this behavior, but only inside its own terminal. Existing shell plugins need a hotkey or a prefix, and they miss most ambiguous input. meant.sh works at the shell layer, so it behaves the same in Ghostty, iTerm2, Terminal.app, or over SSH.

The first release is for macOS and uses Apple's on-device model, `fm`. It needs no account and no API key, and nothing the user types leaves their Mac. Other providers and Linux come later. See the [roadmap](ROADMAP.md).

The target user is a developer on macOS who uses zsh and picked their terminal on purpose.

## Goals and non-goals

v1 succeeds if one prompt line accepts valid shell, a typo, or plain English with no mode switch, and valid commands feel exactly as fast as before.

**Goals**

- Work in any terminal emulator by living entirely in zsh.
- Work right after installing, with no account, API key or config file.
- Keep everything the user types on their Mac.
- Accept valid shell, typos, and plain English on the same line, with no prefix or hotkey required by default.
- Never run a command the user has not seen.
- Add no perceptible delay to commands that are already valid.
- Detect destructive commands where possible, and make them obvious before they run.
- Be a serious tool that is also pleasant to use. See [Look and feel](#look-and-feel).
- Work offline.

**Non-goals for v1**

- A terminal emulator, or any feature that depends on one.
- An agent: no multi-step tasks, no file edits, no reading command output.
- A chat interface or command explanations.
- bash and fish support.
- Linux and Windows.
- Hosted models, such as Claude or models on Together AI.
- A guarantee that every suggestion is right. See [how accurate `fm` is](TRD.md#how-accurate-it-is).
- A guarantee that every secret is caught. See [Privacy](../README.md#privacy).
- A guarantee that every destructive command is detected. See [Destructive commands](CONFIGURATION.md#changing-what-happens-to-destructive-commands).

## Installing

Support these ways to install. Show Homebrew first in the [README](../README.md#install) and on the website.

1. A Homebrew tap used only for this project. Its repo is `meant-sh/homebrew-tap`, because Homebrew needs the `homebrew-` prefix.
2. Oh My Zsh, as a custom plugin.
3. Other zsh plugin managers.
4. `git clone` and one `source` line.

Never require Oh My Zsh or any other plugin manager. It would shut out people who don't use one, and meant.sh has no need for it.

Don't offer an install command that downloads a script and runs it, such as `curl https://meant.sh | zsh`. It asks people to run code they haven't seen, which is what meant.sh promises not to do. The website should show the steps above instead.

### First use

There is no separate setup step. Never print anything when the shell starts, because some prompt themes show a warning when a plugin does.

Don't ask before using `fm`. It runs on the user's own computer, and every suggestion from it is marked as experimental.

If the user has not accepted Apple's terms for `fm`, leave the line in the prompt and tell them to run `sudo fm license`. Never do it for them.

If something meant.sh needs is missing, such as Perl or the word list, say so when a line needs it.

## What it runs on

Support macOS 27 and later on Macs where `fm` works. Users must not have to install anything besides meant.sh.

Keep the design open to other providers and platforms, but don't build for them yet.

## User experience

Whenever meant.sh changes a line, the new command waits in the prompt until the user confirms it. See [Use](../README.md#use) for the keys. If the user edits a suggestion, check it for destructive commands again before it runs.

| Flow | You type | What happens on Enter |
| --- | --- | --- |
| Valid command | `git status` | Runs immediately. No visible difference from stock zsh. |
| Typo | `gti status` | The line becomes `git status`, cursor at the end. Fixed locally, no model call. |
| Plain English | `show the 10 largest files here` | A spinner shows next to the line, then the line becomes the generated command. See [While waiting for an answer](#while-waiting-for-an-answer). |
| Contains a recognized credential | `list stripe customers with sk_live_...` | The model is not asked. The line stays in the prompt with a note saying why. |
| Contains a sensitive-looking value | `extract payroll.zip, the password is Winter2026!` | The model sees `VALUE_1`, and the real value is put back afterward. A note says how many values were hidden. |
| `fm` fails or times out | `show the 10 largest files here` | Nothing runs. The line stays in the prompt with a note saying why. Pressing Enter again runs it as typed. |
| Result detected as destructive | `delete all node_modules folders here` | The command is blocked, and the line stays with a note saying why. The `destructive` setting can change this. |
| Plain English that starts with a real command | `make a folder called x` | Treated as plain English, not run as `make`. See [how it is recognized](TRD.md#recognizing-plain-english-that-starts-with-a-command). |
| Asked for by name | `meant show me the last 5 commits` | The rest of the line goes to the model, even if it looks like a real command. `/meant` works too. Blocking and masking still apply. |
| Automatic help turned off | `show me the last 5 commits` | Runs as typed. With `automatic = off`, meant.sh only acts on lines that start with `meant`. |
| Bypass | A line starting with `\` | Runs as typed, always. |

These behaviors hold whenever meant.sh handles a line:

- **Ctrl-C keeps your line.** Pressing it while meant.sh is waiting for an answer stops the request and brings the prompt back with the text still there. Pressing it again clears the line, as in normal zsh.
- **Undo restores your text.** The standard zsh undo key also brings back the original line after any replacement.
- **Replacements are visible.** A dim one-line note under the prompt shows the keys and what the line was before.
- **Failure never runs anything by surprise.** If the model does not return a usable command, the line stays in the prompt with a short note that offers to run it as typed. Pressing Enter again accepts the offer. Editing the line cancels it, and the new line is handled from the start. A line blocked for containing a credential also stays in the prompt, but without the offer.

## Look and feel

meant.sh is a serious tool that people trust with their shell. It should also be pleasant to use. Use color, emoji and animation where they make something easier to read or understand, and leave them out where they only decorate.

Good uses:

- Color that separates the note from the command, and makes a destructive warning stand out from an ordinary note.
- One emoji or symbol that helps the reader spot the kind of note at a glance, such as 🛑 for a destructive command.
- A small spinner while waiting for an answer, so it's clear that meant.sh is still working.

For example:

```text
$ git reset --hard HEAD~3
  🛑 Detected as destructive: throws away changes. Type y to run, Esc to cancel
```

Follow these limits:

- Never rely on color or emoji alone. The words must carry the full meaning, for people who can't see the color and for terminals that can't show it.
- Use colors from the user's terminal theme, so notes are readable on light and dark backgrounds.
- Turn color off when the `NO_COLOR` variable is set.
- Never let an animation delay anything. Stop it as soon as the answer arrives or the user presses a key.
- Show nothing extra for a valid command. It must look the same as it does in zsh without meant.sh.
- Never suggest that detection is perfect. Say "detected as destructive", not "destructive commands are blocked". Never call a command "safe".
- Keep the wording plain and calm. Don't joke in warnings or errors.

### While waiting for an answer

People will see this many times a day, so it has to make sense at a glance. Show a small spinner and the model's name right after the user's text, where they are already looking. Don't add a line below the prompt, because the screen would jump each time.

Add detail only when it helps:

| When | What to show after the user's text |
| --- | --- |
| Right away | `⠹ fm` |
| After about 3 seconds | `⠹ fm 3s · Ctrl-C to stop` |
| The answer arrives | Nothing. The command replaces the line. |

- Give the spinner one accent color and dim everything else.
- Use spinner characters that are all the same width, so the text next to them doesn't move.
- Don't use emoji here, or changing messages such as "Thinking...". They get tiring when seen often.
- If the spinner can't be animated, show `… fm` instead.

## Functional requirements

P0 items are the v1 release bar. P1 items ship in v1 if they are ready. P2 items are deferred.

**P0**

1. Wrap the `accept-line` widget and classify the line before it runs.
2. Pass valid commands through using zsh built-ins only, with no process spawn. Recognize plain English that starts with a real command, such as `make a folder called x`, under the same limit.
3. Fix command-name typos locally by edit distance against known commands, aliases, and functions.
4. Ask `fm` about anything else and replace the line with exactly one command. See [Supporting fm](TRD.md#supporting-fm).
5. Work with no config file. See [All settings and their defaults](CONFIGURATION.md#all-settings-and-their-defaults).
6. Never give the model a line that contains a credential in a recognized format. Leave it in the prompt and say why.
7. Replace other sensitive-looking values with placeholders before asking the model, and put the real values back afterward. This covers quoted text, random-looking strings, unusual words, and anything that follows a label such as "password".
8. Restore hidden values so that they can never run as code or change what the command does. Reject a reply that puts a placeholder anywhere unsafe. See [Restoring hidden values](TRD.md#restoring-hidden-values).
9. Apply the same blocking and masking to everything the model sees, not only the line itself.
10. Sort every command meant.sh suggests into read-only, destructive, or not sure, after values are restored. Handle the ones detected as destructive as the `destructive` setting says, which by default blocks a command from `fm`, and asks for `y` for a fixed typo. Also require `y` when the request asks for something to be deleted but the command is "not sure", and warn when a destructive command may not be what the user asked for. See [Destructive commands](CONFIGURATION.md#changing-what-happens-to-destructive-commands).
11. Require a second Enter for every replaced line. No setting disables this. A command detected as destructive needs `y` instead by default. Esc cancels and restores the original text. Esc has this meaning only while a command is waiting, and arrow keys, Option shortcuts, and vi mode keep working.
12. Validate model output before showing it: one line, parses under `zsh -n`, no control characters.
13. Check the long options in a generated command against the tool's manual before showing it. Correct a misspelled one, such as `--maxcount`. If an option does not exist, ask the model once more and say why. If it is still wrong, show the command with a warning.
14. When a suggestion fails after the user runs it, offer to try another command. Enter asks the model again, with the command that failed and its exit status. Typing anything else skips it. Don't offer this when the user stopped the command, or when a tool such as `grep` only found nothing.
15. Wait 10 seconds for `fm` by default. While waiting, show the spinner described in [While waiting for an answer](#while-waiting-for-an-answer). Ctrl-C cancels the request and leaves the line in the prompt unchanged. If `fm` does not return a usable command, leave the line in the prompt, say why, and run it as typed only if the user presses Enter again without changing it.
16. Act on any line that starts with `meant` or `/meant`. With `automatic = off`, act on nothing else, including typos.

**P1**

1. After a command the user typed fails, offer a one-key fix on the next prompt.
2. Warn when a command changes files but the request only asked to see something.

**P2**

1. bash and fish ports.
2. A long-lived helper process, if per-call startup proves too slow.
3. Explain mode: turn the command on the line into a sentence.

## What the model sees

Give the model only the line, after blocking and masking, and the fixed instructions and cookbook examples that meant.sh adds. When asking again, also give it the command that was wrong, and its exit status or the option that does not exist.

Never give it anything else, even though it runs on the user's Mac. That includes the current folder, file names, shell history, environment variables, command output and error messages. The cost is that some requests get a more general command.

Read the config file only from `~/.config/meant/config.ini`, never from the current folder. Otherwise a downloaded project could change how meant.sh behaves.

Never add a setting that turns off credential blocking, masking, or the second Enter.
