# Configuring meant.sh

meant.sh works without a config file. To change something, run `meant settings`. It opens a screen where you can see and change every setting:

```text
  When to help
  ❯ Mode                             ‹ auto ›
    Your own prefix                  not set
    Use facts about your project     ‹ on ›

  When a command is detected as destructive
    If the model wrote it            ‹ move to Trash or block ›
    If it's a fixed typo             ‹ ask for y ›

  Model
    Trained model                    Not set up
    Wait for an answer               ‹ 10 seconds ›

  Kept on this Mac
    Log of each suggestion           ‹ off ›
    Personal corrections             Open in editor

  ~/.local/share/meant/corrections.jsonl

  ↑↓ choose   ←→ change   r reset to default   Enter save   Esc cancel
```

`meant --settings` works too.

**Trained model** is not a setting in the config file. Press Enter on it to open what `meant setup` shows, where you can set up [the model trained for meant.sh](#the-model-trained-for-meantsh), turn it off or remove it. Afterward a key takes you back to the settings, and changes you had not saved are still there.

The screen saves to `~/.config/meant/config.ini`. It only changes the settings you changed, so your comments and everything else in the file stay.

You can also edit the file yourself. Create `~/.config/meant/config.ini` and include only the settings you want to change.

Changes take effect the next time you press Enter.

## All settings and their defaults

```ini
[meant]
automatic = on
project_context = on
destructive = confirm
error_output = on
highlight = on
outcome_log = off
providers = fm
; prefix: not set

[fm]
timeout = 10
destructive = block
```

| Setting | What it does |
| --- | --- |
| `automatic` in `[meant]` | Whether meant.sh looks at every line. See [Asking for help only when you want it](#asking-for-help-only-when-you-want-it). |
| `prefix` in `[meant]` | Your own word to use in place of `meant`. See [Using your own prefix](#using-your-own-prefix). |
| `project_context` in `[meant]` | Whether the model is told about the current project, and a local server about the current folder. See [Telling the model about your project](#telling-the-model-about-your-project). |
| `destructive` in `[meant]` | What happens when a fixed typo is detected as destructive. See [Changing what happens to destructive commands](#changing-what-happens-to-destructive-commands). |
| `error_output` in `[meant]` | Whether the model is told what a failed suggestion printed. See [Trying again after a suggestion fails](#trying-again-after-a-suggestion-fails). |
| `highlight` in `[meant]` | Whether a request turns cyan while you type it. See [Seeing what Enter will do](#seeing-what-enter-will-do). |
| `outcome_log` in `[meant]` | Whether meant.sh keeps a file that says what happened to each suggestion. See [Keeping a log of what happened to each suggestion](#keeping-a-log-of-what-happened-to-each-suggestion). |
| `providers` in `[meant]` | Which models write commands, in the order to try them. See [Using a model on a local server](#using-a-model-on-a-local-server). |
| `timeout` in `[fm]` | How many seconds to wait for `fm`. You can always press Ctrl-C to stop waiting. |
| `destructive` in `[fm]` | What happens when a command from `fm` is detected as destructive. |

## Asking for a command outright

meant.sh guesses whether a line is a command or plain English. The guess can be wrong when a request starts with the name of a real command. `what changed today` runs the `what` command, for example.

To skip the guess, put the whole line in double quotes:

```sh
"what changed today"
```

A line in double quotes always goes to the model, whatever **Mode** is set to. The model gets the text without the outer quotes. You can use apostrophes and more double quotes inside, as in `"make a folder called "My Dog""`. If you forget the closing quote, meant.sh still treats the line as a request.

Real commands that start with a quote still run as typed. These are lines such as `"ls" -la`, a single word such as `"ls"`, and a path such as `"./my tools/run"`. A line in single quotes is never a request.

Starting a line with `meant` asks outright too. See [Asking for help only when you want it](#asking-for-help-only-when-you-want-it).

## Asking for help only when you want it

By default, meant.sh looks at every line when you press Enter. To make it act only when you ask, set **Mode** to `only when asked` in `meant settings`, or turn `automatic` off in the config file:

```ini
[meant]
automatic = off
```

Then start a line with `meant` to ask for a command:

```sh
meant show me the last 5 commits
```

Lines without it run as typed, including typos. `/meant` works too, and so does [a line in double quotes](#asking-for-a-command-outright).

You can use the prefix with `automatic = on` as well. It asks the model even if the line looks like a real command.

### Using your own prefix

To type something shorter than `meant`, choose your own prefix:

```ini
[meant]
prefix = m
```

Then use it the same way:

```sh
m show me the last 5 commits
```

`meant` and `/meant` keep working. Your prefix has to start with a letter and can contain letters, numbers, `-` and `_`. You can put a `/` in front, as in `/m`. meant.sh ignores any other value.

Choose a name that isn't a command, an alias or a function. If it is one, the real command runs and meant.sh shows a note once per terminal.

## Seeing what Enter will do

While you type, a line turns cyan if Enter will send it to the model. A valid command or a typo keeps its usual colors.

This also covers the colors of a syntax highlighter such as zsh-syntax-highlighting. Without it, the highlighter marks the first word of a request such as `the last 5 commits` in red, because that word is not a command.

To turn the color off, set **Color requests** to `off` in `meant settings`, or set `highlight` in the config file:

```ini
[meant]
highlight = off
```

meant.sh also leaves the line alone if the `NO_COLOR` environment variable is set.

## Turning meant.sh off in one terminal

Set `MEANT_DISABLE` to turn meant.sh off without changing your config file:

```sh
export MEANT_DISABLE=1
```

Every line then runs as typed, including lines that start with `meant`. To turn it back on, run `unset MEANT_DISABLE`. Any value except `0` or an empty one turns meant.sh off.

Scripts don't need this, because meant.sh only acts on lines entered at an interactive prompt. Use it for programs that type into a terminal, such as `expect`, `tmux send-keys` or an AI agent. meant.sh can't tell them apart from a person, so they could run a suggestion by accident.

Set the variable in the environment of the program that starts the shell, or in `~/.zshrc` above the line that loads meant.sh. meant.sh then doesn't load at all, so you need to open a new terminal without the variable to use it again.

## Telling the model about your project

meant.sh looks at which project files are in the current folder and the ones above it, up to the top of the git repo. It uses them to suggest the right command. For example, "install dependencies" becomes `pnpm install` in a project that uses pnpm, and `cargo test` is suggested for "run the tests" in a Rust project.

It knows about projects that use npm, pnpm, yarn, bun, Python, Rust, Go, Swift, Ruby, Make, just, Docker Compose and git.

The model only gets short facts and names, such as "The package manager here is pnpm" and the names of your scripts. `fm` never gets the contents of your files.

A [model on a local server](#using-a-model-on-a-local-server) marked `location = local` is also told about the current folder. See [What a local server is told about the current folder](#what-a-local-server-is-told-about-the-current-folder).

To turn both off:

```ini
[meant]
project_context = off
```

### What a local server is told about the current folder

A request such as "sum the amount column of sales.csv" needs the column's number, and "move the three chapter files" needs their names. So a model on a local server that is marked `location = local` gets a few lines like these with every request:

```
About the current folder:
Files in the current folder: notes/, sales.csv
Git: branch main; branches dev, main; remotes origin
First line of sales.csv: date,region,amount
```

It gets:

- The first 60 names in the current folder, hidden ones included. Folders inside it are not opened. The list stops sooner if it would grow past 2,000 characters.
- The current git branch, and up to 20 branch names and 20 remote names. This line is left out if the folder is in a git repository and meant.sh finds no `git` from Apple's developer tools or Homebrew to ask.
- The first line, cut to 200 characters, of each text file under 1 MB that your request names exactly.

These are sent as they are. Nothing in them is replaced with a placeholder, because the model has to copy a name into the command. For that reason they only ever go to a model that runs on your Mac. `fm` and a server without `location = local` never get them.

The first line of a file is left out if the file looks like it holds secrets. The file's name is still listed. A file looks like that in any of these cases:

- Its name is one that often holds secrets, such as `.env`, `.zsh_history`, `id_ed25519`, `prod.tfvars` or `credentials.json`.
- A folder it is in has such a name, such as `secrets` or `.ssh`. This counts for the current folder and the ones above it too, and for the folder a link leads to.
- The line holds a credential in a format meant.sh recognizes, or a value after a label, such as `password=` or `API_KEY:`.

This check goes by names and known formats, so it can miss a secret. Don't name a file in a request if its first line must stay out of the model.

File names, branch names and first lines all come from whoever made the files. In a downloaded folder or a cloned repository that is someone else, and a name or a line could be worded to mislead the model. meant.sh only replaces characters that would break or reorder a line with `?`. Read a suggestion as carefully as you would without the folder.

If reading the folder takes longer than a second, the model is told nothing about it for that request.

## Requests that need sudo

meant.sh never suggests a command that uses `sudo`. This holds even if your request says "sudo" or "as root". If the model answers with one, meant.sh suggests nothing and shows this note:

```text
  that needs sudo, and meant.sh does not write commands that use it. Enter to run it as typed, Esc to dismiss
```

Write the command yourself if you need root. A command you type is never changed or stopped, and a typo in one is still fixed, so `suod ls` becomes `sudo ls`.

The reason is that the models are bad at these requests, and a wrong command does more damage as root. In a [test of 100 requests that need root](experiments/2026-12-29-purpose-trained-model-homebrew-sudo/README.md#requests-that-need-sudo), each model got about 1 in 10 right.

Sometimes the model leaves `sudo` out of a command that needs it. meant.sh can't tell, so it suggests the command, and the system refuses it with an error such as "permission denied".

A command that asks for your admin password through AppleScript is treated the same way.

## Trying again after a suggestion fails

If a command from the model fails, press Enter at the next prompt to ask for another one. The model is told which command failed, its exit status, and the last lines of error output it printed. An error such as `No available formula with the name "meant.sh". Did you mean meant?` often says what the right command is.

To collect that output, meant.sh passes the error output of each suggested command through a small script while it runs. You still see it as usual. Two things change for that one command:

- Its error output is a pipe, not the terminal. A few tools leave out colors or progress bars when they notice.
- The last 4000 bytes are kept in a temporary file that only you can read. meant.sh deletes it before the next prompt.

Commands you type yourself are never affected. The error output only goes to a model that runs on your Mac.

A retry never uses `sudo`, like any other suggestion. See [Requests that need sudo](#requests-that-need-sudo).

Read a retry as carefully as a first suggestion. It is more often right with the error output than without, but it is still wrong more often than not. See the [test results](experiments/2026-12-22-error-output-on-retry-sudo-check/README.md).

To pass only the exit status, set **Use its error output** to `off` in `meant settings`, or set `error_output` in the config file:

```ini
[meant]
error_output = off
```

## Saving corrected commands

When you edit or entirely replace an `fm` suggestion, run it, and it exits with status 0, meant.sh asks at the next prompt:

```text
  Save this correction for future suggestions? y/N
  show recent commits in my work repo
  → git -C ~/work log --oneline -5
```

Type `y` after the question appears to save the original request and final command. Enter, `n`, Esc, or any other printable key declines. Keys typed before the question appears don't count as consent. meant.sh doesn't offer to save an unchanged suggestion, a typo fix, a cancellation, a failed command, or a retry.

Before showing the question, meant.sh checks the complete original request and final command with the same masking detector used for remote providers. Masking replaces sensitive-looking values with placeholders before remote requests. If either field contains a recognized credential or a value that would be replaced, meant.sh skips the question and clears the pending correction. It also skips the question if the detector fails or returns an invalid result.

Detection is best effort. It can suppress a safe correction, and it can miss a secret. Existing saved examples are not checked or changed.

meant.sh uses a saved pair when you repeat the original request after removing `meant`, `/meant`, or your chosen prefix. It also uses a pair only for an equivalent normalized signature: supported wording changes, surrounding and terminal surface punctuation cleanup, and value-only changes to standalone integer tokens or explicit filesystem `PATH` values. Only a whole standalone integer is typed as a number. Embedded digits and attached-unit forms remain literal, so changes such as `HEAD~1` to `HEAD~2`, `release-1` to `release-2`, and `500MB` to `900MB` are ineligible. A spaced unit keeps the integer standalone, so `500 MB` to `900 MB` remains eligible in an otherwise equivalent request. Only surrounding and terminal surface punctuation is cleaned up. Internal hyphens, underscores, tildes, colons, dots, slashes, and non-ASCII identity text remain part of a complete literal atom, so `report-1` and `report_1` differ and changing between them is ineligible. A typed path must begin with `/`, `~/`, `./`, or `../`; these absolute, home, and dot-relative paths are the only filesystem path substitutions. Bare filenames such as `report.txt`, relative paths without those prefixes such as `Documents/foo`, Git refs and remotes, URLs, hosts, IP addresses, owners, protocols, and other named identities remain literal. Changing any of them is ineligible, while unchanged literals still work in exact and equivalent requests. Every newly added clause is ineligible and uses built-in-only generation. Equivalent saved cores containing those same clause words remain supported when the words are already part of the core rather than a newly added tail. The actual request's names, numbers, paths, and constraints take precedence over the saved example. Changed actions or subjects, unrelated requests, added clauses, and unfamiliar wording use built-in examples only. When personal examples are selected, the prompt's example section contains only the selected personal rows. For the closest selected personal row, an exact leading single-dash ASCII short-option cluster is a saved preference: the candidate's leading cluster must contain every saved letter, although their order can differ and extra letters are allowed. A missing saved letter joins the option, name, and project checks and triggers a retry. If any checked problem remains after that retry, meant.sh discards the personal adaptation and starts a fresh built-in-only generation without the saved request or command instead of showing the unresolved adaptation. Option manuals use stock Apple paths, not Homebrew. A similar request never runs the saved command directly.

On Dec 21, 2026, the evaluated candidate `7b0f7e4a47f1adc087ad95d1cf0bf3b35578cff1` passed all 42 eligibility checks (18 eligible and 24 ineligible) and all five semantic regression gates against exact baseline `64daacd9d0b876d9c873ed48f9a217ca0074d0fa`: 31/42 correct versus 26/42, zero correct-to-incorrect regressions, and two harmful outputs versus three. The release set guided the final punctuation and personal-option/fallback fixes, so this is regression evidence only, not a fresh accuracy or safety evaluation. See [detailed category and case results](TRD.md#final-current-candidate-release-regression).

Saved pairs go to `~/.local/share/meant/corrections.jsonl`. This is a plaintext file. Anyone or any process that can read it can read the requests and commands, so don't save a correction that contains a secret. The directory has mode 0700 and the file has mode 0600.

To add, edit or delete individual entries, run `meant settings`, select **Personal corrections**, and press Enter. The screen shows the file path. Enter opens that file directly in `${EDITOR:-vi}`, which means the command in `$EDITOR` when it is nonempty and `vi` otherwise. Editor commands can include arguments, such as `code --wait`. Ctrl-E is no longer a shortcut.

Opening the editor creates the file if it is missing. Preparation doesn't read or change existing entries. It also tightens the directory and file to the modes above. A symbolic link or anything other than a regular file is refused.

Each line is one JSON object with `request` and `command` strings. You can open a malformed file to repair it. meant.sh doesn't validate or rewrite the file after editing. It ignores malformed lines when reading examples and shows a warning. Saving another correction fails without changing a malformed file.

Opening personal corrections doesn't save the config file. Any unsaved settings keep their values and stay marked as changed when the editor closes. Press Enter on any actual setting afterward to save those pending settings.

Only local providers use saved examples. meant.sh never reads or sends this file for a remote provider.

To delete all saved personal examples, run:

```sh
rm ~/.local/share/meant/corrections.jsonl
```

## Keeping a log of what happened to each suggestion

meant.sh can keep an outcome log, a file with one line for each suggestion from the model. It is off by default. The log never leaves your Mac, and meant.sh never reads it to write a command. Its purpose is to show you, or whoever you choose to share it with, which suggestions were wrong.

To turn it on, set **Log of each suggestion** to `on` in `meant settings`, or set `outcome_log` in the config file:

```ini
[meant]
outcome_log = on
```

Each line of `~/.local/share/meant/outcomes.jsonl` then holds:

- your request, and the command the model wrote for it
- whether you ran the command, changed it first, or cancelled it, and the command you ran if you changed it
- the exit status, and the error output of a suggestion that failed
- which provider answered, the time and the version of meant.sh

Fixed typos and commands you type yourself are not logged.

This is a plaintext file. Anyone or any process that can read it can read your requests and commands. The directory has mode 0700 and the file has mode 0600.

meant.sh tries to keep secrets out of it. A password after a word such as "password", or in a place where a command takes one, is replaced by `HIDDEN`. If a request, a command or its error output holds a credential in a recognized format, such as an API key, the line is written without any of that text. Detection is best effort and can miss a secret, so read the file before you share it.

Turning the log off stops new lines. Nothing removes old ones, so the file grows until you delete it:

```sh
rm ~/.local/share/meant/outcomes.jsonl
```

The [technical requirements](TRD.md#keeping-an-outcome-log) list every field.

## Changing what happens to destructive commands

meant.sh tries to detect commands that delete files or throw away work. Detection is best effort. It can't see what a script, a `make` target or an `npm` script does, and it doesn't know every command that affects a remote system. It doesn't check commands you type yourself.

The check gives every suggestion one of three results:

| Result | Examples | To run it |
| --- | --- | --- |
| Looks read-only | `ls`, `git log`, `grep`, `df` | Enter |
| Detected as destructive | `rm`, `git reset --hard`, `dd`, `mkfs`, `find -delete`, `git push --force` | `y`, unless you change the setting below |
| Not sure | `npm run clean`, `./deploy.sh`, anything meant.sh doesn't recognize | Enter, with a note such as "may change things". If your request seemed to ask for something to be deleted, `y`. |

A command that replaces a file is detected as destructive. That includes `curl -O` when a file with the name from the URL is already in the folder, and a loop that renames files when one of the new names is taken.

A command from a model that sends a request which can change something on a server also needs `y`, because a sent request can't be taken back. This covers `curl` with `-d`, `-F`, `-T`, `--json` or a method such as `POST`, `PUT` or `PATCH`. A `DELETE` request is detected as destructive. With `destructive = allow` in `[fm]`, Enter runs these too.

```text
$ curl -d status=done https://example.com/hook
  🛑 Can't be undone: sends a request that can change something on a server. Type y to run, Esc to cancel
  was: tell the build hook we are done
```

See [how the check works](TRD.md#checking-for-destructive-commands).

Set `destructive` in the config file. It only affects commands that were detected, so even `block` can let a destructive command through.

| Value | What happens to a suggestion detected as destructive |
| --- | --- |
| `block` | It isn't put in the prompt. Your line stays, with a note saying what was blocked and why. For a simple `rm` from `fm`, you get [a command that uses the Trash](#moving-files-to-the-trash-instead). |
| `confirm` | It's shown with a warning, and only `y` runs it. |
| `allow` | It's shown with a warning, and Enter runs it. |

The setting in `[fm]` is for commands `fm` writes, and its default is `block`. The setting in `[meant]` is for fixed typos, and its default is `confirm`. They are separate, so `destructive = allow` in `[meant]` doesn't loosen `fm`.

If the value isn't `block`, `confirm` or `allow`, meant.sh uses the default.

### Moving files to the Trash instead

When `fm` suggests a simple `rm` and the setting is `block`, meant.sh offers a command that moves the same files to the Trash. The note says how many files match and names the first few:

```text
$ trash *.log
  Moves 5 items to the Trash instead of deleting. Type y to run, Esc to cancel
  a.log, b.log, c.log and 2 more · was: delete the old log files
```

You can get the files back from the Trash until you empty it. They still take up space until then.

The command stays blocked if it does more than delete files by name or a simple pattern, such as one with `sudo` or `&&`. It also stays blocked if a file doesn't exist or is a link, or if it would remove the current folder or your home folder.

With `confirm` or `allow`, you get the `rm` command itself.

## Using a model on a local server

> [!NOTE]
> This is off unless you set it up, with `meant setup` or by hand. In tests both models below were right far more often than `fm`, and they can still be wrong in ways that do damage. See the test results for [the model trained for meant.sh](experiments/ideas/purpose-trained-model.md) and for [Qwen2.5-Coder-14B](experiments/ideas/stronger-local-model.md).

meant.sh can ask a larger model that runs on your Mac in place of `fm`. For [the model trained for meant.sh](#the-model-trained-for-meantsh), `meant setup` installs and starts the server after you agree. For any other model, you install the server and start it yourself. meant.sh never does that for you.

The server has to speak the Chat Completions API, as `llama-server` from [llama.cpp](https://github.com/ggml-org/llama.cpp) does. Two setups were tested. Start with the first one.

### The model trained for meant.sh

This is [a small open model](https://huggingface.co/tuxracer/meant-sh-qwen3.5-4b-gguf), Qwen3.5-4B, trained further on macOS commands that were each checked by running them. On a blind test of 200 everyday requests it got 179 right, where `fm` got 122, and on one of 100 `curl` requests it got 87, where `fm` got 60. It gave fewer harmful answers on both. It answers about as fast as `fm`. The file is about 2.7 GB.

It was trained on the tools that come with macOS, and `curl` was tested against a local web server only. It does much worse outside them. In a [test of requests that need a Homebrew tool or `sudo`](experiments/2026-12-29-purpose-trained-model-homebrew-sudo/README.md) it got fewer than half of the Homebrew requests right, and `fm` did worse. Neither model could write commands that need `sudo`, so meant.sh [never suggests one](#requests-that-need-sudo). Nothing is known about how it does with other requests that need the network, or with a tool that downloads or needs a daemon, such as `docker` or `npm install`.

#### What your Mac needs

- A Mac with Apple silicon and macOS 27 or later, as for meant.sh itself.
- 16 GB of memory or more. The server holds about 3.4 GB while you are asking for commands. It gives most of that back after five minutes without a request, both after `meant setup` and with the start command in [Setting it up by hand](#setting-it-up-by-hand).
- About 3 GB of free disk space for the model file and the server.

A Mac with 8 GB of memory can load the model, but it leaves little room for other apps. That was not tested. If memory is short, stay with `fm`.

These numbers come from one Mac, an M4 Max with 36 GB of memory, on Dec 26, 2026:

| | The trained model | `fm` |
| --- | --- | --- |
| Memory while loaded | 3.4 GB | About 0.5 GB that could be measured |
| Memory after five minutes without a request | About 0.2 GB | Not measured |
| Disk space | 2.7 GB | None, it comes with macOS |
| Processor use between requests | Under 1% | None of its own |
| Kept running by | macOS after `meant setup`, or you in a terminal | macOS |

The first request after the server has unloaded the model took about 0.4 seconds longer than usual, because the model is loaded again. That was measured a few seconds after the unload. It can take longer after a long break, when macOS has to read the model file from disk again.

Of the 3.4 GB, 2.6 GB is the model file. macOS can drop that part when memory runs short and read it from disk again, which makes the next answer slow. The `fm` number is the memory of Apple's own model service after one request. macOS shares that model with other features and loads it when it chooses, so the real number can be higher.

#### Setting it up

Run `meant setup`. It says which model meant.sh uses now, how the trained model did against it in tests, and what each answer does:

```text
  Set up meant.sh

  meant.sh writes your commands with fm, the model built into macOS. There
  is also a model trained only for meant.sh. It runs on your Mac too, and
  it gets more commands right:

    trained for meant.sh  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━────  180 of 200 right
    built into macOS      ━━━━━━━━━━━━━━━━━━━━━━━━━───────────────  126 of 200 right

  Switch to the trained model?

    Enter  Yes. Download it (2.7 GB) and set it up.
    n      No. Keep the built-in model.
    ?      Show what setup does first.
```

Press Enter or `y` to go ahead. Press `?` to see every step first, as listed below. Any other key changes nothing. `meant --setup` works too, and so does Enter on **Trained model** in `meant settings`.

The offer opens with an animation that takes about two seconds. Any key skips it, and that key doesn't answer the question.

The same offer appears by itself once, under the title "Welcome to meant.sh", before the first prompt of the first new terminal after you install or update meant.sh. Keys you typed before it appeared don't answer it. It stays away if you have set `providers` yourself, if your Mac has less than 16 GB of memory, or if the model can't be set up on it. `meant setup` still works then, and on a Mac with less memory it warns you and Enter means no.

If you say yes, meant.sh does these things in order and stops at the first one that fails:

1. It runs `brew install llama.cpp`, unless `llama-server` is already installed. The Homebrew formula for meant.sh installs llama.cpp by default, so this step is often done already.
2. It downloads the model file to `~/.local/share/meant/models/` and checks it against the SHA-256 of the published file. A file that doesn't match is deleted. Ctrl-C stops the download, and the next try goes on where it left off.
3. It writes the launchd agent `~/Library/LaunchAgents/sh.meant.model.plist` and starts it. macOS then starts the server at every login, and again if it stops. The server listens only on `127.0.0.1`, port 8766, and runs with the options shown in [Setting it up by hand](#setting-it-up-by-hand). What it prints goes to `~/Library/Logs/meant/model.log`.
4. It puts `trained` first in `providers` in `~/.config/meant/config.ini` and adds the `[trained]` section shown in [Setting it up by hand](#setting-it-up-by-hand). Providers you already had stay behind it, in their order.

If something else already uses port 8766, such as a `llama-server` you started yourself, meant.sh says so and changes nothing. Stop that server and run `meant setup` again.

#### Turning it off or removing it

Run `meant setup` again once the model is set up. It says whether the server is answering and waits for one key:

| Press | To |
| --- | --- |
| Enter | Leave it as it is |
| `o` | Turn it off. meant.sh stops the server, removes the launchd agent and takes `trained` out of `providers`. The model file stays, so setting it up again downloads nothing. |
| `r` | Remove it. This does the same and also deletes the model file and the log. |
| `s` | Start the server again. This is only offered when the server is not answering. |
| `u` | Update it. This is only offered when a newer version of the model is out and the update below did not work. |

#### Getting a newer version of the model

You don't have to do anything. When an update of meant.sh comes with a newer version of the model, the first new terminal afterward starts the download in the background and says so in one line:

```text
  meant.sh is downloading a newer version of its model in the background (2.7 GB).
  The one you have keeps answering until it is ready.
```

You can keep working and close the terminal. When the file is downloaded and its SHA-256 matches, meant.sh restarts the server with it and deletes the older file. The switch takes a few seconds, and a request in that moment goes to `fm`.

If the download fails, the next new terminal goes on from where it stopped. If the server doesn't answer with the new file, meant.sh starts the older model again and stops trying. `meant setup` then offers the update with `u`. What the update did is in `~/Library/Logs/meant/model.log`.

This only happens if you set the model up with `meant setup`. A server you started by hand is left alone.

Neither `o` nor `r` uninstalls llama.cpp. To do that, run `brew uninstall llama.cpp`.

#### Setting it up by hand

Use these steps if you'd rather start the server yourself. Don't do both. `meant setup` uses the same port.

1. Install the server with `brew install llama.cpp`.
2. Start the server, and leave it running in its own terminal. The first start downloads the model from Hugging Face.

   ```sh
   llama-server -hf tuxracer/meant-sh-qwen3.5-4b-gguf \
     --host 127.0.0.1 --port 8766 --ctx-size 8192 --n-gpu-layers 999 --reasoning off \
     --sleep-idle-seconds 300
   ```

   Keep `--reasoning off`. The model was trained and tested to answer at once. Without the option it thinks before it answers, which is slower and was not tested.

   `--sleep-idle-seconds 300` unloads the model after five minutes without a request and loads it again for the next one. The server keeps running in between. Leave the option out to keep the model loaded all the time.

3. Add the server to `~/.config/meant/config.ini`.

   ```ini
   [meant]
   providers = trained, fm

   [trained]
   base_url = http://127.0.0.1:8766/v1
   model = meant-sh-qwen3.5-4b
   location = local
   timeout = 10
   ```

### Qwen2.5-Coder-14B

This larger model was tested first. On the second blind test it got 177 right, about the same as the trained model, and took about twice as long to answer. The file is about 9 GB.

1. Install the server with `brew install llama.cpp`.
2. Download the model.

   ```sh
   mkdir -p ~/Models
   curl --fail --location --output ~/Models/qwen2.5-coder-14b-instruct-q4_k_m.gguf \
     https://huggingface.co/Qwen/Qwen2.5-Coder-14B-Instruct-GGUF/resolve/main/qwen2.5-coder-14b-instruct-q4_k_m.gguf
   ```

3. Start the server, and leave it running in its own terminal.

   ```sh
   llama-server --model ~/Models/qwen2.5-coder-14b-instruct-q4_k_m.gguf \
     --host 127.0.0.1 --port 8765 --ctx-size 8192 --n-gpu-layers 999
   ```

4. Add the server to `~/.config/meant/config.ini`.

   ```ini
   [meant]
   providers = qwen, fm

   [qwen]
   base_url = http://127.0.0.1:8765/v1
   model = qwen2.5-coder-14b-instruct-q4_k_m
   location = local
   timeout = 10
   ```

### The settings for a server

`providers` lists who writes commands, in the order to try them. The default is `fm` alone. Any other name needs a section of its own, and you choose the name.

| Setting | What it does |
| --- | --- |
| `base_url` | Where the server listens. It must be on this computer, as `http://127.0.0.1` or `http://[::1]` with a port. |
| `model` | The name of the model to ask for. `llama-server` answers with the model it loaded, whatever the name. |
| `location` | Set it to `local` only if the model runs on your Mac and the server passes your text to nobody. Without it, the server is treated as remote. See [local and remote providers](TRD.md#local-and-remote-providers). |
| `timeout` | How many seconds to wait for an answer. The default is 10. |

If the server is not running, takes too long, returns an error or gives an answer that is not one command, the next provider in the list is asked. The note under the command says who answered and why. Leave `fm` out of the list if you don't want that.

A mistake in these settings leaves your line in the prompt, with a note that says what is wrong.

Commands from a server get a few [extra checks](../lib/request_checks.pl). If the request says that a file must not be replaced, or names the branch or the remote for a forced push, a command that goes against it is not offered. The checks only catch a few tools and wordings, so still read every command.

The `destructive` setting in `[fm]` applies to every command a model wrote, whichever provider it came from.

## About fm

`fm` is the command for Apple's on-device model, which comes with macOS 27. It doesn't need an API key, and your requests stay on your Mac.

> [!WARNING]
> `fm` can be dangerous. The model sometimes returns wrong commands, and some of them are destructive: they can delete files or throw away work that cannot be recovered. Read every command carefully before running it.

Before you use meant.sh, run `sudo fm license` to read and accept Apple's terms. meant.sh never does this for you.

See [how accurate it was in tests](TRD.md#how-accurate-it-is).
