#!/bin/sh
# Bootstrap a new machine: install chezmoi, then apply this repo.
#
#   curl -fsLS https://raw.githubusercontent.com/devopsfortunato/devpod-dotfiles-chezmoi/main/.startup.sh | sh
#
# Override the repo with DOTFILES_REPO=... for a fork or a local clone.
set -eu

repo="${DOTFILES_REPO:-https://github.com/devopsfortunato/devpod-dotfiles-chezmoi}"

for cmd in git curl; do
    command -v "$cmd" >/dev/null 2>&1 || {
        echo "error: $cmd is required" >&2
        exit 1
    }
done

if ! command -v chezmoi >/dev/null 2>&1; then
    echo "installing chezmoi into ~/.local/bin"
    mkdir -p "$HOME/.local/bin"
    sh -c "$(curl -fsLS get.chezmoi.io)" -- -b "$HOME/.local/bin"
    PATH="$HOME/.local/bin:$PATH"
    export PATH
fi

exec chezmoi init --apply "$repo"
