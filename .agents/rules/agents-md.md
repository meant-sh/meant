---
description: What belongs in an AGENTS.md or CLAUDE.md file and what to leave out. Use when creating, editing or reviewing any AGENTS.md or CLAUDE.md. Also read writing-docs.md for how to word it
globs: '**/AGENTS.md, **/CLAUDE.md'
alwaysApply: false
paths:
  - '**/AGENTS.md'
  - '**/CLAUDE.md'
---

# What belongs in AGENTS.md

Agents load `AGENTS.md` before they know what the task is, so every line has to be worth reading each time. Keep the file short.

## Before you add something

Add it only if all of these are true:

1. A coding agent couldn't quickly work it out from the code, the config files or the commands it would run anyway.
2. It isn't already written in another doc or rule.
3. It will still be true after the project changes.
4. An agent would do something different because it read it.

Good candidates are priorities, like choosing correct over fast, and traps that look fine until they cause a problem.

## What to leave out

- Directory listings, file descriptions, tech stack lists and dependency versions. An agent can look these up, and they go stale.
- The current status of the project, like "still being planned" or "not built yet".
- Counts, test scores, default values and dates.
- Summaries of the README or other docs, and instructions to go and read them.
- General advice a good coding agent already follows, like "write clear code" or "handle errors".

If something is true but belongs elsewhere, put it in the doc or rule that covers that subject. Guidance for only some files belongs in a rule in `.agents/rules` with matching `paths`, so it loads only when it's needed.

## When you edit an existing file

Check the lines that are already there against the same list. Remove any that have gone stale or are now written elsewhere. If a removed line is still true and useful, move it to the right doc first.
