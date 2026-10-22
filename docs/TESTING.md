# Testing on a fresh VM

The goal is to prove the repo on a clean Ubuntu and a clean Omarchy install
before it touches a daily driver. The Neovim treesitter migration is the main
new change to prove.

## Matrix

| VM | Profile | What to prove |
|---|---|---|
| Ubuntu 24.04/26.04 | `ubuntu` | zsh, shell layer, agents, nvim; no Hyprland/Omarchy files |
| Omarchy (latest) | `omarchy` | bash, Omarchy files, herdr/ghostty, system skills, agents, nvim |

Use a fresh user (for example `tester`) with no existing dotfiles. Snapshot the
VM before applying so rollback is trivial. Test both a truly empty home and a
home with a pre-existing `~/.config/nvim` if you want to verify backups.

## 0. Create the VMs on the Omarchy host

There is no first-party Omarchy plugin that creates a Linux VM. The built-in
Windows VM is separate; the plugin marketplace is for shell plugins, and the
only VM-related plugin I found was USB passthrough for that Windows VM.

The native route is `virt-manager` + libvirt. A community setup script installs
the packages and fixes the Docker/libvirt firewall conflict (Omarchy runs Docker,
and without the fix VMs may have no internet):

```sh
git clone https://github.com/dleerdefi/omarchy-vm-setup.git
cd omarchy-vm-setup
less setup.sh                       # review before running as root
sudo bash setup.sh
# log out and back in so the kvm/libvirt groups take effect
groups "$USER"
virt-manager
```

Create both guests from ISOs: Omarchy (UEFI/OVMF, Q35, virtio disk/network) and
Ubuntu 24.04/26.04. Use at least 4 GB RAM, 2 vCPUs, and 40 GB disk. Take a
`virt-manager` snapshot immediately after the first boot and before applying
dotfiles.

If you only need an Omarchy guest, the official Omarchy site links a one-app
Flatpak: [Try Omarchy for Linux](https://tryomarchy.com/linux/). It needs
Flatpak/Flathub and KVM, supports snapshots and SSH port forwards, but has no
bridged/LAN networking and does not provide an Ubuntu guest.

The current Omarchy ISO is <https://iso.omarchy.org/omarchy-4.0.6.iso> (check
the site for a newer release before downloading).

## 1. Bootstrap without applying

```sh
# Initialize chezmoi without applying. This clones the public repo into
# chezmoi's normal source directory (~/.local/share/chezmoi), so later
# commands need no extra flags.
chezmoi init https://github.com/devopsfortunato/devpod-dotfiles-chezmoi.git

# Optional: inspect the source before writing anything.
chezmoi cd
# exit the shell to return here
```

To test an unpublished local checkout instead, initialize with
`chezmoi init --source "$PWD"`. `chezmoi init` does not persist `--source`, so
pass `--source "$PWD"` to every subsequent chezmoi command, or add
`sourceDir = "/absolute/path/to/checkout"` at the top of
`~/.config/chezmoi/chezmoi.toml`.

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

## 3. Apply from a snapshot

```sh
# Current chezmoi (2.73+) has no --backup flag. The VM snapshot is the
# rollback point; take it before this command. On older chezmoi versions,
# `--backup --backup-dir` also works.
chezmoi apply --force
```

Then:

```sh
chezmoi verify
chezmoi status
```

## 4. Shell and terminal

If packages were skipped, `starship`, `zoxide`, and `mise` may be absent; run
step 7 first or install those tools before this section.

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

If you are SSHing into the guest, use `ssh -t` and set
`TERM=xterm-256color` before launching Neovim. Without a TTY, the session runs
with `TERM=dumb` and the TUI will look broken.

```sh
# Install the pinned tools. Neovim 0.12+ and the tree-sitter CLI are required
# by the current nvim-treesitter API.
mise install
nvim --version | head -1          # expect NVIM v0.12.6
tree-sitter --version             # expect 0.26.9 or newer

# On a fresh Omarchy guest, Omarchy's theme symlink can be dangling until a
# theme is selected. If startup reports `plugins.theme` missing:
OMARCHY_PATH=/usr/share/omarchy omarchy-theme-set tokyo-night

# Capture startup errors.
nvim --headless +qa 2>&1 | tee /tmp/nvim-startup.log

# Install missing plugins, then pin them to lazy-lock.json.
# Do not use `:Lazy sync` during this test: it can update plugins past the lock.
# On Ubuntu this restores the shared lock. On Omarchy, lazy-lock.json is
# machine-local: Omarchy's all-themes.lua adds its theme plugins to it.
nvim --headless "+Lazy! install" +qa 2>&1 | tee /tmp/nvim-lazy-install.log
nvim --headless "+Lazy! restore" +qa 2>&1 | tee /tmp/nvim-lazy-restore.log

# One-time Mason registry bootstrap. Without this, :checkhealth reports the
# registry as uninstalled on a brand-new machine.
nvim --headless "+MasonUpdate" +qa 2>&1 | tee /tmp/nvim-mason-update.log

# Health check. Headless checkhealth needs an explicit write to capture it.
# Set TERM/LANG so non-interactive SSH does not produce false locale/terminal
# errors.
TERM=xterm-256color LANG=C.UTF-8 \
nvim --headless "+checkhealth" "+silent w! /tmp/nvim-health.txt" +qa 2>&1 \
  | tee /tmp/nvim-health.log
```

Then interactively verify:

- `:Lazy` shows no failed plugins.
- `:Mason` starts and the configured LSPs are available.
- `:Telescope find_files` works (the fork `telescope-ghissue` is reachable).
- Open a Go and a Python file; LSP attaches; formatting works.
- Open Lua, Go, and Python files; treesitter highlighting is active and there
  are no query errors (`:Inspect` or `:checkhealth` confirms).
- `:MarkdownPreview` builds and opens; the build uses
  `npx --yes yarn install`, so Node/npm from `mise` must be available.
- `:checkhealth` has no hard errors (warnings for optional providers are fine).

The config now uses the `nvim-treesitter` main API and installs parsers with
`require("nvim-treesitter").install(...)`. If you deliberately update plugins
on a machine that uses the shared lock (Ubuntu or an isolated test), run
`:Lazy sync`, `:TSUpdate`, and commit the resulting
`dot_config/nvim/lazy-lock.json`. On Omarchy the lock is machine-local, so do
not copy its generated lock back into the repo. Do not use `:Lazy sync` as
part of this fresh-install test.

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
# Restore the VM snapshot taken before step 3.
# Chezmoi can also re-apply from source; in a disposable VM you can reset with:
chezmoi purge
```

Do not run `chezmoi purge` on a real machine without reading its prompt.

## Acceptance checklist

- [ ] `scripts/check.sh` passes on the host.
- [ ] `chezmoi doctor` and `chezmoi verify` are clean.
- [ ] Ubuntu has no Hyprland/Omarchy files; Omarchy has them.
- [ ] `~/.claude/skills/synced` survived and canonical/Omarchy links work.
- [ ] Neovim 0.12.6 opens Lua/Go/Python with treesitter highlighting and no
      query errors; `:checkhealth` has no hard errors after `:MasonUpdate`
      (warnings for optional tools are fine).
- [ ] Claude/opencode/omp/Hermes see the canonical instructions and skills.
- [ ] Git signing works with the imported key.
- [ ] `secrets.env` is mode 600 and not tracked.
- [ ] No unexpected changes in `chezmoi diff` after a second apply. On Omarchy,
      `~/.config/nvim/lazy-lock.json` is intentionally machine-local and is
      ignored by chezmoi.
