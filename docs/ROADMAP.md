# Roadmap

The first release only supports macOS and Apple's `fm`. This page holds the plans for what comes after it, so the other docs can describe the first release alone. None of it is built.

See the [product requirements](PRD.md) for the first release.

## Other providers

A provider is a service that runs the AI model. Later versions will also support hosted ones, starting with Anthropic and Together AI. `fm` stays, and works without any setup.

Users choose which providers to use and in what order. Using a hosted provider must always be the user's choice, because it sends their text to another company.

### Settings for providers

Hosted providers will be built in, so they work once their API key is set:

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

If a provider times out, returns an error or gives an unusable answer, the next one is tried. The note tells you when a provider other than your first choice answered. See [what counts as a failure](#when-a-provider-fails).

### Planned settings and their defaults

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

### Treating providers equally

Support every built-in provider equally, including ones added later. Give each the same features, testing and documentation. When a doc, message or example shows how to set one up, show all of them in the same way, such as one row each in a table. Don't present any of them as the main choice or as an alternative to another.

Make adding a provider easy. It should need only its default settings, its API key format on the block list, and a test of its default model. If it needs more than that, look for a way to do it that works for every provider.

One has to come first in the default order. That order is only a default, so always say that users can change it.

### When a provider fails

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

#### When no provider has an API key

Skip a provider that needs an API key and has none. What happens next depends on the list:

| Providers in the list | What happens |
| --- | --- |
| None has a key, and all need one | The line runs as typed, as if meant.sh were not installed. |
| None has a key, but `fm` is in the list | `fm` is used, with its usual warnings and rules. |
| None has a key, but a server that needs no key is in the list | That server is used. |

Never use `fm` only because a key is missing. The user has to add it to the list.

A key that is set but rejected is a failure, not a missing key. Try the next provider, and leave the line in the prompt if none works. Do the same if `fm` is in the list but cannot run.

### What to ask before sending anything

The first time a line would be sent to a hosted provider, show a note that names every provider that could be used and says that masking can miss secrets. Those are the providers in the list that have a key or don't need one. Send nothing unless the user presses `y`. Esc or `n` cancels and leaves the line in the prompt. The user can always try again by pressing Enter.

For example:

```text
$ show me the last 5 commits
  Plain English is sent to anthropic to get a command. Secrets are hidden
  first, but some can be missed. Press y to allow, Esc to cancel
```

Remember the answer. Ask again only when another provider could be used, such as after the user sets a second key, or when a `base_url` changes. Keep the answer out of `config.ini`, because people share that file between computers and with each other.

### Local and remote providers

Hosted providers are remote. See [Local and remote providers](TRD.md#local-and-remote-providers) for what that changes.

Later versions may also support other models that run on the user's computer. A provider the user adds counts as remote, even if its address is on the same computer, unless they say otherwise:

```ini
[my-local-model]
format = openai
base_url = http://localhost:11434/v1
model = some-model
location = local
```

### What is sent to a remote provider

Send only lines that meant.sh cannot handle on the user's computer. Each request contains:

- the line, after blocking and masking
- whether the user is on macOS or Linux, and that the shell is zsh
- fixed instructions that are the same for everyone

Never send anything else. That includes [project facts](TRD.md#project-facts), the current folder, file names, shell history, environment variables, installed tools, command output and error messages.

Every provider gets the same masked text, so trying a second one never reveals more.

Asking again also sends the command that was wrong, with hidden values still masked, and either its exit status or the name of the option that does not exist. It never sends the error output that a local provider gets, because that output is not masked.

Keep API keys in the block list for every supported provider.

### Calling hosted providers

There is no official Anthropic SDK for zsh or Perl, so call the HTTP APIs directly. Send a fixed API version.

When `workspace_id` is set for Anthropic, send it in the `anthropic-workspace-id` header.

Never put API keys, requests, or restored values in process arguments, and never write them to disk. Pass them through pipes. Don't use zsh here-strings (`<<<`) for them, because they write a temporary file.

Run `curl` with `-q` as its first option so it ignores the user's `.curlrc`.

### Open questions about providers

1. Which Claude model should be the default, and which Together AI model should be suggested? This needs a test of accuracy, speed, and cost on the same requests, including requests with masked values.
2. How does `fm` fit in once hosted providers exist? The default order, and the rules above about using `fm` only when the user lists it, were written when `fm` was an optional extra. Now it is the main provider, so they need another look. People who use only `fm` must not have their text sent anywhere after an update.

## Other ways to install

The first release only supports Homebrew, which most Mac developers have. These matter more once meant.sh runs on Linux, where fewer people use it.

Never require Oh My Zsh or any other plugin manager. It would shut out people who don't use one, and meant.sh has no need for it.

### Oh My Zsh

The folder must be called `meant`, or Oh My Zsh won't find the plugin:

```sh
git clone https://github.com/meant-sh/meant.git "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/meant"
```

Then add `meant` to the `plugins=(...)` line in `~/.zshrc`. See [Working with plugin managers](TRD.md#working-with-plugin-managers) for the conflicts to handle.

### Another plugin manager or none

Most zsh plugin managers can load `meant-sh/meant` directly. To install it by hand:

```sh
git clone https://github.com/meant-sh/meant.git ~/.local/share/meant
echo 'source ~/.local/share/meant/meant.plugin.zsh' >> ~/.zshrc
```

## Linux

Later versions should work on Linux wherever zsh does, including inside WSL on Windows. `fm` only works on macOS, so this needs another provider first.

- Tell users which packages to install, with a command they can copy for each common distribution.
- Every feature must work on both, except a provider that only exists on one platform. `fm` only works on macOS.
- Suggest commands that work on the user's system. macOS and Linux often need different options for the same tool. For example, `sed -i ''` is right on macOS and `sed -i` is right on Linux.
- Tell the model whether the user is on macOS or Linux. Don't send the Linux distribution or any version in v1.
- If `fm` is in the list on Linux, skip it and say so in the note.

Linux distributions often leave out tools that macOS includes, so check for them and say what is missing:

- zsh is usually not installed by default.
- `curl` is missing from some minimal installs.
- Perl is often installed without all of its core modules. `lib/mask.pl` needs `JSON::PP`, which some distributions put in a separate package.
- The word list at `/usr/share/dict/words` is usually an optional package, called `wamerican` on Debian and Ubuntu or `words` on Fedora.

```sh
# Debian, Ubuntu, and Ubuntu in WSL
sudo apt install zsh curl perl wamerican

# Fedora
sudo dnf install zsh curl perl words
```

Don't make packages for Linux distributions at first, such as `.deb` files or an AUR package. Homebrew, Oh My Zsh and `git clone` all work on Linux.

These parts depend on the platform and have only been tried on macOS:

- Masking depends on the system's word list, which differs between systems. A longer list hides less, because more words count as ordinary. Run the masking test with the list from each supported system, and don't assume the macOS score applies to the others.
- The destructive check needs commands from both platforms, such as `diskutil eraseDisk` on macOS and `wipefs` on Linux. It also has to know that the same option can mean different things on each.
- The request sent to the model has to name the right platform.

Run every test on both. The command requests in `tests/commands` only have answers for macOS, so write a Linux set before judging a model.

## Proposed features that are not decided

These were proposed on Dec 23, 2026. The owner has not approved any of them, and none is built. Each one says what to decide before building it.

Proposals with a major change, such as a different model or a new way to check answers, are not here. They have pages in the experiment log under [Not tested yet](experiments/README.md#not-tested-yet).

### Show what a destructive command would do

Before the user presses `y`, show what the command would change. Many destructive commands have a read-only form that can be worked out without a model:

| Command | Read-only form |
| --- | --- |
| `find … -delete` | The same `find` without `-delete` |
| `rm` | A list of the files, with a count and a total size |
| `rsync`, `git clean`, `git push` | The same command with its dry-run option |
| `sed -i` | A diff of the file before and after |

The [Trash replacement](TRD.md#using-the-trash-instead-of-rm) already says how many files match. This extends that note to more commands.

Decide first whether meant.sh may run the read-only form without showing it. The [product requirements](PRD.md#goals-and-non-goals) say never to run a command the user has not seen. Showing the read-only form as its own suggestion would keep that rule and cost one more Enter.

### Explain a suggestion from the tool's manual

While a suggestion waits, a key shows each option in the command beside the sentence that the tool's manual page gives for it.

A one-line description written by `fm` was tested and dropped, because about 3 in 10 said something false. See [raising its accuracy](TRD.md#raising-its-accuracy). Text copied from the manual can't be made up by a model. It can still be shown beside the wrong option if the manual is read badly, so test the lookup on commands a separate agent wrote.

Decide first which key opens it, and what to show for a tool with no manual page. Explain mode is a [P2 item](PRD.md#functional-requirements) today, and it assumes a stronger model. This would not need one.

### Give the model the names of the user's aliases and functions

When words in the request match the name of an alias or function the user defined, add that name to what a local provider sees. "Deploy staging" could then find the user's own `deploy_staging`. The typo fix already knows these names. The model does not.

Send names only, never what an alias or function contains, as [project facts](TRD.md#project-facts) do. Decide first whether [what the model sees](PRD.md#what-the-model-sees) may include them. Never send them to a remote provider without deciding that separately. Project facts lowered the score when they were used too often, so score this on a blind set with requests that are not about the user's own commands.

### A cookbook that a team keeps in its repo

Let a project hold a file of its own requests and commands, such as "run the migration" with the command the team really uses. Everyone who clones the repo gets the same answers.

meant.sh reads its config only from the home folder, because a downloaded project could otherwise change how it behaves. See [what the model sees](PRD.md#what-the-model-sees). A project cookbook has the same risk, and a worse one, because its commands steer what the model suggests. Decide first whether an approval step is enough: meant.sh would show the entries, use them only after the user approves that repo, and ask again whenever the file changes.

### Follow-up requests

Let a request refer to the one before it, as in `"same but only today"`. The model would get the last request and the command meant.sh suggested for it.

meant.sh already keeps that pair for [a retry](TRD.md#keeping-error-output-for-a-retry). Decide first whether the model may see it for a new request, how long it is kept, and how meant.sh tells a follow-up from a request that stands alone. Never give it shell history for this.

### More cookbook entries from tldr-pages

The [tldr-pages](https://github.com/tldr-pages/tldr) project holds short examples for thousands of commands, written and reviewed by people, with a separate set for macOS. Turning them into cookbook entries could cover tools where the cookbook is thin.

Decide first whether its license allows this and what credit it requires. Check every entry on stock macOS before adding it, as [raising its accuracy](TRD.md#raising-its-accuracy) requires. Keep the entries only if the score rises on a new blind set that the entries' author has not seen.
