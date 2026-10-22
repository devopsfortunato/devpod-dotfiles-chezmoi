# Shared aliases for bash and zsh. Interactive shells only.

# --- navigation -------------------------------------------------------------
alias ll='ls -alF'
alias la='ls -A'
alias l='ls -CF'
alias md='mkdir -p'
alias count='find . -type f | wc -l'

# --- editor -----------------------------------------------------------------
if command -v nvim >/dev/null 2>&1; then
    alias v='nvim'
    alias vi='nvim'
    alias vim='nvim'
fi

# --- git --------------------------------------------------------------------
alias g='git'
alias gs='git status --short'
alias gst='git status'
alias ga='git add'
alias gaa='git add -A'
alias gc='git commit -m'
alias gca='git commit --amend'
alias gb='git branch'
alias gco='git checkout'
alias gd='git diff'
alias gl='git log --oneline --graph --decorate -20'
alias gp='git push'
if command -v lazygit >/dev/null 2>&1; then
    alias lg='lazygit'
fi

# --- repo shortcuts ---------------------------------------------------------
alias dot='cd "$DOTFILES"'
alias repos='cd "$REPOS"'
alias ghrepos='cd "$GHREPOS"'
alias script='cd "$SCRIPTS"'
alias vault='cd "$VAULT"'
alias hl='cd "$HOMELAB"'
alias nconf='cd "$XDG_CONFIG_HOME/nvim"'

# --- tmux -------------------------------------------------------------------
if command -v tmux >/dev/null 2>&1; then
    alias tns='tmux new -s "$(basename "$PWD")"'
fi

# --- kubernetes -------------------------------------------------------------
if command -v kubectl >/dev/null 2>&1; then
    alias k='kubectl'
    alias kl='kubectl logs'
fi

# --- tools ------------------------------------------------------------------
if command -v bat >/dev/null 2>&1; then
    alias bat='bat --paging=never --style=plain,changes'
elif command -v batcat >/dev/null 2>&1; then
    alias bat='batcat --paging=never --style=plain,changes'
fi
