# Working on meant.sh

Only add something here if a coding agent couldn't quickly work it out from the code or the other docs. Leave out anything that will go stale as the project changes, and anything already written elsewhere.

## When you choose between correct and fast

Choose correct. A wrong command can delete someone's work, and that is worse than waiting a little longer for the right one.

Use the most intelligent model you can for writing commands. Don't switch to a smaller or cheaper model, or lower its reasoning effort, only to save time or money. Do it only if a test shows the commands are just as good.

It still has to feel quick enough to use at a prompt. Look for speed in places that don't affect the answer. If a better answer needs a longer timeout, suggest changing the timeout.

## When you test a rule or a prompt

Don't trust a score from test cases you wrote yourself. They miss the same things your rule misses, so the score comes out far too high. Have a separate agent write them without seeing the code, the prompt or earlier test sets.

Count harmful mistakes separately from ordinary ones. A change that gets more answers right but deletes files when it's wrong is not an improvement.

## When you run commands

Never run a command that a model wrote as part of a test, except in a throwaway directory after you have read it.

Homebrew's GNU tools may come first on your `PATH` and accept options that the macOS versions reject. Put `/usr/bin` and `/bin` first when you check whether a command works.
