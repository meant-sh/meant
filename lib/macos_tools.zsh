# Write a macOS tool by its full path when a GNU tool of the same name would
# run in its place.
#
# Homebrew's GNU tools can be put first on the PATH, in a folder named gnubin.
# A bare `stat` or `date` then runs the GNU tool, which takes different options
# from the macOS one. The model writes commands for macOS, so its
# `stat -f %Su README.md` fails there. Writing `/usr/bin/stat` runs the tool the
# command was written for, and the user can see which one that is.
#
# This is best effort. A tool it misses runs as it did before. See "Using the
# macOS version of a tool" in docs/TRD.md.

# The folders that hold the tools macOS comes with.
typeset -ga _meant_macos_folders
_meant_macos_folders=(/usr/bin /bin /usr/sbin /sbin)

# Words that are followed by a command, where a command could start.
typeset -ga _meant_words_before_a_command
_meant_words_before_a_command=(if then elif else while until do '!' time '{')

# Commands that run the command given to them, and the options of each that
# take a value in the next word. `xargs -n 1 stat` runs stat, not 1.
typeset -gA _meant_wrapper_value_options
_meant_wrapper_value_options=(
  command  ''
  exec     ''
  nohup    ''
  noglob   ''
  nocorrect ''
  env      '-u|-P'
  nice     '-n'
  xargs    '-n|-P|-I|-L|-s|-E|-J|-R|-S|-d|-a'
)

# Set REPLY to the full path of the macOS tool to use for a command name. Fails
# if the bare name already runs the macOS tool, or if macOS has no such tool.
_meant_macos_tool() {
  emulate -L zsh
  local name=$1 folder
  # An alias, function or builtin runs in place of any file on the PATH. It is
  # the user's own choice, such as alias rm='rm -i', so it stays in effect.
  (( $+aliases[$name] || $+functions[$name] || $+builtins[$name] )) && return 1
  # Find the file zsh would run: the first one with this name on the PATH that
  # can be run. zsh's own table, $commands, is not used because it also lists
  # folders, such as the gnubin/man folder of manual pages.
  local found=''
  for folder in $path; do
    if [[ -x $folder/$name && ! -d $folder/$name ]]; then found=$folder; break; fi
  done
  # :t is the last part of the folder's path.
  [[ ${found:t} == gnubin ]] || return 1
  for folder in $_meant_macos_folders; do
    if [[ -x $folder/$name && ! -d $folder/$name ]]; then
      REPLY=$folder/$name
      return 0
    fi
  done
  return 1
}

# Set REPLY to the position of the ) that closes the ( at position $2 of $1.
# Fails if it is never closed.
_meant_closing_paren() {
  emulate -L zsh
  local text=$1
  local -i i=$2+1 level=1
  while (( i <= $#text )); do
    case $text[i] in
      (\\) (( i++ )) ;;
      (\') _meant_closing_quote "$text" $i \' || return 1; i=$REPLY ;;
      (\`) _meant_closing_quote "$text" $i \` || return 1; i=$REPLY ;;
      (\") _meant_closing_double_quote "$text" $i || return 1; i=$REPLY ;;
      ('(') (( level++ )) ;;
      (')') (( --level )) || { REPLY=$i; return 0 } ;;
    esac
    (( i++ ))
  done
  return 1
}

# Set REPLY to the position of the quote $3 that closes the one at position $2
# of $1. Nothing is special inside single quotes. Inside backquotes a backslash
# hides the next character.
_meant_closing_quote() {
  emulate -L zsh
  local text=$1 quote=$3
  local -i i=$2+1
  while (( i <= $#text )); do
    if [[ $text[i] == \\ && $quote != \' ]]; then
      (( i++ ))
    elif [[ $text[i] == $quote ]]; then
      REPLY=$i
      return 0
    fi
    (( i++ ))
  done
  return 1
}

# Set REPLY to the position of the " that closes the one at position $2 of $1.
# A $( ) inside double quotes can hold double quotes of its own.
_meant_closing_double_quote() {
  emulate -L zsh
  local text=$1
  local -i i=$2+1
  while (( i <= $#text )); do
    case $text[i] in
      (\\) (( i++ )) ;;
      (\`) _meant_closing_quote "$text" $i \` || return 1; i=$REPLY ;;
      (\$)
        if [[ $text[i+1] == '(' ]]; then
          _meant_closing_paren "$text" $(( i + 1 )) || return 1
          i=$REPLY
        fi ;;
      (\") REPLY=$i; return 0 ;;
    esac
    (( i++ ))
  done
  return 1
}

# Set REPLY to the position of the } that closes the { at position $2 of $1.
_meant_closing_brace() {
  emulate -L zsh
  local text=$1
  local -i i=$2+1 level=1
  while (( i <= $#text )); do
    case $text[i] in
      (\\) (( i++ )) ;;
      ('{') (( level++ )) ;;
      ('}') (( --level )) || { REPLY=$i; return 0 } ;;
    esac
    (( i++ ))
  done
  return 1
}

# Rewrite the part of a word that starts with the $ or ` at position $2 of $1.
# Set REPLY to the new text of that part and part_end to where it ends.
#   $(command)  and  `command`   hold commands, which are rewritten
#   $((1 + 2))  and  ${name}     hold none, and are copied as they are
# A $ with anything else after it is copied alone.
# Reads and sets part_end, which the caller declares.
_meant_rewrite_expansion() {
  emulate -L zsh
  local text=$1
  local -i start=$2 end
  if [[ $text[start] == \` ]]; then
    _meant_closing_quote "$text" $start \` || return 1
    end=$REPLY
    _meant_rewrite_commands "$text[start+1,end-1]" || return 1
    REPLY="\`$REPLY\`"
  elif [[ $text[start+1,start+2] == '((' ]]; then
    _meant_closing_paren "$text" $(( start + 1 )) || return 1
    end=$REPLY
    REPLY=$text[start,end]
  elif [[ $text[start+1] == '(' ]]; then
    _meant_closing_paren "$text" $(( start + 1 )) || return 1
    end=$REPLY
    _meant_rewrite_commands "$text[start+2,end-1]" || return 1
    REPLY="\$($REPLY)"
  elif [[ $text[start+1] == '{' ]]; then
    _meant_closing_brace "$text" $(( start + 1 )) || return 1
    end=$REPLY
    REPLY=$text[start,end]
  else
    end=start
    REPLY=$text[start]
  fi
  part_end=$end
}

# Read the word that starts at position $2 of $1, up to a space or an operator.
# Set REPLY to the word with the commands inside it rewritten, such as the date
# in "backup-$(date +%F).tar". Sets three variables the caller declares:
#   word_raw   the word as it was written
#   word_end   the position of its last character
#   word_bare  1 if it is a plain name with no quotes, slashes or expansions
_meant_rewrite_word() {
  emulate -L zsh
  local text=$1 char new=''
  local -i start=$2 i=$2 part_end
  word_bare=1
  while (( i <= $#text )); do
    char=$text[i]
    # These end a word unless they are quoted.
    [[ $char == [[:space:]\;\|\&\<\>\)] ]] && break
    case $char in
      (\\)
        new+=$text[i,i+1]; (( i++ )); word_bare=0 ;;
      (\')
        _meant_closing_quote "$text" $i \' || return 1
        new+=$text[i,REPLY]; i=$REPLY; word_bare=0 ;;
      (\")
        word_bare=0
        new+=\"
        (( i++ ))
        # Inside double quotes only $( ) and backquotes hold commands.
        while (( i <= $#text )) && [[ $text[i] != \" ]]; do
          case $text[i] in
            (\\) new+=$text[i,i+1]; (( i++ )) ;;
            (\$|\`)
              _meant_rewrite_expansion "$text" $i || return 1
              new+=$REPLY; i=$part_end ;;
            (*) new+=$text[i] ;;
          esac
          (( i++ ))
        done
        (( i <= $#text )) || return 1
        new+=\" ;;
      (\$|\`)
        word_bare=0
        _meant_rewrite_expansion "$text" $i || return 1
        new+=$REPLY; i=$part_end ;;
      ('(')
        # Inside a word this is a file pattern such as *.(jpg|png), a list such
        # as files=(a b), or the () of a function. None of them runs its words.
        word_bare=0
        _meant_closing_paren "$text" $i || return 1
        new+=$text[i,REPLY]; i=$REPLY ;;
      (*)
        [[ $char == [[:alnum:]_.+-] ]] || word_bare=0
        new+=$char ;;
    esac
    (( i++ ))
  done
  word_raw=$text[start,i-1]
  word_end=$(( i - 1 ))
  REPLY=$new
}

# Set REPLY to shell text $1 with every command name that needs it replaced by
# the path of the macOS tool. Adds each replaced name to the caller's
# `replaced` list. Fails if the text can't be followed.
_meant_rewrite_commands() {
  emulate -L zsh
  setopt extended_glob
  local text=$1 char new='' word wrapper=''
  local word_raw
  local -i i=1 word_end word_bare count
  local -i at_start=1          # the next word is the name of a command
  local -i in_wrapper=0        # reading the options of env, xargs and so on
  local -i value_is_next=0     # the next word is the value of such an option
  local -i file_is_next=0      # the next word is the file of a redirect
  local -i in_test=0           # between [[ and ]], where no word is a command

  while (( i <= $#text )); do
    char=$text[i]
    case $char in
      ([[:space:]\;\|\&])
        new+=$char
        (( i++ ))
        # A space or tab only separates words.
        [[ $char == [' '$'\t'] ]] && continue
        # In >&2, &>file and >|file these are part of a redirect.
        [[ $char == '&' && ( $text[i-2] == '>' || $text[i] == '>' ) ]] && continue
        [[ $char == '|' && $text[i-2] == '>' ]] && continue
        # The && and || of a test join conditions, not commands.
        (( in_test )) && continue
        at_start=1 in_wrapper=0 value_is_next=0 file_is_next=0
        continue ;;
      ('<'|'>')
        if [[ $text[i+1] == '(' ]]; then
          # <(command) and >(command) run a command.
          _meant_closing_paren "$text" $(( i + 1 )) || return 1
          word_end=$REPLY
          _meant_rewrite_commands "$text[i+2,word_end-1]" || return 1
          new+="$char($REPLY)"
          i=$(( word_end + 1 )) at_start=0
          continue
        fi
        count=1
        while [[ $text[i+count] == $char ]]; do (( count++ )); done
        # << starts a here-document. Its lines are text, not commands, and
        # where it ends is not followed here.
        [[ $char == '<' ]] && (( count == 2 )) && return 1
        new+=$text[i,i+count-1]
        (( i += count ))
        file_is_next=1
        continue ;;
      ('(')
        _meant_closing_paren "$text" $i || return 1
        word_end=$REPLY
        if (( at_start )) && [[ $text[i+1] != '(' ]]; then
          # ( command ) runs in a subshell.
          _meant_rewrite_commands "$text[i+1,word_end-1]" || return 1
          new+="($REPLY)"
        else
          # (( 1 + 2 )) is arithmetic. Anywhere else it is a file pattern.
          new+=$text[i,word_end]
        fi
        i=$(( word_end + 1 )) at_start=0
        continue ;;
      (')') return 1 ;;
    esac

    _meant_rewrite_word "$text" $i || return 1
    word=$REPLY
    i=$(( word_end + 1 ))

    if (( file_is_next )); then
      file_is_next=0
      new+=$word
      continue
    fi

    if (( in_wrapper )); then
      if (( value_is_next )); then
        value_is_next=0
        new+=$word
        continue
      fi
      if [[ $word_raw == -* ]]; then
        # ${~...} reads the list of options as a pattern.
        [[ -n $_meant_wrapper_value_options[$wrapper] && $word_raw == (${~_meant_wrapper_value_options[$wrapper]}) ]] && value_is_next=1
        # command -v and command -V only say what a name stands for.
        [[ $wrapper == command && $word_raw == -[vV]* ]] && in_wrapper=0
        new+=$word
        continue
      fi
      # env NAME=value command
      if [[ $wrapper == env && $word_raw == [[:alpha:]_][[:alnum:]_]#=* ]]; then
        new+=$word
        continue
      fi
      # Anything else is the command the wrapper runs.
      in_wrapper=0 at_start=1
    fi

    if (( ! at_start )); then
      new+=$word
      [[ $word_raw == ']]' ]] && in_test=0
      # find runs the command that follows these.
      [[ $word_raw == (-exec|-execdir|-ok|-okdir) ]] && at_start=1
      continue
    fi

    # NAME=value before a command. The command still follows.
    if [[ $word_raw == [[:alpha:]_][[:alnum:]_]#=* ]]; then
      new+=$word
      continue
    fi
    # (Ie) gives the position of an exact match in the list, or 0.
    if (( ${_meant_words_before_a_command[(Ie)$word_raw]} )); then
      new+=$word
      continue
    fi
    at_start=0
    case $word_raw in
      # The patterns of a case statement look like commands and are not.
      (case) return 1 ;;
      # The words of a test are not commands, but a $( ) in one still runs.
      ('[[') in_test=1 ;;
    esac
    if (( word_bare )) && _meant_macos_tool "$word_raw"; then
      new+=$REPLY
      (( ${replaced[(Ie)$word_raw]} )) || replaced+=("$word_raw")
    else
      new+=$word
    fi
    if (( word_bare && $+_meant_wrapper_value_options[$word_raw] )); then
      wrapper=$word_raw in_wrapper=1
    fi
  done
  REPLY=$new
}

# Set REPLY to command $1 with the full path of the macOS tool wherever a GNU
# tool of the same name would run, and reply to the names that were replaced.
# The command comes back unchanged if no GNU tools are first on the PATH, or if
# its text can't be followed.
_meant_use_macos_tools() {
  emulate -L zsh
  local command=$1
  local -a replaced=()
  REPLY=$command reply=()
  # (M) keeps the folders of the PATH that match the pattern after :#. Without
  # a gnubin folder there is nothing to do, which is the usual case.
  [[ -n ${(M)path:#*/gnubin} ]] || return 0
  if _meant_rewrite_commands "$command"; then
    reply=("${replaced[@]}")
  else
    REPLY=$command
  fi
  return 0
}

# Set REPLY to a few words for the note that name the replaced tools, such as
# "uses macOS stat, not the GNU one". The arguments are the names.
_meant_macos_tools_sentence() {
  emulate -L zsh
  local names
  case $# in
    (1) REPLY="uses macOS $1, not the GNU one"; return ;;
    (2) names="$1 and $2" ;;
    # (j:, :) joins all but the last name with a comma and a space.
    (*) names="${(j:, :)@[1,-2]} and $@[-1]" ;;
  esac
  REPLY="uses macOS $names, not the GNU ones"
}
