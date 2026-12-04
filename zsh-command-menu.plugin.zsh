# Zsh command history and saved-command menus.
# Source this file after other plugins that configure arrow keys.
[[ -n ${ZSH_VERSION:-} && -o interactive ]] || return 0

typeset -g _ZCM_ROOT=${${(%):-%N}:A:h}
() {
  emulate -L zsh
  setopt no_aliases
  source "$_ZCM_ROOT/lib/command-menu.zsh"
  _zcm_load
}
