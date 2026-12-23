# Guess whether a command deletes files or throws away work, from its text.
#
# This is best effort. It will miss some destructive commands, so never present
# the result as a guarantee. See "Checking for destructive commands" in
# docs/TRD.md.
#
# _meant_check_command sets three variables:
#   _meant_level    readonly, unsure, or destructive
#   _meant_reason   a few words for the note, such as "deletes files"
#   _meant_missing  the commands in it that are not installed, such as tree

typeset -g _meant_level _meant_reason
typeset -ga _meant_missing

# 0 once the text holds something this file can't follow. Words found in such
# text may not be commands, so none of them is named as missing.
typeset -gi _meant_can_name_missing=1

# 1 while checking a command that runs somewhere else, such as the one given to
# ssh. What is installed here says nothing about that computer.
typeset -gi _meant_runs_elsewhere=0

# How many commands inside commands to follow before giving up.
typeset -gi _meant_max_depth=6

# Commands that only read, whatever their options are.
typeset -ga _meant_reading_commands
_meant_reading_commands=(
  ls cat less more head tail grep egrep fgrep rg wc cut tr diff cmp comm file stat du df ps top who
  whoami w id groups uname uptime cal echo print printf pwd which where whereis whence type man history
  printenv basename dirname realpath readlink cd true false test : jq yq nl rev paste join fold od xxd
  hexdump strings md5 md5sum shasum sha256sum cksum seq sleep dig nslookup host ping traceroute netstat
  lsof sw_vers system_profiler vm_stat iostat tree pgrep pbpaste pbcopy column expand fmt look mdfind
  mdls free lscpu lsblk zipinfo caffeinate say wait jobs
)

# Commands that always delete or overwrite something.
typeset -gA _meant_destroying_commands
_meant_destroying_commands=(
  rm       'deletes files'
  unlink   'deletes files'
  shred    'destroys files'
  srm      'destroys files'
  truncate 'erases file contents'
  wipefs   'erases a disk'
  parted   'changes disk partitions'
  dropdb   'deletes a database'
  userdel  'deletes a user'
  shutdown 'turns off the computer'
  reboot   'restarts the computer'
  halt     'turns off the computer'
)

# Words that mean "delete" in the options and subcommands of many tools, such as
# `helm uninstall`, `terraform destroy` and `tar --remove-files`.
typeset -g _meant_deleting_word='(|--|-)(delete|destroy|terminate|purge|uninstall|unpublish|drop|wipe|erase|flush|remove|zap)*|rm|rb|del'

# The same idea in short programs given to perl, python, node and similar.
typeset -g _meant_deleting_code='*(unlink|rmtree|rmdir|rmSync|remove|delete|truncate|drop|empty trash)*'

_meant_check_command() {
  emulate -L zsh
  _meant_level=readonly _meant_reason=''
  _meant_missing=() _meant_can_name_missing=1 _meant_runs_elsewhere=0
  # Aliases already expanded, so that `alias ls="ls -G"` does not loop.
  local -a expanded_aliases
  _meant_check_text "$1" 0
  (( _meant_can_name_missing )) || _meant_missing=()
}

# Say that the text can't be followed.
_meant_too_complex() {
  emulate -L zsh
  _meant_raise unsure 'is too complex to check'
  _meant_can_name_missing=0
}

# Remember a command name that zsh would not find, for the note. This only
# looks things up in zsh's own tables, so it starts no process.
_meant_note_missing() {
  emulate -L zsh
  local name=$1 folder
  (( _meant_runs_elsewhere )) && return
  # A path such as ./run.sh is not looked up. Whether that file exists is a
  # different question from whether a tool is installed.
  [[ -z $name || $name == */* ]] && return
  (( $+commands[$name] || $+builtins[$name] || $+functions[$name] || $+aliases[$name] )) && return
  # (Ie) gives the position of an exact match in the list, or 0.
  (( ${reswords[(Ie)$name]} )) && return
  # zsh's table of commands can be out of date right after an install, so look
  # in the folders of PATH before calling a command missing.
  for folder in $path; do
    [[ -x $folder/$name && ! -d $folder/$name ]] && return
  done
  (( ${_meant_missing[(Ie)$name]} )) || _meant_missing+=("$name")
}

# Record a finding. Only a more serious level replaces the current one.
_meant_raise() {
  emulate -L zsh
  local -a order=(readonly unsure destructive)
  if (( ${order[(Ie)$1]} > ${order[(Ie)$_meant_level]} )); then
    _meant_level=$1 _meant_reason=$2
  fi
}

# Check every command in a piece of shell text.
_meant_check_text() {
  emulate -L zsh
  setopt extended_glob
  local text=$1 token
  local -i depth=$2 i
  if (( depth > _meant_max_depth )); then
    _meant_too_complex
    return
  fi

  _meant_inner_commands "$text" || _meant_too_complex
  local inner
  for inner in "${reply[@]}"; do _meant_check_text "$inner" $(( depth + 1 )); done

  # (z) splits text the way the shell would. (@) keeps empty words.
  local -a tokens=("${(@z)text}") words=()
  for (( i = 1; i <= $#tokens; i++ )); do
    token=$tokens[i]
    # A function definition or an array assignment holds words that are not
    # commands, such as the b in files=(a b). (z) gives "()" and "files=(" as
    # single words.
    [[ $token == ('()'|*'=(') ]] && _meant_can_name_missing=0
    # Redirects can appear anywhere in a command.
    case $token in
      ([0-9]#'>&'|[0-9]#'<&') (( i++ )); continue ;;
      ([0-9]#'>'|[0-9]#'>|'|'>!'|'&>'|'&>|') (( i++ )); _meant_check_overwrite "$tokens[i]"; continue ;;
      ([0-9]#'>>'|'>>|'|'&>>') (( i++ )); _meant_raise unsure 'writes to a file'; continue ;;
      ([0-9]#'<'|'<<<') (( i++ )); continue ;;
      ('<<'|'<<-') _meant_too_complex; return ;;
    esac
    # These end one command and start another.
    if [[ $token == (';'|';;'|'&'|'&&'|'||'|'|'|'|&'|'&!'|'&|'|'('|')') ]]; then
      _meant_check_simple $depth "${words[@]}"; words=()
      continue
    fi
    # Keywords only count where a command could start.
    if (( $#words == 0 )); then
      case $token in
        (if|then|elif|else|fi|while|until|do|done|'{'|'}'|'!'|time) continue ;;
        (for|select) while (( i < $#tokens )) && [[ $tokens[i+1] != (do|'{') ]]; do (( i++ )); done; continue ;;
        ('[[') while (( i <= $#tokens )) && [[ $tokens[i] != ']]' ]]; do (( i++ )); done; continue ;;
        (case|function|repeat|foreach|coproc) _meant_too_complex ;;
      esac
    fi
    words+=("$token")
  done
  _meant_check_simple $depth "${words[@]}"
}

# Set reply to the commands inside $(...), `...`, <(...), >(...) and =(...).
# Fails if a bracket or quote is never closed.
_meant_inner_commands() {
  emulate -L zsh
  local text=$1 char inner
  local -i i=1 start level
  reply=()
  local in_double=0
  while (( i <= $#text )); do
    char=$text[i]
    case $char in
      (\\) (( i++ )) ;;
      (\") in_double=$(( ! in_double )) ;;
      (\')
        # Nothing runs inside single quotes, so skip to the closing one.
        if (( ! in_double )); then
          (( i++ ))
          while (( i <= $#text )) && [[ $text[i] != \' ]]; do (( i++ )); done
          (( i <= $#text )) || return 1
        fi ;;
      (\`)
        start=i+1; (( i++ ))
        while (( i <= $#text )) && [[ $text[i] != \` ]]; do [[ $text[i] == \\ ]] && (( i++ )); (( i++ )); done
        (( i <= $#text )) || return 1
        reply+=("$text[start,i-1]") ;;
      ([\$\<\>=])
        if [[ $text[i+1] == '(' ]] && { [[ $char == \$ ]] || (( ! in_double )) }; then
          start=i+2 level=1; (( i += 2 ))
          while (( i <= $#text && level )); do
            case $text[i] in (\\) (( i++ )) ;; ('(') (( level++ )) ;; (')') (( level-- )) ;; esac
            (( i++ ))
          done
          (( level == 0 )) || return 1
          inner=$text[start,i-2]; (( i-- ))
          # $((1 + 2)) is arithmetic, not a command, but may hold one.
          if [[ $inner == '('*')' && $char == \$ ]]; then
            [[ $inner == *[\$\`]* ]] && _meant_too_complex
          else
            reply+=("$inner")
          fi
        fi ;;
    esac
    (( i++ ))
  done
  (( ! in_double ))
}

# Check a file that output is redirected to.
_meant_check_overwrite() {
  emulate -L zsh
  local target=${(Q)1}
  target=${target/#\~\//$HOME/}
  case $target in
    (/dev/(null|stdout|stderr|tty)|[0-9]|-) ;;
    (/dev/*) _meant_raise destructive 'writes over a device' ;;
    (*[\$\`]*) _meant_raise unsure 'writes to a file' ;;
    (*) if [[ -f $target && -s $target ]]; then _meant_raise destructive "overwrites ${target:t}"; else _meant_raise unsure 'writes to a file'; fi ;;
  esac
}

# Check one command and its arguments. Words keep their quotes.
_meant_check_simple() {
  emulate -L zsh
  setopt extended_glob
  local -i depth=$1
  shift
  while [[ $1 == [[:alpha:]_][[:alnum:]_]#=* ]]; do shift; done    # VAR=value before the command
  (( $# )) || return
  if (( depth > _meant_max_depth )); then _meant_too_complex; return; fi

  local raw=$1 name=${(Q)1}
  if [[ $raw == *[\$\`\*\?\(]* ]]; then
    _meant_raise unsure "runs a command that can't be read from its text"
    return
  fi
  # Only an unquoted name can be an alias.
  if [[ $raw == $name ]] && (( $+aliases[$name] )) && (( ! ${expanded_aliases[(Ie)$name]} )); then
    expanded_aliases+=($name)
    _meant_check_text "$aliases[$name] ${(j: :)@[2,-1]}" $(( depth + 1 ))
    return
  fi
  if (( $+functions[$name] )); then
    _meant_raise unsure 'runs a shell function'
    return
  fi
  _meant_note_missing "$name"
  name=${name:t}
  shift

  # A glob such as *(e:code:) runs code for every file it matches.
  local word
  for word in "$@"; do
    [[ $word != [\'\"]* && $word == *\(*(e[[:punct:]]|+[[:alpha:]_])*\) ]] && _meant_raise unsure 'runs code inside a file pattern'
  done

  local -a raw_args=("$@") args=("${(@Q)@}")
  if (( ${_meant_reading_commands[(Ie)$name]} )); then return; fi
  if _meant_is_dry_run; then
    _meant_raise unsure 'looks like a dry run'
    return
  fi
  if (( $+_meant_destroying_commands[$name] )); then
    _meant_raise destructive "$_meant_destroying_commands[$name]"
    return
  fi

  case $name in
    (sudo|doas) _meant_check_wrapped '-u|-g|-h|-p|-C|-D|-R|-T' "${raw_args[@]}" ;;
    (env) _meant_check_wrapped '-u|-C|-S' "${raw_args[@]}" ;;
    (xargs) _meant_check_wrapped '-n|-P|-I|-L|-s|-E|-J|-R|-d|-a' "${raw_args[@]}" ;;
    (nice) _meant_check_wrapped '-n' "${raw_args[@]}" ;;
    (nohup|builtin|exec|noglob|nocorrect|stdbuf|setsid) _meant_check_wrapped '' "${raw_args[@]}" ;;
    # command -v and command -V only say what a name stands for. They run nothing.
    (command) [[ $args[1] == -[vV]* ]] || _meant_check_wrapped '' "${raw_args[@]}" ;;
    (timeout|gtimeout) _meant_check_wrapped '-s|-k' "${raw_args[@]}" duration ;;
    (sh|bash|zsh|dash|ksh) _meant_check_shell ;;
    (eval) _meant_raise unsure 'runs text as a command'; _meant_check_text "${(j: :)args}" $(( depth + 1 )) ;;
    (ssh) _meant_raise unsure 'runs on another computer'; _meant_check_remote ;;
    (find|gfind) _meant_check_find ;;
    (git) _meant_check_git ;;
    (docker|podman) _meant_check_docker ;;
    (fdisk) (( ${args[(I)(-l|--list)]} )) || _meant_raise destructive 'changes disk partitions' ;;
    (mkfs*|newfs*) _meant_raise destructive 'erases a disk' ;;
    (dd) if (( ${args[(I)of=*]} )); then _meant_raise destructive 'writes over a file or disk'; fi ;;
    (mv|cp) _meant_check_copy ;;
    (ln) if (( ${args[(I)(-[[:alpha:]]#f*|--force)]} )); then _meant_check_overwrite "$args[-1]"; fi; _meant_raise unsure 'creates a link' ;;
    (tee)
      if (( ${args[(I)(-a|--append)]} )); then _meant_raise unsure 'writes to a file'
      else for word in ${args:#-*}; do _meant_check_overwrite "$word"; done; fi ;;
    (rsync) if (( ${args[(I)--(del*|remove-source*)]} )); then _meant_raise destructive 'deletes files'; else _meant_raise unsure 'may change files'; fi ;;
    (sed|gsed) if (( ${args[(I)(-[[:alpha:]]#i*|--in-place*)]} )); then _meant_raise unsure 'edits files in place'; fi ;;
    (awk|gawk|mawk) [[ ${(j: :)args} == *(system|\>|\|)* ]] && _meant_raise unsure 'may change files' ;;
    (sips) _meant_check_sips ;;
    (sort) _meant_check_output_option ;;
    (uniq) (( ${#args:#-*} > 1 )) && _meant_raise unsure 'writes to a file' ;;
    (date) (( ${args[(I)(-s*|--set*|[0-9]*)]} )) && _meant_raise unsure 'may change the clock' ;;
    (tar) (( ${args[(I)--remove-files]} )) && _meant_raise destructive 'deletes files'
      [[ $args[1] == (-|)[[:alpha:]]#t* ]] || _meant_raise unsure 'may change files' ;;
    (unzip) [[ $args[1] == -[[:alpha:]]#[lt]* ]] || _meant_raise unsure 'may change files' ;;
    (curl) _meant_check_curl; _meant_check_output_option ;;
    (perl|python|python3|ruby|node|osascript|php) _meant_check_program ;;
    (parallel|busybox) _meant_check_wrapped '-j' "${raw_args[@]}"; _meant_raise unsure 'may change things' ;;
    (mkdir|touch) _meant_raise unsure 'creates files or folders' ;;
    (kill|killall|pkill) _meant_raise unsure 'stops a running program' ;;
    (crontab) if (( ${args[(I)-*r*]} )); then _meant_raise destructive 'deletes your cron jobs'; elif [[ $args[1] != -l ]]; then _meant_raise unsure 'may change things'; fi ;;
    (diskutil)
      case ${(L)args[1]} in
        (list|info|'') ;;
        (erase*|partition*|reformat|zero*|random*|secure*) _meant_raise destructive 'erases a disk' ;;
        (*) if [[ ${(L)args[2]} == delete* || ${(L)args[2]} == erase* ]]; then _meant_raise destructive 'erases a disk'; else _meant_raise unsure 'changes a disk'; fi ;;
      esac ;;
    (defaults) case $args[1] in (read*|domains|find) ;; (delete*) _meant_raise destructive 'deletes settings' ;; (*) _meant_raise unsure 'changes settings' ;; esac ;;
    (tmutil) if [[ $args[1] == delete* ]]; then _meant_raise destructive 'deletes backups'; else _meant_raise unsure 'may change things'; fi ;;
    (pmset) [[ $args[1] == -g ]] || _meant_raise unsure 'changes settings' ;;
    (networksetup) [[ $args[1] == -(get|list)* ]] || _meant_raise unsure 'changes settings' ;;
    (ipconfig) [[ $args[1] == get* ]] || _meant_raise unsure 'changes settings' ;;
    (kubectl)
      case $args[1] in
        (get|describe|logs|top|explain|version) ;;
        (delete|drain) _meant_raise destructive 'deletes cluster resources' ;;
        (*) _meant_raise unsure 'may change a cluster' ;;
      esac ;;
    (brew) [[ $args[1] == (uninstall|remove|rm) ]] && _meant_raise destructive 'removes installed software'
      [[ $args[1] == (list|ls|info|search|outdated|deps|leaves|config|doctor|--version|--prefix) ]] || _meant_raise unsure 'may change installed software' ;;
    (npm|yarn|pnpm) [[ $args[1] == unpublish ]] && _meant_raise destructive 'removes a published package'
      [[ $args[1] == (ls|list|outdated|view|info|why) ]] || _meant_raise unsure 'may change things' ;;
    (systemctl) [[ $args[1] == (status|list-*|is-*|show|cat) ]] || _meant_raise unsure 'may change services' ;;
    (sqlite3|psql|mysql)
      if [[ ${(L)${(j: :)args}} == *(drop|delete|truncate)[[:space:]]* ]]; then _meant_raise destructive 'deletes data'
      else _meant_raise unsure 'may change data'; fi ;;
    (*) _meant_check_unknown ;;
  esac
}

# ---- Helpers for single commands. They read args, raw_args and depth from
# _meant_check_simple.

# True for tools where a dry run is known to change nothing.
_meant_is_dry_run() {
  emulate -L zsh
  setopt extended_glob
  case $name in
    (git) (( ${args[(I)--dry-run]} )) ;;
    (kubectl|helm) (( ${args[(I)--dry-run(|=client|=server)]} )) ;;
    (rsync) (( ${args[(I)(--dry-run|-[[:alpha:]]#n[[:alpha:]]#)]} )) ;;
    (*) return 1 ;;
  esac
}

# An option such as -o names a file to write, which may already exist.
_meant_check_output_option() {
  emulate -L zsh
  local -i at=${args[(I)(-o|--output)]}
  (( at )) && _meant_check_overwrite "$args[at+1]"
}

# A program passed as text, such as perl -e '...'.
_meant_check_program() {
  emulate -L zsh
  setopt extended_glob
  if [[ ${(j: :)args} == ${~_meant_deleting_code} ]] && (( ${args[(I)-[[:alpha:]]#[ce]]} )); then
    _meant_raise destructive 'runs code that seems to delete something'
  else
    _meant_raise unsure 'runs a program'
  fi
}

# For a tool we know nothing about, look for words that usually mean deleting.
_meant_check_unknown() {
  emulate -L zsh
  local word
  local -i position=0
  for word in "${args[@]}"; do
    # Subcommands come early. Later words are more likely to be names.
    (( ++position <= 4 )) || [[ $word == --* ]] || continue
    if [[ ${(L)word} == ${~_meant_deleting_word} ]]; then
      _meant_raise destructive 'seems to delete something'
      return
    fi
  done
  _meant_check_output_option
  _meant_raise unsure 'may change things'
}

# Check the command that a wrapper such as sudo runs. $1 lists the wrapper's
# options that take a value. A last argument of "duration" means the first word
# after the options is a time limit.
_meant_check_wrapped() {
  emulate -L zsh
  setopt extended_glob
  local value_options=$1 has_duration=0
  shift
  if [[ ${@[-1]} == duration ]]; then has_duration=1; shift -p; fi
  while (( $# )); do
    if [[ $1 == -- ]]; then shift; break
    elif [[ -n $value_options && $1 == (${~value_options}) ]]; then shift; (( $# )) && shift
    elif [[ $1 == -* || $1 == [[:alpha:]_][[:alnum:]_]#=* ]]; then shift
    else break; fi
  done
  (( has_duration && $# )) && shift
  if (( $# )); then _meant_check_simple $(( depth + 1 )) "$@"; fi
}

# sh -c 'text' runs the text. Anything else runs a script we can't see.
_meant_check_shell() {
  emulate -L zsh
  setopt extended_glob
  local -i at=${args[(I)-[[:alpha:]]#c]}
  if (( at && at < $#args )); then _meant_check_text "$args[at+1]" $(( depth + 1 ))
  else _meant_raise unsure 'runs a script'; fi
}

# Check the command given to ssh, after its options and the host name.
_meant_check_remote() {
  emulate -L zsh
  local -i _meant_runs_elsewhere=1    # also seen by the functions this calls
  local -a rest=("${args[@]}")
  while [[ $rest[1] == -* ]]; do
    [[ $rest[1] == -[bcDEeFIiJLlmOopQRSWw] ]] && shift rest
    (( $#rest )) && shift rest
  done
  (( $#rest > 1 )) && _meant_check_text "${(j: :)rest[2,-1]}" $(( depth + 1 ))
}

_meant_check_find() {
  emulate -L zsh
  local -i i
  local -a command
  for (( i = 1; i <= $#args; i++ )); do
    case $args[i] in
      (-delete) _meant_raise destructive 'deletes files' ;;
      (-fprint*|-fls) _meant_raise unsure 'writes to a file' ;;
      (-exec|-execdir|-ok|-okdir)
        command=()
        while (( ++i <= $#args )) && [[ $args[i] != (';'|'+') ]]; do command+=("$raw_args[i]"); done
        _meant_check_simple $(( depth + 1 )) "${command[@]}" ;;
    esac
  done
}

# mv and cp replace a file that already has the new name.
_meant_check_copy() {
  emulate -L zsh
  setopt extended_glob
  local target=${args[-1]/#\~\//$HOME/}
  if (( ${args[(I)(-[[:alpha:]]#[ni]*|--no-clobber|--interactive)]} == 0 )) && [[ -f $target ]]; then
    _meant_raise destructive "overwrites ${target:t}"
  else
    _meant_raise unsure 'can overwrite files'
  fi
}

# Options that leave the image's contents alone, so they are safe without --out.
typeset -g _meant_sips_safe_options='-g|--getProperty|-x|--extractProfile|-X|--extractTag|--verify|-1|--oneLine|-i|--addIcon|--padColor|-j|--js|--debug|-h|--help|-H|--helpProperties|--man|-v|--version|--formats'

# sips edits the image itself unless --out sends the result somewhere else.
_meant_check_sips() {
  emulate -L zsh
  setopt extended_glob
  local -a match mbegin mend
  _meant_raise unsure 'may change images'
  local -i at=${args[(I)(-o|--out)]}
  local word
  if (( ! at )); then
    for word in "${args[@]}"; do
      if [[ $word == -* && $word != (${~_meant_sips_safe_options}) ]]; then
        _meant_raise destructive 'overwrites the original image'
        return
      fi
    done
    return
  fi

  local output=${args[at+1]/#\~\//$HOME/}
  local -a others=("${(@)args[1,at-1]}" "${(@)args[at+2,-1]}")
  # This also catches a loop that writes "$f" back to "$f".
  # "${f%.jpg}.jpg" takes the ending off $f and puts it back, so it means "$f".
  if [[ $output == (#b)'${'([[:alnum:]_]##)'%'(.[[:alnum:]]##)'}'(.[[:alnum:]]##) && $match[2] == $match[3] ]]; then
    output="\$$match[1]"
  fi
  if [[ -n $output ]] && (( ${others[(Ie)$output]} )); then
    _meant_raise destructive 'overwrites the original image'
  elif [[ -d $output ]]; then
    _meant_check_sips_folder "$output"
  else
    _meant_check_overwrite "$output"
  fi
}

# With a folder as --out, sips keeps each image's name, so it replaces the
# original if the image is already in that folder. A new format usually changes
# the ending of the name, which leaves the original alone.
_meant_check_sips_folder() {
  emulate -L zsh
  local folder=$1 word
  (( ${others[(Ie)format]} )) && return
  for word in "${others[@]}"; do
    # Only a name with an ending, a pattern or a variable can be an image here.
    # Other words are options and their values, such as 800.
    [[ $word == *[.\*\$]* ]] || continue
    # :A makes both paths absolute, and :h removes the file name.
    if [[ ${${word/#\~\//$HOME/}:h:A} == ${folder:A} ]]; then
      _meant_raise destructive 'overwrites the original image'
    fi
  done
}

_meant_check_curl() {
  emulate -L zsh
  local all=" ${(j: :)args} "
  if [[ ${(U)all} == *' -X'(' '|)DELETE' '* || ${(U)all} == *' --REQUEST'(' '|'=')DELETE' '* ]]; then
    _meant_raise destructive 'asks a server to delete something'
  elif [[ $all == *' '(-X|-d|-F|-T|-o|-O|--data|--request|--form|--upload|--output|--remote-name)* || $all == *' -'[[:alpha:]]#[oO]* ]]; then
    _meant_raise unsure 'sends data or saves a file'
  fi
}

_meant_check_docker() {
  emulate -L zsh
  # Management commands come in pairs, such as `docker volume rm`.
  local action=$args[1]
  [[ $action == (container|image|volume|network|system|builder|compose|context) ]] && action=$args[2]
  case $action in
    (ps|ls|list|images|logs|inspect|stats|version|info|top|port|search|df|config) ;;
    (exec) _meant_check_docker_exec; _meant_raise unsure 'runs inside a container' ;;
    (rm|rmi|prune|remove) _meant_raise destructive 'deletes containers, images or volumes' ;;
    (down) if (( ${args[(I)(-v|--volumes)]} )); then _meant_raise destructive 'deletes volumes'; else _meant_raise unsure 'may change containers'; fi ;;
    (*) _meant_raise unsure 'may change containers' ;;
  esac
}

# Check the command in `docker exec [options] container command`.
_meant_check_docker_exec() {
  emulate -L zsh
  local -i _meant_runs_elsewhere=1    # also seen by the functions this calls
  local -a rest=("${raw_args[@]:1}")
  while [[ $rest[1] == -* ]]; do
    [[ $rest[1] == (-u|-w|-e|--user|--workdir|--env) ]] && shift rest
    (( $#rest )) && shift rest
  done
  (( $#rest > 1 )) && _meant_check_simple $(( depth + 1 )) "${(@)rest[2,-1]}"
}

_meant_check_git() {
  emulate -L zsh
  setopt extended_glob
  # Skip options that come before the subcommand.
  while [[ $args[1] == -* ]]; do
    [[ $args[1] == (-C|-c|--git-dir|--work-tree|--namespace) ]] && shift args
    (( $#args )) && shift args
  done
  local subcommand=$args[1]
  (( $#args )) && shift args

  case $subcommand in
    (status|log|diff|show|blame|shortlog|ls-files|ls-tree|ls-remote|rev-parse|rev-list|describe|grep|for-each-ref|cat-file|whatchanged|reflog|fetch|help|version|'')
      [[ $subcommand == reflog && $args[1] == (expire|delete) ]] && _meant_raise destructive 'deletes git history' ;;
    (reset) if (( ${args[(I)--(har*|merge|keep)]} )); then _meant_raise destructive 'throws away changes'; else _meant_raise unsure 'changes the repo'; fi ;;
    (clean) if (( ${args[(I)(-[[:alpha:]]#n*|--dry-run)]} )); then :; else _meant_raise destructive 'deletes untracked files'; fi ;;
    (push)
      if (( ${args[(I)(-[[:alpha:]]#f*|--force*|--mirror|--prune|+*)]} )); then _meant_raise destructive 'can overwrite work on the remote'
      elif (( ${args[(I)(-d|--delete|:*)]} )); then _meant_raise destructive 'deletes a remote branch or tag'
      else _meant_raise unsure 'sends commits to the remote'; fi ;;
    (branch)
      if (( ${args[(I)-[[:alpha:]]#D*]} )) || (( ${args[(I)(-d|--delete)]} && ${args[(I)(-f|--force)]} )); then _meant_raise destructive 'can delete unmerged work'
      elif (( ${args[(I)(-[[:alpha:]]#[dmMcCfu]*|--delete|--move|--copy|--force|--set-upstream*)]} )); then _meant_raise unsure 'changes branches'
      elif (( ${args[(I)-*]} == 0 && $#args )); then _meant_raise unsure 'changes branches'; fi ;;
    (checkout)
      # `git checkout file` and `git checkout -- file` throw away edits.
      if (( ${args[(I)(-f|--force|--|.)]} )) || [[ -e $args[-1] ]]; then _meant_raise destructive 'throws away changes'
      else _meant_raise unsure 'switches branches'; fi ;;
    (switch) if (( ${args[(I)(-f|--force|--discard-changes)]} )); then _meant_raise destructive 'throws away changes'; else _meant_raise unsure 'switches branches'; fi ;;
    (restore) if (( ${args[(I)(-S|--staged)]} && ! ${args[(I)(-W|--worktree)]} )); then _meant_raise unsure 'changes what is staged'; else _meant_raise destructive 'throws away changes'; fi ;;
    (stash)
      case $args[1] in
        (list|show) ;;
        (drop|clear) _meant_raise destructive 'deletes stashed changes' ;;
        (*) _meant_raise unsure 'changes the repo' ;;
      esac ;;
    (rm) if (( ${args[(I)--cached]} )); then _meant_raise unsure 'changes what is tracked'; else _meant_raise destructive 'deletes files'; fi ;;
    (filter-branch|filter-repo) _meant_raise destructive 'rewrites git history' ;;
    (gc|prune) if [[ $subcommand == prune ]] || (( ${args[(I)--prune*]} )); then _meant_raise destructive 'deletes unused git objects'; else _meant_raise unsure 'changes the repo'; fi ;;
    (update-ref) (( ${args[(I)-d]} )) && _meant_raise destructive 'deletes a git reference'; _meant_raise unsure 'changes the repo' ;;
    (worktree) case $args[1] in (list) ;; (remove) _meant_raise destructive 'deletes a worktree' ;; (*) _meant_raise unsure 'changes the repo' ;; esac ;;
    (tag) if (( $#args )) && (( ! ${args[(I)(-l|--list|-n*|--sort*|--contains|--merged)]} )); then _meant_raise unsure 'changes tags'; fi ;;
    (remote) [[ $args[1] == (''|-v|show|get-url) ]] || _meant_raise unsure 'changes remotes' ;;
    (config) (( ${args[(I)(--get*|-l|--list|get|list)]} )) || _meant_raise unsure 'changes git settings' ;;
    (*) _meant_raise unsure 'changes the repo' ;;
  esac
}
