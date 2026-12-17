# meant.sh: fix typos and write shell commands in plain English.
#
# This file handles the prompt: what Enter does, the notes under the line, the
# spinner, and confirming or canceling a suggestion. The decisions live in lib/:
#
#   lib/classify.zsh     is this line a command, a typo, or plain English?
#   lib/destructive.zsh  could this command delete something?
#   lib/suggest.pl       hide secrets, ask the model, put the secrets back
#
# This prototype only supports the experimental fm provider.

# Do nothing outside an interactive shell, or if already loaded.
[[ -o interactive && -o zle ]] || return 0
(( $+_meant_dir )) && return 0

typeset -g _meant_dir=${${(%):-%x}:A:h}    # the folder this file is in
typeset -g MEANT_VERSION=0.0.0

zmodload zsh/parameter zsh/zselect zsh/system
autoload -Uz add-zsh-hook add-zle-hook-widget
source "$_meant_dir/lib/classify.zsh"
source "$_meant_dir/lib/destructive.zsh"

# ---- State --------------------------------------------------------------------

# What the prompt is waiting for:
#   idle       nothing, so Enter works as usual
#   suggested  the user to run or cancel a suggestion
#   failed     the user to run the line as typed, or change it
#   asking     permission to use the provider for the first time
typeset -g _meant_state=idle
typeset -g _meant_line=''          # what the user typed
typeset -g _meant_suggestion=''    # the command offered for it
typeset -g _meant_source=''        # who wrote the suggestion: fm or typo
typeset -gi _meant_needs_y=0       # 1 when Enter is not enough to run it
typeset -gi _meant_accept=0        # 1 when the line should run now
typeset -g _meant_old_keymap=main

typeset -g _meant_note=''          # text shown after the line
typeset -ga _meant_note_styles     # "start end style", counted from the note's start
typeset -g _meant_note_for=''      # the line the note belongs to

_meant_reset() {
  [[ $_meant_state != idle ]] && zle && zle -K $_meant_old_keymap
  _meant_state=idle _meant_line='' _meant_suggestion='' _meant_source='' _meant_needs_y=0
  _meant_hide_note
}

# Ctrl-C at a suggestion starts a new prompt without going through our widgets.
_meant_precmd() { _meant_state=idle _meant_note='' _meant_note_styles=() }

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
  _meant_note='' _meant_note_styles=()
  region_highlight=(${region_highlight:#*memo=meant})
}

# POSTDISPLAY is the only way to show styled text after the line. Other plugins
# also change it, so this runs before every redraw.
_meant_draw_note() {
  emulate -L zsh
  [[ -n $_meant_note ]] || return 0
  # The note no longer fits once the user edits the line.
  if [[ $BUFFER != $_meant_note_for ]]; then _meant_hide_note; return 0; fi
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

# ---- Settings -----------------------------------------------------------------

# Set REPLY to a setting from the config file, or to nothing.
_meant_setting() {
  emulate -L zsh
  setopt extended_glob
  local wanted_section=$1 wanted_key=$2 file=$HOME/.config/meant/config.ini section='' row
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

# ---- Suggestions --------------------------------------------------------------

# Put a command in the prompt and wait for the user. $3 is extra text for the note.
_meant_offer() {
  emulate -L zsh
  local command=$1 source=$2 extra=$3 mode
  _meant_destructive_mode $source; mode=$REPLY
  _meant_check_command "$command"

  if [[ $_meant_level == destructive && $mode == block ]]; then
    _meant_reset
    _meant_show_note danger $'\n  🛑 Blocked' normal ": $source suggested a command detected as destructive. It $_meant_reason." \
      quiet $'\n  '"$(_meant_shorten "$command")"
    return
  fi

  _meant_suggestion=$command _meant_source=$source
  _meant_needs_y=0
  [[ $_meant_level == destructive && $mode == confirm ]] && _meant_needs_y=1
  BUFFER=$command CURSOR=$#command
  _meant_wait_for_key suggested

  local -a details=()
  [[ $source == fm ]] && details+=('from fm, experimental, check carefully')
  [[ $_meant_level == unsure ]] && details+=("$_meant_reason")
  [[ -n $extra ]] && details+=("$extra")
  details+=("was: $_meant_line")

  local -a note
  if [[ $_meant_level == destructive ]]; then
    note=(danger $'\n  🛑 Detected as destructive' normal ": $_meant_reason. ")
  else
    note=(normal $'\n  ')
  fi
  if (( _meant_needs_y )); then note+=(normal 'Type ' key y normal ' to run, '); else note+=(key Enter normal ' to run, '); fi
  note+=(key Esc normal ' to cancel' quiet $'\n  '"$(_meant_shorten "${(j: · :)details}")")
  _meant_show_note "${note[@]}"
}

# Leave the line alone and offer to run it as typed.
_meant_fail() {
  emulate -L zsh
  _meant_wait_for_key failed
  _meant_show_note normal $'\n  '"$1. " key Enter normal ' to run it as typed, ' key Esc normal ' to dismiss'
}

# Switch to a copy of the user's keys where only Esc and y differ.
_meant_wait_for_key() {
  emulate -L zsh
  [[ $_meant_state == idle ]] && _meant_old_keymap=${KEYMAP:-main}
  _meant_state=$1
  bindkey -D _meant_pending 2>/dev/null
  bindkey -N _meant_pending $_meant_old_keymap
  bindkey -M _meant_pending '^[' _meant_cancel y _meant_yes
  zle -K _meant_pending
}

# ---- Asking the provider ------------------------------------------------------

typeset -g _meant_allowed_file=${XDG_STATE_HOME:-$HOME/.local/state}/meant/allowed-providers

_meant_is_allowed() { [[ -r $_meant_allowed_file && -n ${(M)${(f)"$(<$_meant_allowed_file)"}:#fm} ]] }

_meant_allow() {
  emulate -L zsh
  command mkdir -p ${_meant_allowed_file:h} && print -r -- fm >> $_meant_allowed_file
}

_meant_ask_permission() {
  emulate -L zsh
  _meant_wait_for_key asking
  _meant_show_note normal $'\n  Plain English goes to ' key fm normal $', Apple\'s on-device model. Your text stays on this Mac.' \
    danger $'\n  fm is experimental and can be dangerous.' \
    normal $' It often returns wrong commands, and some\n  of them can delete files. Read every command before you run it.\n  Press ' \
    key y normal ' to allow, ' key Esc normal ' to cancel'
}

# Ask fm for a command, with a spinner after the line until it answers.
_meant_ask() {
  emulate -L zsh
  setopt local_traps
  if [[ ! -x /usr/bin/perl ]]; then _meant_fail 'meant.sh needs Perl to hide secrets'; return; fi
  if [[ ! -r /usr/share/dict/words ]]; then _meant_fail 'meant.sh needs the word list at /usr/share/dict/words'; return; fi
  if ! _meant_is_allowed; then _meant_ask_permission; return; fi

  _meant_setting fm timeout
  local timeout=$REPLY result='' interrupted=0
  # The line goes through a pipe, never an argument, so `ps` can't show it.
  local -i answer_fd process
  exec {answer_fd}< <(MEANT_TIMEOUT=$timeout exec /usr/bin/perl "$_meant_dir/lib/suggest.pl" 2>/dev/null < <(print -rn -- "$_meant_line"))
  process=$sysparams[procsubstpid]
  trap 'interrupted=1' INT

  local -a frames=(⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏)
  local -i frame=0 seconds
  local -F started=$SECONDS
  local hint
  local -a ready
  while (( ! interrupted )); do
    seconds=$(( SECONDS - started ))
    hint=''
    (( seconds >= 3 )) && hint=" ${seconds}s · Ctrl-C to stop"
    _meant_show_note key "  $frames[frame++ % $#frames + 1]" quiet " fm$hint"
    zle -R
    # Wait a twelfth of a second for the answer before drawing the next frame.
    zselect -t 8 -a ready -r $answer_fd && break
  done

  if (( interrupted )); then
    kill $process 2>/dev/null
    exec {answer_fd}<&-
    _meant_reset
    return
  fi
  IFS= read -r -u $answer_fd result
  exec {answer_fd}<&-
  # Throw away keys pressed while waiting. An impatient Enter must not run a
  # suggestion nobody has read.
  local key
  while read -s -t 0 -k 1 key; do :; done
  _meant_hide_note
  _meant_use_answer "$result"
}

# Act on the result line from lib/suggest.pl.
_meant_use_answer() {
  emulate -L zsh
  local -a fields=("${(@ps:\t:)1}")
  case $fields[1] in
    (ok)
      local command=$fields[3]
      # zsh -n reads the command without running it.
      if [[ -z $command ]] || ! print -r -- "$command" | ${commands[zsh]:-/bin/zsh} -fn 2>/dev/null; then
        _meant_fail 'fm did not return a usable command'
        return
      fi
      local hidden=''
      (( fields[2] == 1 )) && hidden='1 value hidden'
      (( fields[2] > 1 )) && hidden="$fields[2] values hidden"
      _meant_offer "$command" fm "$hidden" ;;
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
  if [[ $CONTEXT == start ]]; then
    _meant_decide "$options[autocd]"
  else
    _meant_accept=1    # a continuation line, select or vared
  fi
  if (( _meant_accept )); then
    _meant_reset
    zle _meant_original_accept_line -- "$@"
  fi
}

# Decide what Enter does. Sets _meant_accept to 1 to run the line.
_meant_decide() {
  emulate -L zsh
  local auto_cd=$1
  # If something in here breaks, a new line still runs as it would without
  # meant.sh. A suggestion never does.
  _meant_accept=0
  [[ $_meant_state == idle ]] && _meant_accept=1
  {
    case $_meant_state in
      (asking) [[ $BUFFER == $_meant_line ]] && return ;;
      (failed) if [[ $BUFFER == $_meant_line ]]; then _meant_accept=1; return; fi ;;
      (suggested)
        if [[ $BUFFER == $_meant_suggestion ]]; then
          (( _meant_needs_y )) || _meant_accept=1
          return
        fi
        # An edited suggestion is checked again, so a small change can't skip it.
        _meant_check_command "$BUFFER"
        if [[ $_meant_level == destructive ]]; then _meant_offer "$BUFFER" $_meant_source edited; return; fi ;;
    esac
    _meant_reset
    _meant_line=$BUFFER

    _meant_classify "$BUFFER" $auto_cd
    case $REPLY in
      (run) _meant_accept=1 ;;
      (typo) _meant_accept=0; _meant_offer "$reply[1]" typo ;;
      (ask) _meant_accept=0; _meant_ask ;;
    esac
  } always {
    TRY_BLOCK_ERROR=0
  }
}

_meant_yes() {
  if [[ $_meant_state == suggested && $BUFFER == $_meant_suggestion ]] && (( _meant_needs_y )); then
    _meant_reset
    zle _meant_original_accept_line
  elif [[ $_meant_state == asking && $BUFFER == $_meant_line ]]; then
    local line=$_meant_line
    _meant_allow
    _meant_reset
    _meant_line=$line
    _meant_ask
  else
    zle self-insert
  fi
}

_meant_cancel() {
  if [[ $_meant_state == suggested ]]; then
    BUFFER=$_meant_line
    CURSOR=$#BUFFER
  fi
  _meant_reset
}

zle -N _meant_yes
zle -N _meant_cancel
zle -N _meant_draw_note
# Keep whatever Enter did before, so other plugins that change it still work.
zle -A accept-line _meant_original_accept_line
zle -N accept-line _meant_accept_line
add-zle-hook-widget line-pre-redraw _meant_draw_note
add-zsh-hook precmd _meant_precmd
