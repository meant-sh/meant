# Working on meant.sh

## Agent rules

The [`.agents/rules/`](.agents/rules/) directory contains task- and path-specific instructions. Some harnesses, including OpenCode, do not load these rules automatically. Coding agents must consult this index before starting a task. Read and always enforce every rule whose frontmatter `paths` matches any file you will create, edit, or review. Do this even when your harness did not load the rule. [`.claude/rules`](.claude/rules/) is a symlink to the same directory, not a separate ruleset.

Keep this index in sync when adding, removing, or renaming a rule.

| Rule | Read when |
| --- | --- |
| [AGENTS.md and CLAUDE.md guidance](.agents/rules/agents-md.md) | Creating, editing, or reviewing any `AGENTS.md` or `CLAUDE.md`. |
| [Writing documentation](.agents/rules/writing-docs.md) | Writing or editing any Markdown file, including docs, rules, skills, `AGENTS.md`, and `CLAUDE.md`. |
| [Recording experiments](.agents/rules/recording-experiments.md) | Proposing, planning, repeating, running, reviewing, or recording experiments and explorations, or working on `docs/experiments/**/*.md`. |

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

## When you commit

The git history is the changelog, so someone should be able to scan it and see what changed between two versions. Put one change in each commit, and say what changed for the user. Write "Skip providers without a key quietly", not "Update files".

Keep commits atomic and useful on their own. Don't commit an incremental state that has no value by itself. When a requested change is complete and verified, commit it and merge it into local `main`. Don't leave completed work only in a worktree or feature branch.

Don't commit planning documents or agent process records unless the owner explicitly asks to commit them. Writing a design or plan is not permission to commit it, and neither is a tool or skill's default commit step. Keep artifacts such as design documents, implementation plans, task briefs, review reports, and execution ledgers in ignored local storage.

## When you release a version

Ask the owner before you release.

Use semantic versioning. A renamed setting, a changed default or a different key to confirm a command is a breaking change. Before 1.0.0, raise MINOR for a breaking change and PATCH for everything else.

1. Commit all other changes first, and run the tests.
2. Change the version number in a commit of its own, with nothing else in it. Use only the version as the message, like `v0.2.0`.
3. Tag that commit with the same name, and push the commit and the tag together.
4. Update `url` and `sha256` in `Formula/meant.rb` in the [homebrew-tap](https://github.com/meant-sh/homebrew-tap) repo. Get the checksum from the file GitHub serves for the tag, which can take a minute to appear. Then install it with Homebrew to check that it works.

Never move or reuse a tag after it is pushed, because Homebrew downloads releases by tag. If a release is broken, fix it and release a new PATCH version.
