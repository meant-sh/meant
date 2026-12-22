# Developing meant.sh

This guide is for running meant.sh from a clone and changing it.

You need a Mac with macOS 27 or later.

## Run it from your clone

```sh
git clone https://github.com/meant-sh/meant.git
cd meant
sudo fm license    # once per Mac, to read and accept Apple's terms for fm
```

To try it without changing your setup, start a new shell and load the plugin there. Type `exit` to leave it.

```sh
zsh
source meant.plugin.zsh
```

To use it in every terminal, add this line to the end of your `~/.zshrc`, with the path to your clone:

```sh
source ~/path/to/meant/meant.plugin.zsh
```

If Enter stops working, open a shell with `zsh -f`. It ignores your `~/.zshrc`, so you can remove the line.

## See a change you made

After you change `meant.plugin.zsh` or a `.zsh` file in `lib/`, run `exec zsh`. Sourcing the plugin again does nothing, because it only loads once per shell.

Changes to the Perl scripts, the word lists and the cookbook take effect on the next request.

## Find your way around

Start with the comment at the top of `meant.plugin.zsh`. It says what each file in `lib/` does. When you press Enter:

1. `_meant_accept_line` in `meant.plugin.zsh` takes over from zsh.
2. `lib/classify.zsh` decides whether the line is a command, a typo or plain English.
3. For plain English, `lib/suggest.pl` asks the model for a command and checks its options.
4. `lib/destructive.zsh` checks the suggestion before it's shown.

See the [technical requirements](TRD.md) for the reasons behind each part.

## Try one part on its own

Run these from the root of the repo.

Get a suggestion without the prompt:

```sh
print -rn 'show me the last 5 commits' | lib/suggest.pl
```

See how a line is sorted, as `run`, `typo` or `ask`:

```sh
zsh -fc 'source lib/classify.zsh; _meant_classify "$1" off; print $REPLY' - 'make a folder called x'
```

See the result of the destructive check:

```sh
zsh -fc 'source lib/destructive.zsh; _meant_check_command "$1"; print "$_meant_level: $_meant_reason"' - 'git reset --hard'
```

## Test things that are hard to trigger

To allow destructive suggestions from `fm` after you type `y`, add this to `~/.config/meant/config.ini`:

```ini
[fm]
destructive = confirm
```

To get fixed answers without running a model, use the stand-in for `fm`. Its source lists the words that trigger each answer.

```sh
export MEANT_FM=$PWD/tests/plugin/fake-fm
```

To see what a [remote provider](TRD.md#local-and-remote-providers) would get for a line:

```sh
print -rn 'extract payroll.zip, the password is Winter2026!' | lib/mask.pl
```

To use the whole plugin as if `fm` were remote, set this before you load it:

```sh
export MEANT_TREAT_AS=remote
```

## Before repeating an experiment

Check the [experiment log](experiments/README.md) for past approaches, their evidence, and their revisit conditions. Add a dated record with exact agent, model, provider, and commit provenance. Treat negative results as current evidence, and state the concrete changes that would justify another attempt.

## Before you commit

Run the tests that cover what you changed. See [Tests](../tests/README.md).

Follow the commit and release steps in [AGENTS.md](../AGENTS.md#when-you-commit). They apply to people too.

If you change how something works, update the docs in the same commit.
