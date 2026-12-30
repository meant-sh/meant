# The screen that `meant settings` opens, and saving to the config file.
#
# meant.plugin.zsh loads this file only when someone opens the screen, so it
# doesn't slow down new terminals.

# ---- The settings -------------------------------------------------------------

# Each row of the screen, in order. A config row's name is "section key", which
# is also where its value lives. An action row opens something when Enter is
# pressed on it, and never reads or writes the config file through this screen.
typeset -ga _meant_rows
_meant_rows=(
  'meant automatic' 'meant prefix' 'meant project_context'
  'fm destructive' 'meant destructive'
  'action setup' 'fm timeout'
  'meant error_output'
  'meant highlight'
  'meant outcome_log'
  'action corrections'
)

# The heading to show above a row.
typeset -gA _meant_row_headings
_meant_row_headings=(
  'meant automatic'   'When to help'
  'fm destructive'    'When a command is detected as destructive'
  'action setup'      'Model'
  'meant error_output' 'When a suggestion fails'
  'meant highlight'   'While you type'
  'meant outcome_log' 'Kept on this Mac'
)

typeset -gA _meant_row_labels
_meant_row_labels=(
  'meant automatic'       'Mode'
  'meant prefix'          'Your own prefix'
  'meant project_context' 'Use facts about your project'
  'fm destructive'        'If the model wrote it'
  'meant destructive'     "If it's a fixed typo"
  'action setup'          'Trained model'
  'fm timeout'            'Wait for an answer'
  'meant error_output'    'Use its error output'
  'meant highlight'       'Color requests'
  'meant outcome_log'     'Log of each suggestion'
  'action corrections'    'Personal corrections'
)

typeset -gA _meant_row_defaults
_meant_row_defaults=(
  'meant automatic'       on
  'meant prefix'          ''
  'meant project_context' on
  'fm destructive'        block
  'meant destructive'     confirm
  'action setup'          off
  'fm timeout'            10
  'meant error_output'    on
  'meant highlight'       on
  'meant outcome_log'     off
  'action corrections'    open
)

# Succeed for an action row, which has no value in the config file.
_meant_is_action_row() {
  emulate -L zsh
  [[ $1 == 'action '* ]]
}

# Set REPLY to the value a row has now. A missing or unusable value counts as
# the default, the same as when meant.sh reads the setting to use it.
_meant_current_value() {
  emulate -L zsh
  local row=$1
  if [[ $row == 'action setup' ]]; then
    # on if the model trained for meant.sh is set up. lib/setup.zsh knows.
    (( $+functions[_meant_setup_is_on] )) || source "$_meant_dir/lib/setup.zsh"
    REPLY=off
    _meant_setup_is_on && REPLY=on
    return
  elif _meant_is_action_row "$row"; then
    REPLY=$_meant_row_defaults[$row]
    return
  fi
  _meant_setting ${=row}    # = splits the name into its section and key
  case $row in
    ('meant automatic'|'meant project_context'|'meant highlight'|'meant error_output') [[ $REPLY == off ]] || REPLY=on ;;
    # Off unless it says on, the same as _meant_keeps_outcome_log.
    ('meant outcome_log') [[ $REPLY == on ]] || REPLY=off ;;
    ('meant prefix') _meant_is_valid_prefix "$REPLY" || REPLY='' ;;
    (*' destructive') [[ $REPLY == (block|confirm|allow) ]] || REPLY=$_meant_row_defaults[$row] ;;
    # One to four digits that don't start with 0, the same as lib/suggest.pl.
    ('fm timeout') [[ $REPLY == [1-9]([0-9]|)([0-9]|)([0-9]|) ]] || REPLY=$_meant_row_defaults[$row] ;;
  esac
}

# Set reply to the values a row can have. $2 is the value from the config file,
# which stays on offer if it is a number of seconds that isn't on our list.
_meant_row_choices() {
  emulate -L zsh
  case $1 in
    ('meant automatic'|'meant project_context'|'meant highlight'|'meant error_output') reply=(on off) ;;
    ('meant outcome_log') reply=(off on) ;;
    (*' destructive') reply=(block confirm allow) ;;
    ('fm timeout') reply=(5 10 20 30 60 $2); reply=(${(nu)reply}) ;;    # n sorts by number, u drops repeats
    (*) reply=() ;;
  esac
}

# Set REPLY to the words that stand for a value on the screen.
_meant_value_text() {
  emulate -L zsh
  case "$1=$2" in
    ('meant automatic=on') REPLY='auto' ;;
    ('meant automatic=off') REPLY='only when asked' ;;
    ('fm destructive=block') REPLY='move to Trash or block' ;;
    (*' destructive=confirm') REPLY='ask for y' ;;
    (*' destructive=allow') REPLY='allow with Enter' ;;
    ('fm timeout=1') REPLY='1 second' ;;
    ('fm timeout='*) REPLY="$2 seconds" ;;
    ('meant prefix=') REPLY='not set' ;;
    ('action corrections=open') REPLY='Open in editor' ;;
    ('action setup=off') REPLY='Not set up' ;;
    ('action setup=on') REPLY='On' ;;
    (*) REPLY=$2 ;;
  esac
}

# Set REPLY to a sentence or two about what a value does.
_meant_value_help() {
  emulate -L zsh
  case "$1=$2" in
    ('meant automatic=on') REPLY='meant.sh helps by itself when a line is a typo or plain English. Valid commands still run right away.' ;;
    ('meant automatic=off') REPLY='Start a line with "meant" or your own prefix, or put it in double quotes, to get help. Everything else runs as typed, including typos.' ;;
    ('meant prefix=') REPLY='Type a short word, such as m, to use in place of "meant". Then start a line with it to ask for a command.' ;;
    ('meant prefix='*) REPLY="Start a line with it to ask for a command, such as \"$2 show me the last 5 commits\". \"meant\" keeps working too." ;;
    ('meant project_context=on') REPLY='The model gets short facts, such as "uses pnpm" and the names of your scripts. A model on a local server also gets the file names in the current folder, its git branch names, and the first line of files you name.' ;;
    ('meant project_context=off') REPLY='The model is told nothing about your project or the current folder, so its commands may not fit the tools you use.' ;;
    ('fm destructive=block') REPLY='A simple rm becomes a move to the Trash. Anything else detected as destructive is blocked.' ;;
    ('meant destructive=block') REPLY='A fixed typo detected as destructive, such as "git reset --hard", is blocked. Other fixed typos, such as "git log", run with Enter.' ;;
    ('meant destructive=confirm') REPLY='Only y runs a fixed typo detected as destructive, such as "git reset --hard". Other fixed typos, such as "git log", run with Enter.' ;;
    ('fm destructive=confirm') REPLY='Only y runs a command detected as destructive. Other commands from the model run with Enter.' ;;
    (*' destructive=allow') REPLY='Enter runs every command, even one detected as destructive. Those still show a warning.' ;;
    ('fm timeout='*) REPLY='How long to wait for the model before giving up. You can always press Ctrl-C to stop waiting.' ;;
    ('meant error_output=on') REPLY='If you ask for another command, the model is told what the failed one printed. Error output of suggestions passes through meant.sh, so a few tools show it without color.' ;;
    ('meant error_output=off') REPLY='If you ask for another command, the model is only told the exit status of the failed one.' ;;
    ('meant highlight=on') REPLY='A line that Enter will send to the model turns cyan while you type it.' ;;
    ('meant highlight=off') REPLY='Lines keep the colors of your syntax highlighter, which may mark the first word of a request as a mistake.' ;;
    ('meant outcome_log=on') REPLY='Each request is saved in ~/.local/share/meant/outcomes.jsonl with the command the model wrote, what you ran, and whether it worked. The file is plain text and stays on this Mac.' ;;
    ('meant outcome_log=off') REPLY='Nothing about your requests or suggestions is saved. A log that is already there stays until you delete it.' ;;
    ('action setup=off') REPLY='Press Enter to set up a model trained only for meant.sh. It gets more commands right than the one built into macOS, and also runs on your Mac.' ;;
    ('action setup=on') REPLY='The model trained for meant.sh writes your commands. Press Enter to turn it off or remove it.' ;;
    ('action corrections=open') REPLY='Open ~/.local/share/meant/corrections.jsonl in ${EDITOR:-vi}. Unsaved settings stay here and are not saved.' ;;
  esac
}

# If a prefix can't be used, set REPLY to the reason. Fails if it is fine.
_meant_prefix_problem() {
  emulate -L zsh
  local prefix=$1
  [[ -n $prefix ]] || return 1
  if [[ $prefix == (/|)meant ]]; then REPLY="$prefix always works. Choose something else, or leave this empty."
  elif ! _meant_is_valid_prefix "$prefix"; then REPLY='Start with a letter, then use only letters, numbers, - and _. You can put a / in front.'
  elif ! _meant_is_prefix_taken "$prefix"; then return 1
  # (V) makes control characters visible.
  elif (( $+aliases[$prefix] )); then REPLY="$prefix is already an alias for ${(V)aliases[$prefix]}. Choose another prefix."
  elif [[ $prefix == /* ]]; then REPLY="$prefix is already a file or folder. Choose another prefix."
  else REPLY="$prefix is already a command. Choose another prefix."
  fi
}

# ---- Saving -------------------------------------------------------------------

# Change settings in the config file. Arguments come in pairs: a row, then its
# new value. Everything else in the file stays as it is. If it can't be saved,
# set REPLY to the reason and leave the file alone.
_meant_save_settings() {
  emulate -L zsh
  local file row value line
  _meant_config_file; file=$REPLY
  # The file is often a link into a dotfiles repo. :A follows links, so the real
  # file changes and the link stays.
  local target=${file:A}

  local -a lines=()
  if [[ -e $file ]]; then
    if [[ ! -f $file ]]; then REPLY="$file is not a file"; return 1; fi
    if [[ ! -r $file ]]; then REPLY="$file can't be read"; return 1; fi
    if [[ ! -w $file ]]; then REPLY="$file is read-only"; return 1; fi
    while IFS= read -r line || [[ -n $line ]]; do lines+=("$line"); done < $file
  elif [[ -L $file ]]; then
    REPLY="$file is a link to a file that doesn't exist"; return 1
  elif ! /bin/mkdir -p ${file:h} 2>/dev/null; then
    REPLY="${file:h} can't be created"; return 1
  fi

  for row value in "$@"; do _meant_change_lines ${=row} "$value"; done

  # Write a copy and move it into place, so that a full disk can't leave half a
  # file. cp -p gives the copy the same permissions.
  local copy=$target.meant-$$
  {
    if { [[ ! -e $target ]] || /bin/cp -p $target $copy } 2>/dev/null &&
       { (( ! $#lines )) || print -rl -- "${lines[@]}" } 2>/dev/null >| $copy &&
       /bin/mv -f $copy $target 2>/dev/null; then
      return 0
    fi
    REPLY="$file can't be written"
    return 1
  } always {
    /bin/rm -f $copy
  }
}

# Change one setting in the `lines` array of the function above. An empty value
# removes the setting. Reads lines the same way as _meant_setting.
_meant_change_lines() {
  emulate -L zsh
  setopt extended_glob
  local wanted_section=$1 wanted_key=$2 value=$3 section='' trimmed
  local -a matches=()             # lines that hold this setting
  local -i number last_in_section=0
  for (( number = 1; number <= $#lines; number++ )); do
    trimmed=${${lines[number]##[[:space:]]#}%%[[:space:]]#}
    case $trimmed in
      (''|';'*|'#'*) continue ;;
      ('['*']') section=${trimmed[2,-2]} ;;
      (*=*) [[ $section == $wanted_section && ${${trimmed%%=*}%%[[:space:]]#} == $wanted_key ]] && matches+=($number) ;;
    esac
    [[ $section == $wanted_section ]] && last_in_section=$number
  done

  if [[ -z $value ]]; then
    # Go from the bottom up, so the numbers of earlier lines stay right.
    for number in ${(Oa)matches}; do lines[number]=(); done
  elif (( $#matches )); then
    # If a setting is there twice, the last one counts.
    lines[matches[-1]]="$wanted_key = $value"
  elif (( last_in_section )); then
    lines[last_in_section]=("${lines[last_in_section]}" "$wanted_key = $value")
  else
    (( $#lines )) && lines+=('')
    lines+=("[$wanted_section]" "$wanted_key = $value")
  fi
}

# ---- The screen ---------------------------------------------------------------

# Show the screen and wait until the user saves or cancels. The functions below
# it share its local variables.
_meant_open_settings() {
  emulate -L zsh
  if [[ ! -t 0 || ! -t 1 || $TERM == (dumb|) ]]; then
    print -ru2 -- 'meant settings needs a terminal. You can edit ~/.config/meant/config.ini instead.'
    return 1
  fi

  local -A values originals       # what each row shows, and what was saved
  local row REPLY
  for row in "${_meant_rows[@]}"; do
    _meant_current_value $row
    values[$row]=$REPLY originals[$row]=$REPLY
  done
  local -i selected=1 confirmation_fits=0
  local mode=choosing             # choosing, confirming, saved or canceled
  local problem=''                # why the last attempt to save failed

  local key old_terminal=$(/bin/stty -g)
  {
    # Don't show typed keys, and get Ctrl-C as a key. Then nothing can stop us
    # before the terminal is back to normal.
    /bin/stty -echo -icanon -isig
    # Switch to a separate screen, hide the cursor, and cut long lines off.
    print -n '\e[?1049h\e[?25l\e[?7l'
    while [[ $mode == (choosing|confirming) ]]; do
      _meant_draw_settings
      _meant_read_key || { mode=canceled; break }
      key=$REPLY
      [[ $key == redraw ]] && continue
      if [[ $mode == confirming ]]; then
        # Never approve a warning that the last draw could not show in full.
        [[ $key == y ]] && (( ! confirmation_fits )) && continue
        mode=choosing
        [[ $key == y ]] && _meant_try_to_save
      else
        _meant_handle_settings_key "$key"
      fi
    done
  } always {
    print -n '\e[?7h\e[?25h\e[?1049l'
    /bin/stty $old_terminal
  }

  if [[ $mode == saved ]]; then
    print -r -- 'Saved to ~/.config/meant/config.ini. Changes take effect the next time you press Enter.'
  else
    print -r -- 'Nothing was changed.'
  fi
}

# Set REPLY to the key the user pressed: up, down, left, right, enter, escape,
# delete, clear, redraw, or the character itself. Fails if the terminal is gone.
_meant_read_key() {
  emulate -L zsh
  local key rest
  local -i columns=$COLUMNS lines=$LINES
  # Look for a new window size twice a second, because it needs a redraw. zsh
  # only updates COLUMNS and LINES here after a subshell, so start an empty one.
  while ! read -s -t 0.5 -k 1 key; do
    (:)
    [[ -t 0 ]] || return 1
    if (( columns != COLUMNS || lines != LINES )); then REPLY=redraw; return 0; fi
  done
  case $key in
    ($'\n'|$'\r') REPLY=enter ;;
    ($'\C-c') REPLY=escape ;;
    ($'\C-?'|$'\C-h') REPLY=delete ;;
    ($'\C-u') REPLY=clear ;;
    ($'\t') REPLY=down ;;
    ($'\e')
      # Arrow keys send Esc and then more characters. Esc itself sends no more.
      REPLY=escape
      read -s -t 0.05 -k 1 key || return 0
      REPLY=other
      [[ $key == ('['|O) ]] || return 0
      while read -s -t 0.05 -k 1 key; do
        rest+=$key
        [[ $key == [A-Za-z~] ]] && break
      done
      case $rest in
        (A) REPLY=up ;;
        (B) REPLY=down ;;
        (C) REPLY=right ;;
        (D) REPLY=left ;;
      esac ;;
    (*) REPLY=$key ;;
  esac
}

_meant_handle_settings_key() {
  emulate -L zsh
  local key=$1 row=$_meant_rows[selected]
  problem=''
  case $key in
    (up) (( selected = selected > 1 ? selected - 1 : $#_meant_rows )) ;;
    (down) (( selected = selected < $#_meant_rows ? selected + 1 : 1 )) ;;
    (enter)
      if [[ $row == 'action setup' ]]; then _meant_open_setup_from_settings
      elif _meant_is_action_row "$row"; then _meant_open_corrections_editor
      else _meant_start_saving
      fi ;;
    (escape) mode=canceled ;;
    (left|right) _meant_change_choice $row $key ;;
    (*)
      if [[ $row == 'meant prefix' ]]; then _meant_type_prefix "$key"
      # An action row has nothing to reset.
      elif [[ $key == r ]] && ! _meant_is_action_row "$row"; then values[$row]=$_meant_row_defaults[$row]
      fi ;;
  esac
}

# Open the real personal file, then come back with every unsaved setting intact.
# This function shares old_terminal, problem, values, originals, and selected with
# _meant_open_settings. The helper only prepares the path; it never reads it out.
_meant_open_corrections_editor() {
  emulate -L zsh
  local file=$HOME/.local/share/meant/corrections.jsonl
  local prepared
  if ! prepared=$(/usr/bin/perl "$_meant_dir/lib/corrections.pl" --ensure 2>/dev/null) || [[ $prepared != ok ]]; then
    problem="Couldn't prepare personal corrections."
    return 1
  fi

  # = splits EDITOR at whitespace, so an option such as --wait stays an argument.
  # No eval means the editor setting is never run as shell code.
  local editor=${EDITOR:-vi}
  local -a editor_command=( ${=editor} )
  (( $#editor_command )) || editor_command=(vi)
  local -i editor_status=0
  # Keep every raw setting, not just the three changed above. An editor can alter
  # output processing, input translation, flow control, or any other mode.
  local settings_terminal=$(/bin/stty -g)
  {
    # Give the editor the screen, cursor, wrapping, and terminal settings it had
    # when the settings screen opened.
    print -n '\e[?7h\e[?25h\e[?1049l'
    /bin/stty $old_terminal
    "${editor_command[@]}" "$file"
    editor_status=$?
  } always {
    # An editor can fail or be interrupted. Settings always gets its complete
    # terminal state and alternate screen back before the next draw.
    /bin/stty $settings_terminal
    print -n '\e[?1049h\e[?25l\e[?7l'
  }
  (( editor_status == 0 )) || problem='Editor failed. Your changes are still here.'
}

# Leave the screen for what `meant setup` shows, then come back with every
# unsaved setting intact. Shares old_terminal, values and originals with
# _meant_open_settings, like the function above.
_meant_open_setup_from_settings() {
  emulate -L zsh
  local row='action setup' key REPLY
  local settings_terminal=$(/bin/stty -g)
  {
    # Setup prints into the normal screen, so that what it did stays there to
    # scroll back to.
    print -n '\e[?7h\e[?25h\e[?1049l'
    /bin/stty $old_terminal
    _meant_open_setup
    # Leave time to read the result before the settings cover it.
    print -rn -- '  Press any key to go back to the settings. '
    read -s -k 1 key
    print
  } always {
    /bin/stty $settings_terminal
    print -n '\e[?1049h\e[?25l\e[?7l'
  }
  # Setup may have turned the model on or off.
  _meant_current_value $row
  values[$row]=$REPLY originals[$row]=$REPLY
}

# Move a row to its next or previous value, going around at the ends.
_meant_change_choice() {
  emulate -L zsh
  local row=$1 direction=$2
  local -a reply
  _meant_row_choices $row "$originals[$row]"
  (( $#reply )) || return
  local -i place=${reply[(Ie)$values[$row]]}
  if [[ $direction == right ]]; then (( place = place < $#reply ? place + 1 : 1 ))
  else (( place = place > 1 ? place - 1 : $#reply )); fi
  values[$row]=$reply[place]
}

_meant_type_prefix() {
  emulate -L zsh
  local key=$1 row='meant prefix'
  local prefix=$values[$row]
  case $key in
    (delete) prefix=${prefix%?} ;;
    (clear) prefix='' ;;
    # One visible character. Names such as "other" are keys we don't use here.
    ([[:graph:]]) (( $#prefix < 20 )) && prefix+=$key ;;
  esac
  values[$row]=$prefix
}

# Check the new values, and ask first if one of them needs care.
_meant_start_saving() {
  emulate -L zsh
  local row='meant prefix'
  local prefix=$values[$row]
  if [[ $prefix != $originals[$row] ]] && _meant_prefix_problem "$prefix"; then
    selected=${_meant_rows[(Ie)$row]}    # the screen shows the reason there
  elif row='fm destructive'; [[ $values[$row] == allow && $originals[$row] != allow ]]; then
    mode=confirming
  else
    _meant_try_to_save
  fi
}

_meant_try_to_save() {
  emulate -L zsh
  local row
  local -a changes=()
  for row in "${_meant_rows[@]}"; do
    _meant_is_action_row "$row" && continue
    [[ $values[$row] != $originals[$row] ]] && changes+=("$row" "$values[$row]")
  done
  if (( ! $#changes )); then mode=canceled
  elif _meant_save_settings "${changes[@]}"; then mode=saved
  else problem="Not saved: $REPLY."
  fi
}

# ---- Drawing ------------------------------------------------------------------

_meant_draw_settings() {
  emulate -L zsh
  # The same styles as the notes in meant.plugin.zsh.
  local bold=$'\e[1m' quiet=$'\e[90m' accent=$'\e[36m' danger=$'\e[1;31m' normal=$'\e[0m'
  [[ -n $NO_COLOR ]] && bold='' quiet='' accent='' danger='' normal=''

  # Short windows leave out empty lines and optional headings to make room for
  # the action, path, and errors. Keep the destructive heading except when a
  # very small window needs that line for required content.
  local -i roomy=$(( LINES >= 24 ))
  local -i focused_confirmation=0
  (( ! roomy )) && [[ $mode == confirming ]] && focused_confirmation=1
  local -i omit_title=$(( LINES <= 15 || COLUMNS <= 20 ))
  local -i omit_destructive_heading=$(( LINES <= 12 && COLUMNS < 40 ))
  local -a output=() personal_lines=() blocks=() block_kinds=() block=() selected_lines=()
  (( omit_title )) || output+=("  ${bold}meant.sh settings$normal")
  local row heading value marker style changed REPLY
  for row in "${_meant_rows[@]}"; do
    # A short confirmation uses its height for the complete destructive warning.
    (( focused_confirmation )) && [[ $row != $_meant_rows[selected] ]] && continue
    heading=$_meant_row_headings[$row]
    block=()
    if [[ -n $heading ]]; then
      if (( roomy )); then
        block+=('' "  $bold$heading$normal")
      elif [[ $row == 'fm destructive' ]] && (( ! omit_destructive_heading )); then
        block+=("  $bold$heading$normal")
      fi
      if (( $#block )); then
        output+=("${block[@]}")
        # (F) joins the lines with newlines so the block stays one array item.
        blocks+=("${(F)block}") block_kinds+=(heading)
        block=()
      fi
    fi

    _meant_value_text $row "$values[$row]"
    if _meant_is_action_row "$row"; then value=$REPLY
    else value="‹ $REPLY ›"
    fi
    marker=' ' style='' changed=''
    if [[ $row == $_meant_rows[selected] ]]; then
      marker='❯' style=$accent
      [[ $row == 'meant prefix' ]] && value="$values[$row]▏"
    elif [[ $row == 'meant prefix' ]]; then
      value=$REPLY
    fi
    [[ $values[$row] != $originals[$row] ]] && changed="  ${quiet}changed$normal"
    if _meant_is_action_row "$row"; then
      # Keep both action words and its value visible instead of clipping them.
      if (( COLUMNS >= 51 )); then
        # (r:32:) pads the label with spaces to 32 columns.
        block+=("  $style$marker ${(r:32:)_meant_row_labels[$row]} ${(V)value}$normal$changed")
      elif (( COLUMNS >= 39 )); then
        block+=("  $style$marker $_meant_row_labels[$row] ${(V)value}$normal$changed")
      elif (( COLUMNS >= 24 )); then
        block+=("  $style$marker ${(V)_meant_row_labels[$row]}$normal$changed"
                "    $style${(V)value}$normal")
      else
        # At 20 columns the label itself fills a line, so the marker needs one too.
        block+=("  $style$marker$normal")
        if (( COLUMNS <= 20 )) && [[ $row == 'action corrections' ]]; then
          # Leave the right edge unused, where the last character would be clipped.
          block+=("${style}Personal$normal$changed" "${style}corrections$normal"
                  "$style${(V)value}$normal")

        else
          block+=("$style${(V)_meant_row_labels[$row]}$normal$changed" "$style${(V)value}$normal")
        fi
      fi
    else
      # (r:32:) pads the label with spaces to 32 columns.
      block+=("  $style$marker ${(r:32:)_meant_row_labels[$row]} ${(V)value}$normal$changed")
    fi
    output+=("${block[@]}")
    # (F) joins the lines with newlines so the row stays one array item.
    blocks+=("${(F)block}")
    if [[ $row == $_meant_rows[selected] ]]; then
      block_kinds+=(selected) selected_lines=("${block[@]}")
    else
      block_kinds+=(row)
    fi
  done

  if (( ! focused_confirmation )); then
    (( roomy )) && output+=('')
    # The path has no spaces, so wrap it by character instead of using _meant_wrap.
    # [1,path_width] takes the next slice and [path_width+1,-1] keeps the rest.
    local personal_path='~/.local/share/meant/corrections.jsonl'
    local -i path_width=$(( COLUMNS - 4 ))
    # A positive width guarantees that every loop removes at least one character.
    (( path_width < 1 )) && path_width=1
    while (( $#personal_path > path_width )); do
      personal_lines+=("  ${quiet}${personal_path[1,path_width]}$normal")
      personal_path=${personal_path[path_width+1,-1]}
    done
    personal_lines+=("  ${quiet}$personal_path$normal")
  fi

  row=$_meant_rows[selected]
  local message keys
  local -i show_message=$roomy
  _meant_value_help $row "$values[$row]"; message=$REPLY style=''
  if [[ $row == 'meant prefix' ]] && _meant_prefix_problem "$values[$row]"; then
    message=$REPLY style=$danger show_message=1
  fi
  if [[ $row == *' destructive' && $values[$row] == allow ]]; then style=$danger show_message=1; fi
  if [[ -n $problem ]]; then message=$problem style=$danger show_message=1; fi
  if _meant_is_action_row "$row"; then
    keys='↑↓ choose   Enter open editor'
    [[ $row == 'action setup' ]] && keys='↑↓ choose   Enter open setup'
  elif [[ $row == 'meant prefix' ]]; then
    keys='↑↓ choose   type to change   Ctrl-U clear   Enter save'
  else
    keys='↑↓ choose   ←→ change   r reset to default   Enter save'
  fi
  keys+='   Esc cancel'
  if [[ $mode == confirming ]]; then
    message='🛑 If you allow this, Enter runs commands from the model even if they are detected as destructive. The model makes mistakes, and deleted files may be gone for good.'
    style=$danger keys='y save   any other key go back' show_message=1
  fi

  # Ordinary value help is optional in a short window. Warnings and errors stay.
  # Confirmation text uses the full terminal width because every word is required.
  local -a reply=() message_lines=() key_lines=()
  local margin='  '
  local -i text_width=$(( COLUMNS < 76 ? COLUMNS - 4 : 72 ))
  local -i key_width=$(( COLUMNS - 4 )) mandatory_text_fits=1
  if [[ $mode == confirming ]]; then
    margin=''
    # Leave a cell for the end-of-line clear. The warning symbol also occupies
    # two terminal cells but zsh counts it as one character.
    text_width=$(( COLUMNS - 2 ))
    key_width=$(( COLUMNS - 1 ))
  fi
  (( text_width < 1 )) && text_width=1
  (( key_width < 1 )) && key_width=1
  if (( show_message )); then
    _meant_wrap "${(V)message}" $text_width
    for value in "${reply[@]}"; do
      (( $#value <= text_width )) || mandatory_text_fits=0
      message_lines+=("$margin$style$value$normal")
    done
  fi
  _meant_wrap "$keys" $key_width
  for value in "${reply[@]}"; do
    (( $#value <= key_width )) || mandatory_text_fits=0
    key_lines+=("$margin$quiet$value$normal")
  done

  if [[ $mode == confirming ]]; then
    # Reserve the complete warning and its controls before any optional content.
    # A long word or too many lines means y must not approve this draw.
    confirmation_fits=$(( mandatory_text_fits && $#message_lines + $#key_lines <= LINES ))
    output=("${message_lines[@]}" "${key_lines[@]}" "${output[@]}" "${personal_lines[@]}")
  elif (( roomy )); then
    # Leave out the two empty lines if the window is too short for them, so
    # that the keys on the last line stay on the screen.
    local -a gap=('')
    (( $#output + $#personal_lines + $#message_lines + $#key_lines + 2 > LINES )) && gap=()
    output+=("${personal_lines[@]}" "${gap[@]}" "${message_lines[@]}" "${gap[@]}" "${key_lines[@]}")
  else
    # General help is optional. Include the whole block only when it fits after
    # the action, path, and any warning or error are reserved.
    if (( $#output + $#personal_lines + $#message_lines + $#key_lines <= LINES )); then
      output+=("${personal_lines[@]}" "${key_lines[@]}" "${message_lines[@]}")
    else
      # Budget complete row blocks instead of clipping the end of the draw. The
      # selected row, path, and mandatory message come first. Other rows come
      # next, then optional headings, while preserving their original order.
      local -a keep=() block_lines=()
      local kind
      local -i budget_number budget_used=$(( $#selected_lines + $#personal_lines + $#message_lines ))
      for (( budget_number = 1; budget_number <= $#blocks; budget_number++ )); do
        [[ $block_kinds[budget_number] == selected ]] && keep[budget_number]=1 || keep[budget_number]=0
      done
      for kind in row heading; do
        for (( budget_number = 1; budget_number <= $#blocks; budget_number++ )); do
          [[ $block_kinds[budget_number] == $kind ]] || continue
          # (@f) splits the saved block back into separate output lines.
          block_lines=("${(@f)blocks[budget_number]}")
          (( budget_used + $#block_lines <= LINES )) || continue
          keep[budget_number]=1
          (( budget_used += $#block_lines ))
        done
      done
      output=()
      for (( budget_number = 1; budget_number <= $#blocks; budget_number++ )); do
        (( keep[budget_number] )) && output+=("${(@f)blocks[budget_number]}")
      done
      output+=("${personal_lines[@]}" "${message_lines[@]}")
    fi
  fi

  # Draw over the old screen instead of clearing it first, which would flicker.
  # \e[K clears the rest of a line and \e[J everything below.
  local screen=$'\e[H' line
  local -i number=0
  for line in "${(@)output[1,LINES]}"; do
    (( number++ )) && screen+=$'\n'
    screen+="$line"$'\e[K'
  done
  print -rn -- "$screen"$'\e[J'
}

# Set reply to text split into lines of at most $2 characters.
_meant_wrap() {
  emulate -L zsh
  local word line=''
  reply=()
  for word in ${=1}; do    # = splits at spaces
    if [[ -n $line ]] && (( $#line + 1 + $#word > $2 )); then reply+=("$line"); line=''; fi
    line+="${line:+ }$word"
  done
  reply+=("$line")
}
