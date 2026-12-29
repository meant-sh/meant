# What `meant setup` opens: setting up the model trained for meant.sh, and
# turning it off again. The same offer appears by itself once, in the first new
# terminal after meant.sh is installed or updated.
#
# meant.plugin.zsh loads this file only when the offer or `meant setup` needs
# it, so it doesn't slow down new terminals.
#
# Setting up does four things, and the offer lists them before it asks:
#
#   1. installs llama.cpp with Homebrew, if it is missing
#   2. downloads the model file and checks it against a known SHA-256
#   3. adds a launchd agent, so macOS starts the model's server at login
#   4. puts the model first in `providers` in ~/.config/meant/config.ini
#
# Nothing here runs before the user has said yes to that list.

zmodload zsh/datetime zsh/zselect
zmodload -F zsh/stat b:zstat
# For _meant_save_settings and _meant_wrap.
(( $+functions[_meant_save_settings] )) || source "$_meant_dir/lib/settings.zsh"

# ---- The model ----------------------------------------------------------------

# The model file on Hugging Face. The revision is a commit there, so this
# version of meant.sh always downloads the same bytes, and the SHA-256 below
# proves it. Change all four together.
typeset -g _meant_model_repo=tuxracer/meant-sh-qwen3.5-4b-gguf
typeset -g _meant_model_revision=9c9e9bb767d36a65fcccd58fa0174f3759fb89fd
typeset -g _meant_model_filename=meant-qwen3.5-4b-v2-q4_k_m.gguf
typeset -g _meant_model_sha256=461262cd238e6b951ba989aa52e66c736d25658ddb966d12a1a29c76503307ab
typeset -gi _meant_model_bytes=2741249120

# How the config file describes the model. See "The settings for a server" in
# docs/CONFIGURATION.md.
typeset -g _meant_model_provider=trained
typeset -g _meant_model_name=meant-sh-qwen3.5-4b
typeset -gi _meant_model_port=8766

# The name launchd knows the server by.
typeset -g _meant_agent_label=sh.meant.model

# Right answers of 200 on the second blind test, for the two bars in the offer.
# From docs/experiments/2026-12-26-purpose-trained-model-retrain/README.md.
typeset -gi _meant_score_trained=180 _meant_score_fm=126 _meant_score_of=200

# The least memory the model was tested with, and the free disk space it needs.
typeset -gi _meant_setup_memory_gb=16 _meant_setup_disk_gb=4

_meant_setup_model_file() { REPLY=$HOME/.local/share/meant/models/$_meant_model_filename }
_meant_setup_agent_file() { REPLY=$HOME/Library/LaunchAgents/$_meant_agent_label.plist }
_meant_setup_log_file() { REPLY=$HOME/Library/Logs/meant/model.log }

# Set reply to the command that runs the server. $1 is llama-server and $2 the
# model file. --reasoning off is how the model was trained and tested.
# --sleep-idle-seconds 300 unloads the model after five minutes without a
# request, which gives back most of its memory.
_meant_setup_server_command() {
  reply=("$1" --model "$2" --host 127.0.0.1 --port $_meant_model_port
         --ctx-size 8192 --n-gpu-layers 999 --reasoning off --sleep-idle-seconds 300)
}

# ---- Looking at this Mac ------------------------------------------------------

# Set REPLY to the full path of a program, or fail. Programs are run by full
# path, so an alias or a function with the same name can't take their place.
# Tests put stand-ins in the folder MEANT_SETUP_BIN, and then only that folder
# is searched.
_meant_setup_tool() {
  emulate -L zsh
  local name=$1 folder
  local -a folders=(/usr/bin /bin /usr/sbin /sbin /opt/homebrew/bin /usr/local/bin)
  [[ -n $MEANT_SETUP_BIN ]] && folders=("$MEANT_SETUP_BIN")
  for folder in "${folders[@]}"; do
    if [[ -x $folder/$name ]]; then REPLY=$folder/$name; return 0; fi
  done
  # Homebrew can be somewhere else, so fall back to the user's PATH.
  if [[ -z $MEANT_SETUP_BIN && -x ${commands[$name]:-} ]]; then REPLY=$commands[$name]; return 0; fi
  REPLY=''
  return 1
}

# Set REPLY to the size of a file in bytes, or to 0 if it isn't there.
_meant_setup_size() {
  emulate -L zsh
  local -a found
  REPLY=0
  zstat -A found +size -- "$1" 2>/dev/null && REPLY=$found[1]
  return 0
}

# Fill in the caller's variables: is_arm64, memory_gb, free_gb, server and brew
# (paths, or empty), and has_model.
_meant_setup_look() {
  emulate -L zsh
  local REPLY text
  is_arm64=0 memory_gb=0 free_gb=0 server='' brew='' has_model=0
  if _meant_setup_tool sysctl; then
    local sysctl=$REPLY
    [[ $($sysctl -n hw.optional.arm64 2>/dev/null) == 1 ]] && is_arm64=1
    text=$($sysctl -n hw.memsize 2>/dev/null)
    # <-> matches a whole number.
    [[ $text == <-> ]] && (( memory_gb = text / 1024 ** 3 ))
  fi
  if _meant_setup_tool df; then
    # The last line of `df -k` is about the disk that holds the home folder,
    # and its fourth field is the free space in kilobytes. (f) splits the
    # output into lines and = splits the line into fields.
    local -a fields=( ${=${(f)"$($REPLY -k "$HOME" 2>/dev/null)"}[-1]} )
    [[ $fields[4] == <-> ]] && (( free_gb = fields[4] / 1024 ** 2 ))
  fi
  _meant_setup_tool llama-server && server=$REPLY
  _meant_setup_tool brew && brew=$REPLY
  _meant_setup_model_file
  [[ -f $REPLY ]] && has_model=1
  return 0
}

# If the model can't be set up on this Mac, set REPLY to the reason. Fails if
# it can. Uses the variables that _meant_setup_look filled in.
_meant_setup_blocker() {
  emulate -L zsh
  if (( ! is_arm64 )); then
    REPLY='The model needs a Mac with Apple silicon.'
  elif [[ -z $server && -z $brew ]]; then
    REPLY='The model runs on llama.cpp, which meant.sh installs with Homebrew. Install Homebrew from https://brew.sh and run "meant setup" again.'
  elif (( ! has_model && free_gb < _meant_setup_disk_gb )); then
    REPLY="The model needs about 3 GB of disk space, and this Mac has $free_gb GB free."
  elif ! _meant_setup_tool curl; then
    REPLY='meant.sh needs curl to download the model.'
  else
    return 1
  fi
}

# Set reply to the providers in the config file, in order. Without the setting
# that is fm alone, the same as in lib/providers.pl.
_meant_setup_providers() {
  emulate -L zsh
  local REPLY
  _meant_setting meant providers
  # (s:,:) splits at commas and = splits each piece at spaces.
  reply=( ${=${(s:,:)REPLY}} )
  (( $#reply )) || reply=(fm)
}

# True if the model is set up: launchd has its agent and the config file lists it.
_meant_setup_is_on() {
  emulate -L zsh
  local REPLY
  local -a reply
  _meant_setup_agent_file
  [[ -f $REPLY ]] || return 1
  _meant_setup_providers
  # (Ie) gives the place of an exact match in the list, or 0.
  (( ${reply[(Ie)$_meant_model_provider]} ))
}

# True if something answers on the model's port, whoever it is. curl exits
# with 7 only when nothing listens there. --noproxy keeps a proxy from the
# environment out of a request to this computer.
_meant_setup_port_is_taken() {
  emulate -L zsh
  local REPLY
  _meant_setup_tool curl || return 1
  $REPLY --silent --output /dev/null --noproxy '*' --max-time 1 "http://127.0.0.1:$_meant_model_port/health" 2>/dev/null
  (( $? != 7 ))
}

# True once the server has loaded the model. It answers 503 while it loads.
_meant_setup_is_answering() {
  emulate -L zsh
  local REPLY
  _meant_setup_tool curl || return 1
  $REPLY --fail --silent --output /dev/null --noproxy '*' --max-time 2 "http://127.0.0.1:$_meant_model_port/health" 2>/dev/null
}

# ---- Printing -----------------------------------------------------------------

# Fill in the caller's style variables. The same styles as the notes in
# meant.plugin.zsh, and green for a step that is done.
_meant_setup_styles() {
  bold=$'\e[1m' quiet=$'\e[90m' accent=$'\e[36m' good=$'\e[32m' danger=$'\e[1;31m' normal=$'\e[0m'
  [[ -n $NO_COLOR ]] && bold='' quiet='' accent='' good='' danger='' normal=''
  return 0
}

# Print a paragraph, wrapped to the window and indented by two spaces. $2 is a
# style to print it in.
_meant_setup_say() {
  emulate -L zsh
  local bold quiet accent good danger normal line
  _meant_setup_styles
  local -a reply
  local -i width=$(( COLUMNS < 76 ? COLUMNS - 4 : 72 ))
  (( width < 20 )) && width=20
  _meant_wrap "$1" $width
  for line in "${reply[@]}"; do print -r -- "  ${2:-}$line$normal"; done
}

# Print the line for a step that worked, over the spinner if there was one.
# \r goes to the start of the line and \e[K clears what was on it.
_meant_setup_done() {
  emulate -L zsh
  local bold quiet accent good danger normal
  _meant_setup_styles
  print -r -- $'\r\e[K'"  $good✓$normal $1"
}

# Print why a step failed, and how to try again.
_meant_setup_failed() {
  emulate -L zsh
  local bold quiet accent good danger normal
  _meant_setup_styles
  print -rn -- $'\r\e[K'
  _meant_setup_say "✗ $1" $danger
  print
  _meant_setup_say 'Nothing else was changed. Run "meant setup" to try again.' $quiet
}

# Set REPLY to a bar of $2 characters, of which the share $1 (0 to 1) is filled.
_meant_setup_bar() {
  emulate -L zsh
  local bold quiet accent good danger normal
  _meant_setup_styles
  local -F share=$1
  local -i width=$2 filled
  (( share > 1 )) && share=1
  (( filled = share * width + 0.5 ))
  # (l:n::c:) pads an empty string on the left to n characters with c.
  REPLY="$accent${(l:filled::█:)}$quiet${(l:width - filled::░:)}$normal"
}

# Show a spinner and a label until a background process ends. $3 names a
# function that sets REPLY to more text for the line, such as how much is
# downloaded. Fails if the user pressed Ctrl-C, after stopping the process.
# `interrupted` belongs to _meant_open_setup, whose trap sets it.
_meant_setup_watch() {
  emulate -L zsh
  local -i process=$1 frame=0
  local label=$2 detail_function=${3:-} REPLY
  local bold quiet accent good danger normal
  _meant_setup_styles
  local -a frames=(⠋ ⠙ ⠹ ⠸ ⠼ ⠴ ⠦ ⠧ ⠇ ⠏)
  while kill -0 $process 2>/dev/null; do
    if (( interrupted )); then
      kill $process 2>/dev/null
      return 1
    fi
    REPLY=''
    [[ -n $detail_function ]] && $detail_function
    print -rn -- $'\r'"  $accent$frames[frame++ % $#frames + 1]$normal $label$REPLY"$'\e[K'
    zselect -t 8    # a twelfth of a second
  done
  (( ! interrupted ))
}

# ---- The offer ----------------------------------------------------------------

# Wait for one key and set REPLY to it. Fails if the user pressed Ctrl-C or the
# terminal is gone.
#
# Keys typed before this was called are thrown away, so typing ahead can't
# answer a question that was not on the screen yet.
_meant_setup_read_key() {
  emulate -L zsh
  local key
  # -t 0 reads only what is already waiting, and -k 1 one character of it.
  while read -s -t 0 -k 1 key; do :; done
  # zsh goes on reading after the Ctrl-C trap has run, so look at
  # `interrupted` five times a second.
  until read -s -t 0.2 -k 1 key; do
    (( interrupted )) && return 1
    [[ -t 0 ]] || return 1
  done
  (( interrupted )) && return 1
  REPLY=$key
}

# Wait for $1 hundredths of a second between two frames of the animation. A
# key or Ctrl-C ends the animation: `animate`, which belongs to
# _meant_setup_show_offer, becomes 0 and the rest is drawn at once. The key is
# thrown away, so it can't answer the question that follows.
_meant_setup_pause() {
  emulate -L zsh
  local key
  (( animate )) || return 0
  zselect -t $1
  if (( interrupted )) || read -s -t 0 -k 1 key; then animate=0; fi
  return 0
}

# Print the title, which is $1. It has to end in meant.sh. The animation types
# it with two letters swapped and then fixes it, the way meant.sh fixes a typo
# at the prompt.
_meant_setup_show_title() {
  emulate -L zsh
  local bold quiet accent good danger normal
  _meant_setup_styles
  local title=$1
  # ${title%meant.sh} is the title without its last word.
  local typo="${title%meant.sh}maent.sh"
  local -i place
  if (( animate )); then
    print -rn -- "  $bold"
    for (( place = 1; place <= $#typo && animate; place++ )); do
      print -rn -- "$typo[place]"
      _meant_setup_pause 4
    done
    _meant_setup_pause 35
    # The fixed name, in the color of a request for a moment.
    print -rn -- $'\r\e[K'"  $bold${title%meant.sh}$normal${accent}meant.sh$normal"
    _meant_setup_pause 30
  fi
  print -r -- $'\r\e[K'"  $bold$title$normal"
}

# Set REPLY to one row of the comparison: a name, a bar and a score. The bar
# is a thin line, because block characters on two rows merge into one shape in
# terminals that put no space between lines.
_meant_setup_score_row() {
  emulate -L zsh
  local bold quiet accent good danger normal
  _meant_setup_styles
  local name=$1 bar=''
  local -i score=$2 width=40 filled
  if (( COLUMNS >= 84 )); then
    (( filled = score * width / _meant_score_of ))
    # (l:n::c:) pads an empty string on the left to n characters with c.
    bar="$accent${(l:filled::━:)}$quiet${(l:width - filled::─:)}$normal  "
  fi
  # (r:21:) pads the name with spaces to 21 columns, and (l:3:) the score to 3.
  REPLY="    ${(r:21:)name} $bar${(l:3:)score} of $_meant_score_of right"
}

# Print the two rows of the comparison. The animation grows both bars at the
# same speed, so the one for fm stops first.
_meant_setup_show_scores() {
  emulate -L zsh
  local REPLY
  local -i shown=0 step=6
  if (( animate )); then
    print; print
    while (( shown < _meant_score_trained && animate )); do
      (( shown += step ))
      # \e[2A moves the cursor up two lines, to draw over the last frame.
      print -n '\e[2A'
      _meant_setup_score_row 'trained for meant.sh' $(( shown < _meant_score_trained ? shown : _meant_score_trained ))
      print -r -- "$REPLY"$'\e[K'
      _meant_setup_score_row 'built into macOS' $(( shown < _meant_score_fm ? shown : _meant_score_fm ))
      print -r -- "$REPLY"$'\e[K'
      _meant_setup_pause 2
    done
    print -n '\e[2A'
  fi
  _meant_setup_score_row 'trained for meant.sh' $_meant_score_trained
  print -r -- "$REPLY"$'\e[K'
  _meant_setup_score_row 'built into macOS' $_meant_score_fm
  print -r -- "$REPLY"$'\e[K'
}

# Print one row of the list of steps. $1 is 1 if the step is already done, $2
# says what the step does, and $3 is a detail such as the command it runs.
_meant_setup_step_row() {
  emulate -L zsh
  local bold quiet accent good danger normal
  _meant_setup_styles
  local mark="$quiet·$normal" detail=$3
  (( $1 )) && mark="$good✓$normal"
  # The detail only fits beside the step in a wide window.
  (( COLUMNS >= 84 )) || detail=''
  print -r -- "    $mark ${(r:42:)2} $quiet$detail$normal"
}

# Show the offer. It says first what meant.sh uses today, because a new user
# has only heard of the model that comes with macOS. Then it says what the
# other model is and how the two did in tests. The question follows, from
# _meant_setup_ask. $1 is first_run when the offer appeared by itself. Uses the
# variables that _meant_setup_look filled in.
_meant_setup_show_offer() {
  emulate -L zsh
  local bold quiet accent good danger normal line
  _meant_setup_styles
  # 1 while the animation plays. A key ends it early.
  local -i animate=1
  local title='Set up meant.sh'
  [[ ${1:-} == first_run ]] && title='Welcome to meant.sh'
  local -a reply
  local -i width=$(( COLUMNS < 76 ? COLUMNS - 4 : 72 ))
  (( width < 20 )) && width=20
  _meant_wrap 'meant.sh writes your commands with fm, the model built into macOS. There is also a model trained only for meant.sh. It runs on your Mac too, and it gets more commands right:' $width
  print
  # \e[?25l hides the cursor while the animation draws, and \e[?25h shows it.
  print -n '\e[?25l'
  {
    _meant_setup_show_title "$title"
    print
    _meant_setup_pause 15
    # One line at a time, so the text reads as it arrives.
    for line in "${reply[@]}"; do
      print -r -- "  $line"
      _meant_setup_pause 12
    done
    print
    _meant_setup_show_scores
    _meant_setup_pause 25
  } always {
    print -n '\e[?25h'
  }
  print
}

# Show what the offer leaves out: where the scores come from, every step of
# setting up, and what the model costs while it runs.
_meant_setup_show_details() {
  emulate -L zsh
  local bold quiet accent good danger normal
  _meant_setup_styles
  print
  _meant_setup_say "The scores are right answers on $_meant_score_of test requests that neither model had seen before. The trained model still makes mistakes, so keep reading every command."
  print
  print -r -- "  Setting it up will:"
  print
  local server_step='Install llama.cpp, which runs the model' server_detail='brew install llama.cpp'
  [[ -n $server ]] && server_step='Use llama.cpp, which runs the model' server_detail='already installed'
  local model_step='Download the model' model_detail='2.7 GB from huggingface.co'
  if (( has_model )); then model_step='Use the model file' model_detail='already downloaded'; fi
  _meant_setup_step_row $(( $#server > 0 )) "$server_step" "$server_detail"
  _meant_setup_step_row $has_model "$model_step" "$model_detail"
  _meant_setup_step_row 0 'Start the model when you log in' 'a launchd agent'
  _meant_setup_step_row 0 "Ask it first, and fm if it can't answer" '~/.config/meant/config.ini'
  print
  _meant_setup_say 'Nothing you type leaves your Mac. The model holds about 3.4 GB of memory while you ask for commands, and gives most of it back after five minutes. Run "meant setup" again to turn it off or remove it.'
  print
}

# Ask whether to switch to the trained model, and wait for one key. Each
# answer is spelled out with its key, so it is clear what yes and no do. $1 is
# the answer that Enter gives: yes or no. Sets REPLY to yes, no or details.
# The key ? asks for details, and the caller shows them and asks again.
#
# With $2 set to keep, a key that is not an answer counts as no and goes into
# the next prompt, because the user was starting to type a command.
_meant_setup_ask() {
  emulate -L zsh
  # REPLY is not local here, because the answer goes back in it.
  local default=$1 keep_key=${2:-} key answer
  local bold quiet accent good danger normal
  _meant_setup_styles
  local yes_key=Enter no_key=n
  [[ $default == no ]] && yes_key=y no_key=Enter
  local yes_text='Yes. Download it (2.7 GB) and set it up.'
  if [[ -z $server ]] && (( has_model )); then yes_text='Yes. Install llama.cpp and set it up.'
  elif [[ -z $server ]]; then yes_text='Yes. Install llama.cpp, download it (2.7 GB) and set it up.'
  elif (( has_model )); then yes_text='Yes. Set it up. It is already downloaded.'
  fi
  print -r -- "  ${bold}Switch to the trained model?$normal"
  print
  # (r:6:) pads the key's name with spaces to 6 columns.
  print -r -- "    $accent${(r:6:)yes_key}$normal $yes_text"
  print -r -- "    $accent${(r:6:)no_key}$normal No. Keep the built-in model."
  print -r -- "    $accent${(r:6:)${:-?}}$normal Show what setup does first."
  key=$'\e'
  _meant_setup_read_key && key=$REPLY
  case $key in
    ($'\n'|$'\r') answer=$default ;;
    (y|Y) answer=yes ;;
    (n|N) answer=no ;;
    ('?') answer=details ;;
    (*)
      answer=no
      # Arrow keys send Esc and then more characters. Throw those away.
      if [[ $key == $'\e' ]]; then
        while read -s -t 0.05 -k 1 key; do :; done
      # print -z puts text into the next prompt, as if it was typed there.
      elif [[ $keep_key == keep && $key == [[:graph:]] ]]; then
        print -z -- "$key"
      fi ;;
  esac
  REPLY=$answer
}

# ---- The steps ----------------------------------------------------------------

# Each step prints a line when it is done. If it fails, it sets `problem`,
# which belongs to _meant_setup_install, and returns 1.

# Install llama.cpp with Homebrew, unless llama-server is already here. Sets
# `server` to its path.
_meant_setup_install_server() {
  emulate -L zsh
  local bold quiet accent good danger normal REPLY
  _meant_setup_styles
  if [[ -n $server ]]; then
    _meant_setup_done 'llama.cpp is installed'
    return 0
  fi
  print -r -- "  $accent›$normal Installing llama.cpp  $quiet$brew install llama.cpp$normal"
  print
  # Homebrew prints its own progress. Give it the terminal as it was, in case
  # it asks for something, and hide typed keys again afterward.
  /bin/stty $old_terminal
  $brew install llama.cpp
  local -i brew_exit=$?
  /bin/stty -echo
  if (( brew_exit )); then
    print
    problem="Homebrew could not install llama.cpp."
    (( interrupted )) && problem='Stopped while installing llama.cpp.'
    return 1
  fi
  print
  if ! _meant_setup_tool llama-server; then
    problem="Homebrew installed llama.cpp, but meant.sh can't find llama-server."
    return 1
  fi
  server=$REPLY
  _meant_setup_done 'Installed llama.cpp'
}

# Set REPLY to how far the download is, for the spinner's line. Uses the
# variables of _meant_setup_download.
_meant_setup_download_progress() {
  emulate -L zsh
  local -i have left
  local -F elapsed speed=0
  local text=''
  _meant_setup_size "$part"; have=$REPLY
  (( elapsed = EPOCHREALTIME - started ))
  (( elapsed > 1 )) && (( speed = (have - had) / elapsed ))
  if (( COLUMNS >= 100 )); then
    _meant_setup_bar $(( have * 1.0 / _meant_model_bytes )) 24
    text+="  $REPLY"
  fi
  # %.1f prints a number with one digit after the point.
  text+="  $(printf '%.1f of %.1f GB' $(( have / 1e9 )) $(( _meant_model_bytes / 1e9 )))"
  if (( speed > 0 )); then
    text+=" · $(printf '%.0f MB/s' $(( speed / 1e6 )))"
    (( left = (_meant_model_bytes - have) / speed ))
    if (( left >= 90 )); then text+=" · about $(( (left + 30) / 60 )) min left"
    else text+=" · about ${left}s left"; fi
  fi
  REPLY=$text
}

# Download the model file, check it and move it into place. The download goes
# to a file ending in .part, so a file with the real name is always complete
# and checked. A download that was stopped goes on where it left off.
_meant_setup_download() {
  emulate -L zsh
  # A background process would otherwise print a line when it starts and ends.
  setopt local_options no_monitor no_notify
  local REPLY curl shasum file
  _meant_setup_model_file; file=$REPLY
  local part=$file.part
  if [[ -f $file ]]; then
    _meant_setup_done 'The model is already downloaded'
    return 0
  fi
  _meant_setup_tool curl; curl=$REPLY
  if ! _meant_setup_tool shasum; then problem='meant.sh needs shasum to check the download.'; return 1; fi
  shasum=$REPLY
  if ! /bin/mkdir -p ${file:h} 2>/dev/null; then problem="${file:h} can't be created."; return 1; fi

  local -i had process
  _meant_setup_size "$part"; had=$REPLY
  if (( had > _meant_model_bytes )); then
    /bin/rm -f -- "$part"
    had=0
  fi
  if (( had < _meant_model_bytes )); then
    local url="https://huggingface.co/$_meant_model_repo/resolve/$_meant_model_revision/$_meant_model_filename"
    local -F started=$EPOCHREALTIME
    # --continue-at - goes on from the size of the part that is already here.
    # --fail makes an error page a failure, and keeps it out of the file.
    $curl --fail --location --silent --show-error --continue-at - --output "$part" -- "$url" 2>| "$part.error" &
    process=$!
    if ! _meant_setup_watch $process 'Downloading the model' _meant_setup_download_progress; then
      wait $process 2>/dev/null
      /bin/rm -f -- "$part.error"
      problem='Stopped. The part that was downloaded is kept, and the next try goes on from there.'
      return 1
    fi
    wait $process
    local -i curl_exit=$?
    # (f) splits the file into lines. The first one says what went wrong.
    local -a error_lines=("${(@f)$(<"$part.error")}")
    local curl_error=${error_lines[1]:-}
    /bin/rm -f -- "$part.error"
    if (( curl_exit )); then
      problem="The download failed. ${curl_error:-curl exited with $curl_exit}."
      return 1
    fi
  fi

  # Reading 2.7 GB takes a few seconds.
  $shasum -a 256 -- "$part" >| "$part.sha256" 2>/dev/null &
  process=$!
  if ! _meant_setup_watch $process 'Checking the download'; then
    wait $process 2>/dev/null
    /bin/rm -f -- "$part.sha256"
    problem='Stopped. The download is kept, and the next try checks it again.'
    return 1
  fi
  wait $process
  # The SHA-256 is the first word of what shasum prints.
  local -a words=( ${="$(<"$part.sha256")"} )
  /bin/rm -f -- "$part.sha256"
  if [[ $words[1] != $_meant_model_sha256 ]]; then
    /bin/rm -f -- "$part"
    problem="The downloaded file is not the model that was published, so it was deleted."
    return 1
  fi
  if ! /bin/mv -f -- "$part" "$file" 2>/dev/null; then problem="$file can't be written."; return 1; fi
  _meant_setup_done 'Downloaded the model and checked it'
}

# Set REPLY to text that is safe inside an XML file, such as a launchd agent.
_meant_setup_xml() {
  REPLY=${${${1//&/&amp;}//</&lt;}//>/&gt;}
}

# Stop the server and make launchd forget its agent. Fine if there is none.
_meant_setup_stop_agent() {
  emulate -L zsh
  local REPLY
  _meant_setup_tool launchctl || return 0
  local launchctl=$REPLY
  # gui/<user id> is the user's own login session.
  $launchctl bootout "gui/$UID/$_meant_agent_label" 2>/dev/null
  # bootout returns before the server has stopped, and launchd refuses to load
  # the agent again until it has. `launchctl print` fails once launchd has
  # forgotten the agent. Wait up to 15 seconds for that.
  local -i tries=0
  while (( tries++ < 30 )) && $launchctl print "gui/$UID/$_meant_agent_label" >/dev/null 2>&1; do
    zselect -t 50    # half a second
  done
  return 0
}

# Write the launchd agent for the model file $1 and give it to launchd, which
# starts the server now, at every login, and again if it stops. Reads server,
# the path of llama-server, from the caller. Sets problem if it fails.
_meant_setup_load_agent() {
  emulate -L zsh
  local REPLY launchctl agent log model=$1 argument xml=''
  local -a reply
  if ! _meant_setup_tool launchctl; then problem="meant.sh can't find launchctl."; return 1; fi
  launchctl=$REPLY
  _meant_setup_agent_file; agent=$REPLY
  _meant_setup_log_file; log=$REPLY
  if ! /bin/mkdir -p ${agent:h} ${log:h} 2>/dev/null; then problem="${agent:h} can't be created."; return 1; fi

  _meant_setup_server_command "$server" "$model"
  for argument in "${reply[@]}"; do
    _meant_setup_xml "$argument"
    xml+="    <string>$REPLY</string>"$'\n'
  done
  _meant_setup_xml "$log"
  local log_xml=$REPLY
  # RunAtLoad starts the server at login, and KeepAlive starts it again if it
  # stops. What the server prints goes to the log file.
  if ! print -r -- '<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<!-- The server for the model trained for meant.sh. Run "meant setup" to remove it. -->
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>'$_meant_agent_label'</string>
  <key>ProgramArguments</key>
  <array>
'"$xml"'  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>'"$log_xml"'</string>
  <key>StandardErrorPath</key>
  <string>'"$log_xml"'</string>
</dict>
</plist>' >| "$agent" 2>/dev/null; then
    problem="$agent can't be written."
    return 1
  fi

  # launchd can still be busy with an agent of the same name that was just
  # stopped, so try a few times before giving up.
  local -i tries=0
  until $launchctl bootstrap "gui/$UID" "$agent" 2>/dev/null; do
    if (( ++tries >= 5 )); then
      /bin/rm -f -- "$agent"
      problem="launchd did not accept the agent for the model's server."
      return 1
    fi
    zselect -t 100    # one second
  done
  # Without this the function would end with the status of the last pause,
  # which is not 0.
  return 0
}

# How long the server gets to load the model. A test sets
# MEANT_SETUP_START_SECONDS to wait less for a server that never starts.
typeset -gi _meant_setup_start_seconds=${MEANT_SETUP_START_SECONDS:-90}

# Wait for the server to load the model. Fails if it never answers.
_meant_setup_wait_until_answering() {
  emulate -L zsh
  local -i tries=0
  while (( tries++ < _meant_setup_start_seconds * 2 )); do
    _meant_setup_is_answering && return 0
    zselect -t 50    # half a second
  done
  return 1
}

# Write the launchd agent for the current model file and start it, with a
# spinner while the server loads the model.
_meant_setup_start_agent() {
  emulate -L zsh
  setopt local_options no_monitor no_notify
  local REPLY agent log
  _meant_setup_agent_file; agent=$REPLY
  _meant_setup_log_file; log=$REPLY
  _meant_setup_model_file
  _meant_setup_load_agent "$REPLY" || return 1

  # The subshell is the background process that the spinner watches.
  ( _meant_setup_wait_until_answering ) &
  local -i process=$!
  local -i started_ok=0
  if _meant_setup_watch $process 'Starting the model'; then
    wait $process && started_ok=1
  else
    wait $process 2>/dev/null
  fi
  if (( ! started_ok )); then
    # Don't leave launchd starting a server that doesn't work, again and again.
    _meant_setup_stop_agent
    /bin/rm -f -- "$agent"
    problem="The model's server did not start. Its log is ${log/#$HOME/~}. If llama.cpp is old, \"brew upgrade llama.cpp\" may fix it."
    (( interrupted )) && problem='Stopped while the model was starting.'
    return 1
  fi
  _meant_setup_done 'Started the model. macOS starts it again when you log in'
}

# Put the model first in `providers` and describe its server. The other
# providers stay behind it, in their order.
_meant_setup_save_config() {
  emulate -L zsh
  local REPLY
  local -a reply changes
  _meant_setup_providers
  # ${reply:#name} leaves the name out, so it is not listed twice.
  local -a providers=($_meant_model_provider ${reply:#$_meant_model_provider})
  changes=(
    'meant providers' "${(j:, :)providers}"
    "$_meant_model_provider base_url" "http://127.0.0.1:$_meant_model_port/v1"
    "$_meant_model_provider model" $_meant_model_name
    # The server runs on this Mac and passes the text to nobody.
    "$_meant_model_provider location" local
  )
  # Keep a timeout the user chose.
  _meant_setting $_meant_model_provider timeout || changes+=("$_meant_model_provider timeout" 10)
  if ! _meant_save_settings "${changes[@]}"; then
    problem="The config file was not saved: $REPLY. The model is running, but meant.sh doesn't ask it yet."
    return 1
  fi
  _meant_setup_done 'Saved to ~/.config/meant/config.ini'
}

# Take the model out of `providers`. Its own section stays, and does nothing
# while the list doesn't name it.
_meant_setup_unlist() {
  emulate -L zsh
  local REPLY
  local -a reply
  _meant_setup_providers
  local -a providers=(${reply:#$_meant_model_provider})
  local value="${(j:, :)providers}"
  # fm alone is the default, and an empty value removes the setting.
  [[ $value == fm ]] && value=''
  _meant_save_settings 'meant providers' "$value"
}

# Run every step, after the user said yes. Uses the variables that
# _meant_setup_look filled in.
_meant_setup_install() {
  emulate -L zsh
  local problem='' REPLY
  local bold quiet accent good danger normal
  _meant_setup_styles
  print
  # A server from an earlier try would hold the port, so stop it first.
  _meant_setup_stop_agent
  if _meant_setup_port_is_taken; then
    _meant_setup_failed "Something else is already using port $_meant_model_port, such as a llama-server you started yourself. Stop it first."
    return 1
  fi
  # \e[?25l hides the cursor while the spinner draws, and \e[?25h shows it.
  print -n '\e[?25l'
  {
    _meant_setup_install_server && _meant_setup_download && _meant_setup_start_agent && _meant_setup_save_config
  } always {
    print -n '\e[?25h'
  }
  if [[ -n $problem ]]; then
    _meant_setup_failed "$problem"
    return 1
  fi
  # An earlier version of the model may still be here from before it was turned off.
  _meant_setup_remove_older_models
  print
  print -r -- "  ${bold}Ready.$normal Type what you want and press Enter, for example:"
  print
  print -r -- "    ${accent}show me the 5 largest files in this folder$normal"
  print
  _meant_setup_say "While it works, \"$_meant_model_provider\" shows next to the spinner. Run \"meant setup\" to turn the model off or remove it." $quiet
  print
}

# ---- Turning it off -----------------------------------------------------------

# Stop the server, remove its agent and go back to the providers from before.
# With $1 set to remove, also delete the model file and the log.
_meant_setup_turn_off() {
  emulate -L zsh
  local REPLY
  print
  _meant_setup_stop_agent
  _meant_setup_agent_file
  /bin/rm -f -- "$REPLY"
  _meant_setup_done 'Stopped the model. macOS no longer starts it'
  if _meant_setup_unlist; then
    _meant_setup_done 'meant.sh asks fm again'
  else
    _meant_setup_failed "The config file was not saved: $REPLY. Remove \"$_meant_model_provider\" from providers yourself."
    return 1
  fi
  if [[ ${1:-} == remove ]]; then
    _meant_setup_model_file
    /bin/rm -f -- "$REPLY" "$REPLY.part"
    # Also the file of an earlier version of the model, if it was never updated.
    _meant_setup_remove_older_models
    /bin/rmdir -- ${REPLY:h} 2>/dev/null
    _meant_setup_log_file
    /bin/rm -f -- "$REPLY"
    _meant_setup_done 'Deleted the model file'
  fi
  print
  _meant_setup_say 'Run "meant setup" to set it up again.' $quiet
  print
}

# Delete the model files of earlier versions. Everything in the models folder
# was put there by `meant setup`, so every other .gguf file in it is one.
_meant_setup_remove_older_models() {
  emulate -L zsh
  local REPLY
  _meant_setup_model_file
  local current=$REPLY
  # (N) gives nothing when no file matches, and (.) only plain files.
  local -a older=( ${current:h}/*.gguf(N.) ${current:h}/*.gguf.part(N.) )
  # ${older:#name} leaves the current file and its unfinished download out.
  older=( ${${older:#$current}:#$current.part} )
  (( $#older )) && /bin/rm -f -- "${older[@]}"
  return 0
}

# Download the current version of the model and switch the server to it. The
# older file keeps answering until the new one is downloaded and checked. Uses
# the variables that _meant_setup_look filled in.
_meant_setup_update() {
  emulate -L zsh
  local problem='' REPLY
  local bold quiet accent good danger normal
  _meant_setup_styles
  print
  # \e[?25l hides the cursor while the spinner draws, and \e[?25h shows it.
  print -n '\e[?25l'
  {
    if _meant_setup_download; then
      _meant_setup_stop_agent
      _meant_setup_start_agent
    fi
  } always {
    print -n '\e[?25h'
  }
  if [[ -n $problem ]]; then
    _meant_setup_failed "$problem"
    return 1
  fi
  _meant_setup_remove_older_models
  _meant_setup_done 'Deleted the older model file'
  print
}

# ---- Updating by itself -------------------------------------------------------

# A new version of meant.sh can name a new model file. A Mac where the model
# is set up then downloads that file in the background, without being asked,
# and switches to it. The older model keeps answering until then.

# A folder that exists while an update runs. Inside, the file pid holds the
# process ID of the update.
_meant_setup_update_lock() { REPLY=$HOME/.local/state/meant/model-update.lock }

# True if an update is running now. A lock whose process is gone does not count.
_meant_setup_update_is_running() {
  emulate -L zsh
  local REPLY pid=''
  _meant_setup_update_lock
  [[ -r $REPLY/pid ]] || return 1
  pid=$(<$REPLY/pid)
  # <-> matches a whole number. kill -0 sends nothing and only says whether
  # the process exists.
  [[ $pid == <-> ]] && kill -0 $pid 2>/dev/null
}

# Remember that this version of meant.sh has seen to its model, so that a new
# terminal does not check again. _meant_update_model_once in meant.plugin.zsh
# reads the file.
_meant_setup_mark_checked() {
  emulate -L zsh
  local REPLY
  _meant_model_checked_file
  { /bin/mkdir -p ${REPLY:h} && print -r -- $MEANT_VERSION >| $REPLY } 2>/dev/null
}

# Add a line with the time to the model's log, which is where the output of
# the background update goes.
_meant_setup_update_log() {
  # strftime comes from zsh/datetime and writes the date and time into stamp.
  local stamp
  strftime -s stamp '%F %T' $EPOCHSECONDS
  print -r -- "$stamp model update: $1"
}

# What a new terminal runs once after meant.sh changed. Starts the update if
# the model is set up and its file is not the one this version names.
_meant_setup_update_in_background() {
  emulate -L zsh
  setopt local_options no_monitor no_notify
  local REPLY server log
  if ! _meant_setup_is_on; then _meant_setup_mark_checked; return 0; fi
  _meant_setup_model_file
  if [[ -f $REPLY ]]; then _meant_setup_mark_checked; return 0; fi
  _meant_setup_update_is_running && return 0
  # Without these the update can't work. A later terminal tries again.
  _meant_setup_tool llama-server || return 0
  server=$REPLY
  _meant_setup_tool curl && _meant_setup_tool shasum && _meant_setup_tool launchctl || return 0
  _meant_setup_log_file; log=$REPLY
  /bin/mkdir -p ${log:h} 2>/dev/null || return 0

  local bold quiet accent good danger normal
  _meant_setup_styles
  _meant_setup_say 'meant.sh is downloading a newer version of its model in the background (2.7 GB). The one you have keeps answering until it is ready.' $quiet
  # &! starts the subshell without making it a job of this terminal, so it
  # goes on after the terminal is closed. It ignores the hangup signal that
  # closing sends, and Ctrl-C.
  ( trap '' HUP INT; _meant_setup_update_quietly ) </dev/null >>| $log 2>&1 &!
  return 0
}

# The update itself. Prints only log lines, and reads no key. Reads server from
# the caller.
_meant_setup_update_quietly() {
  emulate -L zsh
  zmodload zsh/system
  local REPLY lock problem=''
  _meant_setup_update_lock; lock=$REPLY
  # mkdir fails if the folder is there, so two terminals can't both get the lock.
  if ! /bin/mkdir -p ${lock:h} 2>/dev/null || ! /bin/mkdir $lock 2>/dev/null; then
    _meant_setup_update_is_running && return 0
    # The update that made this lock is gone, so take the lock over.
    /bin/rm -rf -- $lock
    /bin/mkdir $lock 2>/dev/null || return 1
  fi
  # $sysparams[pid] is this subshell's own process ID. $$ would be the terminal's.
  print -r -- $sysparams[pid] >| $lock/pid
  {
    _meant_setup_update_log 'started'
    if ! _meant_setup_fetch_quietly; then
      _meant_setup_update_log "$problem A later terminal tries again."
      return 1
    fi
    _meant_setup_switch_quietly
  } always {
    /bin/rm -rf -- $lock
  }
}

# Download the current model file, check it and move it into place, with no
# spinner. A download that was stopped goes on where it left off. Sets problem
# if it fails.
_meant_setup_fetch_quietly() {
  emulate -L zsh
  local REPLY curl shasum file
  _meant_setup_tool curl; curl=$REPLY
  _meant_setup_tool shasum; shasum=$REPLY
  _meant_setup_model_file; file=$REPLY
  local part=$file.part
  if ! /bin/mkdir -p ${file:h} 2>/dev/null; then problem="${file:h} can't be created."; return 1; fi

  local -i had
  _meant_setup_size "$part"; had=$REPLY
  if (( had > _meant_model_bytes )); then
    /bin/rm -f -- "$part"
    had=0
  fi
  if (( had < _meant_model_bytes )); then
    # The older file stays until the new one works, so both must fit. The last
    # line of `df -k` is about the disk that holds the folder, and its fourth
    # field is the free space in kilobytes.
    if _meant_setup_tool df; then
      local -a fields=( ${=${(f)"$($REPLY -k "${file:h}" 2>/dev/null)"}[-1]} )
      if [[ $fields[4] == <-> ]] && (( fields[4] * 1024 < _meant_model_bytes - had + 1024 ** 3 )); then
        problem='There is too little free disk space for the new model file.'
        return 1
      fi
    fi
    local url="https://huggingface.co/$_meant_model_repo/resolve/$_meant_model_revision/$_meant_model_filename"
    # --continue-at - goes on from the size of the part that is already here.
    # --fail makes an error page a failure, and keeps it out of the file.
    if ! $curl --fail --location --silent --show-error --continue-at - --output "$part" -- "$url"; then
      problem='The download failed.'
      return 1
    fi
  fi
  # The SHA-256 is the first word of what shasum prints.
  local -a words=( ${="$($shasum -a 256 -- "$part" 2>/dev/null)"} )
  if [[ $words[1] != $_meant_model_sha256 ]]; then
    /bin/rm -f -- "$part"
    problem='The downloaded file is not the model that was published, so it was deleted.'
    return 1
  fi
  if ! /bin/mv -f -- "$part" "$file" 2>/dev/null; then problem="$file can't be written."; return 1; fi
  _meant_setup_update_log 'downloaded the new model file and checked it'
}

# Restart the server with the new model file and delete the older one. If the
# server does not answer with the new file, go back to the older one and stop
# trying by itself. `meant setup` still offers the update then.
_meant_setup_switch_quietly() {
  emulate -L zsh
  local REPLY problem='' file
  _meant_setup_model_file; file=$REPLY
  # (N) gives nothing when no file matches, and (.) only plain files.
  local -a older=( ${file:h}/*.gguf(N.) )
  older=( ${older:#$file} )

  _meant_setup_stop_agent
  if _meant_setup_load_agent "$file" && _meant_setup_wait_until_answering; then
    _meant_setup_remove_older_models
    _meant_setup_mark_checked
    _meant_setup_update_log 'the server now runs the new model, and the older file is deleted'
    return 0
  fi
  _meant_setup_stop_agent
  # As a .part file the download is kept, and `meant setup` does not take it
  # for a model that works.
  /bin/mv -f -- "$file" "$file.part" 2>/dev/null
  local failed=$problem
  problem=''
  if (( $#older )) && _meant_setup_load_agent "$older[1]"; then
    _meant_setup_update_log "the server did not answer with the new model, so the older one runs again. $failed Run \"meant setup\" and press u to try again."
  else
    _meant_setup_update_log "the server did not answer with the new model, and the older one could not be started again. $failed $problem Run \"meant setup\" to set the model up again."
  fi
  _meant_setup_mark_checked
  return 1
}

# What `meant setup` shows when the model is already set up.
_meant_setup_manage() {
  emulate -L zsh
  local bold quiet accent good danger normal key REPLY
  _meant_setup_styles
  local is_arm64 memory_gb free_gb server brew has_model
  _meant_setup_look
  local -i answering=0
  _meant_setup_is_answering && answering=1
  print
  print -r -- "  ${bold}meant.sh$normal  $quiet·$normal  the model trained to write your commands"
  print
  if (( answering )); then
    print -r -- "  $good●$normal It is set up and answering."
  else
    _meant_setup_log_file
    _meant_setup_say "● It is set up, but its server is not answering. Its log is ${REPLY/#$HOME/~}." $danger
  fi
  # The file this version of meant.sh names is missing, so the server runs an
  # earlier version of the model.
  # That normally fixes itself in the background. The key is for when it did not.
  local -i can_update=0
  if (( ! has_model )) && _meant_setup_update_is_running; then
    print -r -- "  $accent●$normal A newer version of the model is downloading in the background."
  elif (( ! has_model )) && [[ -n $server ]]; then
    can_update=1
    print -r -- "  $accent●$normal A newer version of the model is out."
  fi
  print
  print -r -- "    ${accent}Enter$normal  leave it as it is"
  (( can_update )) && print -r -- "    ${accent}u$normal      update it     ${quiet}Download 2.7 GB, then delete the older file.$normal"
  (( ! answering )) && [[ -n $server ]] && print -r -- "    ${accent}s$normal      start its server again"
  print -r -- "    ${accent}o$normal      turn it off   ${quiet}Go back to fm. The download stays.$normal"
  print -r -- "    ${accent}r$normal      remove it     ${quiet}Also delete the 2.7 GB model file.$normal"
  print
  key=''
  _meant_setup_read_key && key=$REPLY
  case $key in
    (o) _meant_setup_turn_off ;;
    (r) _meant_setup_turn_off remove ;;
    (u) (( can_update )) && { _meant_setup_update || return 1 } ;;
    (s)
      if (( answering )) || [[ -z $server ]]; then return 0; fi
      local problem=''
      print
      _meant_setup_stop_agent
      print -n '\e[?25l'
      { _meant_setup_start_agent } always { print -n '\e[?25h' }
      if [[ -n $problem ]]; then _meant_setup_failed "$problem"; return 1; fi
      print ;;
    # Arrow keys send Esc and then more characters. Throw those away.
    ($'\e') while read -s -t 0.05 -k 1 key; do :; done ;;
  esac
  return 0
}

# ---- Starting points ----------------------------------------------------------

# What `meant setup` runs. With $1 set to first_run, this is the offer that
# appears by itself, and it stays silent unless this Mac can run the model well.
_meant_open_setup() {
  emulate -L zsh
  # Ctrl-C sets this in place of stopping the function, so that a step can
  # clean up after itself. The functions above read it.
  setopt local_options local_traps
  local -i interrupted=0
  trap 'interrupted=1' INT
  local first_run=${1:-} REPLY
  local bold quiet accent good danger normal
  _meant_setup_styles
  if [[ ! -t 0 || ! -t 1 || $TERM == (dumb|) ]]; then
    [[ -n $first_run ]] || print -ru2 -- 'meant setup needs a terminal.'
    return 1
  fi
  # Don't show typed keys while this draws. A key pressed during the animation
  # or a spinner would otherwise land in the middle of a line. old_terminal is
  # also read by _meant_setup_install_server.
  local old_terminal=$(/bin/stty -g)
  {
    /bin/stty -echo
    _meant_setup_offer_or_manage "$first_run"
  } always {
    /bin/stty $old_terminal
  }
}

# The part of _meant_open_setup that runs while typed keys are hidden. It
# shares that function's variables.
_meant_setup_offer_or_manage() {
  emulate -L zsh
  local first_run=$1
  if _meant_setup_is_on; then
    [[ -n $first_run ]] || _meant_setup_manage
    return
  fi

  local is_arm64 memory_gb free_gb server brew has_model
  _meant_setup_look
  local default=yes keep_key=''
  if [[ -n $first_run ]]; then
    # Don't interrupt a new terminal with an offer that can't be taken, or one
    # for a Mac with less memory than the model was tested with. Someone who
    # chose their own providers has also decided already.
    _meant_setup_blocker && return 0
    (( memory_gb >= _meant_setup_memory_gb )) || return 0
    _meant_setting meant providers && return 0
    keep_key=keep
  fi

  _meant_setup_show_offer "$first_run"
  if _meant_setup_blocker; then
    _meant_setup_say "$REPLY" $danger
    print
    return 1
  fi
  if (( memory_gb < _meant_setup_memory_gb )); then
    _meant_setup_say "This Mac has $memory_gb GB of memory. The model was tested with $_meant_setup_memory_gb GB or more, and here it would leave little room for other apps." $danger
    print
    default=no
  fi
  REPLY=details
  while [[ $REPLY == details ]]; do
    _meant_setup_ask $default $keep_key
    [[ $REPLY == details ]] && _meant_setup_show_details
  done
  if [[ $REPLY != yes ]]; then
    print
    _meant_setup_say 'Nothing was changed. meant.sh keeps using the built-in model. Run "meant setup" any time to switch.' $quiet
    print
    return 0
  fi
  _meant_setup_install
}
