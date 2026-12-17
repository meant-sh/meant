---
description: How to write documentation so it is easy for a human to follow and precise for agents. Use when writing or editing any Markdown file, including README.md, docs, rules, skills, AGENTS.md and CLAUDE.md
globs: '**/*.md'
alwaysApply: false
paths:
  - '**/*.md'
---

# Writing documentation

Someone new to the project should be able to read a page once and know what to do. Write the way you'd explain it to a teammate.

This applies to all documentation, such as the [README](../../README.md), the [test docs](../../tests/README.md) and anything else written in Markdown. Agent rules, skills, `AGENTS.md` and `CLAUDE.md` are documentation too. People read them as well as agents.

Follow this in new files and in any section you change. That includes the `description` in a rule or skill's frontmatter.

It covers prose only. Don't restyle code blocks, commands, frontmatter keys, quoted on-screen text or the files in a skill's `scripts/` or `assets/`.

## Keep it easy to follow

If a reader has to reread a sentence to work out what it means, rewrite it in plain words.

- Tell the reader what to do. Write "Leave the line in the prompt", not "the line's fate is the user's call".
- Lead with what to do. Give the reason after, in a sentence.
- Explain project terms the first time they appear. For example, "masking" means replacing a sensitive value with a placeholder such as `VALUE_1` before a line is sent.
- Keep the exact term the code and the [README](../../README.md) use, like "provider", "masking" or `accept-line`. Don't swap it for another word like "backend" or "redaction". Readers and agents search for the exact term.
- Call the project "meant.sh". Use plain `meant` only in code names, like `~/.config/meant/config.ini`, the `[meant]` section and `MEANT_PROVIDERS`.
- Use the same word for the same thing all the way through.
- Put one idea in each sentence. If a sentence needs a semicolon or an aside in parentheses to hold together, split it. A colon is fine before a list, an example or code.
- Use short paragraphs. Use a list for options to choose from, separate rules a reader will scan, or steps in order. Number the steps. Don't break one line of reasoning into bullets.
- Give a concrete example where a reader might guess wrong. "`$cmd file` is never read-only" is clearer than "treat dynamic commands with caution".
- Keep facts that change in one place, like default values, test scores and word lists. Everywhere else, name the file or section that holds them. Copies go stale.
- Show default values in config examples, except for the setting an example is about.
- Whenever you mention another document in the repo, make it a link. Write `[docs/TRD.md](docs/TRD.md)` or `[technical requirements](docs/TRD.md)`, not a bare file name. Link to the exact section if you mean one. Make the link relative to the file you're writing in, so it works on GitHub. Don't link names in code blocks or frontmatter, or a name that means a kind of file, like "every `AGENTS.md`".
- Write paths to code and other files from the repo root. If you shorten them, say what they are relative to at the top of the same section.
- Put a link to more detail after the instruction as its own short sentence, like "See [Choosing providers](../../docs/CONFIGURATION.md#choosing-providers)."
- Say each thing once per file. Don't end a section with a summary of what it just said.
- Name a heading after what the reader is doing when they need the section, like "When you add a provider". Don't use a category list like "Providers: formats, keys, timeouts".
- Don't write about the rule itself. Cut lines like "this is the bug this rule exists for".

Here is the same instruction before and after a rewrite.

Before:

> Exhaustion of the provider list is not license to execute. The line's disposition reverts to the user, who may affirm it.

After:

> If no provider returns a usable command, leave the line in the prompt and don't run it. Show a short note saying why. If the user presses Enter again without changing the line, run it as typed.

## When you rewrite existing text

Keep every instruction and every link. Plain rewrites tend to drop details, so compare the old version with the new one item by item before you finish.

Keep how strong each instruction is. If the old text says "never", the new text says "never", not "avoid" or "try not to". If it names a default, keep it a default.

## When you write rules and skills

Put rules in `.agents/rules`. `.claude/rules` is a symlink to that directory, so don't add separate copies there.

Say in the `description` what the file covers and when to use it. Agents use the description to decide whether to load the file. When you rewrite one, keep the words an agent matches on, like file types, tool names and the phrases a user would type. Keep any "also read" and "not for" parts too.

## Avoid AI-isms

Don't use em-dashes. Use a period, a comma or a hyphen.

Avoid these words and phrases: delve, leverage (as a verb), robust, seamless, comprehensive, crucial, ensure, utilize, facilitate, "it's important to note", "in order to", "plays a key role".

Avoid these patterns:

- A bold label at the start of every bullet.
- Groups of three for rhythm, like "fast, simple and reliable", when only one is meant.
- Dramatic contrasts like "It's not X. It's Y."
- Clever lead-ins or slogans, like "A timeout is worth saying". State the point plainly.
- Headings like "Why this matters" or "Key takeaways".
- Words that hedge or hype, like "very", "really", "simply" or "powerful".

Before you finish, reread each sentence you changed. If a new teammate couldn't act on it after one read, rewrite it.
