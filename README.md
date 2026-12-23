# meant.sh

Fix typos and write shell commands in plain English, right at your zsh prompt.

```text
$ gti status
$ git status

$ show me the last 5 commits
$ git log --oneline -n 5
  Enter to run, Esc to cancel
```

Press Enter as you always do. If the line isn't a valid command, meant.sh replaces it with the one you meant and waits for you to confirm.

- There is no prefix to type and no hotkey to remember.
- It works in any terminal app.
- Valid commands run as fast as they did before.
- You don't need an account or an API key. It uses the AI model that comes with macOS 27.
- Nothing you type leaves your Mac, and it works offline.

> [!NOTE]
> This is an early version. About 3 in 10 suggestions were wrong [in our tests](docs/TRD.md#how-accurate-it-is).

## Install

You need macOS 27 or later.

```sh
brew install meant-sh/tap/meant
```

Add the `source` line it prints to your `~/.zshrc`.

Then accept Apple's terms for the model and open a new terminal:

```sh
sudo fm license
```

## Use

Type a command, a typo or plain English, then press Enter. A line turns cyan while you type it if Enter will [send it to the model](docs/CONFIGURATION.md#seeing-what-enter-will-do).

When meant.sh suggests a command:

| Press | To |
| --- | --- |
| Enter | Run it |
| Esc | Cancel and get your text back |
| Any other key | Edit it first |

If the model suggests a command detected as destructive, such as `git reset --hard`, it's blocked. For a simple `rm`, meant.sh offers to move the files to the Trash instead. If a fixed typo is, you have to type `y` to run it. You can [change both](docs/CONFIGURATION.md#changing-what-happens-to-destructive-commands).

If a suggestion uses a tool that is not installed, such as `pandoc`, the note says so before you run it.

If a suggestion fails, press Enter to ask for another one. The model is told what the failed command printed as an error. See [Trying again after a suggestion fails](docs/CONFIGURATION.md#trying-again-after-a-suggestion-fails).

To change how meant.sh works, run `meant settings`.

To skip meant.sh for one line, start the line with `\`.

To make sure a line goes to the model, put it in double quotes, as in `"what changed today"`. Without the quotes, that line runs the `what` command. See [Asking for a command outright](docs/CONFIGURATION.md#asking-for-a-command-outright).

If you'd rather ask for help than have meant.sh check every line, [turn off automatic help](docs/CONFIGURATION.md#asking-for-help-only-when-you-want-it) and put a line in double quotes or start it with `meant` when you want a command. You can also [choose a shorter word](docs/CONFIGURATION.md#using-your-own-prefix), such as `m`.

> [!IMPORTANT]
> Read every command before you run it. The model makes mistakes, and meant.sh can't detect every destructive command. See [how accurate it is](docs/TRD.md#how-accurate-it-is).

## Privacy

Everything happens on your Mac. Valid commands and simple typos never reach the model, and the model itself runs on your Mac through Apple's `fm` command.

## Learn more

- [Configuration](docs/CONFIGURATION.md): change when meant.sh helps and how it handles destructive commands
- [Product requirements](docs/PRD.md): what meant.sh does and what is planned
- [Technical requirements](docs/TRD.md): how it works inside
- [Experiment log](docs/experiments/README.md): past approaches, evidence, and revisit guidance
- [Roadmap](docs/ROADMAP.md): plans for Linux and other AI models
- [Developing meant.sh](docs/DEVELOPING.md): run it from a clone, change it and test it
