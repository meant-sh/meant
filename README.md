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
- It works in any terminal app, on macOS, Linux and WSL.
- Valid commands run as fast as they did before.
- You choose the AI provider and bring your own API key.

> [!NOTE]
> meant.sh isn't released yet, and the steps below will work with the first version. There is an early prototype that only supports the [experimental `fm` provider](docs/CONFIGURATION.md#using-fm-experimental) on macOS 27. To try it, see [Developing meant.sh](docs/DEVELOPING.md#run-it-from-your-clone).

## Install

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

<details>
<summary>What you need on Linux</summary>

Install these first:

```sh
# Debian, Ubuntu, and Ubuntu in WSL
sudo apt install zsh curl perl wamerican

# Fedora
sudo dnf install zsh curl perl words
```

On other distributions, look for a package that provides `/usr/share/dict/words`.

</details>

Last, set the API key for your provider in your `~/.zshrc` and open a new terminal:

| Provider | Add this line |
| --- | --- |
| Anthropic | `export ANTHROPIC_API_KEY=your-key` |
| Together AI | `export TOGETHER_API_KEY=your-key` |

You only need one. If you set more than one, meant.sh tries the next when one fails. You can [change the order](docs/CONFIGURATION.md#choosing-providers) or add a provider of your own.

## Use

Type a command, a typo or plain English, then press Enter. When meant.sh suggests a command:

| Press | To |
| --- | --- |
| Enter | Run it |
| Esc | Cancel and get your text back |
| Any other key | Edit it first |

If the command is detected as destructive, such as `rm` or `git reset --hard`, you have to type `y` instead of Enter.

To skip meant.sh for one line, start the line with `\`.

If you'd rather ask for help than have meant.sh check every line, [turn off automatic help](docs/CONFIGURATION.md#asking-for-help-only-when-you-want-it) and start a line with `meant` when you want a command.

> [!IMPORTANT]
> Read every command before you run it. AI models make mistakes, and meant.sh can't detect every destructive command.

## Privacy

Valid commands and simple typos are handled on your computer. Other lines are sent to your provider, along with whether you use macOS or Linux. Nothing else is sent, such as your files, current folder, shell history or command output.

Before sending a line, meant.sh blocks it if it finds an API key, and hides other values that look like secrets. This isn't perfect. A password made of ordinary words can get through. See the [test results](docs/TRD.md#test-results).

meant.sh asks for your permission before it sends anything for the first time.

## Learn more

- [Configuration](docs/CONFIGURATION.md): change providers, models, timeouts and how destructive commands are handled
- [Product requirements](docs/PRD.md): what meant.sh does and what is planned
- [Technical requirements](docs/TRD.md): how it works inside
- [Developing meant.sh](docs/DEVELOPING.md): run it from a clone, change it and test it
