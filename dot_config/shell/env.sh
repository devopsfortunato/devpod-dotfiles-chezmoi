# Shared environment for bash and zsh.
# Sourced by ~/.bashrc, ~/.zshrc and ~/.zprofile, including non-interactive
# shells, so keep it cheap and side-effect free.

export XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"

export EDITOR="${EDITOR:-nvim}"
export VISUAL="${VISUAL:-$EDITOR}"
export PAGER="${PAGER:-less}"

# Paths used by scripts in this repo. Override per machine in
# ~/.config/shell/local.sh rather than editing this file.
export REPOS="${REPOS:-$HOME/Repos}"
export GITUSER="${GITUSER:-devopsfortunato}"
export GHREPOS="${GHREPOS:-$REPOS/github.com/$GITUSER}"
export WORKSPACE="${WORKSPACE:-$HOME/workspace}"
export SCRIPTS="${SCRIPTS:-$WORKSPACE/scripts}"
export DOTFILES="${DOTFILES:-$HOME/.local/share/chezmoi}"
export HOMELAB="${HOMELAB:-$GHREPOS/homelab}"
export VAULT="${VAULT:-$WORKSPACE/note-taking/zettelkasten-vault/PKM system}"

export STARSHIP_CONFIG="$XDG_CONFIG_HOME/starship/starship.toml"

# Prepend a directory to PATH once. Works in bash, zsh and sh.
_prepend_path() {
    [ -d "$1" ] || return 0
    case ":$PATH:" in
        *":$1:"*) ;;
        *) PATH="$1:$PATH" ;;
    esac
}

_prepend_path "$HOME/bin"
_prepend_path "$HOME/.local/bin"
_prepend_path "$HOME/.opencode/bin"
_prepend_path "$HOME/.bun/bin"
_prepend_path "$HOME/.cargo/bin"
_prepend_path "$HOME/go/bin"
_prepend_path "/snap/bin"

export PATH

# Secrets written by run_onchange_after_50-secrets.sh (0600, never in git).
if [ -r "$XDG_CONFIG_HOME/agents/secrets.env" ]; then
    . "$XDG_CONFIG_HOME/agents/secrets.env"
fi

# Machine-specific overrides.
if [ -r "$XDG_CONFIG_HOME/shell/local.sh" ]; then
    . "$XDG_CONFIG_HOME/shell/local.sh"
fi
