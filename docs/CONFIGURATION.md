# Configuring meant.sh

You don't need a config file to use a built-in provider. Read this page when you want to change how meant.sh behaves.

## Asking for help only when you want it

By default, meant.sh looks at every line when you press Enter. To make it act only when you ask, turn that off:

```ini
[meant]
automatic = off
```

Then start a line with `meant` to ask for a command:

```sh
meant show me the last 5 commits
```

Lines without it run as typed, including typos. `/meant` works too.

You can use the prefix with `automatic = on` as well. It asks the model even if the line looks like a real command.

## Choosing providers

A provider is a service that runs the AI model. These are built in, so they work without a config file. Set the API key for the one you use:

| Provider | Variable |
| --- | --- |
| Anthropic | `ANTHROPIC_API_KEY` |
| Together AI | `TOGETHER_API_KEY` |

If you set more than one, meant.sh tries them in the order above and moves on when one fails. A provider without a key is skipped.

To change the order or anything else, create `~/.config/meant/config.ini`. Only include the settings you want to change. For example, this asks Together AI first:

```ini
[meant]
providers = together, anthropic
```

meant.sh tries the providers in the order you list them, one at a time. To stop using one, leave it out of the list. A provider that isn't in the list is never used, even if it has its own section.

If a provider times out, returns an error or gives an unusable answer, the next one is tried. The note tells you when a provider other than your first choice answered. See [what counts as a failure](PRD.md#when-a-provider-fails).

### All settings and their defaults

```ini
[meant]
providers = anthropic, together
automatic = on
destructive = confirm
; total_timeout: not set

[anthropic]
format = anthropic
base_url = https://api.anthropic.com/v1
api_key_env = ANTHROPIC_API_KEY
timeout = 10
; workspace_id: not set
; model: to be chosen by testing

[together]
format = openai
base_url = https://api.together.ai/v1
api_key_env = TOGETHER_API_KEY
timeout = 10
; model: to be chosen by testing

[fm]
format = fm
timeout = 10
destructive = block
```

`timeout` is how many seconds to wait for that provider before trying the next one. Providers you add yourself also get 10 seconds unless you set it.

There is no limit on the whole request by default. To add one, set `total_timeout` in the `[meant]` section, also in seconds. You can always press Ctrl-C to stop waiting.

Set `workspace_id` if your Anthropic key belongs to a whole organization and not to one workspace. Anthropic rejects requests made with these keys without it. The ID isn't a secret, so it can go in the file.

To use a different list for one session, set the `MEANT_PROVIDERS` variable.

### Adding your own provider

Give it a section with `format`, `base_url` and `model`, then add its name to the list:

```ini
[meant]
providers = anthropic, together, work

[work]
format = openai
base_url = https://llm.example.com/v1
model = some-model
api_key_env = WORK_LLM_KEY
```

`format` is the style of API the service uses, either `anthropic` or `openai`. `base_url` must use HTTPS, except for a server on your own computer. Leave out `api_key_env` if the server doesn't need a key.

### Keeping API keys out of the file

Don't put a key in the config file. These files often end up in public dotfiles repos. Use one of these settings instead:

- `api_key_env` names the variable that holds the key.
- `api_key_command` runs a command that prints the key. Use it with a password manager, the macOS Keychain or a Linux keyring.

### If something isn't set up or fails

If none of your providers has an API key, lines meant.sh can't handle on your computer run as typed, as if it weren't installed. Valid commands and typo fixes keep working. A listed provider that needs no key, such as `fm`, is used instead.

If every provider fails, nothing runs. Your line stays in the prompt with a note saying why. Press Enter again to run it as typed.

A mistake in the provider settings also leaves your line in the prompt, with a note saying what is wrong.

## Changing what happens to destructive commands

meant.sh tries to detect commands that delete files or throw away work. Detection is best effort. It can't see what a script, a `make` target or an `npm` script does, and it doesn't know every command that affects a remote system. It doesn't check commands you type yourself.

The check gives every suggestion one of three results:

| Result | Examples | To run it |
| --- | --- | --- |
| Looks read-only | `ls`, `git log`, `grep`, `df` | Enter |
| Detected as destructive | `rm`, `git reset --hard`, `dd`, `mkfs`, `find -delete`, `git push --force` | `y`, unless you change the setting below |
| Not sure | `npm run clean`, `./deploy.sh`, anything meant.sh doesn't recognize | Enter, with a note such as "may change things". If your request seemed to ask for something to be deleted, `y`. |

See [how the check works](TRD.md#checking-for-destructive-commands).

Set `destructive` in the config file. It only affects commands that were detected, so even `block` can let a destructive command through.

| Value | What happens to a suggestion detected as destructive |
| --- | --- |
| `block` | It isn't put in the prompt. Your line stays, with a note saying what was blocked and why. |
| `confirm` (default) | It's shown with a warning, and only `y` runs it. |
| `allow` | It's shown with a warning, and Enter runs it. |

You can also set `destructive` for one provider. meant.sh uses the first of these that is set:

1. `destructive` in the section of the provider that wrote the command.
2. The provider's built-in default. Only `fm` has one, and it is `block`.
3. `destructive` in the `[meant]` section.
4. `confirm`.

This means `destructive = allow` in `[meant]` doesn't loosen `fm`. Only the `[fm]` section can. Typo fixes don't come from a provider, so they use the `[meant]` value.

If the value isn't `block`, `confirm` or `allow`, meant.sh ignores it and tells you in the note.

## Using fm (experimental)

> [!WARNING]
> `fm` support is experimental and can be dangerous. The model often returns wrong commands, and some of them are destructive: they can delete files or throw away work that cannot be recovered. Read every command carefully before running it. If that is not acceptable, do not use `fm`.

`fm` is the command for Apple's on-device model. It only works on a Mac with macOS 27 or later. It doesn't need an API key, and your requests stay on your Mac.

meant.sh never uses `fm` unless you add it to the list:

```ini
[meant]
providers = anthropic, together, fm
```

Before you use it, run `sudo fm license` to read and accept Apple's terms. meant.sh never does this for you.

Commands from `fm` that are detected as destructive are blocked by default. Detection is best effort and not perfect, so a destructive command can still get through. Every command `fm` writes is marked in the note, for example "from fm, experimental, check carefully".

See [how accurate it was in tests](TRD.md#why-it-stays-experimental).
