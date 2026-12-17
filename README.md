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
> meant.sh isn't released yet, and the steps below will work with the first version. To try it today, see [Developing meant.sh](docs/DEVELOPING.md#run-it-from-your-clone).

## Install

You need macOS 27 or later.

**Homebrew**

```sh
brew install meant-sh/tap/meant
```

Then add the `source` line it prints to your `~/.zshrc`.

**Oh My Zsh**

```sh
git clone https://github.com/meant-sh/meant.git "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins/meant"
```

Then add `meant` to the `plugins=(...)` line in your `~/.zshrc`.

<details>
<summary>Without a plugin manager</summary>

```sh
git clone https://github.com/meant-sh/meant.git ~/.local/share/meant
echo 'source ~/.local/share/meant/meant.plugin.zsh' >> ~/.zshrc
```

Most other zsh plugin managers can load `meant-sh/meant` directly.

</details>

Last, accept Apple's terms for the model and open a new terminal:

```sh
sudo fm license
```

## Use

Type a command, a typo or plain English, then press Enter. When meant.sh suggests a command:

| Press | To |
| --- | --- |
| Enter | Run it |
| Esc | Cancel and get your text back |
| Any other key | Edit it first |

If the model suggests a command detected as destructive, such as `rm` or `git reset --hard`, it's blocked. If a fixed typo is, you have to type `y` to run it. You can [change both](docs/CONFIGURATION.md#changing-what-happens-to-destructive-commands).

If a suggestion fails, press Enter to ask for another one.

To skip meant.sh for one line, start the line with `\`.

If you'd rather ask for help than have meant.sh check every line, [turn off automatic help](docs/CONFIGURATION.md#asking-for-help-only-when-you-want-it) and start a line with `meant` when you want a command.

> [!IMPORTANT]
> Read every command before you run it. The model makes mistakes, and meant.sh can't detect every destructive command. See [how accurate it is](docs/TRD.md#how-accurate-it-is).

## Privacy

Everything happens on your Mac. Valid commands and simple typos never reach the model, and the model itself runs on your Mac through Apple's `fm` command.

As an extra precaution, a line with an API key in it is never given to the model, and other values that look like secrets are hidden from it.

## Learn more

- [Configuration](docs/CONFIGURATION.md): change when meant.sh helps and how it handles destructive commands
- [Product requirements](docs/PRD.md): what meant.sh does and what is planned
- [Technical requirements](docs/TRD.md): how it works inside
- [Roadmap](docs/ROADMAP.md): plans for Linux and other AI models
- [Developing meant.sh](docs/DEVELOPING.md): run it from a clone, change it and test it
