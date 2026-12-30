# meant.sh: fix typos and write shell commands in plain English.
#
# This file handles the prompt: what Enter does, the notes under the line, the
# spinner, and confirming or canceling a suggestion. The decisions live in lib/:
#
#   lib/classify.zsh     is this line a command, a typo, or plain English?
#   lib/destructive.zsh  could this command delete something?
#   lib/trash.zsh        move files to the Trash instead of deleting them
#   lib/macos_tools.zsh  use the macOS tool where a GNU one of the same name would run
#   lib/settings.zsh     the screen that `meant settings` opens
#   lib/setup.zsh        what `meant setup` opens, to set up the trained model
#   lib/suggest.pl       ask the model for a command
#   lib/context.pl       find facts about the current project, such as "uses pnpm"
#   lib/mask.pl          hide secrets from models that don't run on this computer
#   lib/outcomes.pl      add a record to the outcome log, if the user turned it on
#
# fm, Apple's on-device model, writes the commands. Nothing is sent anywhere.
# `meant setup` adds a model trained for meant.sh, which also runs on this Mac.

# Do nothing outside an interactive shell, or if already loaded.
[[ -o interactive && -o zle ]] || return 0
(( $+_meant_dir )) && return 0

# True if the user, or a program that types into a terminal, set MEANT_DISABLE
# to anything but 0.
_meant_is_disabled() { [[ -n $MEANT_DISABLE && $MEANT_DISABLE != 0 ]]; }

# Change nothing in a shell that starts with it set.
if _meant_is_disabled; then
  unfunction _meant_is_disabled
  return 0
fi

typeset -g _meant_dir=${${(%):-%x}:A:h}    # the folder this file is in
typeset -g MEANT_VERSION=0.14.0

zmodload zsh/parameter zsh/zselect zsh/system
autoload -Uz add-zle-hook-widget
source "$_meant_dir/lib/classify.zsh"
source "$_meant_dir/lib/destructive.zsh"
source "$_meant_dir/lib/trash.zsh"
source "$_meant_dir/lib/macos_tools.zsh"

# ---- State --------------------------------------------------------------------

# What the prompt is waiting for:
#   idle       nothing, so Enter works as usual
#   suggested  the user to run or cancel a suggestion
#   failed     the user to run the line as typed, or change it
#   retry      the user to ask for another command after one failed
#   correction the user to consent to saving a successful edit
typeset -g _meant_state=idle
typeset -g _meant_line=''          # what the user typed
typeset -g _meant_suggestion=''    # the command offered for it
typeset -g _meant_source=''        # who wrote the suggestion: fm or typo
typeset -gi _meant_needs_y=0       # 1 when Enter is not enough to run it
typeset -gi _meant_accept=0        # 1 when the line should run now
typeset -g _meant_old_keymap=main

# The first fm suggestion and its unprefixed request. Re-offers change
# _meant_suggestion, so keep these separately until the edit runs or is abandoned.
typeset -g _meant_correction_request=''
typeset -g _meant_correction_suggestion=''
typeset -gi _meant_retry_offer=0   # retry suggestions and their edits are not corrections
# A successful correction waits here for the next prompt. Empty means none.
typeset -g _meant_pending_request=''
typeset -g _meant_pending_command=''

_meant_clear_correction() {
  _meant_correction_request='' _meant_correction_suggestion=''
}

typeset -g _meant_note=''          # text shown after the line
typeset -ga _meant_note_styles     # "start end style", counted from the note's start
typeset -g _meant_note_for=''      # the line the note belongs to
typeset -gi _meant_note_visible=0

_meant_reset() {
  [[ $_meant_state != idle ]] && zle && zle -K $_meant_old_keymap
  _meant_state=idle _meant_line='' _meant_suggestion='' _meant_source='' _meant_needs_y=0
  _meant_retry_offer=0
  # An edited command can fall through classification and run as an ordinary
  # command. Its candidate must survive this reset, but no other candidate does.
  [[ ${1:-} == keep_correction ]] || _meant_clear_correction
  _meant_hide_note
}

# The last suggestion the user ran, and what they had typed to get it.
typeset -g _meant_ran='' _meant_ran_for=''
typeset -gi _meant_ran_status=0
typeset -g _meant_ran_errors=''       # the last error output of that suggestion, if it failed

# ---- The outcome log ----------------------------------------------------------

# With `outcome_log = on`, each suggestion from the model gets one record in
# ~/.local/share/meant/outcomes.jsonl that says what happened to it. The log is
# off by default, because it puts the user's requests and commands on disk.
# Nothing in it leaves the computer. lib/outcomes.pl writes the file.
#
# A record is open from the model's answer until its outcome is known:
#   offered  the suggestion is in the prompt
#   running  zsh is running a command in its place
# Empty means no record is open.
typeset -g _meant_log_state=''
typeset -g _meant_log_request=''      # what the user asked for, without a prefix
typeset -g _meant_log_provider=''     # who answered
typeset -gi _meant_log_retry=0        # 1 if this is another try after a failed suggestion
typeset -g _meant_log_suggestion=''   # the command the model wrote
typeset -g _meant_log_offered=''      # the command put in the prompt, which can differ: a move to the Trash, or a macOS tool's path
typeset -g _meant_log_ran=''          # the command zsh ran

# True if the user turned the outcome log on.
_meant_keeps_outcome_log() { _meant_setting meant outcome_log; [[ $REPLY == on ]] }

# Open a record for the answer to a request, or write it at once if there is
# nothing for the user to decide. $1 is the request, $2 the provider, $3 is 1
# for another try, and $4 the result line from lib/suggest.pl. Call this after
# _meant_use_answer, because it reads what that did with the answer.
_meant_log_answer() {
  emulate -L zsh
  local REPLY
  _meant_keeps_outcome_log || return 0
  # (ps:\t:) splits the result line at tabs.
  local -a fields=("${(@ps:\t:)4}")
  _meant_log_request=$1 _meant_log_provider=$2 _meant_log_retry=$3
  _meant_log_suggestion='' _meant_log_offered='' _meant_log_ran=''
  case $fields[1] in
    (ok)
      _meant_log_suggestion=$fields[3]
      case $_meant_state in
        (suggested) _meant_log_offered=$_meant_suggestion _meant_log_state=offered ;;
        (failed) _meant_log_write no_answer '' '' '' 'not a usable command' ;;
        (*) _meant_log_write blocked ;;
      esac ;;
    # The request holds a credential, so nothing about it is written.
    (blocked) ;;
    (fail) _meant_log_write no_answer '' '' '' "$fields[2]" ;;
    (*) _meant_log_write no_answer '' '' '' 'unreadable answer' ;;
  esac
}

# Run from preexec. Note which command runs in place of an offered suggestion.
_meant_log_preexec() {
  emulate -L zsh
  [[ $_meant_log_state == offered ]] || return 0
  # _meant_prepare_run has already filled this in if the suggestion runs as it
  # was shown. Otherwise the user changed it. $1 is the line as typed, which is
  # empty when the shell keeps no history, and $3 is the command zsh will run.
  [[ -n $_meant_log_ran ]] || _meant_log_ran=${1:-$3}
  _meant_log_state=running
}

# Run before each prompt with the exit status of the last command, and its
# error output if a failed suggestion's was kept.
_meant_log_finish() {
  emulate -L zsh
  local -i exit_status=$1
  local errors=$2 outcome=edited
  local -i failed=0
  case $_meant_log_state in
    (running)
      [[ $_meant_log_ran == $_meant_log_offered ]] && outcome=ran
      _meant_is_failure "$_meant_log_ran" $exit_status && failed=1
      _meant_log_write $outcome $exit_status $failed "$errors" ;;
    # A new prompt with nothing run: Ctrl-C, or Enter on an emptied line.
    (offered) _meant_log_write cancelled ;;
  esac
}

# Hand the open record to lib/outcomes.pl and close it. $1 is the outcome. The
# rest are the exit status, 1 if that is a failure, the error output, and the
# reason no command was offered, each empty when it does not apply.
_meant_log_write() {
  emulate -L zsh
  local -a pairs=(
    outcome "$1" retry "$_meant_log_retry" provider "$_meant_log_provider" version "$MEANT_VERSION"
    request "$_meant_log_request" suggestion "$_meant_log_suggestion" ran "$_meant_log_ran"
    exit_status "${2:-}" failed "${3:-}" errors "${4:-}" reason "${5:-}"
  )
  _meant_log_state='' _meant_log_request='' _meant_log_provider='' _meant_log_retry=0
  _meant_log_suggestion='' _meant_log_offered='' _meant_log_ran=''
  [[ -x /usr/bin/perl ]] || return 0
  # The text goes through a pipe, never an argument, so `ps` can't show it.
  # (pj:\0:) joins the names and values with NUL, and one more ends the last.
  # The command runs in the background so the prompt does not wait for it. The
  # subshell around it keeps zsh from printing a job number.
  ( print -rn -- "${(pj:\0:)pairs}"$'\0' | /usr/bin/perl "$_meant_dir/lib/outcomes.pl" &>/dev/null & )
}

# ---- Keeping error output -----------------------------------------------------

# While a suggestion from the model runs, its error output passes through
# lib/error_tail.pl, which shows it as usual and keeps the last part in a file.
# If the command fails, the next try tells the model what it printed. An error
# such as "No available formula with the name X. Did you mean Y?" often says
# what the right command is, and an exit status alone does not.
#
# This costs something. For that one command standard error is a pipe, not the
# terminal, so a few tools leave out colors or progress bars there. The
# error_output setting turns it off.
typeset -gi _meant_keep_errors=0      # 1 when the command about to run is a suggestion
typeset -g _meant_errors_file=''      # where its error output is kept. Empty when none is.
typeset -gi _meant_terminal_errors=-1 # a copy of the terminal's standard error, to put back
typeset -gi _meant_errors_reader=0    # the process id of lib/error_tail.pl

# Run from preexec. Point standard error at lib/error_tail.pl for a suggestion.
_meant_start_keeping_errors() {
  emulate -L zsh
  (( _meant_keep_errors )) || return 0
  _meant_keep_errors=0
  _meant_setting meant error_output
  [[ $REPLY != off && -x /usr/bin/perl ]] || return 0
  # Leave standard error alone if it already goes somewhere other than the terminal.
  [[ -t 2 ]] || return 0
  # `exec zsh` and `exit` never come back to a prompt, so standard error would
  # never be put back. (z) splits the command into shell words, and (r) finds
  # the first word that matches.
  [[ -z ${${(z)1}[(r)(exec|exit|logout)]} ]] || return 0

  local file
  # mktemp makes a file that only the user can read.
  file=$(/usr/bin/mktemp "${TMPDIR:-/tmp}/meant-errors.XXXXXX" 2>/dev/null) || return 0
  # {name}>&2 opens a new file descriptor that is a copy of 2 and puts its
  # number in the variable.
  exec {_meant_terminal_errors}>&2
  # >(...) runs the script with a pipe as its standard input. Its own output
  # goes to the terminal, through the copy made above.
  exec 2> >(exec /usr/bin/perl "$_meant_dir/lib/error_tail.pl" "$file" >&$_meant_terminal_errors 2>/dev/null)
  _meant_errors_reader=$sysparams[procsubstpid]
  _meant_errors_file=$file
}

# Run before each prompt. Put standard error back, and set REPLY to the error
# output that was kept. Pass 1 if the command failed. Otherwise REPLY is empty.
_meant_stop_keeping_errors() {
  emulate -L zsh
  local -i failed=$1
  REPLY=''
  _meant_keep_errors=0
  [[ -n $_meant_errors_file ]] || return 0
  exec 2>&$_meant_terminal_errors
  exec {_meant_terminal_errors}>&-
  _meant_terminal_errors=-1

  # The script ends when the command has closed its side of the pipe. Wait up to
  # 0.3 seconds for that, so the last error text appears above the new prompt
  # and is in the file. A job that is still running in the background keeps the
  # pipe open, and then the script must stay too.
  local -i waited=0
  while (( waited++ < 30 )) && kill -0 $_meant_errors_reader 2>/dev/null; do
    zselect -t 1    # sleeps for a hundredth of a second
  done

  # $(<file) reads the file without starting another process.
  (( failed )) && REPLY=$(<$_meant_errors_file) 2>/dev/null
  /bin/rm -f -- $_meant_errors_file
  _meant_errors_file='' _meant_errors_reader=0
}

# Runs before each prompt. $? is the exit status of the command that just
# finished, so read it before anything else changes it.
_meant_precmd() {
  local -i exit_status=$?
  # Before anything here prints, because standard error may still be a pipe.
  local -i failed=0
  [[ -n $_meant_ran ]] && _meant_is_failure "$_meant_ran" $exit_status && failed=1
  _meant_stop_keeping_errors $failed
  local errors=$REPLY
  _meant_log_finish $exit_status "$errors"
  _meant_clear_correction
  (( exit_status == 0 )) || _meant_pending_request='' _meant_pending_command=''
  # Ctrl-C at a suggestion starts a new prompt without going through our keys.
  _meant_state=idle _meant_note='' _meant_note_styles=() _meant_note_visible=0
  _meant_ran_status=0
  _meant_restore_history_expansion
  _meant_take_back_name
  _meant_warn_about_taken_prefix
  if (( failed )); then
    _meant_ran_status=$exit_status _meant_ran_errors=$errors
  else
    _meant_ran='' _meant_ran_for='' _meant_ran_errors=''
  fi
}

# True if an exit status means that a command did not work.
_meant_is_failure() {
  emulate -L zsh
  local command=$1
  local -i exit_status=$2
  # 130, 141 and 143 mean it was stopped, often on purpose.
  (( exit_status == 0 || exit_status == 130 || exit_status == 141 || exit_status == 143 )) && return 1
  # For these, 1 only means "no match" or "there is a difference".
  if (( exit_status == 1 )) && [[ ${${(z)command}[(r)(grep|egrep|fgrep|rg|diff|cmp|pgrep|lsof|test|\[)]} != '' ]]; then
    return 1
  fi
  return 0
}

# Check both pending fields without exposing them in process arguments. The
# appended status keeps command substitution from hiding extra trailing newlines.
_meant_correction_is_clear() {
  emulate -L zsh
  local result
  result=$(
    print -rn -- "$_meant_pending_request"$'\0'"$_meant_pending_command" | \
      /usr/bin/perl "$_meant_dir/lib/corrections.pl" --sensitive 2>/dev/null
    print -rn -- $'\t'$?
  )
  [[ $result == $'clear\n\t0' ]]
}

# Runs when a new prompt appears. Offers another try if a suggestion just failed.
_meant_line_init() {
  emulate -L zsh
  _meant_forget_highlight
  _meant_keep_highlight_last
  if [[ -z $BUFFER && -n $_meant_pending_request && -n $_meant_pending_command ]]; then
    # Sensitive-looking input, malformed output, and helper errors all fail closed.
    if ! _meant_correction_is_clear; then
      _meant_pending_request='' _meant_pending_command=''
      return 0
    fi
    # Prepare the complete note before activating its answers. ZLE redraws after
    # this hook returns, so the drain in _meant_wait_for_key is still pre-visible.
    _meant_show_note normal $'\n  Save this correction for future suggestions? ' key y/N \
      normal $'\n  '"${(V)_meant_pending_request}"$'\n  → '"${(V)_meant_pending_command}"
    _meant_wait_for_key correction
    return
  fi
  (( _meant_ran_status )) && [[ -z $BUFFER ]] || return 0
  _meant_wait_for_key retry
  _meant_show_note normal "  That didn't work. " key Enter normal ' to try another command, or keep typing'
}

# ---- Notes --------------------------------------------------------------------

# Show text after the line. Arguments come in pairs: a style, then its text.
# Styles are normal, quiet, key, and danger. Only use emoji that are always two
# columns wide, such as 🛑. Others, such as ⚠️, garble the text after them.
_meant_show_note() {
  emulate -L zsh
  local -A colors=(normal default quiet fg=8 key fg=cyan danger fg=red,bold)
  local style text
  _meant_note='' _meant_note_styles=()
  for style text in "$@"; do
    _meant_note_styles+=("$#_meant_note $(( $#_meant_note + $#text )) $colors[$style]")
    _meant_note+=$text
  done
  _meant_note_for=$BUFFER
  _meant_stop_autosuggestion
  _meant_draw_note
}

# zsh-autosuggestions looks for suggestions in the background and shows them in
# the same place as our notes. If the user types fast, its answer arrives after
# Enter and wipes the note, so stop waiting for that answer.
_meant_stop_autosuggestion() {
  emulate -L zsh
  local pending=$_ZSH_AUTOSUGGEST_ASYNC_FD
  [[ -n $pending ]] || return 0
  if { true <&$pending } 2>/dev/null; then
    zle -F $pending
    exec {pending}<&-
  fi
  _ZSH_AUTOSUGGEST_ASYNC_FD=''
}

# Print text cut to fit on one line of the terminal, after the note's indent.
_meant_shorten() {
  emulate -L zsh
  local -i room=$(( COLUMNS - 4 ))
  if (( $#1 > room )); then print -rn -- "${1[1,room-1]}…"; else print -rn -- "$1"; fi
}

_meant_hide_note() {
  [[ -n $_meant_note ]] && POSTDISPLAY=''
  _meant_note='' _meant_note_styles=() _meant_note_visible=0
  region_highlight=(${region_highlight:#*memo=meant})
}

# POSTDISPLAY is the only way to show styled text after the line. Other plugins
# also change it, so this runs before every redraw.
_meant_draw_note() {
  emulate -L zsh
  [[ -n $_meant_note ]] || return 0
  # Hide the note while the line is different, but keep it. If the user undoes
  # the edit, we are still waiting for the same key and have to say so.
  if [[ $BUFFER != $_meant_note_for ]]; then
    if (( _meant_note_visible )); then
      POSTDISPLAY=''
      region_highlight=(${region_highlight:#*memo=meant})
      _meant_note_visible=0
    fi
    return 0
  fi
  _meant_note_visible=1
  POSTDISPLAY=$_meant_note
  region_highlight=(${region_highlight:#*memo=meant})
  [[ -n $NO_COLOR ]] && return 0
  local style
  local -a parts
  for style in $_meant_note_styles; do
    parts=(${=style})
    [[ $parts[3] == default ]] && continue
    region_highlight+=("$(( $#BUFFER + parts[1] )) $(( $#BUFFER + parts[2] )) $parts[3] memo=meant")
  done
}

# ---- Highlighting requests ----------------------------------------------------

# Syntax highlighters mark the first word of a request such as "the last 5
# commits" as a mistake, because it is not a command. That looks like something
# is wrong when it isn't. So a line that Enter will send to the model gets one
# color of its own, which also shows what Enter will do before it is pressed.

typeset -g _meant_request_style='fg=cyan'
typeset -g _meant_checked_line=''          # the line the answer below is for
typeset -gi _meant_checked_is_request=0    # 1 if Enter would ask the model about it
typeset -gA _meant_typo_memo               # see _meant_find_typo_again

# True unless the user turned the color off.
_meant_highlights_requests() { _meant_setting meant highlight; [[ $REPLY != off ]] }

# Forget what was worked out for the last prompt. A `cd` or a newly installed
# command can change the answer for the same line.
_meant_forget_highlight() {
  _meant_checked_line='' _meant_checked_is_request=0 _meant_typo_memo=()
}

# The same as _meant_fix_typo, for the highlighter. Finding a typo can take
# 50 ms, which is too slow to repeat on every key. The answer only depends on
# the first word and on whether the line has a space in it, so remember it for
# the rest of this prompt.
_meant_find_typo_again() {
  emulate -L zsh
  local line=$1 word key fixed
  _meant_first_word $line || return 1
  word=$REPLY key=$REPLY
  [[ $line == *[[:space:]]* ]] && key+=' '
  if (( ! $+_meant_typo_memo[$key] )); then
    fixed=''
    # The fixed line starts with the fixed word.
    _meant_fix_typo $line && _meant_first_word $REPLY && fixed=$REPLY
    _meant_typo_memo[$key]=$fixed
  fi
  fixed=$_meant_typo_memo[$key]
  [[ -n $fixed ]] || return 1
  REPLY=${line/$word/$fixed}
}

# Runs before every redraw, so it only does real work when the line changed.
_meant_highlight_request() {
  # `emulate` resets the user's options, so read this one first.
  local auto_cd=$options[autocd]
  emulate -L zsh
  region_highlight=(${region_highlight:#*memo=meant-request})
  # Always succeed. A failing hook stops the hooks of other plugins from running.
  [[ $CONTEXT == start && -z $NO_COLOR ]] || return 0
  _meant_is_disabled && return 0
  # Enter doesn't ask the model about these lines. It runs a suggestion, or a
  # line that the model just failed on, as it is.
  [[ $_meant_state == suggested ]] && return 0
  [[ $_meant_state == failed && $BUFFER == $_meant_line ]] && return 0
  if [[ $BUFFER != $_meant_checked_line ]]; then
    _meant_checked_line=$BUFFER _meant_checked_is_request=0
    if _meant_highlights_requests; then
      # _meant_split_prefix notes a taken prefix here so that the next prompt can
      # warn about it. Only Enter should cause that warning, so keep our own copy.
      local _meant_taken_prefix=''
      local -a reply
      _meant_plan "$BUFFER" $auto_cd _meant_find_typo_again
      [[ $REPLY == ask ]] && _meant_checked_is_request=1
    fi
  fi
  # Where two entries overlap, the later one wins, so this covers the colors a
  # syntax highlighter gave the line. It has to be a real color to do that:
  # zsh ignores "none" and "fg=default" on top of another entry.
  (( _meant_checked_is_request )) && region_highlight+=("0 $#BUFFER $_meant_request_style memo=meant-request")
  return 0
}

# Syntax highlighters paint from the same hook, and hooks run in the order they
# were added. Add ours again at each prompt, so it also comes after a plugin
# that loaded later than meant.sh.
_meant_keep_highlight_last() {
  emulate -L zsh
  add-zle-hook-widget -d line-pre-redraw _meant_highlight_request
  add-zle-hook-widget line-pre-redraw _meant_highlight_request
}

# ---- Settings -----------------------------------------------------------------

_meant_config_file() { REPLY=$HOME/.config/meant/config.ini }

# Set REPLY to a setting from the config file, or to nothing.
_meant_setting() {
  emulate -L zsh
  setopt extended_glob
  local wanted_section=$1 wanted_key=$2 file section='' row
  _meant_config_file; file=$REPLY
  REPLY=''
  [[ -r $file ]] || return 1
  while IFS= read -r row || [[ -n $row ]]; do
    row=${${row##[[:space:]]#}%%[[:space:]]#}
    case $row in
      (''|';'*|'#'*) ;;
      ('['*']') section=${row[2,-2]} ;;
      (*=*)
        if [[ $section == $wanted_section && ${${row%%=*}%%[[:space:]]#} == $wanted_key ]]; then
          REPLY=${${row#*=}##[[:space:]]#}
        fi ;;
    esac
  done < $file
  [[ -n $REPLY ]]
}

# Set REPLY to block, confirm or allow for whoever wrote a command. Unknown
# values are ignored. fm is blocked unless its own section says otherwise.
_meant_destructive_mode() {
  emulate -L zsh
  local source=$1 mode
  if [[ $source == fm ]]; then mode=block; _meant_setting fm destructive
  else mode=confirm; _meant_setting meant destructive; fi
  [[ $REPLY == (block|confirm|allow) ]] || REPLY=$mode
}

# True unless the user only wants help when a line starts with a prefix.
_meant_is_automatic() { _meant_setting meant automatic; [[ $REPLY != off ]] }

# ---- The "meant" prefix -------------------------------------------------------

# Set REPLY to the user's own prefix, such as m, or to nothing. A value that
# isn't a plain name is ignored, because zsh could give it another meaning.
_meant_own_prefix() {
  emulate -L zsh
  _meant_setting meant prefix
  _meant_is_valid_prefix "$REPLY" && return 0
  REPLY=''
  return 1
}

# True for a letter followed by letters, numbers, - or _. It may start with /.
_meant_is_valid_prefix() {
  emulate -L zsh
  setopt extended_glob
  [[ $1 == (/|)[[:alpha:]][[:alnum:]_-]# && $1 != (/|)meant ]]
}

# Set REPLY to the prefix to show in help: the user's own if it works, or meant.
_meant_prefix_for_help() {
  emulate -L zsh
  _meant_own_prefix && ! _meant_is_prefix_taken "$REPLY" || REPLY=meant
}

# True if zsh already runs something by this name. The real command wins then,
# so a prefix can't stop the user from running it.
_meant_is_prefix_taken() {
  emulate -L zsh
  if [[ $1 == /* ]]; then [[ -e $1 ]]; return; fi
  (( ${reswords[(Ie)$1]} )) || _meant_is_command "$1"
}

typeset -g _meant_taken_prefix=''      # a taken prefix the user just typed
typeset -g _meant_warned_prefix=''     # the one we already warned about
typeset -g _meant_lent_name=''         # see _meant_lend_name

# If a line starts with "meant", "/meant" or the user's own prefix, set reply to
# the prefix and the rest of the line.
_meant_split_prefix() {
  emulate -L zsh
  setopt extended_glob
  # The first word goes in $match[1]. Remove one separator character and leave
  # every later space in $match[3], so exact request identity stays lossless.
  [[ $1 == (#b)[[:space:]]#([^[:space:]]##)(|[[:space:]](*)) ]] || return 1
  local word=$match[1] rest=$match[3]
  if [[ $word != (/|)meant ]]; then
    _meant_own_prefix && [[ $word == "$REPLY" ]] || return 1
    if _meant_is_prefix_taken "$word"; then _meant_taken_prefix=$word; return 1; fi
  fi
  reply=("$word" "$rest")
}

# If a line asks for help, such as "meant show me the commits", set REPLY to the
# request. `meant`, `meant settings`, `meant setup` and `meant --version` are
# not requests.
_meant_without_prefix() {
  emulate -L zsh
  setopt extended_glob
  local -a reply
  _meant_split_prefix "$1" || return 1
  # Classification and meant's own options ignore surrounding whitespace, but
  # REPLY keeps the exact post-prefix request for capture and retrieval.
  local request=${${reply[2]##[[:space:]]#}%%[[:space:]]#}
  [[ -n $request && $request != -* && $request != (settings|setup) ]] || return 1
  REPLY=$reply[2]
}

# If the user asked for a command outright, set REPLY to the request. There are
# two ways to ask: start the line with a prefix, as in `meant show me the
# commits`, or put the whole line in double quotes, as in "show me the commits".
_meant_asked_request() {
  emulate -L zsh
  _meant_without_prefix "$1" || _meant_quoted_request "$1"
}

# Let a line such as `m` or `m --version` run the meant command below. The name
# only exists while that line runs, so it can't get in the way of a real command.
_meant_lend_name() {
  emulate -L zsh
  [[ $1 == meant ]] && return
  _meant_lent_name=$1
  functions[$1]='meant "$@"'
}

_meant_take_back_name() {
  emulate -L zsh
  [[ -n $_meant_lent_name ]] || return 0
  unfunction -- "$_meant_lent_name" 2>/dev/null
  _meant_lent_name=''
}

# Say once per terminal that the user's prefix now belongs to a real command.
_meant_warn_about_taken_prefix() {
  emulate -L zsh
  local prefix=$_meant_taken_prefix
  _meant_taken_prefix=''
  [[ -n $prefix && $prefix != $_meant_warned_prefix ]] || return 0
  _meant_warned_prefix=$prefix
  print -ru2 -- "meant.sh: $prefix is also a command, so it can't be your prefix. Use meant, or choose another prefix."
}

# What runs if someone types `meant` with nothing after it. Having a real
# command also stops syntax highlighting from marking the prefix as a mistake.
meant() {
  emulate -L zsh
  _meant_take_back_name
  if [[ $1 == --version ]]; then
    print -r -- "meant.sh $MEANT_VERSION"
  elif [[ $1 == (settings|--settings) ]]; then
    # The folder is gone if Homebrew updated meant.sh after this shell started.
    if [[ ! -r $_meant_dir/lib/settings.zsh ]]; then
      print -ru2 -- 'meant.sh was updated or moved. Open a new terminal and try again.'
      return 1
    fi
    _meant_remember_tip    # no need for the tip anymore
    source "$_meant_dir/lib/settings.zsh" && _meant_open_settings
  elif [[ $1 == (setup|--setup) ]]; then
    if [[ ! -r $_meant_dir/lib/setup.zsh ]]; then
      print -ru2 -- 'meant.sh was updated or moved. Open a new terminal and try again.'
      return 1
    fi
    _meant_remember_setup_offer    # no need to offer it in a new terminal anymore
    source "$_meant_dir/lib/setup.zsh" && _meant_open_setup
  else
    local REPLY
    _meant_prefix_for_help
    print -r -- "Type what you want after \"$REPLY\", then press Enter. For example:"
    print -r -- "  $REPLY show me the last 5 commits"
    print -r -- "To change how meant.sh works, run: $REPLY settings"
    print -r -- "To set up a more accurate model, or remove it, run: $REPLY setup"
  fi
}

# ---- History expansion --------------------------------------------------------

# zsh replaces text such as !! with an earlier command after Enter is pressed.
# In a suggestion, that would run something the user never saw and that was never
# checked. So show what it stands for first, then run the line exactly as shown.

typeset -g _meant_histchars=''           # the user's setting while ours is in use
typeset -gi _meant_expansion_is_off=0
typeset -g _meant_bang_hist=on           # whether the user has history expansion on

# Replace text such as !! in the line with what it stands for.
_meant_expand_history() {
  [[ $_meant_bang_hist == on ]] && zle .expand-history
}

# Make zsh run the next line exactly as it is. Changing the BANG_HIST option is
# too late at this point, but zsh reads histchars again for every character.
_meant_stop_history_expansion() {
  emulate -L zsh
  (( _meant_expansion_is_off )) && return
  _meant_histchars=$histchars _meant_expansion_is_off=1
  # The first two characters start an expansion. The third starts a comment, so
  # keep it. Without it, `rm a # b` would also delete b.
  histchars=$'\0\0'$histchars[3]
}

_meant_restore_history_expansion() {
  emulate -L zsh
  (( _meant_expansion_is_off )) || return 0
  histchars=$_meant_histchars _meant_expansion_is_off=0
}

# ---- The tip about settings ---------------------------------------------------

# An empty file that exists once the user has seen the tip. It isn't next to the
# config file, because that folder is often part of a dotfiles repo.
_meant_tip_file() { REPLY=$HOME/.local/state/meant/settings-tip-shown }

# Remember not to show the tip again. Fails if that can't be saved.
_meant_remember_tip() {
  emulate -L zsh
  local REPLY
  _meant_tip_file
  [[ -e $REPLY ]] && return 0
  { /bin/mkdir -p ${REPLY:h} && : >| $REPLY } 2>/dev/null
}

# Set REPLY to the tip the first time this is called on a computer. After that,
# fail. Also fail if we can't remember it, or the tip would show every time.
_meant_first_time_tip() {
  emulate -L zsh
  _meant_tip_file
  [[ ! -e $REPLY ]] && _meant_remember_tip || return 1
  _meant_prefix_for_help
  REPLY="Tip: run \"$REPLY settings\" to change how meant.sh works"
}

# ---- Offering the trained model -----------------------------------------------

# The first new terminal after meant.sh is installed or updated offers the
# model trained for meant.sh, once per computer. lib/setup.zsh has the offer.

# An empty file that exists once the offer was made, or `meant setup` was run.
_meant_setup_offer_file() { REPLY=$HOME/.local/state/meant/setup-offered }

# Remember not to make the offer again. Fails if that can't be saved.
_meant_remember_setup_offer() {
  emulate -L zsh
  local REPLY
  _meant_setup_offer_file
  [[ -e $REPLY ]] && return 0
  { /bin/mkdir -p ${REPLY:h} && : >| $REPLY } 2>/dev/null
}

# Runs before the first prompt of a terminal, and only then. It waits for the
# first prompt because some prompt themes show a warning when a plugin prints
# while the shell starts.
_meant_offer_setup_once() {
  # ${name:#pattern} leaves out the matching entries, so this never runs again.
  precmd_functions=(${precmd_functions:#_meant_offer_setup_once})
  emulate -L zsh
  local REPLY
  # After the first time, this one check is all a new terminal pays.
  _meant_setup_offer_file
  [[ -e $REPLY ]] && return 0
  [[ -t 0 && -t 1 && -r $_meant_dir/lib/setup.zsh ]] || return 0
  # Remember it before asking. If that can't be saved, don't ask, or the offer
  # would come back in every terminal.
  _meant_remember_setup_offer || return 0
  source "$_meant_dir/lib/setup.zsh" && _meant_open_setup first_run
  return 0
}

# ---- Updating the trained model -----------------------------------------------

# A file that holds the version of meant.sh that last saw to the trained model.
_meant_model_checked_file() { REPLY=$HOME/.local/state/meant/model-checked }

# Runs before the first prompt of a terminal, and only then. After meant.sh was
# updated, a Mac where the trained model is set up downloads the model file the
# new version names, in the background. lib/setup.zsh has the update.
_meant_update_model_once() {
  # ${name:#pattern} leaves out the matching entries, so this never runs again.
  precmd_functions=(${precmd_functions:#_meant_update_model_once})
  emulate -L zsh
  local REPLY
  # After the first terminal, reading this small file is all a new one pays.
  # $(<file) reads it without starting a process.
  _meant_model_checked_file
  [[ -r $REPLY && "$(<$REPLY)" == $MEANT_VERSION ]] && return 0
  [[ -r $_meant_dir/lib/setup.zsh ]] || return 0
  source "$_meant_dir/lib/setup.zsh" && _meant_setup_update_in_background
  return 0
}

# ---- Suggestions --------------------------------------------------------------

# Set REPLY to a sentence that names the commands in the checked suggestion
# that are not installed, such as "pandoc is not installed. ". Fails if there
# are none. _meant_check_command finds them.
_meant_missing_sentence() {
  emulate -L zsh
  (( $#_meant_missing )) || return 1
  if (( $#_meant_missing == 1 )); then
    REPLY="$_meant_missing[1] is not installed. "
  else
    # (j:, :) joins the names with a comma and a space.
    REPLY="${(j:, :)_meant_missing} are not installed. "
  fi
}

# Put a command in the prompt and wait for the user. $3 is extra text for the
# note. $4 is what the user seemed to ask for: deletes, keeps, or unknown.
_meant_offer() {
  emulate -L zsh
  local command=$1 source=$2 extra=$3 intent=$4 mode
  _meant_destructive_mode $source; mode=$REPLY
  _meant_check_command "$command"

  # Compare the command with what the user asked for. This only adds caution.
  local surprise='' likely_deletes=0
  if [[ $_meant_level == destructive && $intent == keeps ]]; then
    surprise=$'\n  This may not be what you asked for.'
  elif [[ $_meant_level == unsure && $intent == deletes && $_meant_reason != 'creates files or folders' ]]; then
    likely_deletes=1
  fi
  # A command from the model that changes something outside this computer can't
  # be undone either, so it waits for y. A typo the user wrote is left alone.
  local cannot_undo=''
  [[ -n $_meant_confirm_reason && $source == fm && $_meant_level != destructive ]] && cannot_undo=$_meant_confirm_reason

  if [[ $_meant_level == destructive && $mode == block ]]; then
    # A blocked rm may have a version that can be undone.
    if [[ $source == fm ]] && _meant_use_trash "$command"; then
      _meant_offer_trash "$REPLY" "$extra" "$surprise" "${reply[@]}"
      return
    fi
    _meant_reset
    _meant_show_note danger $'\n  🛑 Blocked' normal ": $source suggested a command detected as destructive. It $_meant_reason.$surprise" \
      quiet $'\n  '"$(_meant_shorten "$command")"
    return
  fi

  _meant_suggestion=$command _meant_source=$source
  _meant_needs_y=0
  [[ $_meant_level == destructive && $mode == confirm ]] && _meant_needs_y=1
  (( likely_deletes )) && [[ $mode != allow ]] && _meant_needs_y=1
  [[ -n $cannot_undo && $mode != allow ]] && _meant_needs_y=1
  BUFFER=$command CURSOR=$#command
  _meant_wait_for_key suggested

  local -a details=()
  [[ $_meant_level == unsure ]] && details+=("$_meant_reason")
  [[ -n $extra ]] && details+=("$extra")
  details+=("was: $_meant_line")

  local -a note
  if [[ $_meant_level == destructive ]]; then
    note=(danger $'\n  🛑 Detected as destructive' normal ": $_meant_reason.$surprise ")
  elif (( likely_deletes )); then
    note=(danger $'\n  🛑 May delete something' normal ', because you asked for that. ')
  elif [[ -n $cannot_undo ]]; then
    note=(danger $'\n  🛑 Can\'t be undone' normal ": $cannot_undo. ")
  else
    note=(normal $'\n  ')
  fi
  # Say so before the user finds out from "command not found". The command
  # stays as it is, because the user may know something we don't.
  local has_missing=0
  if _meant_missing_sentence; then
    has_missing=1
    note+=(normal "$REPLY")
  fi
  if (( _meant_needs_y )); then note+=(normal 'Type ' key y normal ' to run, '); else note+=(key Enter normal ' to run, '); fi
  note+=(key Esc normal ' to cancel' quiet $'\n  '"$(_meant_shorten "${(j: · :)details}")")
  # Keep the tip away from warnings, so it can't distract from them.
  if [[ $_meant_level != destructive ]] && (( ! _meant_needs_y && ! likely_deletes && ! has_missing )) && [[ -z $cannot_undo ]] && _meant_first_time_tip; then
    note+=(quiet $'\n  '"$(_meant_shorten "$REPLY")")
  fi
  _meant_show_note "${note[@]}"
}

# Offer a command that moves files to the Trash, in place of a blocked rm. $2 is
# extra text for the note and $3 a warning. The rest are the files it would move.
_meant_offer_trash() {
  emulate -L zsh
  local command=$1 extra=$2 surprise=$3
  shift 3
  local count="$# items"
  (( $# == 1 )) && count='1 item'
  # Name the first few. (V) makes control characters in a file name visible.
  local names=${(j:, :)${(@V)@[1,3]}}
  (( $# > 3 )) && names+=" and $(( $# - 3 )) more"

  _meant_suggestion=$command _meant_source=fm _meant_needs_y=1
  BUFFER=$command CURSOR=$#command
  _meant_wait_for_key suggested
  local -a details=("$names")
  [[ -n $extra ]] && details+=("$extra")
  details+=("was: $_meant_line")
  _meant_show_note normal $'\n  '"Moves $count to the Trash instead of deleting.$surprise Type " key y normal ' to run, ' \
    key Esc normal ' to cancel' quiet $'\n  '"$(_meant_shorten "${(j: · :)details}")"
}

# Leave the line alone and offer to run it as typed.
_meant_fail() {
  emulate -L zsh
  _meant_wait_for_key failed
  _meant_show_note normal $'\n  '"$1. " key Enter normal ' to run it as typed, ' key Esc normal ' to dismiss'
}

# Switch to a copy of the user's keys where only the answer keys differ.
_meant_wait_for_key() {
  emulate -L zsh
  [[ $_meant_state == idle ]] && _meant_old_keymap=${KEYMAP:-main}
  _meant_state=$1
  if [[ $_meant_state == correction ]]; then
    # Discard input queued before the visible question, then activate y. Input
    # typed after this hook returns is handled normally, including printable
    # keys that dismiss the question and insert themselves.
    local key
    while read -s -t 0 -k 1 key; do :; done
  fi
  bindkey -D _meant_pending 2>/dev/null
  bindkey -N _meant_pending $_meant_old_keymap
  if [[ $_meant_state == correction ]]; then
    # A printable key that is not an answer dismisses the question and then
    # inserts itself. Specific answers below replace these generic bindings.
    bindkey -M _meant_pending -R ' '-'~' _meant_correction_key
    # UTF-8 arrives through zsh's high-byte range, written \M-^@ to \M-^?.
    # Override its inherited self-insert bindings too, for keys such as é.
    bindkey -M _meant_pending -R "\M-^@"-"\M-^?" _meant_correction_key
    bindkey -M _meant_pending '^[' _meant_discard_correction '^M' _meant_discard_correction '^J' _meant_discard_correction \
      y _meant_save_correction n _meant_discard_correction
  else
    bindkey -M _meant_pending '^[' _meant_cancel y _meant_yes n _meant_no
  fi
  zle -K _meant_pending
}

# ---- Asking the provider ------------------------------------------------------

# Ask the providers for a command, with a spinner after the line until one
# answers. The name of the provider being asked shows next to the spinner.
# After a suggestion failed, pass that command, its exit status and the error
# output that was kept for it.
_meant_ask() {
  emulate -L zsh
  setopt local_traps
  if [[ ! -x /usr/bin/perl ]]; then _meant_fail 'meant.sh needs Perl'; return; fi

  local request=$_meant_line
  _meant_asked_request "$_meant_line" && request=$REPLY
  # A suggestion that is still in the prompt was changed into this request.
  [[ $_meant_log_state == offered ]] && _meant_log_write cancelled
  # For the outcome log, before the request gets longer below.
  local asked=$request
  local -i is_retry=0
  # Say what went wrong if this is another try.
  # The error output comes last, because it can have several lines.
  if [[ -n $1 ]]; then
    is_retry=1
    request+=$'\n'"$1"$'\n'"$2"$'\n'"${3:-}"
  fi

  _meant_setting meant project_context
  local project_context=$REPLY
  _meant_setting fm timeout
  local timeout=$REPLY result='' interrupted=0
  # The line goes through a pipe, never an argument, so `ps` can't show it.
  local -i answer_fd process
  exec {answer_fd}< <(MEANT_PROGRESS=1 MEANT_TIMEOUT=$timeout MEANT_CONTEXT=$project_context exec /usr/bin/perl "$_meant_dir/lib/suggest.pl" 2>/dev/null < <(print -rn -- "$request"))
  process=$sysparams[procsubstpid]
  trap 'interrupted=1' INT

  local -a frames=(⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏)
  local -i frame=0 seconds
  local -F started=$SECONDS
  local hint row
  local provider=''    # who is being asked, once lib/suggest.pl has said so
  local -a ready
  while (( ! interrupted )); do
    seconds=$(( SECONDS - started ))
    hint=''
    (( seconds >= 3 )) && hint=" · ${seconds}s · Ctrl-C to stop"
    _meant_show_note key "  $frames[frame++ % $#frames + 1]" quiet " meant${provider:+ · $provider}$hint"
    zle -R
    # Wait a twelfth of a second for a line before drawing the next frame.
    zselect -t 8 -a ready -r $answer_fd || continue
    # The end of the output without a result leaves $result empty, which is
    # reported as an answer that could not be read.
    IFS= read -r -u $answer_fd row || break
    # "asking<TAB>name" says which provider is being asked now. It comes again
    # with another name if that provider can't answer. Any other line is the
    # result.
    if [[ $row == asking$'\t'* ]]; then
      provider=${row#asking$'\t'}
    else
      result=$row
      break
    fi
  done

  if (( interrupted )); then
    kill $process 2>/dev/null
    exec {answer_fd}<&-
    _meant_reset
    return
  fi
  exec {answer_fd}<&-
  # Throw away keys pressed while waiting. An impatient Enter must not run a
  # suggestion nobody has read.
  local key
  while read -s -t 0 -k 1 key; do :; done
  _meant_hide_note
  _meant_use_answer "$result"
  _meant_log_answer "$asked" "$provider" $is_retry "$result"
}

# Succeeds if zsh can read $1 as a command. zsh -n reads it without running it.
_meant_is_valid_zsh() {
  emulate -L zsh
  print -r -- "$1" | ${commands[zsh]:-/bin/zsh} -fn 2>/dev/null
}

# Act on the result line from lib/suggest.pl.
_meant_use_answer() {
  emulate -L zsh
  local -a fields=("${(@ps:\t:)1}")
  case $fields[1] in
    (ok)
      local command=$fields[3]
      if [[ -z $command ]] || ! _meant_is_valid_zsh "$command"; then
        _meant_fail 'fm did not return a usable command'
        return
      fi
      # The model writes for the tools macOS comes with. Where a GNU tool of
      # the same name would run, write the path of the macOS one.
      local uses_macos_tools=''
      _meant_use_macos_tools "$command"
      if (( $#reply )) && _meant_is_valid_zsh "$REPLY"; then
        command=$REPLY
        _meant_macos_tools_sentence "${reply[@]}"
        uses_macos_tools=$REPLY
      fi
      local hidden=''
      (( fields[2] == 1 )) && hidden='1 value hidden'
      (( fields[2] > 1 )) && hidden="$fields[2] values hidden"
      local -a extra=()
      [[ -n $fields[4] ]] && extra+=("$fields[4]")    # such as "git log has no option --x"
      [[ -n $hidden ]] && extra+=("$hidden")
      [[ -n $uses_macos_tools ]] && extra+=("$uses_macos_tools")
      _meant_offer "$command" fm "${(j: · :)extra}" "$fields[5]" ;;
    (blocked)
      _meant_reset
      _meant_show_note danger $'\n  Not sent' normal ': this looks like it contains an API key or another credential.' ;;
    (fail) _meant_fail "$fields[2]" ;;
    (*) _meant_fail 'meant.sh could not read the answer' ;;
  esac
}

# ---- Keys ---------------------------------------------------------------------

# Enter. Runs outside `emulate`, so other plugins see the user's own options.
_meant_accept_line() {
  # A new command supersedes any correction left by the previous prompt.
  [[ $CONTEXT == start ]] && _meant_pending_request='' _meant_pending_command=''
  local preserve_correction=''
  if _meant_is_disabled; then
    _meant_accept=1    # turned off after the shell started
  else
    if [[ $CONTEXT == start ]]; then
      _meant_bang_hist=$options[banghist] _meant_glob_dots=$options[globdots] _meant_case_glob=$options[caseglob]
      _meant_decide "$options[autocd]"
    else
      _meant_accept=1    # a continuation line, select or vared
    fi
    # preexec finalizes only the command that actually runs. Keep its candidate
    # through continuation accepts and any re-offered confirmation until then.
    [[ -n $_meant_correction_suggestion ]] && preserve_correction=keep_correction
  fi
  if (( _meant_accept )); then
    _meant_reset $preserve_correction
    zle _meant_original_accept_line -- "$@"
  fi
}

# Remember the first fm suggestion when the user starts changing it. Later
# re-offers must not replace this original with the edited command.
_meant_capture_correction() {
  emulate -L zsh
  [[ $_meant_state == suggested && $_meant_source == fm ]] && (( ! _meant_retry_offer )) || return 0
  [[ -z $_meant_correction_suggestion && $BUFFER != $_meant_suggestion ]] || return 0
  _meant_correction_suggestion=$_meant_suggestion
  if _meant_asked_request "$_meant_line"; then
    _meant_correction_request=$REPLY
  else
    _meant_correction_request=$_meant_line
  fi
}

# Run from preexec with the complete command, after every continuation has been
# accepted. _meant_precmd keeps the pair only if that command succeeds.
_meant_finish_correction() {
  emulate -L zsh
  # ${1//[[:space:]]/} removes whitespace. An empty result runs no command.
  if [[ -n $_meant_correction_suggestion && -n ${1//[[:space:]]/} && $1 != $_meant_correction_suggestion ]]; then
    _meant_pending_request=$_meant_correction_request
    _meant_pending_command=$1
  else
    _meant_pending_request='' _meant_pending_command=''
  fi
  _meant_clear_correction
}

# Set REPLY to what Enter does with a new line:
#   own   run it, because it is `meant` alone or with one of its own options.
#         reply[1] is the prefix that was typed.
#   run   run it as typed
#   typo  offer a fixed line, which is in reply[1]
#   ask   ask the model for a command
# The highlighter calls this too, so that it shows what Enter will really do.
# $3 is the typo finder for _meant_classify.
_meant_plan() {
  emulate -L zsh
  setopt extended_glob
  local line=$1 auto_cd=$2 find_typo=${3:-_meant_fix_typo}
  # `meant` alone, or with one of its own options, runs like any command.
  if _meant_split_prefix "$line" && ! _meant_without_prefix "$line"; then REPLY=own; return; fi

  # A request in double quotes always asks for help, in either mode.
  if _meant_quoted_request "$line"; then REPLY=ask; return; fi

  # "meant ..." always asks for help, even if the rest is a valid command.
  local asked_for_help=0
  if _meant_without_prefix "$line"; then
    asked_for_help=1
    local request=${${REPLY##[[:space:]]#}%%[[:space:]]#}
    _meant_classify "$request" $auto_cd $find_typo
    [[ $REPLY == run ]] && REPLY=ask
  else
    _meant_classify "$line" $auto_cd $find_typo
  fi
  # Reading a setting changes REPLY, so keep the decision somewhere else.
  local decision=$REPLY
  if [[ $decision != run ]] && (( ! asked_for_help )) && ! _meant_is_automatic; then decision=run; fi
  REPLY=$decision
}

# Decide what Enter does. Sets _meant_accept to 1 to run the line.
_meant_decide() {
  emulate -L zsh
  setopt extended_glob
  local auto_cd=$1
  # If something in here breaks, a new line still runs as it would without
  # meant.sh. A suggestion never does.
  _meant_accept=0
  [[ $_meant_state == suggested ]] || _meant_clear_correction
  local preserve_correction=''
  [[ $_meant_state == idle ]] && _meant_accept=1
  {
    case $_meant_state in
      (retry)
        if [[ -z $BUFFER ]]; then
          local command=$_meant_ran exit_status=$_meant_ran_status errors=$_meant_ran_errors
          _meant_reset
          _meant_line=$_meant_ran_for _meant_ran='' _meant_ran_status=0 _meant_ran_errors=''
          BUFFER=$_meant_line CURSOR=$#_meant_line
          _meant_retry_offer=1
          _meant_ask "$command" $exit_status "$errors"
          return
        fi ;;
      (failed) if [[ $BUFFER == $_meant_line ]]; then _meant_accept=1; return; fi ;;
      (suggested)
        if [[ $BUFFER == $_meant_suggestion ]]; then
          (( _meant_needs_y )) && return
          _meant_prepare_run
          _meant_accept=1
          return
        fi
        # If the edit added something like !!, show what it stands for first.
        local edited=$BUFFER
        _meant_capture_correction
        [[ -n $_meant_correction_suggestion ]] && preserve_correction=keep_correction
        _meant_expand_history
        if [[ $BUFFER != $edited ]]; then _meant_offer "$BUFFER" $_meant_source edited unknown; return; fi
        # An edited suggestion is checked again, so a small change can't skip it.
        _meant_check_command "$BUFFER"
        if [[ $_meant_level == destructive || ( -n $_meant_confirm_reason && $_meant_source == fm ) ]]; then
          _meant_offer "$BUFFER" $_meant_source edited unknown
          return
        fi ;;
    esac
    _meant_reset $preserve_correction
    _meant_line=$BUFFER

    local -a reply
    _meant_plan "$BUFFER" $auto_cd
    case $REPLY in
      (own)
        _meant_clear_correction
        _meant_lend_name "$reply[1]"
        _meant_accept=1 ;;
      (run) _meant_accept=1 ;;
      (typo)
        _meant_clear_correction
        _meant_accept=0
        BUFFER=$reply[1]
        _meant_expand_history
        _meant_offer "$BUFFER" typo ;;
      (ask) _meant_clear_correction; _meant_accept=0; _meant_ask ;;
    esac
  } always {
    TRY_BLOCK_ERROR=0
  }
}

# Get ready to run a suggestion: run exactly what was shown, and note which one
# it was in case it fails.
_meant_prepare_run() {
  _meant_stop_history_expansion
  [[ $_meant_log_state == offered ]] && _meant_log_ran=$_meant_suggestion
  if [[ $_meant_source == fm ]]; then
    _meant_ran=$_meant_suggestion _meant_ran_for=$_meant_line _meant_ran_errors=''
    _meant_keep_errors=1
  fi
}

_meant_discard_correction() {
  emulate -L zsh
  [[ $_meant_state == correction ]] || return 0
  _meant_pending_request='' _meant_pending_command=''
  _meant_reset
}

_meant_correction_key() {
  emulate -L zsh
  [[ $_meant_state == correction ]] || return 0
  _meant_discard_correction
  zle self-insert
}

_meant_save_correction() {
  emulate -L zsh
  [[ $_meant_state == correction ]] || return 0
  local request=$_meant_pending_request command=$_meant_pending_command
  # The two fields travel on standard input, separated by NUL. Neither personal
  # value appears in the helper's process arguments.
  local result
  result=$(print -rn -- "$request"$'\0'"$command" | /usr/bin/perl "$_meant_dir/lib/corrections.pl" --save 2>/dev/null)
  local -a fields=("${(@ps:\t:)result}")
  _meant_pending_request='' _meant_pending_command=''
  _meant_reset
  if [[ $fields[1] == ok ]]; then
    _meant_show_note normal $'\n  Correction saved'
  else
    local reason='storage helper failed'
    [[ $fields[1] == fail && -n $fields[2] ]] && reason=$fields[2]
    _meant_show_note danger $'\n  Correction not saved: '"${(V)reason}"
  fi
}

_meant_yes() {
  if [[ $_meant_state == suggested && $BUFFER == $_meant_suggestion ]] && (( _meant_needs_y )); then
    local preserve_correction=''
    [[ -n $_meant_correction_suggestion ]] && preserve_correction=keep_correction
    _meant_prepare_run
    _meant_reset $preserve_correction
    zle _meant_original_accept_line
  else
    zle self-insert
  fi
}

# n is an answer only when the note asks for y. Anywhere else it is just a letter.
_meant_no() {
  if (( _meant_needs_y )) && [[ $BUFFER == $_meant_suggestion ]]; then
    _meant_cancel
  else
    zle self-insert
  fi
}

_meant_cancel() {
  if [[ $_meant_state == suggested ]]; then
    [[ $_meant_log_state == offered ]] && _meant_log_write cancelled
    BUFFER=$_meant_line
    CURSOR=$#BUFFER
  fi
  _meant_reset
}

zle -N _meant_yes
zle -N _meant_no
zle -N _meant_cancel
zle -N _meant_discard_correction
zle -N _meant_correction_key
zle -N _meant_save_correction
zle -N _meant_draw_note
zle -N _meant_highlight_request
zle -N _meant_line_init
# Keep whatever Enter did before, so other plugins that change it still work.
zle -A accept-line _meant_original_accept_line
zle -N accept-line _meant_accept_line
add-zle-hook-widget line-pre-redraw _meant_draw_note
add-zle-hook-widget line-pre-redraw _meant_highlight_request
add-zle-hook-widget line-init _meant_line_init
# Finalize a correction only when zsh is about to run the complete command.
# ${preexec_functions[@]-} also works with nounset when no other hooks exist.
preexec_functions=(_meant_finish_correction _meant_log_preexec ${preexec_functions[@]-})
# Last, so that the other hooks still write their errors to the terminal.
preexec_functions+=(_meant_start_keeping_errors)
# First, because other hooks would change the exit status it needs.
precmd_functions=(_meant_precmd $precmd_functions)
# Last, so that it prints after everything else that runs before a prompt.
precmd_functions+=(_meant_offer_setup_once _meant_update_model_once)
