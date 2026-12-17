# meant: product requirements

Dec 15, 2026, updated Dec 16, 2026 · @Derek

## Summary

meant is a zsh plugin that turns a typo or a plain-English request into the command you meant when you press Enter, in any terminal app.

Warp offers this behavior, but only inside its own terminal. Existing shell plugins need a hotkey or a prefix, and they miss most ambiguous input. meant works at the shell layer, so it behaves the same in Ghostty, iTerm2, Terminal.app, or over SSH.

Plain-English requests go to a hosted model, using the user's own API key. The default is Claude through the Anthropic API. Users can configure other providers, such as Together AI, and choose the order to try them in. Before a request leaves the machine, meant blocks recognized credentials and replaces other sensitive-looking values with placeholders. Valid commands and simple typos are handled locally and never sent.

The target user is a developer on macOS who uses zsh and picked their terminal on purpose.

## Goals and non-goals

v1 succeeds if one prompt line accepts valid shell, a typo, or plain English with no mode switch, and valid commands feel exactly as fast as before.

**Goals**

- Work in any terminal emulator by living entirely in zsh.
- Accept valid shell, typos, and plain English on the same line, with no prefix or hotkey required.
- Never run a command the user has not seen.
- Add no perceptible delay to commands that are already valid.
- Keep API keys and other secrets from being sent to the model by accident.
- Make destructive commands obvious before they run.
- Let users choose which model providers to use, and in what order.
- Keep valid commands and local typo fixes working offline and without an API key.

**Non-goals for v1**

- A terminal emulator, or any feature that depends on one.
- An agent: no multi-step tasks, no file edits, no reading command output.
- A chat interface or command explanations.
- bash and fish support.
- Linux and Windows support. v1 targets the tools and options that ship with macOS.
- Reliable results from on-device or local models. Apple's `fm` is available as an [experimental provider](#experimental-fm), and users can point a provider at a local server, but v1 does not recommend either.
- A guarantee that every secret is caught. See [Privacy](#privacy).

## User experience

Whenever meant changes a line, the new command sits in the prompt until the user confirms it:

```text
$ show me the last 5 commits          [Enter]
$ git log --oneline -n 5
  Enter to run, Esc to cancel. Was: show me the last 5 commits
```

- **Enter** runs the command.
- **Esc** cancels and brings back the original text. Nothing runs.
- **Any other key** edits the command as usual. Enter then handles the edited line from the start. If it began as a suggestion from meant, it is checked for destructive commands again.

By default, a command that meant knows is destructive needs `y` instead, so pressing Enter twice out of habit cannot run it. See [Destructive commands](#destructive-commands).

```text
$ git reset --hard HEAD~3
  DESTRUCTIVE: throws away commits and changes. Type y to run, Esc to cancel
```

| Flow | You type | What happens on Enter |
| --- | --- | --- |
| Valid command | `git status` | Runs immediately. No visible difference from stock zsh. |
| Typo | `gti status` | The line becomes `git status`, cursor at the end. Fixed locally, no model call. |
| Plain English | `show the 10 largest files here` | A short "thinking" hint, then the line becomes the generated command. |
| Contains a recognized credential | `list stripe customers with sk_live_...` | Nothing is sent. The line stays in the prompt with a note saying why. |
| Contains a sensitive-looking value | `extract payroll.zip, the password is Winter2026!` | The value is sent as `VALUE_1` and put back locally. A note says how many values were masked. |
| First provider fails | `show the 10 largest files here` | The next provider in the list is tried. The note says which one answered. |
| Every provider fails | `show the 10 largest files here` | Nothing runs. The line stays in the prompt with a note saying why. Pressing Enter again runs it as typed. |
| Destructive result | `delete all node_modules folders here` | The line becomes the generated command, with a warning. Enter does nothing, and `y` runs it. The `destructive` setting can change this. |
| Plain English that starts with a real command | `make a folder called x` | Treated as plain English, not run as `make`. See [Plain English that looks like a command](#plain-english-that-looks-like-a-command). |
| Forced translation | Anything, then the force key | Skips classification and sends the line to the model. |
| Bypass | A line starting with `\` | Runs as typed, always. |

These behaviors hold whenever meant handles a line:

- **Ctrl-C keeps your line.** Pressing it while meant is waiting for an answer stops the request and brings the prompt back with the text still there. Pressing it again clears the line, as in normal zsh.
- **Undo restores your text.** The standard zsh undo key also brings back the original line after any replacement.
- **Replacements are visible.** A dim one-line note under the prompt shows the keys and what the line was before.
- **Failure never runs anything by surprise.** If no provider returns a usable command, the line stays in the prompt with a short note that offers to run it as typed. Pressing Enter again accepts the offer. Editing the line cancels it, and the new line is handled from the start. A line blocked for containing a credential also stays in the prompt, but without the offer.

## Functional requirements

P0 items are the v1 release bar. P1 items ship in v1 if they are ready. P2 items are deferred.

**P0**

1. Wrap the `accept-line` widget and classify the line before it runs.
2. Pass valid commands through using zsh built-ins only, with no process spawn. Recognize plain English that starts with a real command, such as `make a folder called x`, under the same limit.
3. Fix command-name typos locally by edit distance against known commands, aliases, and functions.
4. Send anything else to the first provider in the user's list and replace the line with exactly one command. See [Providers](#providers).
5. With no config file, use Anthropic and `ANTHROPIC_API_KEY`. If no provider in the list can be used because none has an API key, valid commands and local typo fixes still work, and other lines run as typed. `fm` needs no key, so if it is in the list it is used instead. See [No API key](#no-api-key).
6. Never send a line that contains a credential in a recognized format. Leave it in the prompt and say why.
7. Replace other sensitive-looking values with placeholders before sending, and put the real values back locally. This covers quoted text, random-looking strings, unusual words, and anything that follows a label such as "password".
8. Restore hidden values so that they can never run as code or change what the command does. Reject a reply that puts a placeholder anywhere unsafe. See [Restoring hidden values](#restoring-hidden-values).
9. Apply the same blocking and masking to everything that is sent, not only the line itself.
10. Sort every command meant suggests into read-only, destructive, or not sure, after values are restored. Handle destructive ones as the `destructive` setting says, which by default means a warning and `y` to run. See [Destructive commands](#destructive-commands).
11. Require a second Enter for every replaced line. No setting disables this. A destructive command needs `y` instead by default. Esc cancels and restores the original text. Esc has this meaning only while a command is waiting, and arrow keys, Option shortcuts, and vi mode keep working.
12. Validate model output before showing it: one line, parses under `zsh -n`, no control characters.
13. Give each provider 3 seconds and the whole request 10 seconds by default. Ctrl-C while waiting cancels the request, tries no other provider, and leaves the line in the prompt unchanged. If no provider returns a usable command, leave the line in the prompt, say why, and run it as typed only if the user presses Enter again without changing it.
14. State during setup which providers plain-English requests are sent to, and that masking does not catch every secret.

**P1**

1. After a failed command, offer a one-key fix on the next prompt through a `precmd` hook.
2. A force key that sends the current line to the model regardless of classification. Blocking and masking still apply.
3. Check that the tools and options in a generated command exist on this machine, and retry once with the error if they do not.
4. Warn when a command changes files but the request only asked to see something.

**P2**

1. bash and fish ports.
2. A long-lived helper process, if per-call startup proves too slow.
3. Explain mode: turn the command on the line into a sentence.

## How it is built

v1 uses only tools that ship with macOS. There is nothing to compile, sign, or install besides the plugin itself.

| Part | Tool |
| --- | --- |
| Handling Enter, `y`, Esc, and Ctrl-C, sorting lines, fixing typos, notes, restoring values, the destructive check | zsh |
| Blocking and masking, reading the config file, writing and reading JSON | Perl, with core modules only |
| Calling hosted providers | `curl` |
| Calling Apple's on-device model (experimental) | `fm respond` |
| Development tests, not shipped to users | Python |

There is no official Anthropic SDK for zsh or Perl, so meant calls the HTTP APIs directly and sends a fixed API version.

- **Perl may go away.** Apple said in 2019 that future versions of macOS would not include scripting languages by default, without giving a date. Perl is still in macOS 27. All of it sits behind one script that takes a line or JSON on standard input and prints JSON, so a small Swift program could replace it. If Perl is missing, nothing is sent to any provider, and valid commands and typo fixes keep working.
- **Secrets stay out of sight.** API keys, requests, and restored values never appear in process arguments and are never written to disk. They are passed through pipes. zsh here-strings (`<<<`) are not used for them, because they write a temporary file. `curl` is run with `-q` as its first option so it ignores the user's `.curlrc`.
- **User settings do not interfere.** Every zsh function starts with `emulate -L zsh`. meant must work alongside zsh-autosuggestions and zsh-syntax-highlighting, loaded in any order.

## Plain English that looks like a command

Many English requests start with the name of a real command: `make`, `find`, `open`, `who`, `what`, `which`, `kill`, `sort`, `split`, `write`. Running them as typed is at best an error and at worst does something unwanted. meant treats a line as plain English when all of these are true:

1. The first word is on a short list of command names that are also common English words.
2. At least two words follow it, and one is a word such as "a", "the", "all", "my", "in", or "called" that is not the name of a file in the current folder.
3. Nothing looks like shell: no options, pipes, redirects, variables, globs, or quotes.

Commands that take ordinary text, such as `echo` and `say`, are never on the list. When in doubt the line runs as typed, because delaying or sending a real command is the worse mistake. A line starting with `\` always runs as typed.

The rule is measured on a blind set of real commands and English requests. The target is no real command mistaken for English. Requests it misses run as typed, and the one-key fix on the next prompt (P1) covers them.

## Destructive commands

meant checks the text of every command it suggests, including typo fixes, before showing it:

| Result | Examples | What the user sees |
| --- | --- | --- |
| Read-only | `ls`, `git log`, `grep`, `df` | Enter to run. |
| Destructive | `rm`, `git reset --hard`, `dd`, `mkfs`, `find -delete`, `git push --force` | Depends on the `destructive` setting. By default, a warning that says what it does, and `y` to run. |
| Not sure | `npm run clean`, `./deploy.sh`, anything not on either list | Enter to run, with a note such as "may change things". |

Anything meant does not recognize is "not sure", never read-only. The check works like this:

1. Split the command into parts with zsh's own parser, so both halves of `cd build && rm -rf *` are checked.
2. Remove quoting and expand aliases, so `"rm"` and an alias such as `g` for `git` are recognized.
3. Look inside everything that can hold another command, and check that command the same way. This covers `$(...)`, backticks, `<(...)`, `${x:-$(...)}`, wrappers such as `sudo`, `xargs`, and `find -exec`, and the text given to `sh -c`. The parser alone leaves these as single words.
4. Check options as well as names. `git reset` is mild and `git reset --hard` is not. `sed` prints and `sed -i` changes files.
5. Treat writing over an existing file, as in `sort a.txt > b.txt`, as destructive.
6. Answer "not sure" at best when the command cannot be known from its text. Examples are a variable as the command name (`$cmd file`), `eval`, shell functions, code in a glob such as `*(e:...:)`, and anything that does not parse or is nested too deeply.
7. Ask the model to say whether its command changes or deletes anything. Its answer can only add caution. If it says the command is safe, the rules above still apply.

The most serious result for any part decides the result for the whole command.

The `destructive` setting in the config file decides what happens to a command found to be destructive:

```ini
[meant]
destructive = confirm
```

| Value | What happens |
| --- | --- |
| `block` | The command is not put in the prompt. The original line stays, with a note saying what was blocked and why. |
| `confirm` (default) | The command is shown with a warning. Enter does nothing, and `y` runs it. |
| `allow` | The command is treated like any other: Enter runs it. The warning is still shown. |

`allow` removes the extra step, not the confirmation. meant never runs a command the user has not seen.

A provider section can set its own value, which wins over the one in `[meant]`. These are the defaults:

```ini
[meant]
destructive = confirm

[fm]
destructive = block
```

For each command, meant uses the first of these that is set:

1. `destructive` in the section of the provider that wrote the command.
2. The provider's built-in default. Only `fm` has one, and it is `block`.
3. `destructive` in `[meant]`.
4. `confirm`.

So `destructive = allow` in `[meant]` does not loosen `fm`. Only the `[fm]` section can. After a fallback, the setting of the provider that answered applies. Typo fixes do not come from a provider, so they use the `[meant]` value.

A value that is not one of the three is ignored, as if it were not set, and the note says so.

None of these modes affects commands the user types themselves, or commands that are "not sure". `block` is not a guarantee, because the check can miss things.

This cannot catch everything. meant cannot see what a script, a `make` target, or an `npm` script does, and it cannot know every command that affects a remote system. The documentation must say so.

The rules are measured on a blind set of destructive and harmless commands, counting both misses and false alarms. Too many false alarms would teach people to press `y` without reading.

## Providers

Providers are set in `~/.config/meant/config.ini`. The file is optional, and every setting has a default. This file shows all of the defaults, so it does the same as having no file:

```ini
[meant]
providers = anthropic
timeout = 3
total_timeout = 10
destructive = confirm

[anthropic]
format = anthropic
base_url = https://api.anthropic.com/v1
api_key_env = ANTHROPIC_API_KEY
; workspace_id: not set, see below
; model: to be chosen by testing

[together]
format = openai
base_url = https://api.together.ai/v1
api_key_env = TOGETHER_API_KEY
; model: to be chosen by testing

[fm]
; experimental, runs Apple's on-device model on this Mac
format = fm
destructive = block
```

`timeout` is for each provider and `total_timeout` is for the whole request, both in seconds. See [Destructive commands](#destructive-commands) for `destructive`.

Anthropic keys that belong to a whole organization, not to one workspace, need `workspace_id` in the `[anthropic]` section. meant sends it in the `anthropic-workspace-id` header. Without it, Anthropic rejects requests made with these keys. The ID is not a secret, so it can be in the file.

Only the settings that differ from the defaults need to be in the file. To use Together AI when Anthropic fails, this is the whole file:

```ini
[meant]
providers = anthropic, together
```

A service that meant does not know needs its own section and a place in the list:

```ini
[meant]
providers = anthropic, work

[work]
format = openai
base_url = https://llm.example.com/v1
model = some-model
api_key_env = WORK_LLM_KEY
```

Examples in the documentation show default values, except for the setting an example is about.

`format` is the API style, either `anthropic` or `openai`. Only the built-in `fm` provider uses `fm`. A provider that meant does not know needs `format`, `base_url`, and `model`. The key settings can be left out for a server that does not need one.

**Order.** meant tries only the providers in `providers`, one at a time, in that order. Listing a provider is how the user agrees to send requests to it. A section on its own does nothing until its name is in the list.

| What happened | Next step |
| --- | --- |
| Timeout, no connection, server error, or rate limit | Try the next provider. |
| Missing or rejected API key, or unknown model | Try the next provider, and say so in the note. If no provider has a key, see [No API key](#no-api-key). |
| Anthropic key needs a workspace ID | Try the next provider, and say in the note to set `workspace_id`. |
| Reply is not a usable command | Try the next provider. |
| The model declines the request | Stop. Leave the line in the prompt. With `fm`, try the next provider instead, because it often declines harmless requests. |
| Line blocked for containing a credential | Stop. Nothing is sent to anyone. |

### No API key

A provider that needs an API key and has none is skipped. What happens next depends on the list:

| Providers in the list | What happens |
| --- | --- |
| None has a key, and all need one | The line runs as typed, as if meant were not installed. |
| None has a key, but `fm` is in the list | `fm` is used, with its usual warnings and rules. |
| None has a key, but a server that needs no key is in the list | That server is used. |

`fm` is never used just because a key is missing. The user has to add it to the list. A key that is set but rejected is a failure, not a missing key, so the next provider is tried and the line stays in the prompt if none works. The same is true if `fm` is in the list but cannot run.

### Provider rules

- Every provider gets the same masked text, so a fallback never reveals more.
- API keys are not written in the file, which may end up in a public dotfiles repo. `api_key_env` names the variable that holds the key. `api_key_command` runs a command that prints it, for use with the macOS Keychain or a password manager.
- `base_url` must use HTTPS, except for a server on the same machine.
- The file is read from this one location, never from the current folder. Otherwise a downloaded project could redirect requests.
- `MEANT_PROVIDERS` overrides the list for one session.
- A mistake in the provider settings leaves the line in the prompt with a note saying what is wrong.
- No setting turns off credential blocking, masking, or the second Enter.

## Privacy

Only lines that meant cannot handle locally are sent to a provider. Each request contains:

- the line, after blocking and masking
- the fact that the user is on macOS and uses zsh
- fixed instructions that are the same for everyone

Nothing else is sent in v1: not the current folder, file names, shell history, environment variables, installed tools, command output, or error messages. The cost is that the model cannot use them, so some requests get a more general command.

Two P1 features stay within this. The one-key fix sends only the failed command, not its output. The retry after an option check also sends back the model's own command, still masked, and the name of the tool or option that does not exist.

Each line goes through two steps before it is sent:

1. **Block.** If the line contains a credential in a recognized format, such as an Anthropic, AWS, GitHub, or Stripe key, nothing is sent. The list should cover the keys of every supported provider.
2. **Mask.** Any other value that looks sensitive becomes `VALUE_1`, `VALUE_2`, and so on. The real values stay on the machine and go back into the command after the model replies.

Masking by default means a false alarm costs little. Hiding a git SHA or a branch name rarely affects the command, so the rules can be much stricter than if every match stopped the user.

### Restoring hidden values

Putting a real value back into a command is risky, because shell quoting depends on where the value lands. With the hidden value `$(touch x)`, quoting it the usual way is safe in `echo VALUE_1` but runs the hidden code in `echo 'VALUE_1'`, `echo "VALUE_1"`, and `sh -c 'echo VALUE_1'`. `zsh -n` accepts all four, so it cannot catch this.

The rules:

1. The model is told to write placeholders only as plain, unquoted text, such as `VALUE_1` or `~/VALUE_1.pub`. meant adds the quoting.
2. A placeholder is rejected inside single quotes, double quotes, or backticks, as the name of a command, or in text that another program runs as code. Examples are `sh -c`, `eval`, `ssh`, and `sed`, `awk`, or `perl` programs.
3. One exception: a value made only of letters, digits, and underscores is allowed inside quotes and in those programs, because it has no special meaning there. This keeps requests such as "replace 'foo' with 'bar'" working.
4. A value that starts with `-` is rejected where a command could read it as an option.
5. Whole placeholders are matched, so restoring `VALUE_1` does not damage `VALUE_10`. A placeholder that was never sent is rejected.

A rejected reply counts as unusable, so the next provider is tried. The destructive check runs on the final command, after values are restored.

### Test results

A prototype was tested on 100 lines with fake secrets and 100 harmless lines, written without sight of the rules:

| Type of secret | Kept private |
| --- | --- |
| Vendor tokens | 35/35 |
| Generic keys | 20/20 |
| Connection strings, private keys, and similar | 10/10 |
| Passwords | 24/35 |

Nearly all of the missed passwords were ordinary words, as in `protect it with hazelnut`. No harmless line was blocked, and 95 of 100 kept every word the model would need. Of the 70 secret lines that were masked, 15 also lost a useful word, such as a file extension.

## Experimental: fm

> **Warning:** `fm` support is experimental and can be dangerous. The model often returns wrong commands, and some of them are destructive: they can delete files or throw away work that cannot be recovered. Read every command carefully before running it. If that is not acceptable, do not use `fm`.

`fm` is the command for Apple's on-device model. It needs macOS 27 or later. It needs no API key, and requests stay on the Mac. It is never used unless the user adds it to the list:

```ini
[meant]
providers = anthropic, fm
```

Tests on an M4 Max showed why it stays experimental:

- **Accuracy.** On 60 new requests it was right 22% of the time with a plain prompt, and 65% with a cookbook of examples in the prompt. Even with the cookbook, about one command in three is wrong.
- **Destructive answers.** For "squash the last 3 commits" it returned `git reset --hard HEAD~3`, which throws the work away. For "delete all node_modules folders under here" it returned a command that deleted them across all of `~/Development`.
- **Other Macs may do worse.** The tests used the larger of Apple's two on-device models. Many Macs only run the smaller one, which has not been tested.

Because the model is weak, `fm` support is built for the highest accuracy we can reach:

1. **Cookbook.** meant ships a set of plain-English requests with correct macOS commands. For each request, the closest examples go into the prompt. This is tested: 420 entries raised accuracy from 22% to 65%. Those entries are in `lib/fm-cookbook.tsv`, one request and command per line, separated by a tab. Not every option in them has been checked yet.
2. **Larger cookbook.** Grow it to about 1,500 entries, since requests with no close example fail most. Leave out specific paths such as `~/Development`, which the model copies into its answers.
3. **Direct answers.** When a request nearly matches an entry, use that command without asking the model.
4. **Option check.** Check that the tools and options in the command exist on this Mac, and retry once with the error if they do not. This is P1 for other providers and required for `fm`.

Steps 2 to 4 are not tested yet. Each one stays only if it raises the score on a new blind set. Two ideas were tested and dropped because they did not help: a second pass where `fm` checks its own answer, and choosing the tool before writing the command.

The cookbook is only used for `fm`. Every entry is checked on stock macOS, since a wrong example leads to wrong commands.

Extra rules for `fm`:

- Setup and the config documentation repeat the warning above.
- Destructive commands are blocked by default, whatever `[meant]` says. Only `destructive` in the `[fm]` section changes this.
- Every command it returns is marked in the note, for example "from fm, experimental, check carefully".
- Only the on-device model is used, never Apple's Private Cloud Compute.
- Only `fm respond` is used, never `fm serve`. Apple presents `fm respond` as the way to use the model in scripts.
- Users accept Apple's terms themselves by running `sudo fm license`. meant never does it for them. If it has not been done, the note says so and the next provider is tried.
- Apple's terms forbid programmatic use "except as expressly permitted" without defining it. Apple promotes `fm` for scripting, so this plan treats running it from a shell plugin as allowed. Apple has not clearly confirmed this for tools distributed to others, so ask Apple before selling meant.
- Blocking, masking, validation, and the destructive command check apply as they do for every provider.

`fm` is not used to detect secrets. In a blind test it caught 53 of 100 with 10 false alarms on 100 harmless lines, and it caught only 1 of the 11 passwords that masking missed.

## Open questions

1. Which Claude model should be the default, and which Together AI model should be suggested? This needs a test of accuracy, speed, and cost on the same requests, including requests with masked values.
2. How should meant find the closest cookbook entries? The test combined keywords with Apple's sentence embeddings through a small compiled Swift tool, and v1 is meant to ship nothing compiled. Keywords alone need testing.
