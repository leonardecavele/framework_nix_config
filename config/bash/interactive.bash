export FZF_DEFAULT_OPTS="--color=light,fg:@color.text@,bg:-1,fg+:@color.text@,bg+:@color.selection@,hl:@color.clay@,hl+:@color.clay@,info:@color.textMuted@,pointer:@color.accentText@,prompt:@color.accentText@,marker:@color.accentText@,border:@color.line@"
# Nix substitutes the store path when building the profile.
# shellcheck disable=SC1091
source @fzf@/share/fzf/key-bindings.bash
if @terminal.atuin@ && [[ -t 0 && -t 1 && -z ${__atuin_initialized-} ]]; then
  eval "$(atuin init bash)"
fi
shopt -s histappend
HISTCONTROL=ignoreboth
HISTIGNORE='*password=*:*passwd=*:*secret=*:*token=*:*api_key=*:*Authorization:*'
HISTSIZE=@terminal.history@
HISTFILESIZE=@historyFile@

framework_prompt() {
  local status=$? color=32
  history -a
  ((status == 0)) || color=31
  # PS1 expands variables once. Never evaluate path or branch names as shell code.
  framework_dir=${PWD##*/}
  framework_git=
  local branch
  if @terminal.branch@ && branch=$(@git@/bin/git branch --show-current 2>/dev/null); then
    if [[ -z $branch ]]; then
      branch="HEAD@$(@git@/bin/git rev-parse --short HEAD 2>/dev/null)"
    fi
    framework_git=" ($branch)"
  fi
  PS1="\[\e[${color}m\]$status \[\e[32m\]\u@\h \[\e[34m\]\${framework_dir:-/}\[\e[35m\]\${framework_git}\[\e[0m\] \$ "
}
if [[ ${PROMPT_COMMAND[*]-} != *framework_prompt* ]]; then
  PROMPT_COMMAND=(framework_prompt "${PROMPT_COMMAND[@]}")
fi

# Only the first new interactive shell in the desktop's dev session claims the greeting.
if @terminal.greeting@ && [[ ${ZELLIJ_SESSION_NAME-} == dev && -n ${SWAYSOCK-} && -n ${XDG_RUNTIME_DIR-} ]]; then
  greeting=$XDG_RUNTIME_DIR/${SWAYSOCK##*/}.macchina
  if [[ ! -e $greeting ]] && (
    set -C
    : >"$greeting"
  ) 2>/dev/null; then
    macchina
  fi
  unset greeting
fi
