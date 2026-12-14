# Nix substitutes the store path when building the profile.
# shellcheck disable=SC1091
source @fzf@/share/fzf/key-bindings.bash
shopt -s histappend
HISTCONTROL=ignoreboth
HISTSIZE=20000
HISTFILESIZE=40000

devbook_prompt() {
    local status=$? color=32
    history -a
    (( status == 0 )) || color=31
    # PS1 expands variables once. Never evaluate path or branch names as shell code.
    devbook_dir=${PWD##*/}
    devbook_git=
    local branch
    if branch=$(@git@/bin/git branch --show-current 2>/dev/null); then
        if [[ -z $branch ]]; then
            branch="HEAD@$(@git@/bin/git rev-parse --short HEAD 2>/dev/null)"
        fi
        devbook_git=" ($branch)"
    fi
    PS1="\[\e[${color}m\]$status \[\e[32m\]\u@\h \[\e[34m\]\${devbook_dir:-/}\[\e[35m\]\${devbook_git}\[\e[0m\] \$ "
}
if [[ ${PROMPT_COMMAND[0]-} != devbook_prompt ]]; then
    PROMPT_COMMAND=(devbook_prompt "${PROMPT_COMMAND[@]}")
fi

# Only the first new interactive shell in the desktop's dev session claims the greeting.
if [[ ${ZELLIJ_SESSION_NAME-} == dev && -n ${SWAYSOCK-} && -n ${XDG_RUNTIME_DIR-} ]]; then
    greeting=$XDG_RUNTIME_DIR/${SWAYSOCK##*/}.macchina
    if [[ ! -e $greeting ]] && (set -C; : > "$greeting") 2>/dev/null; then
        macchina
    fi
    unset greeting
fi
