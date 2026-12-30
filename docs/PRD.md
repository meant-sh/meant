# meant.sh: product requirements

Dec 15, 2026, updated Dec 27, 2026 · @Derek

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
- A guarantee that every destructive command is detected. See [Destructive commands](CONFIGURATION.md#changing-what-happens-to-destructive-commands).

The Dec 21, 2026 current-candidate release comparison passed 42/42 eligibility expectations and all five semantic regression gates, with 31/42 candidate outputs correct against 26/42 for the exact baseline and no correct-to-incorrect regression. The release set guided the final punctuation and personal-option/fallback fixes, so these are category-limited regression results, not fresh evidence of general accuracy or safety. See [the measured comparison and its limitations](TRD.md#final-current-candidate-release-regression).

## Installing

Install with Homebrew, from a tap used only for this project. Its repo is `meant-sh/homebrew-tap`, because Homebrew needs the `homebrew-` prefix.

Other ways to install can come later. See [Other ways to install](ROADMAP.md#other-ways-to-install).

Don't offer an install command that downloads a script and runs it, such as `curl https://meant.sh | zsh`. It asks people to run code they haven't seen, which is what meant.sh promises not to do. The website should show the Homebrew command instead.

### First use

There is no setup step that the user has to take. Never print anything while the shell starts, because some prompt themes show a warning when a plugin does.

Before the first prompt of the first new terminal, offer the [model trained for meant.sh](CONFIGURATION.md#the-model-trained-for-meantsh) once. See [Offering the trained model](#offering-the-trained-model).

Don't ask before using `fm`, because it runs on the user's own computer. Don't put a general warning on every suggestion either. People stop reading a warning they always see. Warn in the docs, and on suggestions that may be destructive.

If the user has not accepted Apple's terms for `fm`, leave the line in the prompt and tell them to run `sudo fm license`. Never do it for them.

If something meant.sh needs is missing, such as Perl, say so when a line needs it.

The first suggestion that isn't a warning has an extra line in its note:

```text
  Tip: run "meant settings" to change how meant.sh works
```

Show the tip once, not once per terminal. Skip it for people who have already opened the settings.

### Offering the trained model

In tests the model trained for meant.sh was right far more often than `fm`. See [its test results](experiments/ideas/purpose-trained-model.md). Setting it up by hand means installing a server, keeping it running and editing the config file, so few people would get the better answers. Offer to do it for them.

- Show the offer once per computer, before the first prompt of the first new terminal after meant.sh is installed or updated. `meant setup` shows it again at any time.
- Give the context before the question. A new user has only heard of the model that comes with macOS, so "a trained model" means nothing to them yet. Say that this is a welcome, that meant.sh uses `fm` today, that there is a second model trained only for meant.sh that also runs on their Mac, and how the two did in tests.
- Ask one plain question, and spell out what each answer does next to its key: yes downloads and sets up, no keeps the built-in model.
- Keep the offer short enough to take in at a glance. A longer one that listed every step was tried first and was overwhelming. A shorter one without the context was tried next, and it was not clear what was being asked or why.
- Put the rest one key away, behind `?`: where the scores come from, that the model still makes mistakes, every step of setting up with the launchd agent and the config file, and the memory the model holds. Ask again after showing it.
- Open with a short animation that fits the product. The title is typed with two letters swapped and then fixed, the text arrives line by line, and the two bars grow side by side. Keep it to about two seconds, let any key skip it, and never let that key answer the question.
- Do nothing before the user says yes.
- Make yes the default, so Enter accepts. Throw away keys typed before the question appeared. Any key that is not an answer means no, and when the offer came by itself, put that key into the next prompt, because the user was starting to type a command.
- Don't make the offer by itself when it can't be taken, when the Mac has less memory than the model was tested with, or when the user already chose their own `providers`.
- Check the downloaded file against a SHA-256 that is part of meant.sh. Never start a file that doesn't match.
- Change the config file last, after the server has answered. If a step fails, say which one and why, and leave no launchd agent behind.
- Let the user turn the model off or remove it from the same command. Removing deletes the model file too.
- When a new version of meant.sh names a new version of the model, a Mac where the model is set up gets it without being asked and without pressing a key. Download it in the background, say so in one line, and keep the older model answering until the new file is downloaded and checked. Then switch to it and delete the older file. If the new file doesn't work, go back to the older one.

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
| `fm` fails or times out | `show the 10 largest files here` | Nothing runs. The line stays in the prompt with a note saying why. Pressing Enter again runs it as typed. |
| Result detected as destructive | `delete all node_modules folders here` | The command is blocked, and the line stays with a note saying why. The `destructive` setting can change this. |
| A simple `rm` is blocked | `delete the old log files` | The line becomes a command that moves the files to the Trash, with a note saying how many match. Only `y` runs it. |
| Plain English that starts with a real command | `make a folder called x` | Treated as plain English, not run as `make`. See [how it is recognized](TRD.md#recognizing-plain-english-that-starts-with-a-command). |
| Asked for by name | `meant show me the last 5 commits` | The rest of the line goes to the model, even if it looks like a real command. `/meant` works too, and so does [a prefix the user chose](CONFIGURATION.md#using-your-own-prefix). |
| Asked for in double quotes | `"what changed today"` | The text inside the quotes goes to the model, even if it looks like a real command and even with `automatic = off`. A real command that starts with a quote, such as `"ls" -la`, runs as typed. See [how it is recognized](TRD.md#recognizing-a-request-in-double-quotes). |
| Settings | `meant settings` | A screen opens for changing [the settings](CONFIGURATION.md). Only this exact line or `meant --settings` opens it. `meant open settings` is a request like any other. |
| Automatic help turned off | `show me the last 5 commits` | Runs as typed. With `automatic = off`, meant.sh only acts on lines that start with `meant` or the user's own prefix, and on lines in double quotes. |
| Bypass | A line starting with `\` | Runs as typed, always. |

These behaviors hold whenever meant.sh handles a line:

- **Ctrl-C keeps your line.** Pressing it while meant.sh is waiting for an answer stops the request and brings the prompt back with the text still there. Pressing it again clears the line, as in normal zsh.
- **Undo restores your text.** The standard zsh undo key also brings back the original line after any replacement.
- **Replacements are visible.** A dim one-line note under the prompt shows the keys and what the line was before.
- **Failure never runs anything by surprise.** If the model does not return a usable command, the line stays in the prompt with a short note that offers to run it as typed. Pressing Enter again accepts the offer. Editing the line cancels it, and the new line is handled from the start.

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

People will see this many times a day, so it has to make sense at a glance. Show a small spinner and `meant` right after the user's text, where they are already looking. The name reminds people that meant.sh is handling the line, not zsh. Don't add a line below the prompt, because the screen would jump each time.

After `meant`, show the name of the provider being asked, such as `fm` or the name the user gave a server in `providers`. If that provider can't answer and the next one is asked, change the name. This tells the user which model is writing the command before the command appears.

Add detail only when it helps:

| When | What to show after the user's text |
| --- | --- |
| Right away | `⠹ meant · fm` |
| After about 3 seconds | `⠹ meant · fm · 3s · Ctrl-C to stop` |
| The answer arrives | Nothing. The command replaces the line. |

- Give the spinner one accent color and dim everything else.
- Use spinner characters that are all the same width, so the text next to them doesn't move.
- Don't use emoji here, or changing messages such as "Thinking...". They get tiring when seen often.
- If the spinner can't be animated, show `… meant · fm` instead.

## Functional requirements

P0 items are the v1 release bar. P1 items ship in v1 if they are ready. P2 items are deferred.

**P0**

1. Wrap the `accept-line` widget and classify the line before it runs.
2. Pass valid commands through using zsh built-ins only, with no process spawn. Recognize plain English that starts with a real command, such as `make a folder called x`, under the same limit.
3. Fix command-name typos locally by edit distance against known commands, aliases, and functions.
4. Ask `fm` about anything else and replace the line with exactly one command. See [Supporting fm](TRD.md#supporting-fm).
5. Work with no config file. See [All settings and their defaults](CONFIGURATION.md#all-settings-and-their-defaults).
6. Mark every provider as local or remote. A local one runs on the user's computer. Treat a provider as remote unless it is marked local. See [Local and remote providers](TRD.md#local-and-remote-providers).
7. Give a local provider the line as typed. `fm` is local, so this covers the first release.
8. Keep blocking credentials and hiding secrets working for remote providers, even though the first release has none. Their tests must keep passing.
9. Sort every command meant.sh suggests into read-only, destructive, or not sure. Handle the ones detected as destructive as the `destructive` setting says, which by default blocks a command from `fm`, and asks for `y` for a fixed typo. Replace a simple blocked `rm` from `fm` with a move to the Trash, which needs `y`. Also require `y` when the request asks for something to be deleted but the command is "not sure", and warn when a destructive command may not be what the user asked for. See [Destructive commands](CONFIGURATION.md#changing-what-happens-to-destructive-commands).
10. Require a second Enter for every replaced line. No setting disables this. A command detected as destructive needs `y` instead by default. Esc cancels and restores the original text. Esc has this meaning only while a command is waiting, and arrow keys, Option shortcuts, and vi mode keep working.
11. Validate model output before showing it: one line, parses under `zsh -n`, no control characters.
12. Check the long options in a generated command against the tool's manual before showing it. Correct a misspelled one, such as `--maxcount`. If an option does not exist, ask the model once more and say why. If it is still wrong, show the command with a warning. Do the same when the command names a script, target or service that the project does not have, or when the command leaves out an exact name from the request, such as a file or a host.
13. When a suggestion fails after the user runs it, offer to try another command. Enter asks the model again, with the command that failed and its exit status. A local provider also gets the last lines of error output that the command printed, unless `error_output` is `off`. Never offer a retry that adds `sudo` which the failed command did not have, unless the request asks for it. Typing anything else skips it. Don't offer this when the user stopped the command, or when a tool such as `grep` only found nothing.
14. Wait 10 seconds for `fm` by default. While waiting, show the spinner described in [While waiting for an answer](#while-waiting-for-an-answer). Ctrl-C cancels the request and leaves the line in the prompt unchanged. If `fm` does not return a usable command, leave the line in the prompt, say why, and run it as typed only if the user presses Enter again without changing it.
15. Act on any line that starts with `meant`, `/meant` or the prefix the user chose. If the chosen prefix is also a real command, run the command and say so once per terminal. Act on a whole line in double quotes the same way. With `automatic = off`, act on nothing else, including typos.

16. Open a screen for changing settings when the user enters `meant settings`. It has to offer every setting in the config file, and leave the rest of the file as it is. Ask for `y` before saving a setting that lets Enter run a destructive command from the model.
17. Offer to save a correction only after the user edits or entirely replaces an `fm` suggestion, runs it, and it exits with status 0. Before asking, check the complete original request and final command with masking. Skip the question quietly if either field contains a recognized credential or a value masking would replace. Also skip it if detection fails or returns an invalid result, and clear both pending fields. Existing saved examples stay unchanged. Detection is best effort and cannot guarantee a secret-free personal file. Ask at the next prompt, showing the original request and final command. Only `y` typed after the visible question grants consent. Discard earlier typeahead, and don't save typo fixes, unchanged suggestions, cancellations, failures, or retries. See [Saving corrected commands](CONFIGURATION.md#saving-corrected-commands).
18. Let local providers use an explicitly saved personal example only for an exact request or an equivalent normalized signature after removing `meant`, `/meant`, or the chosen prefix. Support ordered normalized signatures and value-only substitutions of standalone integer tokens and explicit filesystem `PATH` atoms. Only a whole standalone integer is typed as a number. Embedded digits and attached-unit forms remain literal and changes to them are ineligible, including `HEAD~1` to `HEAD~2`, `release-1` to `release-2`, and `500MB` to `900MB`. A spaced unit keeps the integer standalone, so `500 MB` to `900 MB` remains eligible in an otherwise equivalent request. Surface punctuation normalization is limited to surrounding punctuation and terminal sentence punctuation. Internal hyphens, underscores, tildes, colons, dots, slashes, and non-ASCII identity text remain part of a complete literal atom; changing punctuation inside an identity, such as `report-1` to `report_1`, is ineligible. A typed path must begin with `/`, `~/`, `./`, or `../`; absolute, home, and dot-relative filesystem paths are the only path substitutions. Bare filenames, relative paths without those prefixes, Git refs and remotes, URLs, hosts, IP addresses, owners, protocols, and other named identities remain literal. Changing a literal identity is ineligible; unchanged literals still work in exact and equivalent requests. Every newly added clause is ineligible and uses built-in-only generation; no extended trailing-clause adaptation is performed. Equivalent saved cores containing those same clause words remain supported when the words belong to the core rather than a newly added tail. Reject changed actions or subjects and unrelated requests. Treat the actual request's names, numbers, paths, constraints, and additional output as authoritative; never execute or directly rewrite the saved command. Rank eligible personal and built-in cookbook entries together to select eight examples total, with no personal boost or reserved slots. When at least one selected example is personal, the prompt's example section contains only the selected personal rows, not selected built-in rows. For the closest selected personal row, treat an exact leading single-dash ASCII letter cluster as saved short-option preferences. The candidate's leading cluster must contain every saved letter; order may change and extra letters are allowed. Include omissions with the existing option, name, and project validation and personal retry. If any checked problem remains after retry, discard the personal adaptation and start built-in-only generation with personal examples skipped and without the saved request or command; never show the unresolved personal adaptation. Preserve the built-in-only prompt byte-for-byte when no personal example is selected. Option manuals use stock Apple paths, not Homebrew. Never read or send personal examples for a remote provider.
19. Show the personal corrections file path and a final **Personal corrections** action row in settings. Show `Open in editor` as its value. Enter on that row opens the actual file in `${EDITOR:-vi}`, including editor commands with arguments. Enter on every actual setting retains its save and confirmation behavior. The action participates in Up/Down selection and wrapping. Left/right and reset leave it unchanged. It never reads or writes config settings, and never saves config changes as a side effect. Ctrl-E is no longer a shortcut. Create a missing file with user-only permissions, and leave existing entries unchanged. Return to the selected action after editor success or failure with all unsaved setting values intact. Keep correction contents out of settings. Don't validate or rewrite the file after editing. Users can open and repair a malformed file themselves. See [Saving corrected commands](CONFIGURATION.md#saving-corrected-commands).
20. Say in the note when a suggested command uses a command that is not installed, such as `pandoc is not installed`. Never change the suggestion or ask the model again because of it. See [Naming a command that is not installed](TRD.md#naming-a-command-that-is-not-installed).

21. Offer the model trained for meant.sh once, and set it up when the user says yes. `meant setup` makes the same offer, and turns the model off or removes it once it is set up. A **Trained model** row in the settings says whether it is set up, and Enter on it opens the same thing without saving or losing unsaved settings. See [Offering the trained model](#offering-the-trained-model).

22. Keep a log of what happened to each suggestion from the model only if the user turns it on in the settings. It holds the request, the command, whether the user ran, changed or cancelled it, and whether it worked. Never send it anywhere. See [Keeping an outcome log](TRD.md#keeping-an-outcome-log).

**P1**

1. After a command the user typed fails, offer a one-key fix on the next prompt.
2. Warn when a command changes files but the request only asked to see something.

**P2**

1. bash and fish ports.
2. A long-lived helper process, if per-call startup proves too slow.
3. Explain mode: turn the command on the line into a sentence. This needs a stronger model than `fm`. See [what was tested](TRD.md#raising-its-accuracy).

## What the model sees

Give the model only the line, the fixed instructions and cookbook examples that meant.sh adds, and facts about the current project. See [Project facts](TRD.md#project-facts). A local provider can also get personal examples that the user explicitly saved. When asking again, also give it the command that was wrong, and its exit status or the option that does not exist. A local provider also gets the error output of the failed command. See [Keeping error output for a retry](TRD.md#keeping-error-output-for-a-retry).

Never give it anything else, even though it runs on the user's Mac. That includes the contents of files, the path of the current folder, shell history, environment variables, command output and error messages. The cost is that some requests get a more general command.

Never give project facts to a remote provider without deciding that separately. They can include names that a company keeps private.

Read the config file only from `~/.config/meant/config.ini`, never from the current folder. Otherwise a downloaded project could change how meant.sh behaves.

Never add a setting that turns off the second Enter, or the hiding of secrets from remote providers.
