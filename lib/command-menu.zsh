function _zcm_history_candidates {
  emulate -L zsh
  local number command_text
  local -A seen
  for number in ${(Onk)history}; do
    command_text=${history[$number]}
    [[ -n ${seen[$command_text]:-} ]] && continue
    seen[$command_text]=1
    printf '%s\t%s\0' "$number" "$command_text"
  done
}

function _zcm_saved_candidates {
  emulate -L zsh
  local line label command_text
  while IFS= read -r line || [[ -n $line ]]; do
    [[ -z $line || $line == \#* || $line != *$'\t'* ]] && continue
    label=${line%%$'\t'*}
    command_text=${line#*$'\t'}
    [[ -z $label || -z $command_text ]] && continue
    printf '%s\t%s\0' "$label" "$command_text"
  done < "$ZCM_COMMANDS_FILE"
}

function _zcm_pick {
  emulate -L zsh
  local menu=$1 query=${2:-} selected
  local -a display_options
  typeset -g _ZCM_SELECTION=''

  if (( ! $+commands[fzf] )); then
    print -u2 -- 'zsh-command-menu requires fzf.'
    return 1
  fi
  if [[ $menu == saved && ! -r $ZCM_COMMANDS_FILE ]]; then
    print -u2 -- 'Saved commands file is missing. Run: zcm init'
    return 1
  fi
  if [[ $menu == history ]]; then
    display_options=(--with-nth=2.. --no-sort --tiebreak=index --prompt='History > '
      --preview-window="down:${ZCM_PREVIEW_LINES}:wrap")
  else
    display_options=(--with-nth=1 --prompt='Saved commands > '
      --preview-window='right:60%:wrap')
  fi

  # Command substitution keeps fzf in the foreground terminal process group.
  # NUL records preserve multiline commands and trailing newlines.
  selected=$(
    if [[ $menu == history ]]; then
      _zcm_history_candidates
    else
      _zcm_saved_candidates
    fi | FZF_DEFAULT_OPTS= FZF_DEFAULT_OPTS_FILE= command fzf \
      --read0 --print0 --delimiter=$'\t' --no-multi \
      --height="$ZCM_HEIGHT" --layout=reverse --border=rounded \
      --bind="${ZCM_ACCEPT_KEY}:accept,${ZCM_CANCEL_KEY}:abort,enter:ignore" \
      --header="${ZCM_ACCEPT_KEY}: select and edit | ${ZCM_CANCEL_KEY}/Esc: cancel | Enter: no action" \
      --preview='printf "%s\n" {2..}' \
      --query="$query" "${display_options[@]}"
  ) || return 1
  [[ -n $selected ]] || return 1
  selected=${selected%$'\0'}
  typeset -g _ZCM_SELECTION=${selected#*$'\t'}
}

function _zcm_history_widget {
  emulate -L zsh
  if [[ $WIDGET == _zcm_down_widget && $RBUFFER == *$'\n'* ]]; then
    zle down-line
    return 0
  elif [[ $WIDGET != _zcm_down_widget && $LBUFFER == *$'\n'* ]]; then
    zle up-line
    return 0
  fi
  if _zcm_pick history "$LBUFFER"; then
    BUFFER=$_ZCM_SELECTION
    CURSOR=${#BUFFER}
  fi
  zle redisplay
  return 0
}

function _zcm_bind {
  emulate -L zsh
  local keymap sequence widget binding record
  local -a sequences fields
  (( $+parameters[_ZCM_PREVIOUS_BINDINGS] )) || typeset -gA _ZCM_PREVIOUS_BINDINGS
  for keymap in "${ZCM_KEYMAPS[@]}"; do
    if ! bindkey -M "$keymap" >/dev/null 2>&1; then
      print -u2 -- "Unknown Zsh keymap: $keymap"
      return 1
    fi
  done
  for keymap in "${ZCM_KEYMAPS[@]}"; do
    sequences=($'\e[A' $'\eOA' $'\e[B' $'\eOB')
    [[ -n ${terminfo[kcuu1]:-} ]] && sequences+=("${terminfo[kcuu1]}")
    [[ -n ${terminfo[kcud1]:-} ]] && sequences+=("${terminfo[kcud1]}")
    for sequence in "${sequences[@]}"; do
      widget=_zcm_up_widget
      if [[ $sequence == $'\e[B' || $sequence == $'\eOB' ||
          ( -n ${terminfo[kcud1]:-} && $sequence == "${terminfo[kcud1]}" ) ]]; then
        widget=_zcm_down_widget
      fi
      record="$keymap:$sequence"
      if (( ! ${+_ZCM_PREVIOUS_BINDINGS[$record]} )); then
        binding=$(bindkey -M "$keymap" "$sequence")
        fields=("${(@Q)${(z)binding}}")
        _ZCM_PREVIOUS_BINDINGS[$record]=${fields[-1]}
      fi
      bindkey -M "$keymap" "$sequence" "$widget"
    done
  done
}

function _zcm_unload {
  emulate -L zsh
  local record keymap sequence current
  for record in "${(@k)_ZCM_PREVIOUS_BINDINGS}"; do
    keymap=${record%%:*}
    sequence=${record#*:}
    current=$(bindkey -M "$keymap" "$sequence" 2>/dev/null) || continue
    # Keep bindings that the user or another plugin changes after loading.
    if [[ $current == *' _zcm_up_widget' || $current == *' _zcm_down_widget' ]]; then
      bindkey -M "$keymap" "$sequence" "${_ZCM_PREVIOUS_BINDINGS[$record]}"
    fi
  done
  unset _ZCM_PREVIOUS_BINDINGS
  zle -D _zcm_up_widget _zcm_down_widget 2>/dev/null
  return 0
}

function _zcm_init_file {
  emulate -L zsh
  if [[ -e $ZCM_COMMANDS_FILE || -L $ZCM_COMMANDS_FILE ]]; then
    print -r -- "Saved commands already exist: $ZCM_COMMANDS_FILE"
    return 0
  fi
  (
    umask 077
    mkdir -p -- "${ZCM_COMMANDS_FILE:h}" || exit
    setopt noclobber
    command cat -- "$_ZCM_ROOT/examples/commands.tsv" > "$ZCM_COMMANDS_FILE"
  ) || return
  print -r -- "Created saved commands: $ZCM_COMMANDS_FILE"
}

function _zcm_add {
  emulate -L zsh
  if (( $# != 2 )) || [[ -z $1 || -z $2 || $1 == \#* ||
      $1 == *$'\t'* || $1 == *$'\n'* || $1 == *$'\r'* ||
      $2 == *$'\n'* || $2 == *$'\r'* ]]; then
    print -u2 -- "Usage: zcm add 'Label' 'command to edit and run'"
    return 2
  fi
  (
    umask 077
    mkdir -p -- "${ZCM_COMMANDS_FILE:h}" || exit
    printf '%s\t%s\n' "$1" "$2" >> "$ZCM_COMMANDS_FILE"
  )
}

function _zcm_edit {
  emulate -L zsh
  [[ -e $ZCM_COMMANDS_FILE ]] || _zcm_init_file || return
  local editor=${VISUAL:-${EDITOR:-nano}}
  local -a editor_command
  editor_command=("${(@Q)${(z)editor}}")
  "${editor_command[@]}" "$ZCM_COMMANDS_FILE"
}

function zcm {
  emulate -L zsh
  local action=${1:-help}
  (( $# )) && shift
  case $action in
    history|commands)
      local menu=history
      [[ $action == commands ]] && menu=saved
      _zcm_pick "$menu" "${1:-}" || return 0
      print -z -- "$_ZCM_SELECTION"
      ;;
    init) _zcm_init_file ;;
    add) _zcm_add "$@" ;;
    edit) _zcm_edit ;;
    bind)
      zle -N _zcm_up_widget _zcm_history_widget
      zle -N _zcm_down_widget _zcm_history_widget
      _zcm_bind
      ;;
    unload) _zcm_unload ;;
    help|--help|-h)
      print -r -- 'zcm history [query]   Browse command history'
      print -r -- 'zcm commands [query]  Browse saved commands'
      print -r -- 'zcm init              Create a saved-command file'
      print -r -- "zcm add 'Label' 'command'"
      print -r -- 'zcm edit              Edit saved commands'
      print -r -- 'zcm bind              Enable arrow-key menus'
      print -r -- 'zcm unload            Restore previous arrow-key bindings'
      ;;
    *) print -u2 -- "Unknown action: $action. Run: zcm help"; return 2 ;;
  esac
}

function _zcm_load {
  emulate -L zsh
  if (( ! $+commands[fzf] )); then
    print -u2 -- 'zsh-command-menu requires fzf. Install fzf before loading this plugin.'
    return 1
  fi
  zmodload zsh/parameter || return
  zmodload zsh/terminfo || return
  : ${ZCM_COMMANDS_FILE:=${XDG_CONFIG_HOME:-$HOME/.config}/zsh-command-menu/commands.tsv}
  : ${ZCM_HEIGHT:=80%}
  : ${ZCM_PREVIEW_LINES:=3}
  : ${ZCM_ACCEPT_KEY:=right}
  : ${ZCM_CANCEL_KEY:=left}
  : ${ZCM_BIND_ARROWS:=1}
  (( $+parameters[ZCM_KEYMAPS] )) || typeset -ga ZCM_KEYMAPS=(emacs viins)
  if [[ $ZCM_ACCEPT_KEY != (right|tab|ctrl-y) || $ZCM_CANCEL_KEY != (left|esc|ctrl-g) ]]; then
    print -u2 -- 'Invalid menu keys. Accept: right, tab, ctrl-y. Cancel: left, esc, ctrl-g.'
    return 2
  fi
  zle -N _zcm_up_widget _zcm_history_widget
  zle -N _zcm_down_widget _zcm_history_widget
  if [[ $ZCM_BIND_ARROWS == 1 ]]; then
    _zcm_bind || return
  fi
  return 0
}
