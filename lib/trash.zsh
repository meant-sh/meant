# Turn a simple rm command into one that moves the same files to the Trash.

# The user's settings for which files a pattern such as *.log matches.
typeset -g _meant_glob_dots=off _meant_case_glob=on

# Set REPLY to a command that moves files to the Trash instead of deleting them,
# and reply to the files it would move. Fails if $1 is anything but a plain rm,
# or if the two commands might not act on the same files.
_meant_use_trash() {
  emulate -L zsh
  setopt extended_glob
  local trash=/usr/bin/trash
  [[ -x $trash ]] || return 1
  # Use the short name if that is what it runs. Homebrew has another `trash`.
  [[ $commands[trash] == $trash ]] && (( ! $+aliases[trash] && ! $+functions[trash] )) && trash=trash

  # Leave anything with more to it than names and simple patterns, such as a
  # second command, a variable, or a pattern that can run code.
  [[ $1 == *[\$\`\;\|\&\<\>\(\)\{\}\#\^\!\=[:cntrl:]]* ]] && return 1
  # ** can search a whole disk, which is too slow to do before showing a note.
  [[ $1 == *'**'* ]] && return 1

  local -a words=("${(@z)1}")    # (z) splits text the way the shell would
  [[ $words[1] == (rm|/bin/rm) ]] || return 1
  shift words
  local -i recursive=0
  while [[ $words[1] == -* ]]; do
    [[ $words[1] == -[rRf]## ]] || return 1
    [[ $words[1] == *[rR]* ]] && recursive=1
    shift words
  done
  (( $#words )) || return 1

  local word file
  local -a files
  for word in "${words[@]}"; do
    _meant_matching_files "$word" || return 1
    for file in "${reply[@]}"; do
      _meant_can_trash "$file" $recursive || return 1
      files+=("$file")
    done
  done
  REPLY="$trash ${(j: :)words}"
  reply=("${files[@]}")
}

# Set reply to the files that one word of a command stands for. Fails if there
# are none, or if the word mixes quotes with a pattern.
_meant_matching_files() {
  emulate -L zsh
  local word=$1
  reply=()
  if [[ $word == *[\'\"\\]* ]]; then
    [[ $word == *[\*\?\[~]* ]] && return 1
    reply=("${(Q)word}")    # (Q) removes the quotes
    return 0
  fi
  # Allow ~ only for the user's own home folder.
  [[ ${word#\~/} == *\~* ]] && return 1
  # Match what the user's shell will match when the command runs.
  [[ $_meant_glob_dots == on ]] && setopt glob_dots
  [[ $_meant_case_glob == off ]] && unsetopt case_glob
  setopt null_glob
  reply=(${~word})    # ~ expands patterns and the home folder
  (( $#reply ))
}

# True if moving a file to the Trash does the same as rm would, except that it
# can be undone. $2 is 1 if rm was told to delete folders too.
_meant_can_trash() {
  emulate -L zsh
  local file=$1
  local -i recursive=$2
  # trash would read a name that starts with - as an option.
  [[ $file == -* ]] && return 1
  # Links are left out, because the note could not say what is being moved.
  [[ -e $file && ! -L ${file%/} ]] || return 1
  [[ -d $file ]] && (( ! recursive )) && return 1
  local full=${file:A}    # the full path, with links followed
  # Files in the Trash are already there.
  [[ $full/ == */.Trash(|es)/* ]] && return 1
  # Never offer the current folder, the home folder or one that holds them.
  [[ ${PWD:A}/ == ${full%/}/* || ${HOME:A}/ == ${full%/}/* ]] && return 1
  return 0
}
