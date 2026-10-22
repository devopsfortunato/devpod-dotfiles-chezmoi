# Shared functions for bash and zsh. Interactive shells only.

# mkdir -p and cd into it
mdcd() {
    [ -n "${1:-}" ] || { echo "usage: mdcd <dir>" >&2; return 2; }
    mkdir -p -- "$1" && cd -P -- "$1" || return
}

# Commit everything and push the current branch
gcap() {
    [ -n "${1:-}" ] || { echo "usage: gcap <message>" >&2; return 2; }
    git add -A && git commit -m "$1" && git push
}

# Merge the current branch into <branch>
gmerge() {
    [ -n "${1:-}" ] || { echo "usage: gmerge <branch>" >&2; return 2; }
    branch="$(git rev-parse --abbrev-ref HEAD)" || return
    echo "merging $branch into $1"
    git checkout "$1" && git merge "$branch"
}

# kubectl get with yaml shortcut
kgy() {
    [ -n "${1:-}" ] || { echo "usage: kgy <resource> [name]" >&2; return 2; }
    kubectl get "$@" -o yaml
}

# fzf file picker with a bat preview
fzfb() {
    fzf --preview 'bat --color=always --style=numbers,changes {} 2>/dev/null || cat {}'
}

# Open the file picked by fzfb
fv() {
    file="$(fzfb)" || return
    [ -n "$file" ] && nvim "$file"
}
