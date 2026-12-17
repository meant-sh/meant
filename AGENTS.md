# Working on meant.sh

This file only covers what the other docs don't make obvious. Read `README.md`, `docs/PRD.md` and `docs/TRD.md` first.

## When you choose between correct and fast

Choose correct. A wrong command can delete someone's work, and that is worse than waiting a little longer for the right one.

Use the most intelligent model you can for writing commands. Don't switch to a smaller or cheaper model, or lower its reasoning effort, only to save time or money. Do it only if a test shows the commands are just as good.

It still has to feel quick enough to use at a prompt. Look for speed in places that don't affect the answer, like process startup and the size of the request. If a better answer needs a longer timeout, suggest changing the timeout.

This tradeoff is only for lines that go to a model. Valid commands must still run with no noticeable delay.

## Before you write plugin code

The project is still being planned. Don't start building until the owner says to. Updating the docs is fine.

## When you test a rule or a prompt

Don't trust a score from test cases you wrote yourself. Our first secret detector caught 35 of 36 secrets in its author's test, and 58 of 100 in a test written by someone who hadn't seen the rules.

Have a separate agent write the test set without seeing the code, the prompt or earlier test sets. Once you have looked at the results and changed something, write a new set before you report a score.

Count harmful mistakes separately from ordinary ones. A setup that is right more often but deletes files when it's wrong is not better.

## When you run commands

Never run a command that a model wrote as part of a test, except in a throwaway directory after you have read it.

Check commands against the tools that ship with macOS. Homebrew's GNU versions may come first on your `PATH` and accept options that the built-in ones reject. Put the built-in ones first:

```sh
export PATH=/usr/bin:/bin:/usr/sbin:/sbin:$PATH
```

## When you need a fake API key

Generate it when the test runs. Don't commit one that looks real, because GitHub can block the push.
