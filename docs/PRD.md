# meant.sh: product requirements

Dec 15, 2026, updated Dec 16, 2026 · @Derek

This document says what meant.sh must do and for whom. See the [README](../README.md) for how to use it, [Configuration](CONFIGURATION.md) for its settings, and the [technical requirements](TRD.md) for how it works inside.

## Summary

meant.sh is a zsh plugin that turns a typo or a plain-English request into the command you meant when you press Enter, in any terminal app.

Warp offers this behavior, but only inside its own terminal. Existing shell plugins need a hotkey or a prefix, and they miss most ambiguous input. meant.sh works at the shell layer, so it behaves the same in Ghostty, iTerm2, Terminal.app, or over SSH.

The target user is a developer on macOS or Linux who uses zsh and picked their terminal on purpose.

## Goals and non-goals

v1 succeeds if one prompt line accepts valid shell, a typo, or plain English with no mode switch, and valid commands feel exactly as fast as before.

**Goals**

- Work in any terminal emulator by living entirely in zsh.
- Work the same on macOS and Linux. Windows users can run it inside WSL. See [Platforms](#platforms).
- Accept valid shell, typos, and plain English on the same line, with no prefix or hotkey required by default.
- Never run a command the user has not seen.
- Add no perceptible delay to commands that are already valid.
- Keep API keys and other secrets from being sent to the model by accident.
- Detect destructive commands where possible, and make them obvious before they run.
- Let users choose which model providers to use, and in what order.
- Be a serious tool that is also pleasant to use. See [Look and feel](#look-and-feel).
- Keep valid commands and local typo fixes working offline and without an API key.

**Non-goals for v1**

- A terminal emulator, or any feature that depends on one.
- An agent: no multi-step tasks, no file edits, no reading command output.
- A chat interface or command explanations.
- bash and fish support.
- Windows outside WSL.
- Reliable results from on-device or local models. Apple's `fm` is available as an [experimental provider](CONFIGURATION.md#using-fm-experimental), and users can point a provider at a local server, but v1 does not recommend either.
- A guarantee that every secret is caught. See [Privacy](../README.md#privacy).
- A guarantee that every destructive command is detected. See [Destructive commands](CONFIGURATION.md#changing-what-happens-to-destructive-commands).

## Platforms

meant.sh is cross-platform. It should work on macOS and Linux wherever zsh does, including Linux inside WSL on Windows.

- On macOS, support macOS 27 and later. Mac users must not have to install anything besides meant.sh.
- On Linux, tell users which packages to install, with a command they can copy for each common distribution.
- Every feature must work on both, except a provider that only exists on one platform. `fm` only works on macOS.
- Suggest commands that work on the user's system. macOS and Linux often need different options for the same tool. For example, `sed -i ''` is right on macOS and `sed -i` is right on Linux.
- Tell the model whether the user is on macOS or Linux. Don't send the Linux distribution or any version in v1.
- If `fm` is in the list on Linux, skip it and say so in the note.
- Don't call the project a macOS tool in docs, messages or on the website.

## Installing

Support these ways to install. Show Homebrew first in the [README](../README.md#install) and on the website.

1. A Homebrew tap used only for this project, on macOS and Linux. Its repo is `meant-sh/homebrew-tap`, because Homebrew needs the `homebrew-` prefix.
2. Oh My Zsh, as a custom plugin, on macOS and Linux.
3. Other zsh plugin managers.
4. `git clone` and one `source` line.

Don't make packages for Linux distributions in v1, such as `.deb` files or an AUR package. Linux users can use any of the ways above.

Never require Oh My Zsh or any other plugin manager. It would shut out people who don't use one, and meant.sh has no need for it.

Don't offer an install command that downloads a script and runs it, such as `curl https://meant.sh | zsh`. It asks people to run code they haven't seen, which is what meant.sh promises not to do. The website should show the steps above instead.

### First use

There is no separate setup step. Never print anything when the shell starts, because some prompt themes show a warning when a plugin does.

Don't ask before using `fm`. It runs on the user's own computer, they chose it themselves, and every suggestion from it is marked as experimental.

For every other provider, the first time a line would be sent, show a note that names every provider that could be used and says that masking can miss secrets. Those are the providers in the list that have a key or don't need one. Send nothing unless the user presses `y`. Esc or `n` cancels and leaves the line in the prompt. The user can always try again by pressing Enter.

For example:

```text
$ show me the last 5 commits
  Plain English is sent to anthropic to get a command. Secrets are hidden
  first, but some can be missed. Press y to allow, Esc to cancel
```

Remember the answer. Ask again only when another provider could be used, such as after the user sets a second key, or when a `base_url` changes. Keep the answer out of `config.ini`, because people share that file between computers and with each other.

If something meant.sh needs is missing, such as Perl or the word list, say so at this point and name the package to install.

## User experience

Whenever meant.sh changes a line, the new command waits in the prompt until the user confirms it. See [Use](../README.md#use) for the keys. If the user edits a suggestion, check it for destructive commands again before it runs.

| Flow | You type | What happens on Enter |
| --- | --- | --- |
| Valid command | `git status` | Runs immediately. No visible difference from stock zsh. |
| Typo | `gti status` | The line becomes `git status`, cursor at the end. Fixed locally, no model call. |
| Plain English | `show the 10 largest files here` | A spinner next to the line shows which provider meant.sh is waiting for, then the line becomes the generated command. See [While waiting for a provider](#while-waiting-for-a-provider). |
| Contains a recognized credential | `list stripe customers with sk_live_...` | Nothing is sent. The line stays in the prompt with a note saying why. |
| Contains a sensitive-looking value | `extract payroll.zip, the password is Winter2026!` | The value is sent as `VALUE_1` and put back locally. A note says how many values were masked. |
| First provider fails | `show the 10 largest files here` | The next provider in the list is tried. The spinner shows the new provider and what went wrong with the last one. Afterward the note says which one answered. |
| Every provider fails | `show the 10 largest files here` | Nothing runs. The line stays in the prompt with a note saying why. Pressing Enter again runs it as typed. |
| Result detected as destructive | `delete all node_modules folders here` | The line becomes the generated command, with a warning. Enter does nothing, and `y` runs it. The `destructive` setting can change this. |
| Plain English that starts with a real command | `make a folder called x` | Treated as plain English, not run as `make`. See [how it is recognized](TRD.md#recognizing-plain-english-that-starts-with-a-command). |
| Asked for by name | `meant show me the last 5 commits` | The rest of the line goes to the model, even if it looks like a real command. `/meant` works too. Blocking and masking still apply. |
| Automatic help turned off | `show me the last 5 commits` | Runs as typed. With `automatic = off`, meant.sh only acts on lines that start with `meant`. |
| Bypass | A line starting with `\` | Runs as typed, always. |

These behaviors hold whenever meant.sh handles a line:

- **Ctrl-C keeps your line.** Pressing it while meant.sh is waiting for an answer stops the request and brings the prompt back with the text still there. Pressing it again clears the line, as in normal zsh.
- **Undo restores your text.** The standard zsh undo key also brings back the original line after any replacement.
- **Replacements are visible.** A dim one-line note under the prompt shows the keys and what the line was before.
- **Failure never runs anything by surprise.** If no provider returns a usable command, the line stays in the prompt with a short note that offers to run it as typed. Pressing Enter again accepts the offer. Editing the line cancels it, and the new line is handled from the start. A line blocked for containing a credential also stays in the prompt, but without the offer.

## Look and feel

meant.sh is a serious tool that people trust with their shell. It should also be pleasant to use. Use color, emoji and animation where they make something easier to read or understand, and leave them out where they only decorate.

Good uses:

- Color that separates the note from the command, and makes a destructive warning stand out from an ordinary note.
- One emoji or symbol that helps the reader spot the kind of note at a glance, such as 🛑 for a destructive command.
- A small spinner while waiting for a provider, so it's clear that meant.sh is still working.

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

### While waiting for a provider

People will see this many times a day, so it has to make sense at a glance. Show a small spinner and the provider's name right after the user's text, where they are already looking. Don't add a line below the prompt, because the screen would jump each time.

Add detail only when it helps:

| When | What to show after the user's text |
| --- | --- |
| Right away | `⠹ anthropic` |
| After about 3 seconds | `⠹ anthropic 3s · Ctrl-C to stop` |
| A provider failed and the next one is being tried | `⠹ together · anthropic timed out` |
| The answer arrives | Nothing. The command replaces the line. |

- Give the spinner one accent color and dim everything else.
- Use spinner characters that are all the same width, so the text next to them doesn't move.
- Use the provider's name from the config file.
- Don't use emoji here, or changing messages such as "Thinking...". They get tiring when seen often.
- If the spinner can't be animated, show `… anthropic` instead.

## Functional requirements

P0 items are the v1 release bar. P1 items ship in v1 if they are ready. P2 items are deferred.

**P0**

1. Wrap the `accept-line` widget and classify the line before it runs.
2. Pass valid commands through using zsh built-ins only, with no process spawn. Recognize plain English that starts with a real command, such as `make a folder called x`, under the same limit.
3. Fix command-name typos locally by edit distance against known commands, aliases, and functions.
4. Send anything else to the first provider in the user's list and replace the line with exactly one command. See [Choosing providers](CONFIGURATION.md#choosing-providers).
5. Support every built-in provider with no config file. Try them in the default order and skip any whose key is not set. v1 has Anthropic and Together AI. See [All settings and their defaults](CONFIGURATION.md#all-settings-and-their-defaults) for the order and the key variables. If no provider in the list can be used because none has an API key, valid commands and local typo fixes still work, and other lines run as typed. `fm` needs no key, so if it is in the list it is used instead. See [When no provider has an API key](#when-no-provider-has-an-api-key).
6. Never send a line that contains a credential in a recognized format. Leave it in the prompt and say why.
7. Replace other sensitive-looking values with placeholders before sending, and put the real values back locally. This covers quoted text, random-looking strings, unusual words, and anything that follows a label such as "password".
8. Restore hidden values so that they can never run as code or change what the command does. Reject a reply that puts a placeholder anywhere unsafe. See [Restoring hidden values](TRD.md#restoring-hidden-values).
9. Apply the same blocking and masking to everything that is sent, not only the line itself.
10. Sort every command meant.sh suggests into read-only, destructive, or not sure, after values are restored. Handle the ones detected as destructive as the `destructive` setting says, which by default means a warning and `y` to run. Also require `y` when the request asks for something to be deleted but the command is "not sure", and warn when a destructive command may not be what the user asked for. See [Destructive commands](CONFIGURATION.md#changing-what-happens-to-destructive-commands).
11. Require a second Enter for every replaced line. No setting disables this. A command detected as destructive needs `y` instead by default. Esc cancels and restores the original text. Esc has this meaning only while a command is waiting, and arrow keys, Option shortcuts, and vi mode keep working.
12. Validate model output before showing it: one line, parses under `zsh -n`, no control characters.
13. Check the long options in a generated command against the tool's manual before showing it. Correct a misspelled one, such as `--maxcount`. If an option does not exist, ask the model once more and say why. If it is still wrong, show the command with a warning.
14. When a suggestion fails after the user runs it, offer to try another command. Enter asks the model again, with the command that failed and its exit status. Typing anything else skips it. Don't offer this when the user stopped the command, or when a tool such as `grep` only found nothing.
15. Give each provider 10 seconds by default, set by `timeout` in its own section. Set no limit on the whole request unless the user adds `total_timeout` to the `[meant]` section. When that limit runs out, stop and try no other provider. While waiting, show the spinner described in [While waiting for a provider](#while-waiting-for-a-provider). Ctrl-C while waiting cancels the request, tries no other provider, and leaves the line in the prompt unchanged. If no provider returns a usable command, leave the line in the prompt, say why, and run it as typed only if the user presses Enter again without changing it.
16. Act on any line that starts with `meant` or `/meant`. With `automatic = off`, act on nothing else, including typos.
17. Before the first request, say which providers plain-English requests are sent to and that masking does not catch every secret. Send nothing until the user agrees. See [First use](#first-use).

**P1**

1. After a command the user typed fails, offer a one-key fix on the next prompt.
2. Warn when a command changes files but the request only asked to see something.

**P2**

1. bash and fish ports.
2. A long-lived helper process, if per-call startup proves too slow.
3. Explain mode: turn the command on the line into a sentence.

## Treating providers equally

Support every built-in provider equally, including ones added later. Give each the same features, testing and documentation. When a doc, message or example shows how to set one up, show all of them in the same way, such as one row each in a table. Don't present any of them as the main choice or as an alternative to another.

Make adding a provider easy. It should need only its default settings, its API key format on the block list, and a test of its default model. If it needs more than that, look for a way to do it that works for every provider.

One has to come first in the default order. That order is only a default, so always say that users can change it.

An experimental provider, such as `fm`, is an exception. Mark it as experimental, and don't turn it on by default.

## When a provider fails

Try only the providers in the user's list, one at a time, in order.

| What happened | Next step |
| --- | --- |
| Timeout, no connection, server error, or rate limit | Try the next provider. |
| No API key set | Skip the provider without a note. If no provider has a key, see [When no provider has an API key](#when-no-provider-has-an-api-key). |
| Rejected API key, or unknown model | Try the next provider, and say so in the note. |
| Anthropic key needs a workspace ID | Try the next provider, and say in the note to set `workspace_id`. |
| Reply is not a usable command | Try the next provider. |
| The model declines the request | Stop. Leave the line in the prompt. With `fm`, try the next provider instead, because it often declines harmless requests. |
| `fm` is not available on this computer, or Apple's terms for it have not been accepted | Try the next provider, and say so in the note. |
| Line blocked for containing a credential | Stop. Nothing is sent to anyone. |

After a fallback, use the `destructive` setting of the provider that answered.

### When no provider has an API key

Skip a provider that needs an API key and has none. What happens next depends on the list:

| Providers in the list | What happens |
| --- | --- |
| None has a key, and all need one | The line runs as typed, as if meant.sh were not installed. |
| None has a key, but `fm` is in the list | `fm` is used, with its usual warnings and rules. |
| None has a key, but a server that needs no key is in the list | That server is used. |

Never use `fm` only because a key is missing. The user has to add it to the list.

A key that is set but rejected is a failure, not a missing key. Try the next provider, and leave the line in the prompt if none works. Do the same if `fm` is in the list but cannot run.

## What is sent to a provider

Send only lines that meant.sh cannot handle on the user's computer. Each request contains:

- the line, after blocking and masking
- whether the user is on macOS or Linux, and that the shell is zsh
- fixed instructions that are the same for everyone

Never send anything else. That includes the current folder, file names, shell history, environment variables, installed tools, command output and error messages.

Every provider gets the same masked text, so trying a second one never reveals more.

## Config file and privacy rules

Read the config file only from `~/.config/meant/config.ini`, never from the current folder. Otherwise a downloaded project could redirect requests.

Never add a setting that turns off credential blocking, masking, or the second Enter.

Asking again sends more than the first request does, and must stay within these limits. It also sends the command that was wrong, with hidden values still masked, and either its exit status or the name of the option that does not exist. Never send the command's output or error message.

Sending so little has a cost. The model cannot use the current folder or file names, so some requests get a more general command.

## Requirements for fm

Repeat the warning from [Using fm](CONFIGURATION.md#using-fm-experimental) in the config documentation.

Apply blocking, masking, validation, and the destructive command check to `fm` as for every provider.

## Open questions

1. Which Claude model should be the default, and which Together AI model should be suggested? This needs a test of accuracy, speed, and cost on the same requests, including requests with masked values.
