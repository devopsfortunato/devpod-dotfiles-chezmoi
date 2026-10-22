# Testing on a fresh VM

The goal is to prove the repo on a clean Ubuntu and a clean Omarchy install
before it touches a daily driver. The old Neovim config is the main unknown.

## Matrix

| VM | Profile | What to prove |
|---|---|---|
| Ubuntu 24.04/26.04 | `ubuntu` | zsh, shell layer, agents, nvim; no Hyprland/Omarchy files |
| Omarchy (latest) | `omarchy` | bash, Omarchy files, herdr/ghostty, system skills, agents, nvim |

Use a fresh user (for example `tester`) with no existing dotfiles. Snapshot the
VM before applying so rollback is trivial. Test both a truly empty home and a
home with a pre-existing `~/.config/nvim` if you want to verify backups.

## 1. Bootstrap without applying

```sh
# Public repo: clone it, then initialize chezmoi without applying.
git clone https://github.com/devopsfortunato/devpod-dotfiles-chezmoi.git
cd devpod-dotfiles-chezmoi
chezmoi init --source "$PWD"
```

Or use the public one-liner (it applies immediately; prefer the manual path for
the first test):

```sh
curl -fsLS https://raw.githubusercontent.com/devopsfortunato/devpod-dotfiles-chezmoi/main/.startup.sh | sh
```

## 2. Inspect before writing

```sh
chezmoi doctor
chezmoi diff
chezmoi apply --dry-run
```

Check specifically:

- On Ubuntu: `~/.config/hypr`, `~/.config/omarchy`, and the two Omarchy skill
  links must not appear.
- On Omarchy: `~/.config/hypr/hyprland.lua`, `~/.config/omarchy/shell.json`,
  and the `diagnose-crash` / `omarchy` skill links must appear.
- `~/.claude/skills/synced/` must survive (the repo uses one symlink per skill,
  not a symlink for the whole directory).

## 3. Apply with backups

```sh
backup="$HOME/.local/state/chezmoi-backups/$(date +%Y%m%d-%H%M%S)"
chezmoi apply --backup --backup-dir "$backup"
```

Then:

```sh
chezmoi verify
chezmoi status
```

## 4. Shell and terminal

```sh
# bash (Omarchy)
bash -lic 'echo "$EDITOR"; command -v starship; command -v zoxide; command -v mise'

# zsh (Ubuntu)
zsh -lic 'echo "$EDITOR"; command -v starship; command -v zoxide; command -v mise'

starship prompt >/dev/null && echo "starship ok"
```

On Omarchy, confirm `ghostty +show-config` loads and `command -v herdr` exists.
On Ubuntu the Ghostty config is harmless if Ghostty is not installed.

## 5. Neovim — the main event

```sh
# Capture startup errors.
nvim --headless +qa 2>&1 | tee /tmp/nvim-startup.log

# Install missing plugins, then pin them to lazy-lock.json.
# Do NOT use `:Lazy sync` here: it updates nvim-treesitter past the legacy
# `nvim-treesitter.configs` API that this config still uses.
nvim --headless "+Lazy! install" +qa 2>&1 | tee /tmp/nvim-lazy-install.log
nvim --headless "+Lazy! restore" +qa 2>&1 | tee /tmp/nvim-lazy-restore.log

# Health check. Headless checkhealth needs an explicit write to capture it.
nvim --headless "+checkhealth" "+silent w! /tmp/nvim-health.txt" +qa 2>&1 \
  | tee /tmp/nvim-health.log
```

Then interactively verify:

- `:Lazy` shows no failed plugins.
- `:Mason` starts and the configured LSPs are available.
- `:Telescope find_files` works (the fork `telescope-ghissue` is reachable).
- Open a Go and a Python file; LSP attaches; formatting works.
- Open a Lua file and confirm there is no treesitter query error.
- `:checkhealth` has no hard errors (warnings for optional providers are fine).

The repo config is older than the live LazyVim setup. As of 2026-10, on
Neovim 0.12 the legacy `nvim-treesitter` pin produces `Invalid field name`
query errors when a Lua file is opened, and `:Lazy sync` updates the plugin to
a branch that removed `nvim-treesitter.configs`. Treat Neovim as a decision
point: either pin Neovim 0.11.x and restore the lockfile, or migrate the
treesitter setup to the current API. Do not roll this config out to `$HOME`
until that is resolved.

## 6. Agents and skills

```sh
for cmd in opencode omp claude hermes; do
    command -v "$cmd" >/dev/null 2>&1 && "$cmd" --version
done

# Canonical skills are visible to Claude and point at ~/.agents/skills.
ls -l ~/.claude/skills | head
test -L ~/.claude/skills/design && echo "canonical skill ok"
test -L ~/.claude/skills/omarchy && echo "omarchy skill ok"   # Omarchy only
test -d ~/.claude/skills/synced && echo "synced skills preserved"
```

Check that `~/.config/opencode/AGENTS.md`, `~/.claude/CLAUDE.md`, and
`~/.hermes/skills/shared` resolve.

## 7. Git, secrets, packages

```sh
# Signing key and identity.
tmp="$(mktemp -d)"
git -C "$tmp" init -q
git -C "$tmp" commit --allow-empty -m "signing test"

# Secrets: mode 600, key visible in an interactive shell.
stat -c '%a %n' ~/.config/agents/secrets.env 2>/dev/null || true
bash -lic 'test -n "${SPARK_API_KEY:-}" && echo "spark key ok"'

# Packages are opt-in and slow; run only on a disposable VM.
DOTFILES_INSTALL_PACKAGES=1 chezmoi apply
```

If Bitwarden is locked, git signing and `SPARK_API_KEY` will fail. That is
expected; unlock Bitwarden, re-apply, and retest before blaming the repo.

## 8. Rollback

```sh
# Restore the backup made in step 3.
# Chezmoi can also re-apply from source; in a disposable VM you can reset with:
chezmoi purge
```

Do not run `chezmoi purge` on a real machine without reading its prompt.

## Acceptance checklist

- [ ] `scripts/check.sh` passes on the host.
- [ ] `chezmoi doctor` and `chezmoi verify` are clean.
- [ ] Ubuntu has no Hyprland/Omarchy files; Omarchy has them.
- [ ] `~/.claude/skills/synced` survived and canonical/Omarchy links work.
- [ ] Neovim decision made and verified: pinned 0.11.x opens Lua/Go/Python
      without treesitter query errors, or the treesitter setup is migrated.
      `:checkhealth` has no unexplained hard errors.
- [ ] Claude/opencode/omp/Hermes see the canonical instructions and skills.
- [ ] Git signing works with the imported key.
- [ ] `secrets.env` is mode 600 and not tracked.
- [ ] No unexpected changes in `chezmoi diff` after a second apply.
