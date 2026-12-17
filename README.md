# meant.sh

meant.sh is a zsh plugin that turns a typo or a plain-English request into the command you meant when you press Enter, in any terminal app.

Plain-English requests go to a hosted model, using the user's own API key. The default is Claude through the Anthropic API. Users can configure other providers, such as Together AI, and choose the order to try them in. Before a request leaves the machine, meant.sh blocks recognized credentials and replaces other sensitive-looking values with placeholders. Valid commands and simple typos are handled locally and never sent.

meant.sh is still being planned. There is nothing to install yet, and this page describes how v1 will work.

See `docs/PRD.md` for the product requirements and `docs/TRD.md` for how meant.sh works inside.

## Running or canceling a suggestion

Whenever meant.sh changes a line, the new command sits in the prompt until the user confirms it:

```text
$ show me the last 5 commits          [Enter]
$ git log --oneline -n 5
  Enter to run, Esc to cancel. Was: show me the last 5 commits
```

- **Enter** runs the command.
- **Esc** cancels and brings back the original text. Nothing runs.
- **Any other key** edits the command as usual. Enter then handles the edited line from the start. If it began as a suggestion from meant.sh, it is checked for destructive commands again.

By default, a command that meant.sh knows is destructive needs `y` instead, so pressing Enter twice out of habit cannot run it. See [Destructive commands](#destructive-commands).

```text
$ git reset --hard HEAD~3
  DESTRUCTIVE: throws away commits and changes. Type y to run, Esc to cancel
```

To skip meant.sh for one line, start it with `\`. The line runs as typed.

## Destructive commands

meant.sh checks the text of every command it suggests, including typo fixes, before showing it:

| Result | Examples | What the user sees |
| --- | --- | --- |
| Read-only | `ls`, `git log`, `grep`, `df` | Enter to run. |
| Destructive | `rm`, `git reset --hard`, `dd`, `mkfs`, `find -delete`, `git push --force` | Depends on the `destructive` setting. By default, a warning that says what it does, and `y` to run. |
| Not sure | `npm run clean`, `./deploy.sh`, anything not on either list | Enter to run, with a note such as "may change things". |

Anything meant.sh does not recognize is "not sure", never read-only. See [how the check works](docs/TRD.md#checking-for-destructive-commands).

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

`allow` removes the extra step, not the confirmation. meant.sh never runs a command the user has not seen.

A provider section can set its own value, which wins over the one in `[meant]`. These are the defaults:

```ini
[meant]
destructive = confirm

[fm]
destructive = block
```

For each command, meant.sh uses the first of these that is set:

1. `destructive` in the section of the provider that wrote the command.
2. The provider's built-in default. Only `fm` has one, and it is `block`.
3. `destructive` in `[meant]`.
4. `confirm`.

So `destructive = allow` in `[meant]` does not loosen `fm`. Only the `[fm]` section can. After a fallback, the setting of the provider that answered applies. Typo fixes do not come from a provider, so they use the `[meant]` value.

A value that is not one of the three is ignored, as if it were not set, and the note says so.

None of these modes affects commands the user types themselves, or commands that are "not sure". `block` is not a guarantee, because the check can miss things.

This cannot catch everything. meant.sh cannot see what a script, a `make` target, or an `npm` script does, and it cannot know every command that affects a remote system. The documentation must say so.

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

Anthropic keys that belong to a whole organization, not to one workspace, need `workspace_id` in the `[anthropic]` section. Without it, Anthropic rejects requests made with these keys. The ID is not a secret, so it can be in the file.

Only the settings that differ from the defaults need to be in the file. To use Together AI when Anthropic fails, this is the whole file:

```ini
[meant]
providers = anthropic, together
```

A service that meant.sh does not know needs its own section and a place in the list:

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

`format` is the API style, either `anthropic` or `openai`. Only the built-in `fm` provider uses `fm`. A provider that meant.sh does not know needs `format`, `base_url`, and `model`. The key settings can be left out for a server that does not need one.

**Order.** meant.sh tries only the providers in `providers`, one at a time, in that order. Listing a provider is how the user agrees to send requests to it. A section on its own does nothing until its name is in the list.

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
| None has a key, and all need one | The line runs as typed, as if meant.sh were not installed. |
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

Only lines that meant.sh cannot handle locally are sent to a provider. Each request contains:

- the line, after blocking and masking
- the fact that the user is on macOS and uses zsh
- fixed instructions that are the same for everyone

Nothing else is sent in v1: not the current folder, file names, shell history, environment variables, installed tools, command output, or error messages. The cost is that the model cannot use them, so some requests get a more general command.

Two features planned for later stay within this. The one-key fix sends only the failed command, not its output. The retry after an option check also sends back the model's own command, still masked, and the name of the tool or option that does not exist.

Each line goes through two steps before it is sent:

1. **Block.** If the line contains a credential in a recognized format, such as an Anthropic, AWS, GitHub, or Stripe key, nothing is sent.
2. **Mask.** Any other value that looks sensitive becomes `VALUE_1`, `VALUE_2`, and so on. The real values stay on the machine and go back into the command after the model replies.

Masking does not catch everything. It is most likely to miss a password made of ordinary words, as in `protect it with hazelnut`. See the [test results](docs/TRD.md#test-results).

## Experimental: fm

> **Warning:** `fm` support is experimental and can be dangerous. The model often returns wrong commands, and some of them are destructive: they can delete files or throw away work that cannot be recovered. Read every command carefully before running it. If that is not acceptable, do not use `fm`.

`fm` is the command for Apple's on-device model. It needs macOS 27 or later. It needs no API key, and requests stay on the Mac. It is never used unless the user adds it to the list:

```ini
[meant]
providers = anthropic, fm
```

See [why it stays experimental](docs/TRD.md#why-it-stays-experimental) for test results, and [how its accuracy is raised](docs/TRD.md#raising-its-accuracy).

Extra rules for `fm`:

- Setup and the config documentation repeat the warning above.
- Destructive commands are blocked by default, whatever `[meant]` says. Only `destructive` in the `[fm]` section changes this.
- Every command it returns is marked in the note, for example "from fm, experimental, check carefully".
- Only the on-device model is used, never Apple's Private Cloud Compute.
- Users accept Apple's terms themselves by running `sudo fm license`. meant.sh never does it for them. If it has not been done, the note says so and the next provider is tried.
- Blocking, masking, validation, and the destructive command check apply as they do for every provider.
