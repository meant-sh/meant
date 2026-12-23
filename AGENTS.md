# Working on meant.sh

## Agent rules

The [`.agents/rules/`](.agents/rules/) directory contains task- and path-specific instructions. Coding agents must consult this index before starting a task. Read and always enforce every rule whose frontmatter `paths` matches any file you will create, edit, or review.

Keep this index in sync when adding, removing, or renaming a rule.

| Rule | Read when |
| --- | --- |
| [AGENTS.md guidance](.agents/rules/agents-md.md) | Creating, editing, or reviewing any `AGENTS.md`. |
| [Writing documentation](.agents/rules/writing-docs.md) | Writing or editing any Markdown file, including docs, rules, skills, `AGENTS.md`, and `CLAUDE.md`. |
| [Recording experiments](.agents/rules/recording-experiments.md) | Proposing, planning, repeating, running, reviewing, or recording an experiment with a major change, or working on `docs/experiments/**/*.md`. Not for building an ordinary feature. |

## Before you try a new approach or improvement

Check the [experiment log](docs/experiments/README.md) first. Do this even for an idea you wouldn't call an experiment, such as a new check, prompt, or matching method. Many ideas that sound promising were already tested and dropped.

Checking the log is not the same as adding to it. Add a record only for an experiment with a major change, such as a different model or a new way to check or retry answers. Don't add one for an ordinary feature, even if you scored it on a blind set. Put that feature's rule and score in the [technical requirements](docs/TRD.md).

If a record covers your idea, tell the owner what it found. Don't try the idea again unless one of the record's revisit conditions is met.

## When you choose between correct and fast

Choose correct. A wrong command can delete someone's work, and that is worse than waiting a little longer for the right one.

Where there is a choice of model for writing commands, use the most intelligent one. Don't switch to a smaller or cheaper model, or lower its reasoning effort, only to save time or money. Do it only if a test shows the commands are just as good.

It still has to feel quick enough to use at a prompt. Look for speed in places that don't affect the answer. If a better answer needs a longer timeout, suggest changing the timeout.

## When you write code

Write it for a person to read and understand first. People will want to check what a tool that handles their shell does, and zsh and Perl both get cryptic fast.

- Choose the clear way over the short or clever way. Take the faster way only where speed matters to the user, such as on every Enter, and say so in a comment.
- Give each function one job and a name that says what it does.
- Explain any zsh expansion flags, glob qualifiers or long regular expressions in a comment, because few readers know them by heart.
- Say why in comments when the reason isn't clear from the code.

## When you test a rule or a prompt

Don't trust a score from test cases you wrote yourself. They miss the same things your rule misses, so the score comes out far too high. Have a separate agent write them without seeing the code, the prompt or earlier test sets.

Count harmful mistakes separately from ordinary ones. A change that gets more answers right but deletes files when it's wrong is not an improvement.

## When you run commands

Never run a command that a model wrote as part of a test, except in a throwaway directory after you have read it.

A command that works on your machine can fail on another platform. macOS and Linux tools often share a name but take different options. On a Mac, Homebrew's GNU tools may also come first on your `PATH` and hide the macOS versions. Put `/usr/bin` and `/bin` first when you check a macOS command, and check Linux commands on Linux.

## When you run the tests

Before you start a test that takes more than a few seconds, tell the developer how long it usually takes. See [how long the tests take](tests/README.md#how-long-the-tests-take).

## When you commit

The git history is the changelog, so someone should be able to scan it and see what changed between two versions. Put one change in each commit, and say what changed for the user. Write "Skip providers without a key quietly", not "Update files".

Keep commits atomic and useful on their own. Don't commit an incremental state that has no value by itself. When a requested change is complete and verified, commit it, rebase the branch onto local `main`, and fast-forward `main`. Keep the git history linear; don't create merge commits. Don't leave completed work only in a worktree or feature branch.

Don't commit planning documents or agent process records unless the owner explicitly asks to commit them. Writing a design or plan is not permission to commit it, and neither is a tool or skill's default commit step. Keep artifacts such as design documents, implementation plans, task briefs, review reports, and execution ledgers in ignored local storage.

## When you release a version

Ask the owner before you release. Follow the [release-version skill](.agents/skills/release-version/SKILL.md) for versioning, tests, tagging, Homebrew, and verification.

Never move or reuse a tag after it is pushed, because Homebrew downloads releases by tag. If a release is broken, fix it and release a new PATCH version.
