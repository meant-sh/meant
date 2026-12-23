# Decide what to do with a line before it runs. Uses only zsh built-ins for
# valid commands, so they run without delay.

# Command names that are also common English words.
typeset -ga _meant_english_commands
_meant_english_commands=(
  make find open who what which where kill sort split write cut join look test watch install head
  tail last less more compare convert print type stop start sleep file clear read set wait history
  help link expand paste nice finger zip unzip patch mount at trash host log
)

# Words that show up in English requests but rarely as arguments.
typeset -ga _meant_english_words
_meant_english_words=(
  a an the all my me this that these those every each any in into from for with to called named of on
  is are i and
)

# Common commands, tried first when fixing a typo.
typeset -ga _meant_common_commands
_meant_common_commands=(git ls cd cat grep find docker kubectl brew npm yarn pnpm node python python3 pip
  pip3 make mkdir rm cp mv touch chmod chown curl wget ssh scp rsync tar zip unzip sudo echo export source
  history clear exit man less more head tail sort sed awk xargs kill ps top htop vim nvim nano code cargo go
  rustc java ruby bundle rails terraform aws gcloud gh jq tmux screen open which whoami ping dig du df diff)

# Set REPLY to the first word of a line. Fails if there is none.
_meant_first_word() {
  emulate -L zsh
  REPLY=${${1##[[:space:]]#}%%[[:space:]]*}
  [[ -n $REPLY ]]
}

# True if a word names something zsh can run. $2 is "on" if the user has AUTO_CD set.
_meant_is_command() {
  emulate -L zsh
  local word=$1 dir
  # These are only valid inside a longer command, so they can't start one.
  [[ $word == (do|done|then|else|elif|fi|esac|end) ]] && return 1
  (( $+aliases[$word] || $+galiases[$word] || $+functions[$word] || $+builtins[$word] || $+commands[$word] )) && return 0
  (( ${reswords[(Ie)$word]} )) && return 0
  [[ $word == *.* ]] && (( $+saliases[${word##*.}] )) && return 0
  [[ $2 == on && -d $word ]] && return 0
  # The command table can be out of date right after something is installed.
  if [[ $word == ${(L)word} ]]; then
    for dir in $path; do [[ -f $dir/$word && -x $dir/$word ]] && return 0; done
  fi
  return 1
}

# True if a line that starts with a real command reads as English instead.
_meant_is_english() {
  emulate -L zsh
  setopt extended_glob
  local line=${1%%[[:space:]?.!]#} word
  # Contractions such as "what's" are not shell quoting.
  line=${line//(#b)([[:alpha:]])\'(s|t|re|ve|ll|d|m)((#e)|[[:space:]])/$match[1]$match[2]$match[3]}
  # People put quotes around names in English too, such as a folder called "Dog".
  # Look for signs of shell in the rest of the line. Text in quotes that holds a
  # variable, a command or a backslash stays in, so it still counts as shell.
  local unquoted=${line//(\"[^\"\$\`\\]#\"|\'[^\']#\')/}
  [[ $unquoted == *[\'\"\\\`\$\|\&\;\<\>\(\)\{\}\*\?\[\]\=\#\~\!]* ]] && return 1
  # (z) keeps "two words" in quotes together, with the quotes still on. So a word
  # in quotes never counts as an English word below. (Q) removes the quotes.
  local -a words=("${(@z)line}")
  (( $#words >= 3 )) || return 1
  if (( ! ${_meant_english_commands[(Ie)${(L)words[1]}]} )); then
    _meant_is_long_english "${words[@]}"
    return
  fi
  [[ $line == "who am i" ]] && return 1
  for word in $words[2,-1]; do [[ $word == -* || $word == . || $word == .. ]] && return 1; done
  # An existing file as the first argument means it is a command.
  [[ -e ${(Q)words[2]} ]] && return 1
  _meant_is_counted_request "${words[@]}" && return 0
  for word in $words[2,-1]; do
    [[ ${(L)words[1]} == make && $word == (all|install|test) ]] && return 1
    (( ${_meant_english_words[(Ie)${(L)word}]} )) && [[ ! -e $word ]] && return 0
  done
  return 1
}

# True for requests such as "last 4 commits" or "tail 20 lines". The real commands
# take a count as an option, such as `last -n 4`, not as a bare number.
_meant_is_counted_request() {
  emulate -L zsh
  [[ ${(L)1} == (last|head|tail) ]] || return 1
  # <-> matches a whole number.
  [[ $2 == <-> ]] || return 1
  local word
  local -i found=0
  for word in "${@[3,-1]}"; do
    [[ -e ${(Q)word} ]] && return 1        # a file to read
    [[ $word != <-> ]] && (( found++ ))    # `last 1 2` lists two terminals on Linux
  done
  (( found > 0 ))
}

# For commands that are not on the list above, such as `touch` or `ping`. A long
# line with several English words is not a real command, unless the command
# takes ordinary text.
_meant_is_long_english() {
  emulate -L zsh
  [[ $1 == (echo|print|printf|say|banner|logger|wall|mail|git|alias|export|for|if|while|case|select|repeat|function) ]] && return 1
  (( $# >= 6 )) || return 1
  local word
  local -i found=0
  for word in "${@[2,-1]}"; do
    [[ $word == -* || $word == */* ]] && return 1
    (( ${_meant_english_words[(Ie)${(L)word}]} )) && [[ ! -e $word ]] && (( found++ ))
  done
  (( found >= 2 ))
}

# True if a word is in the system word list, with or without a common ending.
_meant_is_english_word() {
  emulate -L zsh
  local list=/usr/share/dict/words word=${(L)1}
  [[ $word == (whats|whos|wheres|hows|whens|whys|pls|plz|gimme|lets|dont|cant|im|ive) ]] && return 0
  [[ -r $list ]] || return 0
  local -a forms=($word ${word%s} ${word%es} ${word%ed} ${word%d} ${word%ing})
  command grep -iqxF ${(@)${(u)forms}/#/-e} $list 2>/dev/null
}

# If the first word looks like a mistyped command, set REPLY to the fixed line.
_meant_fix_typo() {
  emulate -L zsh
  setopt extended_glob
  local line=$1 word fixed
  _meant_first_word $line || return 1
  word=$REPLY
  [[ $word == [[:alpha:]][[:alnum:]_-]# ]] || return 1
  (( $#word >= 2 )) || return 1
  local sorted=${(j::)${(os::)word}} name
  # (#a1) allows one wrong, missing, extra or swapped letter.
  local -a close=(${(M)_meant_common_commands:#(#a1)$word}) swapped
  close+=(${(M)${(k)aliases}:#(#a1)$word})
  close=(${(u)close})    # drop repeats
  for name in $close; do [[ ${(j::)${(os::)name}} == $sorted ]] && swapped+=($name); done
  if (( $#swapped == 1 )); then
    fixed=$swapped[1]
  elif (( $#word >= 3 && $#close == 1 )); then
    fixed=$close[1]
  elif (( $#word >= 5 && $#close == 0 )); then
    close=(${(M)${(k)commands}:#(#a1)$word} ${(M)${(k)functions}:#(#a1)$word})
    close=(${(u)close:#_*})    # drop repeats and private functions
    (( $#close == 1 )) && fixed=$close[1]
  fi
  [[ -n $fixed ]] || return 1
  # "show the files" is English, even though "show" is close to a command.
  [[ $line == *[[:space:]]* ]] && _meant_is_english_word $word && return 1
  _meant_is_command $fixed || return 1
  REPLY=${line/$word/$fixed}
}

# If a whole line is a request in double quotes, such as
#   "what is the largest file here"
# set REPLY to the text inside the quotes. A request like this always asks for a
# command, because zsh could only read the line as one command whose name has
# spaces in it.
#
# A real command can start with a quote too, such as `"ls" -la` or
# `"./my tool/run" file`. Those fail here and run as typed. When in doubt, this
# fails, because sending a real command to a model is the worse mistake.
_meant_quoted_request() {
  emulate -L zsh
  setopt extended_glob
  # Drop the whitespace around the line. [[:space:]]# means "any amount of it".
  local line=${${1##[[:space:]]#}%%[[:space:]]#}
  [[ $line == \"* && $line != *$'\n'* ]] || return 1
  local inside=${line#\"}
  if [[ $inside == *\" ]]; then
    inside=${inside%\"}
  elif [[ $inside == *\"* ]]; then
    # The line goes on after a closing quote, as in `"ls" -la`.
    return 1
  fi
  # With no closing quote at all, zsh would only wait for more input, so the
  # rest of the line is the request.
  inside=${${inside##[[:space:]]#}%%[[:space:]]#}

  # The first word has to be plain: it starts with a letter or a number and has
  # none of / $ ` \ in it. This leaves paths and variables alone, such as
  # "/opt/my tool/run" and "$HOME/my tool/run".
  local first=${inside%%[[:space:]]*}
  [[ $first == [[:alnum:]][^/\$\`\\]# ]] || return 1
  # One word in quotes, such as "ls", is a command.
  [[ $inside == *[[:space:]]* ]] || return 1

  # zsh reads the text up to the next quote as the command name. In
  # `"git" commit -m "fix it"` that name is git, an ordinary one-word command,
  # so the line runs as typed. Only a name with a space in it reads as a request.
  local name=${inside%%\"*}
  [[ $name == *[[:space:]]* ]] || return 1
  # If something by that name exists, however odd, run the line as typed.
  _meant_is_command "$name" && return 1
  [[ -e $name ]] && return 1
  REPLY=$inside
}

# Set REPLY to run, ask, or typo. For a typo, set reply to the fixed line.
# $3 names the function that looks for a typo. Enter uses _meant_fix_typo. The
# highlighter runs on every key, so it passes one that remembers its answers.
_meant_classify() {
  emulate -L zsh
  setopt extended_glob
  local line=$1 auto_cd=$2 find_typo=${3:-_meant_fix_typo} word
  if [[ -z ${line//[[:space:]]/} || $line == [[:space:]]#\\* || $line == *$'\n'* ]]; then REPLY=run; return; fi
  _meant_first_word $line; word=$REPLY
  # Contractions such as "what's" start plain English, not an open quote.
  if [[ $word == [[:alpha:]]##\'(s|t|re|ve|ll|d|m) && $line == *[^[:space:]]##[[:space:]]##[^[:space:]]* ]]; then REPLY=ask; return; fi
  # Anything else that starts like shell is left alone.
  if [[ $word != [[:alnum:]][[:alnum:]_.+-]#[,?]# ]]; then REPLY=run; return; fi
  word=${word%%[,?]#}
  if _meant_is_command $word $auto_cd; then
    if _meant_is_english $line; then REPLY=ask; else REPLY=run; fi
    return
  fi
  if $find_typo $line; then reply=($REPLY); REPLY=typo; return; fi
  # One unknown word is not enough to guess from, so let zsh report it.
  if [[ ${line##[[:space:]]#} != *[[:space:]]##[^[:space:]]* ]]; then REPLY=run; return; fi
  REPLY=ask
}
