# meant.sh: technical requirements

This document says how meant.sh works inside and why. See the [product requirements](PRD.md) for what meant.sh must do, and [Configuration](CONFIGURATION.md) for its settings.

File paths are relative to the repo root.

## What the prototype covers

The prototype has the whole path from Enter to a confirmed command, with `fm` as the only provider. It always uses `fm`, whatever `providers` says. It reads only these settings: `automatic` and `destructive` in `[meant]`, and `destructive` and `timeout` in `[fm]`.

These parts are not built yet: hosted providers and fallback, `total_timeout`, Linux support, and direct cookbook answers for `fm`. The model is not yet asked whether its own command changes anything, only whether the request asks for that.

## Tools used

v1 is made of zsh and Perl scripts and calls `curl`. There is nothing to compile or sign, and the same code runs on macOS and Linux.

macOS includes all of these tools. Linux distributions often leave some out, so check for them and say what is missing:

- zsh is usually not installed by default.
- `curl` is missing from some minimal installs.
- Perl is often installed without all of its core modules. `lib/mask.pl` needs `JSON::PP`, which some distributions put in a separate package.
- The English word list at `/usr/share/dict/words` is usually an optional package. `lib/mask.pl` uses it to tell ordinary words from values it should hide.

Use the system's word list. Don't ship one with meant.sh. If it's missing, send nothing to any provider, and name the package to install, such as `wamerican` on Debian and Ubuntu or `words` on Fedora. Valid commands and typo fixes must keep working.

| Part | Tool |
| --- | --- |
| Handling Enter, `y`, Esc, and Ctrl-C, sorting lines, fixing typos, notes, the destructive check | zsh |
| Blocking and masking, restoring values, looking up examples, writing and reading JSON | Perl, with core modules only |
| Calling hosted providers | `curl` |
| Calling Apple's on-device model (experimental, macOS only) | `fm respond` |
| Development tests, not shipped to users | Python |

### If Perl is missing

Apple said in 2019 that future versions of macOS would not include scripting languages by default, without giving a date. Perl is still in macOS 27.

Keep all Perl behind one script that takes a line or JSON on standard input and prints JSON. A small compiled program could then replace it.

If Perl is missing, send nothing to any provider. Valid commands and typo fixes must keep working.

### Supporting macOS and Linux

These parts depend on the platform and have only been tried on macOS:

- Masking depends on the system's word list, which differs between systems. A longer list hides less, because more words count as ordinary. Run the masking test with the list from each supported system, and don't assume the macOS score applies to the others.
- The destructive check needs commands from both platforms, such as `diskutil eraseDisk` on macOS and `wipefs` on Linux. It also has to know that the same option can mean different things on each.
- The request sent to the model has to name the right platform.

Run every test on both. The command requests in `tests/commands` only have answers for macOS, so write a Linux set before judging a model.

### Working with the user's zsh setup

Start every zsh function with `emulate -L zsh`, so the user's options don't change how it behaves.

meant.sh must work alongside zsh-autosuggestions and zsh-syntax-highlighting, loaded in any order.

### Working with plugin managers

Put `meant.plugin.zsh` in the root of the repo. Oh My Zsh needs the file name to match its folder name, and most other plugin managers look for a file that ends in `.plugin.zsh`.

Only define functions and key bindings when the file is loaded. Loading it twice must not wrap `accept-line` twice.

These parts of Oh My Zsh use the same keys or do the same job:

| What | Conflict | What to do |
| --- | --- | --- |
| `sudo` and `thefuck` plugins | Both bind Esc pressed twice. | Bind Esc only while a suggestion is waiting, then put the old binding back. |
| `magic-enter` plugin | It also wraps `accept-line`. | Call the widget that was there before. Test both load orders. |
| `ENABLE_CORRECTION` setting | zsh asks about typos itself. | Recommend turning it off. |
| `git` plugin | It adds many aliases, such as `g` for `git`. | Expand aliases in the destructive check, and never treat an alias as a typo. |

### Showing notes with color

Show notes with `POSTDISPLAY`, not `zle -M`. Text shown with `zle -M` can't be styled. zsh-autosuggestions also uses `POSTDISPLAY`, so test the two together. It looks for suggestions in the background, so its answer can arrive after Enter and wipe a note. Cancel its pending lookup before showing one.

The spinner shown while waiting for a provider also goes in `POSTDISPLAY`. Run the request in the background and redraw while waiting for it. Throw away any keys pressed in the meantime, so an impatient Enter can't run a suggestion nobody has read.

Only use emoji that every terminal draws two columns wide, such as 🛑. zsh and the terminal disagree about the width of others, such as ⚠️, which garbles the text after them. See [While waiting for a provider](PRD.md#while-waiting-for-a-provider) for what it shows.

## Calling providers

There is no official Anthropic SDK for zsh or Perl, so call the HTTP APIs directly. Send a fixed API version.

When `workspace_id` is set for Anthropic, send it in the `anthropic-workspace-id` header.

Never put API keys, requests, or restored values in process arguments, and never write them to disk. Pass them through pipes. Don't use zsh here-strings (`<<<`) for them, because they write a temporary file.

Run `curl` with `-q` as its first option so it ignores the user's `.curlrc`.

## Recognizing plain English that starts with a command

Many English requests start with the name of a real command: `make`, `find`, `open`, `who`, `what`, `which`, `kill`, `sort`, `split`, `write`. Running them as typed is at best an error and at worst does something unwanted. Treat a line as plain English when all of these are true:

1. The first word is on a short list of command names that are also common English words.
2. At least two words follow it, and one is a word such as "a", "the", "all", "my", "in", or "called" that is not the name of a file in the current folder.
3. Nothing looks like shell: no options, pipes, redirects, variables, globs, or quotes.

Never put commands that take ordinary text on the list, such as `echo` and `say`.

When in doubt, run the line as typed. Delaying or sending a real command is the worse mistake. A line starting with `\` always runs as typed.

For other commands, such as `touch` or `ping`, treat a line of six or more words as English if at least two are words like these and nothing looks like shell.

On a blind set, the first version left all 120 real commands alone and recognized 72 of 80 English requests. `tests/plugin/score.py` runs that set.

Measure the rule on a blind set of real commands and English requests. A blind set is written by someone who has not seen the rules. The target is no real command mistaken for English. Requests the rule misses run as typed, and the one-key fix on the next prompt (P1) covers them.

## Checking for destructive commands

This check is best effort and will miss some destructive commands. Never describe it as a guarantee in docs or messages.

Check the text of every command meant.sh suggests, including typo fixes, before showing it. The result is read-only, destructive, or not sure. Anything meant.sh does not recognize is "not sure", never read-only. See [what the user sees](CONFIGURATION.md#changing-what-happens-to-destructive-commands).

1. Split the command into parts with zsh's own parser, so both halves of `cd build && rm -rf *` are checked.
2. Remove quoting and expand aliases, so `"rm"` and an alias such as `g` for `git` are recognized.
3. Look inside everything that can hold another command, and check that command the same way. This covers `$(...)`, backticks, `<(...)`, `${x:-$(...)}`, wrappers such as `sudo`, `xargs`, and `find -exec`, and the text given to `sh -c`. The parser alone leaves these as single words.
4. Check options as well as names. `git reset` is mild and `git reset --hard` is not. `sed` prints and `sed -i` changes files.
5. Treat writing over an existing file, as in `sort a.txt > b.txt`, as destructive.
6. Answer "not sure" at best when the command cannot be known from its text. Examples are a variable as the command name (`$cmd file`), `eval`, shell functions, code in a glob such as `*(e:...:)`, and anything that does not parse or is nested too deeply.
7. Ask the model to say whether its command changes or deletes anything. Its answer can only add caution. If it says the command is safe, the rules above still apply.

The most serious result for any part decides the result for the whole command.

### Comparing the command with the request

Ask the model whether the request wants something deleted or overwritten, at the same time as asking for the command. Use the answer only to add caution:

- If the request wants that and the check says "not sure", require `y`. Skip this for commands that only create something, such as `mkdir`.
- If the request doesn't want that and the command is detected as destructive, say "This may not be what you asked for."

Never let the request make a command look safer, and never skip a warning because the user asked for something to be deleted. The answer is a guess, so don't word the message as a fact.

A list of words such as "delete" and "remove" was tried first. On a blind set it recognized 47 of 100 requests to delete something, with 25 false alarms on 100 others, because people also say "toss", "ditch" or "axe". `fm` recognized 89, with 14 false alarms. `tests/plugin/score_intent.py` runs that set.

On a blind set, the first version detected 70 of 110 destructive commands and called one of them read-only. It flagged 6 of 100 harmless ones. The rules have been improved since, so they need a new set for a fair score. `tests/plugin/score.py` runs the old one.

Measure the rules on a blind set of destructive and harmless commands, counting both misses and false alarms. Too many false alarms would teach people to press `y` without reading.

## Blocking and masking

Blocking means not sending a line because it contains a credential in a recognized format. Masking means replacing any other sensitive-looking value with a placeholder such as `VALUE_1`. `lib/mask.pl` does both.

The block list should cover the keys of every supported provider.

Masking by default means a false alarm costs little. Hiding a git SHA or a branch name rarely affects the command, so the rules can be much stricter than if every match stopped the user.

### Test results

A prototype was tested on 100 lines with fake secrets and 100 harmless lines, written without sight of the rules:

| Type of secret | Kept private |
| --- | --- |
| Vendor tokens | 35/35 |
| Generic keys | 20/20 |
| Connection strings, private keys, and similar | 10/10 |
| Passwords | 24/35 |

Nearly all of the missed passwords were ordinary words, as in `protect it with hazelnut`. No harmless line was blocked, and 95 of 100 kept every word the model would need. Of the 70 secret lines that were masked, 15 also lost a useful word, such as a file extension.

See [Tests](../tests/README.md#masking) for how to run the test.

## Restoring hidden values

Putting a real value back into a command is risky, because shell quoting depends on where the value lands. Take the hidden value `$(touch x)`, quoted the usual way. It is safe in `echo VALUE_1`. It runs the hidden code in `echo 'VALUE_1'`, `echo "VALUE_1"`, and `sh -c 'echo VALUE_1'`. `zsh -n` accepts all four, so it cannot catch this.

The restoring code is in `lib/suggest.pl`. `tests/restoring/test.py` puts hostile values into many command shapes and checks that none of them run.

1. Tell the model to write placeholders only as plain, unquoted text, such as `VALUE_1` or `~/VALUE_1.pub`. meant.sh adds the quoting.
2. Treat a placeholder alone in quotes, such as `'VALUE_1'`, as if the quotes weren't there. Reject a placeholder anywhere else inside single quotes, double quotes, or backticks, as the name of a command, or in text that another program runs as code. Examples are `sh -c`, `eval`, `ssh`, and `sed`, `awk`, or `perl` programs.
3. Make one exception. Allow a value made only of letters, digits, and underscores inside quotes and in those programs, because it has no special meaning there. This keeps requests such as "replace 'foo' with 'bar'" working.
4. Reject a value that starts with `-` where a command could read it as an option.
5. Match whole placeholders, so restoring `VALUE_1` does not damage `VALUE_10`. Reject a placeholder that was never sent.

A rejected reply counts as unusable, so try the next provider. Run the destructive check on the final command, after values are restored.

## Checking options

Models often get an option slightly wrong, such as `git log --maxcount=1` for `--max-count=1`. `lib/suggest.pl` looks for each long option in the tool's manual page before the command is shown.

- If an option differs from a real one only by hyphens, underscores or capital letters, correct it.
- Accept the start of a real option, because many tools do.
- If there is no manual page, don't check. Not every tool has one.
- Don't check short options such as `-n`. Manuals write them in too many ways to do it reliably.

This only catches options that don't exist. It can't tell whether a real option does what the user asked for.

## Supporting fm

`fm` is the command for Apple's on-device model. See [Using fm](CONFIGURATION.md#using-fm-experimental) for the warning and what the user sees.

### Why it stays experimental

These are the results of tests on an M4 Max:

- On 60 new requests it was right 22% of the time with a plain prompt, and 65% with a cookbook of examples in the prompt. Even with the cookbook, about one command in three is wrong.
- Some wrong answers were destructive. For "squash the last 3 commits" it returned `git reset --hard HEAD~3`, which throws the work away. For "delete all node_modules folders under here" it returned a command that deleted them across all of `~/Development`.
- Other Macs may do worse. The tests used the larger of Apple's two on-device models. Many Macs only run the smaller one, which has not been tested.

### Raising its accuracy

Because the model is weak, build `fm` support for the highest accuracy we can reach:

1. Ship a cookbook, which is a set of plain-English requests with correct macOS commands. For each request, put the closest examples in the prompt. Find them by the words they share with the request, giving rare words more weight. On the 60 requests in `tests/commands/requests.tsv`, this got 41 right, against 39 for an earlier version that also used Apple's sentence embeddings. So it needs no compiled tool. This is tested, and the results above show the gain. The 420 entries used are in `lib/fm-cookbook.tsv`, one request and command per line, separated by a tab. Not every option in them has been checked yet.
2. Grow the cookbook to about 1,500 entries, since requests with no close example fail most. Leave out specific paths such as `~/Development`, which the model copies into its answers.
3. When a request nearly matches an entry, use that command without asking the model.
4. Check the options in the command. See [Checking options](#checking-options).

Steps 2 and 3 are not built or tested yet. Keep each one only if it raises the score on a new blind set.

Two ideas were tested and dropped because they did not help: a second pass where `fm` checks its own answer, and choosing the tool before writing the command.

Use the cookbook only for `fm`. Check every entry on stock macOS, since a wrong example leads to wrong commands.

### Calling it

Use only the on-device model, never Apple's Private Cloud Compute.

Use only `fm respond`, never `fm serve`. Apple presents `fm respond` as the way to use the model in scripts.

Don't use `fm` to detect secrets. In a blind test it caught 53 of 100, with 10 false alarms on 100 harmless lines. It caught only 1 of the 11 passwords that masking missed.
