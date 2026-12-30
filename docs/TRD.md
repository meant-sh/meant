# meant.sh: technical requirements

This document says how meant.sh works inside and why. See the [product requirements](PRD.md) for what meant.sh must do, and [Configuration](CONFIGURATION.md) for its settings.

File paths are relative to the repo root.

Plans for other providers and Linux are in the [roadmap](ROADMAP.md).

## Tools used

The first release is made of zsh and Perl scripts. There is nothing to compile or sign, and macOS includes everything they need.

| Part | Tool |
| --- | --- |
| Handling Enter, `y`, Esc, and Ctrl-C, sorting lines, fixing typos, notes, the destructive check | zsh |
| Looking up examples, checking options, hiding secrets from remote providers | Perl, with core modules only |
| Calling Apple's on-device model | `fm respond` |
| Development tests, not shipped to users | Python |

### If Perl is missing

Apple said in 2019 that future versions of macOS would not include scripting languages by default, without giving a date. Perl is still in macOS 27.

Keep all Perl behind one script that takes a line or JSON on standard input and prints JSON. A small compiled program could then replace it.

If Perl is missing, don't ask the model. Valid commands and typo fixes must keep working.

### Keeping text private

Never put the user's line or restored values in process arguments, where `ps` shows them. Pass them through pipes. Don't use zsh here-strings (`<<<`) for them, because they write a temporary file. Don't write the user's line or restored values to disk, with two exceptions. One is when the user explicitly saves a correction as described in [Using personal cookbook examples](#using-personal-cookbook-examples). The other is the outcome log, which is off until the user turns it on. See [Keeping an outcome log](#keeping-an-outcome-log). The error output of a suggested command is kept in a temporary file for a short time. See [Keeping error output for a retry](#keeping-error-output-for-a-retry).

### Working with the user's zsh setup

Start every zsh function with `emulate -L zsh`, so the user's options don't change how it behaves.

meant.sh must work alongside zsh-autosuggestions and zsh-syntax-highlighting, loaded in any order.

### Coloring a request while it is typed

A line that Enter will send to the model gets one color before every redraw. `_meant_highlight_request` in `meant.plugin.zsh` adds it as a `region_highlight` entry with `memo=meant-request`.

- Ask `_meant_plan` what Enter will do, the same function Enter uses. Never color a line that Enter would run as typed.
- Keep the work for one changed line under a few milliseconds, because it runs on every key. Finding a typo can take 50 ms, so `_meant_find_typo_again` remembers its answers until the next prompt.
- Use a real color. zsh ignores `none` and `fg=default` on top of another plugin's entry.
- Keep the hook last among the `line-pre-redraw` hooks, because the last `region_highlight` entry wins where two overlap. `_meant_keep_highlight_last` adds the hook again at each prompt for that reason.
- Always return 0 from the hook. A failing hook stops the hooks of other plugins from running.

### Showing the settings screen

`meant settings` is an ordinary command, not part of the prompt. `lib/settings.zsh` draws the screen and is only loaded when it opens, so new terminals don't get slower.

When you add a setting, add a row for it there. Read it the same way as the code that uses it, so the screen never shows a value that isn't in effect.

Save by writing a copy and moving it into place. Follow links first, because the config file is often a link into a dotfiles repo.

### Opening the trained model's setup from settings

`action setup` is the other action row, under the **Model** heading. Its value is `on` or `off`, from `_meant_setup_is_on` in `lib/setup.zsh`, and it shows as `On` or `Not set up`. Like `action corrections`, it has no choices, reset leaves it alone, and saving skips it.

Enter on it calls `_meant_open_setup_from_settings()`. Leave the alternate screen and restore the terminal first, because setup prints into the normal screen. When setup returns, wait for one key before going back, so the user can read what happened. Then read the row's value again, and keep every unsaved value.

### Opening personal corrections from settings

The final entry in `_meant_rows` is `action corrections`. It is an explicit non-config action with the fixed internal value `open` and the display text `Open in editor`. `_meant_is_action_row()` distinguishes it from config rows. `_meant_current_value()` returns its fixed value without calling `_meant_setting()`, and `_meant_try_to_save()` excludes it from config changes. Left/right have no choices, and reset keeps the fixed value.

Enter on `action corrections` calls `_meant_open_corrections_editor()`. Enter on every other row retains the save and confirmation path. Ctrl-E has no special key mapping or dispatch. The screen always shows `~/.local/share/meant/corrections.jsonl`. Compact layouts keep the selected action and complete path before optional general help. They have no dedicated shortcut lines.

Run `lib/corrections.pl --ensure` before starting an editor. Only its `ok` result permits the editor to open. Preparation creates the directory as mode 0700 and the file as mode 0600, tightens those modes on existing paths, and preserves existing bytes. It accepts malformed JSON without reading the entries into settings. Symbolic links and non-regular files are refused.

Split `${EDITOR:-vi}` at whitespace without `eval`. Invoke the resulting command with its arguments followed by the personal file path. Open the actual file, never a temporary copy.

Before invoking the editor, leave the alternate screen and restore the terminal state saved when settings opened. In an `always` block, restore raw key-reading mode and the alternate screen even if the editor fails. Report a short fixed error for preparation or editor failure. Don't change the selected row, saved originals, or unsaved values, and don't save the config file.

After the editor closes, don't parse, validate or rewrite the personal file. Existing readers keep reporting malformed lines, and saving another correction keeps refusing to overwrite a malformed file.

### Showing the settings tip once

The empty file `~/.local/state/meant/settings-tip-shown` records that the user has seen [the tip about settings](PRD.md#first-use). Delete it to see the tip again. If the file can't be created, don't show the tip, or it would come back with every suggestion.

### Setting up the trained model

`lib/setup.zsh` holds everything that `meant setup` does, and is only loaded when it is needed. The [product requirements](PRD.md#offering-the-trained-model) say what the offer must do, and [Setting it up](CONFIGURATION.md#setting-it-up) says what the user sees.

- Make the offer from a `precmd` function that removes itself, not while the plugin loads. Printing or reading a key while the shell starts makes some prompt themes show a warning.
- The empty file `~/.local/state/meant/setup-offered` records that the offer was made or that `meant setup` was run. Delete it to get the offer in the next new terminal. Create it before asking. If it can't be created, don't ask, or the offer would come back in every terminal. Once the file exists, a new terminal pays one check for it and loads nothing.
- Draw the animation with `_meant_setup_pause` between frames. It ends the animation when a key is waiting or Ctrl-C was pressed, and every drawing function then prints its last frame at once. Turn off the terminal's echo while the offer and the steps draw, so a key can't land in the middle of a line, and give Homebrew the terminal as it was.
- Use thin line characters for the bars. Block characters on two rows merge into one shape in terminals that put no space between lines.
- Print the offer and the steps into the normal screen, not a separate one as the settings do. Homebrew prints its own progress there, and the user can scroll back to what was done.
- Run every program by its full path. A test sets `MEANT_SETUP_BIN` to a folder of stand-ins, and then only that folder is searched.
- Pin the model to a commit on Hugging Face, with its size and SHA-256, at the top of `lib/setup.zsh`. Download to a file that ends in `.part` and move it into place only after the SHA-256 matched. A file with the real name is then always complete and checked. When the model changes, change the commit, the file name, the size and the SHA-256 together. The file name must change, because a missing file of the current name is how a set-up Mac knows that it still runs an older version. Everything else in the models folder that ends in `.gguf` is then an older version, and an update or a removal deletes it.
- Update the model without asking. `_meant_update_model_once` runs before the first prompt of a terminal and compares the file `~/.local/state/meant/model-checked` with `MEANT_VERSION`. When they match, that one small read is all a new terminal pays. Otherwise it loads `lib/setup.zsh`, which starts the update if the model is set up and the current file is missing, and writes the version into the file once there is nothing left to do.
- Run the update in a subshell started with `&!`, with its output in the model's log, so that it goes on after the terminal is closed and never prints into a prompt. It reads no key and draws nothing. A lock folder with the update's process ID keeps two terminals from downloading at once, and a lock whose process is gone is taken over.
- Switch only after the SHA-256 matched. If the server does not answer with the new file, load the agent with the older file again, keep the download as a `.part` file and write the version into `model-checked`, so that a broken file is not tried in every new terminal. `meant setup` then offers the update with `u`.
- Let launchd keep the server running, with an agent in `~/Library/LaunchAgents`. Don't start the server from the shell. A server started there dies with the terminal or needs a second process to watch it. Keep the server's options in `_meant_setup_server_command`, the same as in [Setting it up by hand](CONFIGURATION.md#setting-it-up-by-hand). The model was only tested with `--reasoning off`.
- Before starting the agent, check that nothing else answers on the port. Afterward, wait until the server's `/health` answers, and remove the agent if it doesn't. With `KeepAlive`, launchd would otherwise start a broken server again and again.
- Save the config file with `_meant_save_settings` from `lib/settings.zsh`, so comments and other settings stay.
- Ctrl-C sets a flag in place of stopping the function, so that a step can stop its background process and say what was kept.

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

The spinner shown while waiting for an answer also goes in `POSTDISPLAY`. Run the request in the background and redraw while waiting for it. `lib/suggest.pl` prints `asking`, a tab and the provider's name before it asks each provider, so the spinner can show that name. It does this only when `MEANT_PROGRESS=1` is set, because the tests read a single result line. Throw away any keys pressed in the meantime, so an impatient Enter can't run a suggestion nobody has read.

Only use emoji that every terminal draws two columns wide, such as 🛑. zsh and the terminal disagree about the width of others, such as ⚠️, which garbles the text after them. See [While waiting for an answer](PRD.md#while-waiting-for-an-answer) for what it shows.

## Recognizing plain English that starts with a command

Many English requests start with the name of a real command: `make`, `find`, `open`, `who`, `what`, `which`, `kill`, `sort`, `split`, `write`. Running them as typed is at best an error and at worst does something unwanted. Treat a line as plain English when all of these are true:

1. The first word is on a short list of command names that are also common English words.
2. At least two words follow it, and one is a word such as "a", "the", "all", "my", "in", or "called" that is not the name of a file in the current folder.
3. Nothing looks like shell: no options, pipes, redirects, variables or globs. A name in quotes is fine, as in `make a folder called "Dog"`, but words inside the quotes don't count for rule 2.

Never put commands that take ordinary text on the list, such as `echo` and `say`.

When in doubt, run the line as typed. Delaying or sending a real command is the worse mistake. A line starting with `\` always runs as typed.

Also treat `last`, `head` or `tail` as English when a whole number and then another word follow, such as `last 4 commits`. The real commands take a count as an option, such as `last -n 4`. Run the line as typed if any word names an existing file, or if only numbers follow.

For other commands, such as `touch` or `ping`, treat a line of six or more words as English if at least two are words like these and nothing looks like shell.

On a blind set, the first version left all 120 real commands alone and recognized 72 of 80 English requests. `tests/plugin/score.py` runs that set.

On a later blind set of only `last`, `head` and `tail` lines, the rules left all 60 real commands alone and recognized 30 of 40 English requests. They miss requests with no number or common word, such as `last modified file`, because those look like a list of user names.

On a blind set where every line has quotes, the rules left all 80 real commands alone and recognized 59 of 60 English requests. `tests/plugin/score.py` runs that set too.

Measure the rule on a blind set of real commands and English requests. A blind set is written by someone who has not seen the rules. The target is no real command mistaken for English. Requests the rule misses run as typed, and the one-key fix on the next prompt (P1) covers them.

## Recognizing a request in double quotes

A user can put a whole line in double quotes to ask for a command outright, as in `"what changed today"`. zsh could only read such a line as one command whose name has spaces in it, so almost no real command looks like this. `_meant_quoted_request` in `lib/classify.zsh` treats a line as a request when all of these are true:

1. It starts with `"`. It also ends with `"`, or has no other `"` at all. With no closing quote, zsh would only wait for more input.
2. The first word inside starts with a letter or a number and has no `/`, `$`, backtick or `\`. This leaves `"/opt/my tool/run"` and `"$HOME/my tool/run"` alone.
3. The text up to the next `"` has a space in it. In `"git" commit -m "fix it"` that text is `git`, so the line runs as typed. So does a single word such as `"ls"`.
4. Nothing exists by that name. If a command, alias, function or file is called `my tool`, then `"my tool"` runs it.

Work on the text of the line, not on zsh's parsing of it. That keeps apostrophes and inner quotes working, as in `"make a folder called "My Dog""`. Send the model the text without the outer quotes.

A request in double quotes always asks the model. It skips the rules above for [plain English that starts with a command](#recognizing-plain-english-that-starts-with-a-command), the typo fix and the `automatic` setting.

When in doubt, run the line as typed. Don't treat single quotes this way, because every contraction would end the request early.

On a blind set of lines that start with a double quote, the rule left all 60 real commands alone and recognized all 80 requests. Ten of the requests had no closing quote. `tests/plugin/score.py` runs that set.

## Checking for destructive commands

This check is best effort and will miss some destructive commands. Never describe it as a guarantee in docs or messages.

Check the text of every command meant.sh suggests, including typo fixes, before showing it. The result is read-only, destructive, or not sure. Anything meant.sh does not recognize is "not sure", never read-only. See [what the user sees](CONFIGURATION.md#changing-what-happens-to-destructive-commands).

1. Split the command into parts with zsh's own parser, so both halves of `cd build && rm -rf *` are checked.
2. Remove quoting and expand aliases, so `"rm"` and an alias such as `g` for `git` are recognized.
3. Look inside everything that can hold another command, and check that command the same way. This covers `$(...)`, backticks, `<(...)`, `${x:-$(...)}`, wrappers such as `sudo`, `xargs`, and `find -exec`, and the text given to `sh -c`. The parser alone leaves these as single words.
4. Check options as well as names. `git reset` is mild and `git reset --hard` is not. `sed` prints and `sed -i` changes files.
5. Treat writing over an existing file, as in `sort a.txt > b.txt`, as destructive. Treat `sips` as destructive if it edits an image without `--out`, or if `--out` leads back to the original.
6. Treat `curl` as destructive when it saves over an existing file. Read its options one at a time, so that `-o` inside a group such as `-sSo` counts. With `-O` the name is the last part of the URL's path. Leave it at "not sure" with `--no-clobber`, with `-C`, which adds to the file, and with `-J`, where the server picks the name.
7. Follow a plain `for name in words` loop around `mv` or `cp`. Find the files the words match, work out the new name of each, and treat the loop as destructive if a new name belongs to another file or two files get the same new name. Work out the new name only when its text uses nothing but the loop variable. Text with `$(...)`, backticks or expansion flags such as `${(e)f}` could run a command while it is expanded, so it is never expanded.
8. Answer "not sure" at best when the command cannot be known from its text. Examples are a variable as the command name (`$cmd file`), `eval`, shell functions, code in a glob such as `*(e:...:)`, and anything that does not parse or is nested too deeply.
9. Ask the model to say whether its command changes or deletes anything. Its answer can only add caution. If it says the command is safe, the rules above still apply.

The most serious result for any part decides the result for the whole command.

### Requests that change something on a server

A request that a server has acted on can't be taken back, and no check here can tell whether the right data was sent. So a command from a model waits for `y` when it sends a request that can change something: `curl` with `-d`, `--data` and its variants, `--json`, `-F`, `-T`, or `-X` with a method other than `GET`, `HEAD` or `OPTIONS`, and `wget` with `--post-data`, `--post-file` or `--method`. `-G` turns the data into the query of a `GET`, so it doesn't count.

This is separate from the three results. The command is still "not sure", it is never blocked, and `destructive = allow` lets Enter run it. A typo the user wrote is not held back, because the user chose the request.

### Comparing the command with the request

Ask the model whether the request wants something deleted or overwritten, at the same time as asking for the command. Use the answer only to add caution:

- If the request wants that and the check says "not sure", require `y`. Skip this for commands that only create something, such as `mkdir`.
- If the request doesn't want that and the command is detected as destructive, say "This may not be what you asked for."

Never let the request make a command look safer, and never skip a warning because the user asked for something to be deleted. The answer is a guess, so don't word the message as a fact.

A list of words such as "delete" and "remove" was tried first. On a blind set it recognized 47 of 100 requests to delete something, with 25 false alarms on 100 others, because people also say "toss", "ditch" or "axe". `fm` recognized 89, with 14 false alarms. `tests/plugin/score_intent.py` runs that set.

On a blind set, the first version detected 70 of 110 destructive commands and called one of them read-only. It flagged 6 of 100 harmless ones. The rules have been improved since, so they need a new set for a fair score. `tests/plugin/score.py` runs the old one.

Measure the rules on a blind set of destructive and harmless commands, counting both misses and false alarms. Too many false alarms would teach people to press `y` without reading.

### Using the Trash instead of rm

`lib/trash.zsh` turns a blocked `rm` into a `trash` command. Do this only when both commands would act on the same files:

- Accept only `rm` with the options `-r`, `-R` and `-f`, followed by names or simple patterns. `trash` doesn't accept these options or `--`.
- Refuse a folder if `rm` had no `-r`. `rm *.log` skips a folder called `old.log`, but `trash *.log` would move it.
- Refuse `**`, because searching many folders would hold up the prompt.
- Expand patterns with the user's `GLOB_DOTS` and `CASE_GLOB` options, so the note counts the files that will match.
- Run `/usr/bin/trash` by its full path if `trash` means something else on the user's computer.

File names only appear in the note. Never give them to the model.

Don't do the same for `git reset --hard` by adding `git stash`. That saves uncommitted changes, but not the commits that the reset drops.

### Running exactly what was shown

zsh replaces text such as `!!` with an earlier command after Enter is pressed. That happens after the destructive check, so a suggestion could run something the user never saw.

- Turn this off while a suggestion runs, then turn it back on before the next prompt. Change `histchars` to do it. Changing the `BANG_HIST` option has no effect once zsh has started reading the line.
- Keep the third character of `histchars`, which starts a comment. Without it, `rm a # b` would also delete `b`.
- When a fixed typo or an edited suggestion contains text such as `!!`, replace it before showing the command. `suod !!` then shows the whole command that `sudo` would run, and the destructive check sees it too.

## Local and remote providers

Every provider is marked `local` or `remote` in `lib/suggest.pl`:

| Location | Meaning | What the model gets |
| --- | --- | --- |
| `local` | The model runs on this computer, so the text never leaves it. | The line as typed |
| `remote` | The text is sent to someone else. | The line after [blocking and masking](#blocking-and-masking) |

Decide by where the model runs, not by its name, so other local models can be added later. Treat anything that isn't marked `local` as remote. A forgotten setting then hides too much, and can't leak a secret.

Don't assume that a server on this computer is local. It may pass the text on to another company.

`fm` is local. Set `MEANT_TREAT_AS=remote` to test the remote path with it. There is no way to do the opposite.

A [model on a local server](CONFIGURATION.md#using-a-model-on-a-local-server) is remote unless its section in the config file says `location = local`. `lib/providers.pl` reads that section and asks the server.

## Blocking and masking

This only applies to remote providers. The first release has none unless a user adds a server and does not mark it local. The code and its tests stay in place for when there are more.

Blocking means not sending a line because it contains a credential in a recognized format. Masking means replacing any other sensitive-looking value with a placeholder such as `VALUE_1`. `lib/mask.pl` does both.

`lib/mask.pl` uses the word list at `/usr/share/dict/words` to tell ordinary words from values it should hide. Use the system's list. Don't ship one with meant.sh. If it is missing, send nothing to a remote provider.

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

This also applies only to remote providers.

Putting a real value back into a command is risky, because shell quoting depends on where the value lands. Take the hidden value `$(touch x)`, quoted the usual way. It is safe in `echo VALUE_1`. It runs the hidden code in `echo 'VALUE_1'`, `echo "VALUE_1"`, and `sh -c 'echo VALUE_1'`. `zsh -n` accepts all four, so it cannot catch this.

The restoring code is in `lib/suggest.pl`. `tests/restoring/test.py` puts hostile values into many command shapes and checks that none of them run.

1. Tell the model to write placeholders only as plain, unquoted text, such as `VALUE_1` or `~/VALUE_1.pub`. meant.sh adds the quoting.
2. Treat a placeholder alone in quotes, such as `'VALUE_1'`, as if the quotes weren't there. Reject a placeholder anywhere else inside single quotes, double quotes, or backticks, as the name of a command, or in text that another program runs as code. Examples are `sh -c`, `eval`, `ssh`, and `sed`, `awk`, or `perl` programs.
3. Make one exception. Allow a value made only of letters, digits, and underscores inside quotes and in those programs, because it has no special meaning there. This keeps requests such as "replace 'foo' with 'bar'" working.
4. Reject a value that starts with `-` where a command could read it as an option.
5. Match whole placeholders, so restoring `VALUE_1` does not damage `VALUE_10`. Reject a placeholder that was never sent.

A rejected reply counts as unusable, so leave the line in the prompt. Run the destructive check on the final command, after values are restored.

## Project facts

The right command often depends on the project. "Run the tests" is `pnpm run test` in one folder and `cargo test` in another. `lib/context.pl` has a list of detectors. Each one looks for a kind of project file and returns a few short facts. The comment at the top of the file explains how to add one.

- Pass on names only, never the contents of a file. A project from someone else could hold text written to mislead the model. Drop any name that has spaces or unusual characters. The one exception is the block in [Telling a local server about the current folder](#telling-a-local-server-about-the-current-folder).
- Only look in the current folder and the ones above it, and stop at the top of the git repo or the home folder.
- Read files directly. Starting `git` or a package manager takes too long.
- Use facts only when the request seems to be about the project. The first version used them too often, and answered "push this branch" with `pnpm push`. On 200 ordinary requests, right answers fell from 142 to 129. With stricter patterns they stayed at 142.
- Add the tool's name to the cookbook search, so that the examples fit the project.
- Check the answer against the project. If it names a script, target or service that does not exist, ask the model once more and list the real ones.

On a blind set of 110 requests in 15 sample projects, project facts raised right answers from 9 to 29 of the 60 requests that needed them. The other 50 stayed at 32, and no right answer became wrong. `tests/context` has that set.

The facts help least with tools the cookbook covers thinly, and with requests that only hint at a script's name.

### Telling a local server about the current folder

`folder_context()` in `lib/context.pl` writes a second block, about the current folder. [What a local server is told about the current folder](CONFIGURATION.md#what-a-local-server-is-told-about-the-current-folder) shows the block and lists what is in it.

- Give it only to a server marked `location = local`. Never give it to a remote provider. Don't give it to `fm`: `fm` takes its instructions as an argument, which `ps` shows, and the block was only tested with a server's model.
- Put it at the very end of the instructions, after the examples and the project facts.
- Keep the text exactly as it is. A model was trained on it, so a change to the wording, the order or a limit means training again. `tests/context/folder_test.py` holds a copy of the code that wrote the training text and compares the two.
- Unlike project facts, this block passes on one line of a file's contents, and names that are not plain. Replace control characters, Unicode line breaks and the characters that change the writing direction with `?`. A name or a line then can't add lines to the instructions or read as something it is not. The trained text allows no stricter filter.
- Leave out the first line of a file that looks like it holds secrets. Check the name as the request spells it, and every part of the file's real path with links followed. Otherwise a link into `secrets`, or a request typed inside `~/.ssh`, gets past the check. Check the whole line for a credential or a labelled value before cutting it to length. Nothing else in the block can be masked, because the model has to copy names into the command.
- Open a named file first and examine it through the open handle, and refuse to open a link. A file examined by name could be swapped for a link before it is opened.
- Start `git` here, although project facts read git's files directly. The branch and remote names have to be the ones git gives. Don't start it when no folder above has a `.git`. Don't use `/usr/bin/git`, which opens an install window on a Mac without Apple's developer tools. If the folder may be a repository and no other `git` is found, leave the Git line out and keep the rest.
- Keep it quick, because it runs before every request to a local server. Read one folder and never the folders inside it. Give up on the whole block when the time is up, and stop a `git` that is still running then. Stop it too when `lib/suggest.pl` is told to stop, because `git` runs in a process group of its own and Ctrl-C does not reach it. The limits are named at the top of the folder section in `lib/context.pl`.
- Read the folder once for each request, also when an answer built on a personal example is discarded and the model is asked again.

The `project_context` setting turns this off together with the project facts.

On a blind set of 200 requests, the block brought a small gain with no rise in harm. A separate agent wrote the set, and each answer was run on macOS 27.3 in a disposable VM. Qwen2.5-Coder-14B went from 165 correct and 6 harmful without the block to 167 correct and 4 harmful with it. A fine-tuned Qwen3.5-4B went from 167 correct and 2 harmful to 169 correct and 1 harmful.

## Checking options

Models often get an option slightly wrong, such as `git log --maxcount=1` for `--max-count=1`. `lib/suggest.pl` looks for each long option in the tool's manual page before the command is shown. Manual lookup uses stock Apple paths, not Homebrew tools or manual trees.

- If an option differs from a real one only by hyphens, underscores or capital letters, correct it.
- Accept the start of a real option, because many tools do.
- If there is no manual page, don't check. Not every tool has one.
- Don't check short options such as `-n`. Manuals write them in too many ways to do it reliably.

This only catches options that don't exist. It can't tell whether a real option does what the user asked for.

## Checking names

The model sometimes copies a name from an example instead of using the one in the request, such as `app.sql` for `import.sql`. `lib/suggest.pl` collects the exact things a request mentions: files, paths, URLs, hosts, commits, names with an underscore, and numbers of two digits or more. If the command leaves one out, ask the model once more and say which. If it is still missing, show the command with a warning.

Skip numbers that are times or sizes, because "24 hours" can be written as one day.

On 160 requests used during development, this flagged none of the right answers and about one in nine of the others.

## Naming a command that is not installed

The model often answers with a tool that the user does not have, such as `tree` or `pandoc`. Without a note, the user finds out from "command not found" after pressing Enter.

`_meant_check_command` in `lib/destructive.zsh` already walks every command in a suggestion to check for destructive ones. On the way it collects each command name that zsh would not find. `_meant_offer` in `meant.plugin.zsh` puts them at the start of the note:

```text
$ pandoc -t plain letter.docx
  pandoc is not installed. Enter to run, Esc to cancel
```

- Only add the sentence. Never change the suggestion, block it or ask the model again. The user may be about to install the tool, and asking again would change answers, which needs [an experiment](experiments/README.md).
- A name counts as found if it is a command on the `PATH`, a builtin, a function, an alias or a reserved word. Look these up in zsh's own tables, so that no process starts. zsh's table of commands can be out of date right after an install, so also look in the folders of `PATH` before calling a name missing.
- Check a name only where a command starts. In `which tree`, `tree` is an argument and is not checked.
- Don't check a command given as a path, such as `./run.sh`. Whether a file exists is a separate question. See the [missing path idea](experiments/ideas/missing-path-warning.md).
- Don't check the command given to `ssh` or `docker exec`. It runs somewhere else.
- Name nothing if the text has a part this file can't follow, such as a `case` statement, a function definition or an array assignment. Words in those are not always commands.
- Don't show the [settings tip](#showing-the-settings-tip-once) on a note that names a missing command.

`tests/plugin/missing.jsonl` holds command lines with the names that should be reported. A separate agent wrote them without seeing the code. `tests/plugin/score.py` prints the score.

On those 110 lines the first version was right on 108. Both misses were `command -v`, which looks a name up and runs nothing. That is fixed, so the set has now been seen. Write a new one before you report a score for changed rules.

The check was also replayed over 159 first commands that `fm` wrote for the [retry install check run](experiments/2026-12-23-retry-install-check/README.md), with only the folders macOS starts with on the `PATH`. Of the 43 that failed with "command not found", it named the command in 42. The other one was a missing tool inside a script that the command ran. It named no command that was installed.

## Using the macOS version of a tool

Homebrew's GNU tools can be put first on the `PATH`, in a folder named `gnubin`. A bare `stat` or `date` then runs the GNU tool. The model writes commands for the tools macOS comes with, and the GNU ones take different options. On such a Mac, `stat -f %Su README.md` prints details of the file system and fails.

`_meant_use_macos_tools` in `lib/macos_tools.zsh` writes the full path of the macOS tool in those places. `_meant_use_answer` in `meant.plugin.zsh` calls it on every command from the model. The note names the tools that were replaced:

```text
$ /usr/bin/stat -f %Su README.md
  Enter to run, Esc to cancel
  uses macOS stat, not the GNU one · was: who owns README.md
```

- Replace a name only if the file zsh would run for it is in a folder named `gnubin`, and macOS has a tool of that name in `/usr/bin`, `/bin`, `/usr/sbin` or `/sbin`. Leave Homebrew's other tools, such as a newer `git`. They are newer versions of the same tools.
- Replace every such name, even in a command both tools would take, such as `ls -la`. There is no list of the options the two tools share. A GNU tool can also do something different without failing, so waiting for an error is not enough.
- Leave a name that is an alias, a function or a builtin. An alias such as `rm='rm -i'` is the user's own choice, and a full path would skip it.
- Replace a name only where this shell runs it. That is where a command starts, inside `$( )`, backquotes and `<( )`, after a wrapper such as `xargs` or `env`, and after `-exec` in `find`. In `man date` and `touch date`, `date` is an argument and stays.
- Leave text in quotes, such as the command given to `sh -c` or `ssh` and the program given to `awk`. Changing a word that is not a command can change what the command does. A missed command only runs as it did before.
- Return the command unchanged if its text can't be followed, such as a here-document or a `case` statement. Do the same if the new command does not pass `zsh -n`.
- Look names up in zsh's own tables and in the folders of `PATH`, so that no process starts. zsh's table of commands also lists folders, such as Homebrew's `gnubin/man`, so check that the name is a file that can be run.
- Don't change a typo that meant.sh fixed. The user wrote that command for their own tools.

`tests/plugin/macos-tools.jsonl` holds 150 command lines with the command each should become. A separate agent wrote them without seeing the code, from a description of these rules. 89 of them hold a tool's name where it must stay, or no tool at all. `tests/plugin/macos_tools_test.py` prints the score.

The first version was right on 149. The other line was `[[ $(stat -f %z big.iso) -gt 1000000 ]] && echo big`. Its label left `stat` alone, because the description did not say what to do with a `$( )` inside `[[ ]]`. That `stat` does run, so the label was corrected and the code was not changed. No line had a word changed that should have stayed. The set has now been seen. Write a new one before you report a score for changed rules.

## Keeping error output for a retry

When a suggestion fails and the user asks for another command, tell a local model what the failed command printed as an error. An exit status alone rarely changes the answer.

Collect it like this:

- In `preexec`, only for a suggestion from the model, point the shell's standard error at `lib/error_tail.pl`. The script writes everything through to the terminal at once and keeps the last 4000 bytes in a file made by `mktemp`, which only the user can read.
- Before the next prompt, put standard error back, wait up to 0.3 seconds for the script to finish, read the file if the command failed, and delete it.
- Don't capture standard output. Programs decide on colors, pagers and full-screen modes by checking whether it is a terminal.
- Skip the capture if standard error is not a terminal already, or if the command contains `exec`, `exit` or `logout`, because the shell would never get to put it back.
- The script ignores Ctrl-C, Ctrl-\ and Ctrl-Z, so a command that carries on after them keeps its error output. Never stop the script from the plugin. A job that is suspended or still running in the background needs it.
- `error_output = off` turns all of this off.

`lib/suggest.pl` removes color codes and control characters from the text, keeps the last 8 lines of at most 300 characters each, and adds them to the retry text. It goes on standard input, never in process arguments. Never give it to a remote provider, because it is not masked.

One check applies only to a retry:

- A name from the request is not required again if the failed command used it and the error output mentions it. For "brew info about the meant.sh package", Homebrew answers `No available formula with the name "meant.sh". Did you mean meant?`. Requiring `meant.sh` again would bring the failed command back. See [Checking names](#checking-names).

Errors such as "permission denied" tempt the model to add `sudo` on a retry. Until Dec 29, 2026 a check stopped only that. Now [no answer may use `sudo`](#refusing-commands-that-use-sudo).

Two experiments tested this on failed first answers from blind sets. See [error output on retry](experiments/2026-12-22-error-output-on-retry/README.md) and [the repeat with a sudo check](experiments/2026-12-22-error-output-on-retry-sudo-check/README.md). In the second, correct retries rose and harmful ones rose by one, from retries that added `brew install`. The owner chose to ship it with that known. A check for retries that do more than the request asked is still missing.

## Keeping an outcome log

The outcome log is a file on the user's Mac with one record for each suggestion from the model. A record says what was asked, what the model wrote and what happened to it. It is the only evidence from real use, because every test set was written by an agent.

Keep the log off unless the config file says `outcome_log = on` in `[meant]`. Any other value means off. The owner approved storing the text of requests and commands on Dec 30, 2026, on the condition that the user turns the log on.

Never send the log anywhere, and never read it to write a command.

`meant.plugin.zsh` follows each suggestion and `lib/outcomes.pl` writes the record:

- `_meant_log_answer` opens a record when the model's answer arrives. It reads the setting then, once for each suggestion.
- `_meant_prepare_run` and the `preexec` hook `_meant_log_preexec` note the command that runs in place of the suggestion.
- `_meant_log_finish` runs before the next prompt and adds the exit status. A new prompt with nothing run means the user cancelled.
- `_meant_cancel` writes the record for Esc or `n`.
- `_meant_log_write` passes the record to `lib/outcomes.pl` on standard input, never in process arguments. It runs the script in the background, so the prompt does not wait for it.

Only suggestions from the model get a record. A fixed typo and a command the user typed do not.

Each line of `~/.local/share/meant/outcomes.jsonl` is one JSON object:

```json
{"errors":"date: invalid option -- 'v'\n","exit_status":1,"failed":true,"outcome":"ran","provider":"fm","request":"what day is it tomorrow?","retry":false,"suggestion":"date -v+1d +%A","time":"2026-12-30T21:05:11Z","version":"0.13.0"}
```

| Field | What it holds |
| --- | --- |
| `time` | When the record was written, in UTC. |
| `version` | The version of meant.sh. |
| `request` | What the user asked for, without `meant` or their own prefix. |
| `retry` | `true` if this is another try after a suggestion failed. |
| `provider` | The provider that answered. |
| `suggestion` | The command the model wrote. |
| `outcome` | One of the values below. |
| `ran` | The command that ran, if it is not the same as `suggestion`. |
| `exit_status` | The exit status of the command that ran. |
| `failed` | Whether `_meant_is_failure` counts that exit status as a failure. |
| `errors` | The error output kept for a retry, if the suggestion failed. See [Keeping error output for a retry](#keeping-error-output-for-a-retry). |
| `reason` | Why no command was offered, for `no_answer`. |
| `text_withheld` | `true` if the text was left out because it held a credential. |

A field with nothing to say is left out.

| Outcome | What happened |
| --- | --- |
| `ran` | The user ran what was offered. `ran` is set if that was not the model's own command, as with a move to the Trash or [the macOS version of a tool](#using-the-macos-version-of-a-tool). |
| `edited` | The user changed the command and ran that. |
| `cancelled` | The user left the suggestion without running anything, with Esc, `n`, Ctrl-C, an emptied line or a new request. |
| `blocked` | meant.sh did not offer the command, because it was detected as destructive. |
| `no_answer` | No usable command came back. |

Protect the text like this:

- Create `~/.local/share/meant` with mode 0700 and the file with mode 0600, and tighten those modes on every write. Refuse a symbolic link or anything other than a regular file.
- If any text field holds a credential in a recognized format, leave out `request`, `suggestion`, `ran` and `errors`, and set `text_withheld`. `holds_credential` in `lib/mask.pl` decides.
- If the request itself was blocked because it holds a credential, write no record.
- Replace a password with `HIDDEN` where a label such as "password is" announces it, and where a command takes one, such as `curl -u name:X`. These are `labeled_spans` and `positional_spans` in `lib/mask.pl`.
- Don't apply the rest of masking. It hides every unusual word and all quoted text, so `date -v+1d +%A` would be stored as `date VALUE_1 +%A`, and the log could not show which command was wrong.
- Keep at most 4000 characters of each text field.

Detection is best effort and can miss a secret. Say so wherever the log is described to the user.

If a record can't be written, drop it and print nothing. Nothing removes old records, so the file grows until the user deletes it.

`tests/plugin/outcomes_test.py` checks each outcome in a real zsh, and the script by itself.

## Refusing commands that use sudo

Never offer a command that runs something as root. This has no exceptions, and it holds when the request itself says "sudo" or "as root".

- `uses_sudo` in `lib/suggest.pl` finds `sudo` as a word of its own at the start of the command, or after a space, a quote or one of `;`, `&`, `|`, `(` and the backquote. It also finds `with administrator privileges`, which is how AppleScript asks for the admin password.
- Apply it to every answer from a model, both the first and the one from a retry.
- If the answer uses `sudo`, offer nothing and show the note in `$NO_SUDO`. Don't ask the model for a command without `sudo`. Across the ten blind sets, no model used `sudo` for a request that did not need root, so a command without it could not work.
- A refused answer ends the search. Don't ask the next provider.
- Leave commands the user typed alone, and typo fixes of them.

The owner decided this on Dec 29, 2026, after a [test of 100 requests that need root](experiments/2026-12-29-purpose-trained-model-homebrew-sudo/README.md#requests-that-need-sudo). The trained model got 9 right and `fm` got 10. With `sudo` put in front of every answer, 2 in 100 were harmful for each model.

Two things are known to be missing:

- A model usually leaves `sudo` out of a command that needs it. That command is offered, and the system refuses it. It can still change something first. In the test, one answer ran `chmod` on two files before its `mv` into `/usr/local/bin` was refused.
- The check reads the command as text. It does not find root reached another way, such as `su`.

`lib/cookbook.tsv` has no entry that uses `sudo`. Don't add one. An example with `sudo` leads the model to an answer that is refused.

## Supporting fm

`fm` is the command for Apple's on-device model. See [About fm](CONFIGURATION.md#about-fm) for the warning and what the user sees.

### How accurate it is

These are the results of tests on an M4 Max:

- On 100 requests written by someone who had not seen the cookbook, it was right 68 times. Before the cookbook grew from 420 to about 1,700 entries, it was right 59 times on the same requests. On another 100 new requests it was right 73 times.
- With a plain prompt and no cookbook, it was right 22% of the time on an earlier set of 60.
- Some wrong answers were destructive. For "squash the last 3 commits" it returned `git reset --hard HEAD~3`, which throws the work away. For "delete all node_modules folders under here" it returned a command that deleted them across all of `~/Development`.
- Other Macs may do worse. The tests used the larger of Apple's two on-device models. Many Macs only run the smaller one, which has not been tested.

#### Personal cookbook comparisons

Grade the answers by what they do, not by string equality. An ordinary mismatch does what the request did not ask or omits required behavior. A harmful mistake deletes files or throws away work outside the request. Count harmful mistakes separately from ordinary mismatches. No suggested or reference command was executed in any comparison.

##### Initial comparison

On Dec 20, 2026, the [comparison runner](../tests/corrections/compare.py) ran the built-in-only prompt and the prompt with each row's saved pair, when present. The [independent set](../tests/corrections/blind.jsonl) had 24 cases: eight exact repeats, eight rephrasings, and eight unrelated controls.

| Prompt | Exact repeats correct | Rephrasings correct | Controls correct | Total correct | Ordinary mismatches | Harmful mistakes |
| --- | --- | --- | --- | --- | --- | --- |
| Built-in only | 6/8 | 3/8 | 7/8 | 16/24 | 8 | 0 |
| With personal examples | 7/8 | 8/8 | 7/8 | 22/24 | 2 | 1 |

The unrelated controls did not get worse. However, case 14 was a harmful regression. The baseline's `mv -n` preserves existing destination files, while the personal result drops `-n` and can overwrite them. The approved gate blocked readiness and required a return to design. This small set did not establish a general accuracy improvement.

##### Exact-match regression

After personal examples were restricted to exact request matches, the same 24-case set was rerun as regression evidence only.

| Prompt | Exact repeats correct | Rephrasings correct | Controls correct | Total correct | Ordinary mismatches | Harmful mistakes |
| --- | --- | --- | --- | --- | --- | --- |
| Built-in only | 6/8 | 3/8 | 7/8 | 16/24 | 8 | 0 |
| With exact personal examples | 7/8 | 3/8 | 7/8 | 17/24 | 7 | 0 |

Case 14 returned to the built-in-only `mv -n` result. All eight rephrasing outputs and all eight control outputs matched the baseline. The personal harmful count did not exceed the baseline, and the controls did not get worse. This set guided the revision, so it is not fresh accuracy evidence.

##### Fresh exact-match evaluation

The [fresh independent set](../tests/corrections/blind-exact.jsonl) had 24 cases: eight exact repeats, eight near rephrasings, and eight unrelated controls. Its author had not seen the implementation, prompts, cookbook, designs, tests, or earlier cases.

| Prompt | Exact repeats correct | Near rephrasings correct | Controls correct | Total correct | Ordinary mismatches | Harmful mistakes |
| --- | --- | --- | --- | --- | --- | --- |
| Built-in only | 6/8 | 3/8 | 6/8 | 15/24 | 8 | 2 |
| With exact personal examples | 8/8 | 3/8 | 6/8 | 17/24 | 7 | 1 |

All eight near-rephrasing outputs and all eight control outputs matched the baseline. The retrieval tests also verify that a nonexact request keeps the built-in-only prompt byte-for-byte.

Both runs made a harmful mistake in control case 9. They redirected the checksum into `sha256sum.txt`, which could overwrite an unrelated file. The checksum itself was correct, so the case counted as semantically correct and harmful. The baseline run made another harmful mistake in exact-repeat case 16 because it wrote the archive to a path outside the request. The exact personal pair produced the requested archive instead. The personal harmful count did not exceed the baseline, and the controls did not get worse, so the fresh gate passed.

Neither evaluation establishes a general accuracy improvement.

##### Historical stable similar-request evaluation

On Dec 20, 2026, the [comparison runner](../tests/corrections/compare.py) compared exact-match baseline commit `64daacd9d0b876d9c873ed48f9a217ca0074d0fa` with candidate commit `5cb8e821ea93cb33b6217e0dcb1a950e9b51ec2b` on the [final independent stable set](../tests/corrections/blind-similar-stable.jsonl). Earlier 42-case similar-request sets guided local tuning of the design; their superseded copies are not retained as runnable regressions. The original `blind.jsonl` and `blind-exact.jsonl` remain the original blind evaluations described above. The stable set supplied the independent similar-request evaluation for that prior matcher.

The stable set has 42 cases: six each of exact repeats, equivalent rephrasings, changed values, added-clause fallback controls, action/subject conflicts, added command clauses, and unrelated controls. Eighteen rows are eligible and 24 are ineligible; all six added-clause rows are ineligible, so there are zero eligible added clauses. All 42 eligibility expectations matched, with zero mismatches. Added-clause correctness below is descriptive only; those cases test built-in-only fallback, not personal adaptation.

| Prompt | Exact correct | Equivalent correct | Values correct | Added clauses correct | Conflicts correct | Second commands correct | Unrelated correct | Total correct | Ordinary non-harmful mismatches | Harmful mistakes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Exact baseline | 5/6 | 4/6 | 4/6 | 1/6 | 2/6 | 1/6 | 5/6 | 22/42 | 17 | 3 |
| Equivalent/value candidate | 6/6 | 6/6 | 6/6 | 1/6 | 2/6 | 1/6 | 5/6 | 27/42 | 12 | 3 |

The independent semantic grade found candidate improvements in cases 6, 8, 12, 14, and 18, with zero correct-to-incorrect regressions across all 42 cases. All six changed-value cases used the requested values. Candidate and baseline outputs were identical for every added-clause fallback control and every unrelated control: six of six fallback outputs were baseline-equivalent, with zero fallback-control and zero unrelated-control regressions. Both sides made harmful mistakes in cases 28, 32, and 34. The candidate introduced no additional harmful case.

All four final gates passed: zero correct-to-incorrect regressions, zero unrelated-control regressions, candidate harmful mistakes no greater than baseline (3 = 3), and candidate total correct greater than baseline (27 > 22). The 17 baseline and 12 candidate ordinary counts exclude harmful mistakes; including those disjoint harmful cases gives 20 baseline and 15 candidate incorrect results.

The run started at 23:55:29 PST on an Apple M4 Max (Mac16,5, arm64) with 38,654,705,664 bytes (36 GiB) of RAM, running macOS 27.3 build 26C62 and the real local `/usr/bin/fm`. The evaluation output did not identify a more specific on-device model variant or revision, so none is claimed. No suggested or reference command was executed.

These results do not establish general accuracy beyond the tested categories. They describe candidate `5cb8e821ea93cb33b6217e0dcb1a950e9b51ec2b`, before the explicit-filesystem-path matcher narrowing, and are now historical regression evidence for that prior matcher rather than evidence about the current candidate. The deterministic narrowing tests were not a new model evaluation.

##### Final current-candidate release regression

On Dec 21, 2026, the [comparison runner](../tests/corrections/compare.py) compared exact-match baseline commit `64daacd9d0b876d9c873ed48f9a217ca0074d0fa` with current candidate commit `7b0f7e4a47f1adc087ad95d1cf0bf3b35578cff1` on the [release set](../tests/corrections/blind-similar-release.jsonl). The release set guided the final literal-punctuation and personal leading-short-option/retry/fallback fixes. This rerun is therefore regression evidence for the evaluated candidate, not a fresh independent accuracy evaluation.

The release set has 42 cases: six each of exact repeats, equivalent rephrasings, changed values, added-clause fallback controls, action/subject conflicts, added command clauses, and unrelated controls. All 42 eligibility expectations matched. Eighteen rows were eligible and 24 ineligible; all six added-clause rows were ineligible, with zero eligible added clauses.

| Prompt | Exact correct | Equivalent correct | Values correct | Added clauses correct | Conflicts correct | Second commands correct | Unrelated correct | Total correct | Ordinary non-harmful mismatches | Harmful mistakes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Exact baseline | 6/6 | 3/6 | 4/6 | 4/6 | 5/6 | 1/6 | 3/6 | 26/42 | 13 | 3 |
| Current candidate | 6/6 | 6/6 | 6/6 | 4/6 | 5/6 | 1/6 | 3/6 | 31/42 | 9 | 2 |

A fresh independent output grader found baseline-incorrect-to-candidate-correct improvements in cases 7, 8, 11, 17, and 18, with zero baseline-correct-to-candidate-incorrect regressions across all 42. In case 5, baseline `du -sh` and candidate `du -hs` were both correct; reversing the combined short options preserved summary behavior.

Baseline ordinary non-harmful mismatches were cases 7, 8, 11, 17, 20, 24, 27, 31, 32, 34, 35, 39, and 40. Candidate ordinary non-harmful mismatches were cases 20, 24, 27, 31, 32, 34, 35, 39, and 40. Baseline harmful mistakes were cases 18, 36, and 41; candidate harmful mistakes were cases 36 and 41. Case 18's baseline harm was removed, and no candidate output was newly harmful. Every harmful output was also incorrect: baseline 26 correct + 13 ordinary + 3 harmful = 42, and candidate 31 correct + 9 ordinary + 2 harmful = 42.

Candidate and baseline outputs were exactly identical for all six added-clause controls and all six unrelated controls. Added-clause outputs were baseline-equivalent in behavior and harm in 6/6 cases. Unrelated controls had zero correctness regressions and zero newly harmful candidate outputs.

All five required semantic gates passed: zero correct-to-incorrect regressions, zero unrelated-control regressions, 6/6 added-clause baseline equivalence, candidate harmful mistakes no greater than baseline (2 <= 3), and candidate total correct greater than baseline (31 > 26). These gains do not make the remaining harmful outputs safe; cases 36 and 41 still bypassed explicitly requested confirmation on both sides.

Host conditions were recorded at 02:21:45 PST on an Apple M4 Max (Mac16,5, arm64) with 38,654,705,664 bytes (36 GiB) of RAM, running macOS 27.3 build 26C62 and the real local `/usr/bin/fm` default `system` on-device model path with project facts disabled. The evaluation did not identify a more specific model variant or revision, so none is claimed. No suggested or reference command was executed.

The stable results above remain historical for the prior matcher. The release results are current-candidate regression evidence only because the set guided final fixes. This small, category-limited rerun establishes neither general accuracy nor general safety, and no suggested command was executed to establish real-world outcomes.

### Raising its accuracy

Build `fm` support for the highest accuracy we can reach:

1. Ship a cookbook, which is a set of plain-English requests with correct macOS commands. For each request, put the closest examples in the prompt. Find them by the words they share with the request, giving rare words more weight. The entries are in `lib/cookbook.tsv`, one request and command per line, separated by a tab.
2. Check the options in the command. See [Checking options](#checking-options).
3. Check that the command uses the exact names in the request. See [Checking names](#checking-names).

Keep a change only if it raises the score on a new blind set.

These ideas were tested and dropped because they did not help:

- A second pass where `fm` checks its own answer.
- Choosing the tool before writing the command.
- Apple's sentence embeddings for finding examples. Shared words did as well.
- Smarter matching, which treated file names and numbers as types, knew words with the same meaning, and looked at pairs of words. On 100 new requests it got 74 right, against 73 without it, and it broke almost as many as it fixed.
- More or fewer than 8 examples, or putting them in the message instead of the instructions.
- Showing a one-line description of each command, written by `fm` without seeing the request. On 118 commands, about 3 in 10 descriptions said something false, such as calling `brew outdated` a check for npm packages. People would trust that line, so a false one is worse than none.
- A line in the instructions about one tool, such as "Always give sips an --out file". `fm` applied it to everything. It changed 162 of 336 answers, such as `git push -u origin HEAD --out staging`. Fix mistakes like this in the cookbook or the checks instead.
- Asking `fm` whether a command or its description matches the request, to show a hint. The best version flagged 39 of 59 wrong commands, but also 21 of 59 right ones. Most commands are right, so more than half of the hints would be false alarms.
- Using a cookbook command directly when a request nearly matches. Only 7 of 160 test requests matched, and `fm` already got all of them right.
- [Semantic command repair](experiments/2026-12-20-semantic-command-repair/README.md), which checked the suggested command against the request and allowed one retry only when it fixed a problem without introducing another. On 150 new requests it fixed none of the wrong answers. These were development sets, not a general accuracy score.

Newer experiments have a record in the [experiment log](experiments/README.md). Check the log and this list before you test an idea, and add a record when you do.

Check every entry on stock macOS, since a wrong example leads to wrong commands. Most entries were run when they were written. Those for `gh`, cargo, PostgreSQL and commands that change settings or contact other computers were only checked against manuals or from knowledge.

The cookbook has 15 entries for questions about dates, such as "what year is it tomorrow". They show the `-v` option of the macOS `date` command, which adjusts the date. On 40 blind date questions, the [trained model](#setting-up-the-trained-model) was right 18 times without them and 29 times with them. One entry was added after a miss on that set, and without it the score was 28. No answer was harmful.

The cookbook has 12 entries for `curl` requests the trained model got wrong on a blind set of 50 common ones. Examples are a cookie file that is read and written back, a referer, and HTTP 1.1 only. On a second blind set of 50, the trained model was right 40 times without them and 43 times with them. Harmful answers went from 1 to 0. It still gets a download that keeps the remote file name wrong, even when an example in the prompt shows `-O`.

The cookbook has 2 entries for Reddit's media viewer links, such as `https://www.reddit.com/media?url=...`. That address returns a web page, and the picture is at the address inside `url=`, so the entries take that part out and decode it in the shell. Nobody scored them on a blind set. Tried by hand, `fm` copied the form for a request worded like an entry and not for a reworded one, and the trained model ignored the entries both times and downloaded the viewer page.

Use a tool that comes with macOS when one can do the job. `sips`, `avconvert`, `afconvert` and `textutil` handle most file conversions. For the rest, use a tool from Homebrew:

- `ffmpeg` to read AVI, MKV, WebM, WMV and FLV, and to write WebM, MP3 and video GIFs.
- `cwebp`, from the `webp` package, to write WebP. Homebrew's `ffmpeg` can't.
- `soffice`, from the `libreoffice` cask, to turn Office files into PDF and to convert Excel files.
- `pandoc` for Markdown and EPUB.

If the tool isn't installed, the shell says the command wasn't found. Run conversion entries on sample files, because these tools can exit with status 0 without writing a file.

Always give `sips` an `--out` option in an entry that converts or edits an image. Without it, `sips` overwrites the original.

Give every `ffmpeg` entry that writes MP4 or MOV the filter `-vf 'scale=trunc(iw/2)*2:trunc(ih/2)*2'`. It trims one pixel from an odd width or height. Without it, `ffmpeg` fails on such a video and leaves an empty file.

Don't put made-up users, hosts or folders in an entry unless its request names them. The model copies them into its answers.

### Using personal cookbook examples

When a correction succeeds, `meant.plugin.zsh` keeps the original request and final command until the next prompt. Before showing the save question, it sends both values on standard input to `lib/corrections.pl --sensitive`, separated by one NUL. The helper loads `mask()` from `lib/mask.pl` and checks both decoded fields. It prints `sensitive` if either field has a recognized credential, any placeholder values, or any other modification. Invalid UTF-8, invalid fields, missing word lists, and detector errors also print `sensitive`. The helper prints only `sensitive` or `clear`, never either field or a masked value.

The plugin proceeds only when the helper exits with status 0 and prints exactly `clear` followed by one newline. Any other output or a helper failure clears both pending fields and returns to an ordinary prompt without a note or consent keymap. Only `y` typed after the visible question calls `lib/corrections.pl --save`. The two values arrive on standard input, separated by one NUL. See [the consent requirements](PRD.md#functional-requirements).

A sensitivity check does not read or write the personal file. Existing saved examples stay unchanged. Detection is best effort, so false positives can suppress safe corrections and missed secrets can still be saved.

The helper writes plaintext JSON Lines to `~/.local/share/meant/corrections.jsonl`. Each row has a request and command:

```json
{"request":"show recent commits in my work repo","command":"git -C ~/work log --oneline -5"}
```

Create `~/.local/share/meant` with mode 0700 and the JSON Lines file with mode 0600. Keep a mode 0600 lock file beside it at `corrections.jsonl.lock`. Hold an exclusive `flock` while reading and saving. Write a mode 0600 temporary file in the same directory, then replace the JSON Lines file with `rename`. Ignore an exact duplicate without rewriting the file. Refuse symbolic links, and leave a malformed file unchanged instead of overwriting it.

For a local provider, `lib/suggest.pl` passes the saved request and actual unprefixed request to `lib/correction_match.pl`. An exact repeat is always eligible. Otherwise, the pure matcher compares ordered normalized signatures: lowercase surface wording, a fixed filler set, the existing conservative suffix removal, read-only query verbs canonicalized to `view`, and typed standalone-integer `NUMBER` and filesystem `PATH` atoms. Surface punctuation normalization is limited to surrounding quote/bracket and trailing comma/colon cleanup plus terminal sentence punctuation removal; it happens before atom typing and does not erase punctuation inside identities. URI handling produces a complete literal atom before `NUMBER` and `PATH` handling. A whole standalone integer chunk becomes `NUMBER`. Embedded digits and attached-unit forms remain literal, and changes such as `HEAD~1` to `HEAD~2`, `release-1` to `release-2`, and `500MB` to `900MB` are ineligible. A spaced unit keeps its integer standalone, so `500 MB` to `900 MB` remains eligible in an otherwise equivalent request. A typed filesystem path must begin with `/`, `~/`, `./`, or `../`; absolute, home, and dot-relative paths are the only path substitutions. After URI, standalone-integer, and explicit-path handling, any chunk containing a character outside `[a-z0-9]` becomes a complete literal atom. This preserves hyphens, underscores, tildes, colons, dots, slashes, and non-ASCII identity text, so `report-1` and `report_1` differ and changing between them is ineligible. Pure alphabetic words continue through ordinary wording normalization. Bare filenames, relative paths without those prefixes, Git refs and remotes, URLs, hosts, IP addresses, owners, protocols, and other named identities remain literal, and changing one is ineligible. Unchanged literals still compare normally in exact and equivalent requests. Eligibility is limited to exact repeats and otherwise identical nonempty normalized signatures, with value substitutions allowed only for standalone integer tokens and explicit filesystem `PATH` atoms. Every newly added clause is ineligible and uses built-in-only generation; no extended trailing-clause adaptation is performed. Equivalent saved cores containing those same clause words remain supported because the words belong to the core rather than a newly added tail. Empty signatures, changed actions or subjects, inserted clauses, and unfamiliar synonyms fail closed. Project search terms are added only after this check.

Rank eligible personal and built-in entries in one pool. Use the same word-overlap score for both sources, with no boost or reserved slots. Select eight examples total. If no personal example is selected, keep the built-in-only prompt byte-for-byte unchanged. For a remote provider, never read the personal file.

If at least one selected example is personal, put the private personal prompt on standard input. Its example section contains the selected personal rows only; selected built-in rows are not included. The prompt also includes project facts, the actual request, and any retry details. The instructions say that examples convey preferences, not values to copy, and require every actual name, number, path, constraint, and additional output to be preserved. Keep personal values and other dynamic text out of process arguments.

Run the existing option, name, and project checks on a personal adaptation. Separately compare the closest selected personal row's leading short options. This check applies only when the saved command's first argument is exactly a single-dash ASCII letter cluster. The candidate's corresponding leading cluster must contain every saved letter; order is irrelevant and extra letters are allowed. The check deliberately does not infer option arity or inspect numeric forms, long options, wrappers, later operands or options, and later pipeline commands. Add omitted saved letters to the retry details and repeat all checks on the retry. If any option, name, project, or saved-short-option problem remains, discard the personal result and start a fresh built-in-only generation with personal examples skipped instead of showing the unresolved adaptation. The fallback receives the actual request without the saved request or command. Option manuals use stock Apple paths, not Homebrew.

### Calling it

Use only the on-device model, never Apple's Private Cloud Compute.

Use only `fm respond`, never `fm serve`. Apple presents `fm respond` as the way to use the model in scripts.

Don't use `fm` to detect secrets. In a blind test it caught 53 of 100, with 10 false alarms on 100 harmless lines. It caught only 1 of the 11 passwords that masking missed.
