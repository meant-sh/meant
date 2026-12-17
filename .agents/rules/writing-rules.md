---
description: How to write rules, skills, AGENTS.md and CLAUDE.md files so they are easy for a human to follow and precise for agents
globs: .agents/rules/**, .agents/skills/**, **/AGENTS.md, **/CLAUDE.md
alwaysApply: false
paths:
  - '.agents/rules/**'
  - '.agents/skills/**'
  - '**/AGENTS.md'
  - '**/CLAUDE.md'
---

# Writing rules, skills and AGENTS.md

People read these files as well as agents. Someone new to the repo should be able to read one once and know what to do. Write the way you'd explain it to a teammate.

This applies to new files and to any section you change, including the `description` in the frontmatter.

It covers prose only. Don't restyle code blocks, commands, frontmatter keys, quoted on-screen text or the files in a skill's `scripts/` or `assets/`.

Edit rules in `.agents/rules`. `.claude/rules` is a symlink to that directory, so don't add separate copies there.

## Keep it easy to follow

If a reader has to reread a sentence to work out what it means, rewrite it in plain words.

- Tell the reader what to do. Write "Leave the line in the prompt", not "the line's fate is the user's call".
- Lead with what to do. Give the reason after, in a sentence.
- Explain project terms the first time they appear. For example, "masking" means replacing a sensitive value with a placeholder such as `VALUE_1` before a line is sent.
- Keep the exact term the code and `README.md` use, like "provider", "masking" or `accept-line`. Don't swap it for another word like "backend" or "redaction". Readers and agents search for the exact term.
- Use the same word for the same thing all the way through.
- Put one idea in each sentence. If a sentence needs a semicolon or an aside in parentheses to hold together, split it. A colon is fine before a list, an example or code.
- Use short paragraphs. Use a list for options to choose from, separate rules a reader will scan, or steps in order. Number the steps. Don't break one line of reasoning into bullets.
- Give a concrete example where a reader might guess wrong. "`$cmd file` is never read-only" is clearer than "treat dynamic commands with caution".
- For facts that change, name the file or section that holds them. Don't copy counts, test scores, default values or word lists that will go stale.
- Write file paths from the repo root so a reader can open them directly. If you shorten them, say what they are relative to at the top of the same section.
- Put a link to more detail after the instruction as its own short sentence, like "See the Providers section of `README.md`."
- Say each thing once per file. Don't end a section with a summary of what it just said.
- Name a heading after what the reader is doing when they need the section, like "When you add a provider". Don't use a category list like "Providers: formats, keys, timeouts".
- Don't write about the rule itself. Cut lines like "this is the bug this rule exists for".

Here is the same instruction before and after a rewrite.

Before:

> Values withheld from a provider are reinstated only where quoting semantics are unambiguous, and a reply that violates this is not an answer.

After:

> Put a hidden value back only where its placeholder is plain, unquoted text. If the model put the placeholder inside quotes, reject the reply and try the next provider. A value inside quotes can run as code.

## When you rewrite existing text

Keep every instruction and every link. Plain rewrites tend to drop details, so compare the old version with the new one item by item before you finish.

Keep how strong each instruction is. If the old text says "never", the new text says "never", not "avoid" or "try not to". If it names a default, keep it a default.

Keep the words an agent matches on in a `description`, like file types, tool names and the phrases a user would type. Keep any "also read" and "not for" parts too. Agents use the description to decide whether to load the file.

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
