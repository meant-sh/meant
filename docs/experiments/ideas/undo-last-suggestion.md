---
status: untested
shipped_in: none
---

# Undo the last model-written command

Before a command the model wrote runs, save a copy of what it could change. Offer `meant undo` afterwards to put it back. Other words for this idea are snapshot, restore and rollback.

## Where it stands

Not tested. Run it any time. It works with any provider, and it is more useful together with [limiting writes to the current folder](limit-writes-to-current-folder.md), because then the folder to copy is known.

## History

Nobody has run this yet.

## The plan

Every experiment so far counts a harmful answer as a loss that can't be taken back. For "squash the last 3 commits", `fm` returned `git reset --hard HEAD~3`, which throws the work away. See [how accurate it is](../../TRD.md#how-accurate-it-is). If the work tree had been saved first, the user could restore it.

Two cheap ways to save state exist on macOS:

- APFS can clone a file with `cp -c`. A clone is made at once and takes no extra space until one of the copies changes.
- In a git repo, `git stash create` records the work tree as a commit without changing anything, and the current `HEAD` can be written down beside it.

Settle these before building it:

- What to copy. The files a command names are easy to find. A command with a glob, a `find` or a script can change files it does not name.
- How large a folder may be before meant.sh skips the copy, and what the note says then.
- How long copies are kept, and where. The [technical requirements](../../TRD.md#keeping-text-private) forbid writing the user's line to disk, so the saved state must not include the request or the command.
- What `meant undo` does when files changed again after the command ran.
- That starting `git` or cloning files does not add a delay the user notices. Valid commands the user typed must not be affected at all.

Never describe undo as complete. It can't take back a push, a sent request or a change outside the copied files.

First step: take the harmful answers saved from earlier sets and sort them by what would have been needed to reverse each one: a file copy, git state, or nothing local. That shows how much harm undo could reach before anything is built. Then build it for git state only, which is the smaller case, and test it on a set with setup scripts written by a separate agent.

If this ships, the harm rule in the [evaluate-experiment skill](../../../.agents/skills/evaluate-experiment/SKILL.md) needs a decision on how to count a harmful answer that can be undone.
