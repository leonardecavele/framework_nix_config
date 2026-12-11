source @git@/share/bash-completion/completions/git-prompt.sh
source @fzf@/share/fzf/key-bindings.bash
shopt -s histappend
HISTCONTROL=ignoreboth
HISTSIZE=20000
HISTFILESIZE=40000
devbook_prompt() {
    local status=$? failure=
    history -a
    (( status == 0 )) || failure=" [exit $status]"
    PS1="\[\e[34m\]\w\[\e[0m\]\$(__git_ps1 ' (%s)')$failure\\$ "
}
PROMPT_COMMAND=(devbook_prompt "${PROMPT_COMMAND[@]}")
