# meant.sh

Type what you want at your zsh prompt and press Enter. If you made a typo or wrote plain English, meant.sh replaces the line with the command you meant and waits for you to confirm it.

```text
$ show me the last 5 commits          [Enter]
$ git log --oneline -n 5
  Enter to run, Esc to cancel. Was: show me the last 5 commits
```

It is a zsh plugin for macOS and Linux, and it works in any terminal app. On Windows, use it inside WSL. There is no prefix to type and no hotkey to remember.

> **Status:** meant.sh is still being planned. There is nothing to install yet. This page describes how the first version will work.

## What you need

On either platform, you need an API key for a [provider](#choosing-providers).

### macOS

You need macOS 27 or later. It already includes everything else meant.sh uses.

### Linux

You need zsh, `curl`, Perl and a system word list at `/usr/share/dict/words`. Some of these may not be installed yet.

On Debian or Ubuntu, including Ubuntu in WSL:

```sh
sudo apt install zsh curl perl wamerican
```

On Fedora:

```sh
sudo dnf install zsh curl perl words
```

On other distributions, look for a package called `words` or one that provides `/usr/share/dict/words`.

## Installing

These steps will work once the first version is released. meant.sh doesn't need Oh My Zsh or any other plugin manager.

### With Oh My Zsh

This works on macOS and Linux.

1. Clone the repo into a folder called `meant`. Oh My Zsh won't find the plugin under any other name.

   ```sh
   git clone https://github.com/meant-sh/meant.git "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/meant"
   ```

2. Add `meant` to the plugins in your `~/.zshrc`:

   ```sh
   plugins=(git meant)
   ```

3. Open a new terminal window.

If your `~/.zshrc` sets `ENABLE_CORRECTION="true"`, remove that line. It turns on zsh's own typo correction, which asks about the same mistakes meant.sh fixes.

### With Homebrew

This works on macOS and Linux:

```sh
brew install meant-sh/tap/meant
```

Then add the `source` line it prints to your `~/.zshrc`.

### With another plugin manager or none

Most zsh plugin managers can load meant.sh from its GitHub address, `meant-sh/meant`.

To install it by hand, clone the repo and load it from your `~/.zshrc`:

```sh
git clone https://github.com/meant-sh/meant.git ~/.local/share/meant
echo 'source ~/.local/share/meant/meant.plugin.zsh' >> ~/.zshrc
```

### The first time you use it

Set your API key in your `~/.zshrc` or wherever you keep your variables. See [Keeping API keys out of the file](#keeping-api-keys-out-of-the-file).

The first time you type plain English, meant.sh asks before it sends anything:

```text
$ show me the last 5 commits
  Plain English is sent to anthropic to get a command. Secrets are hidden
  first, but some can be missed. Press y to allow, Esc to cancel
```

The note names every provider you have set up. meant.sh asks again only when you add another one or change the address of one.

## What happens when you press Enter

| You type | What happens |
| --- | --- |
| `git status` | It's a valid command, so it runs right away. |
| `gti status` | The line becomes `git status`. Simple typos are fixed on your computer. |
| `show the 10 largest files here` | An AI model writes the command, and you confirm it. |
| `make a folder called x` | It starts with a real command but reads as English, so the model writes the command. |
| `\make a folder called x` | A line that starts with `\` always runs as typed. |

Valid commands run as fast as they do without meant.sh, and they are never sent anywhere.

## Running or canceling a suggestion

meant.sh never runs a command you haven't seen. When it changes your line, press one of these keys:

- Enter runs the command.
- Esc cancels it and brings back what you typed.
- Any other key edits the command. If you change a suggestion, it is checked for destructive commands again before it runs.

A note under the prompt shows the keys and your original line. The usual zsh undo key also brings your text back.

While you wait for a model, a small spinner next to your line shows which provider meant.sh is asking:

```text
$ show me the last 5 commits  ⠹ anthropic
```

Press Ctrl-C to stop waiting and keep your line. After a few seconds, the spinner also shows how long you've waited and reminds you of that key. If a provider fails and you have listed another, it shows both:

```text
$ show me the last 5 commits  ⠹ together · anthropic timed out
```

## Destructive commands

Some commands delete files or throw away work. meant.sh tries to detect these before it shows you a suggestion.

**Detection is best effort. It will miss some destructive commands, so read every command before you run it.** It can't see what a script, a `make` target or an `npm` script does, and it doesn't know every command that affects a remote system. It doesn't check commands you type yourself.

When meant.sh detects a destructive command, Enter does nothing. You have to type `y`:

```text
$ git reset --hard HEAD~3
  DESTRUCTIVE: throws away commits and changes. Type y to run, Esc to cancel
```

The check gives every suggestion one of three results:

| Result | Examples | To run it |
| --- | --- | --- |
| Looks read-only | `ls`, `git log`, `grep`, `df` | Enter |
| Detected as destructive | `rm`, `git reset --hard`, `dd`, `mkfs`, `find -delete`, `git push --force` | `y`, unless you change the setting below |
| Not sure | `npm run clean`, `./deploy.sh`, anything meant.sh doesn't recognize | Enter, with a note such as "may change things" |

See [how the check works](docs/TRD.md#checking-for-destructive-commands).

### Changing what happens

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

## Choosing providers

A provider is a service that runs the AI model. meant.sh supports Anthropic and Together AI without a config file. Set the API key for the one you use:

| Provider | Variable |
| --- | --- |
| Anthropic | `ANTHROPIC_API_KEY` |
| Together AI | `TOGETHER_API_KEY` |

If you set both, meant.sh asks Anthropic first and uses Together AI when Anthropic fails. A provider without a key is skipped.

To change the order or anything else, create `~/.config/meant/config.ini`. Only include the settings you want to change. For example, this asks Together AI first:

```ini
[meant]
providers = together, anthropic
```

meant.sh tries the providers in the order you list them, one at a time. To stop using one, leave it out of the list. A provider that isn't in the list is never used, even if it has its own section.

If a provider times out, returns an error or gives an unusable answer, the next one is tried. The note tells you when a provider other than your first choice answered. See [what counts as a failure](docs/PRD.md#when-a-provider-fails).

### All settings and their defaults

```ini
[meant]
providers = anthropic, together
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

## Privacy

Only lines that meant.sh can't handle on your computer are sent to a provider. Each request contains:

- your line, after the checks below
- whether you use macOS or Linux, and that your shell is zsh
- fixed instructions that are the same for everyone

Nothing else is sent. That includes your current folder, file names, shell history, environment variables, installed tools, command output and error messages.

Your line goes through two checks first:

1. If it contains a credential in a format meant.sh recognizes, such as an Anthropic, AWS, GitHub or Stripe key, nothing is sent. Your line stays in the prompt with a note saying why.
2. Any other value that looks sensitive is replaced with a placeholder. `extract payroll.zip, the password is Winter2026!` is sent as `extract payroll.zip, the password is VALUE_1`. The real value stays on your computer and is put back into the command afterward.

Don't rely on this to catch everything. It is most likely to miss a password made of ordinary words, as in `protect it with hazelnut`. See the [test results](docs/TRD.md#test-results).

You can't turn these checks off. Every provider gets the same text, so trying a second one never reveals more.

## Experimental: fm

> **Warning:** `fm` support is experimental and can be dangerous. The model often returns wrong commands, and some of them are destructive: they can delete files or throw away work that cannot be recovered. Read every command carefully before running it. If that is not acceptable, do not use `fm`.

`fm` is the command for Apple's on-device model. It only works on a Mac with macOS 27 or later. It doesn't need an API key, and your requests stay on your Mac.

meant.sh never uses `fm` unless you add it to the list:

```ini
[meant]
providers = anthropic, together, fm
```

Before you use it, run `sudo fm license` to read and accept Apple's terms. meant.sh never does this for you.

Commands from `fm` that are detected as destructive are blocked by default. Detection is best effort and not perfect, so a destructive command can still get through. Every command `fm` writes is marked in the note, for example "from fm, experimental, check carefully".

See [how accurate it was in tests](docs/TRD.md#why-it-stays-experimental).

## More documentation

- `docs/PRD.md` lists what meant.sh must do and what is planned for later.
- `docs/TRD.md` explains how it works inside and why.
- `tests/README.md` explains how to run the tests.
