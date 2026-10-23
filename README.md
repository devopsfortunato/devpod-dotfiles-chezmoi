# devpod-dotfiles-chezmoi

One public [chezmoi](https://www.chezmoi.io/) repo for shell, terminal, editor,
and agent-harness config across two Omarchy machines and one Ubuntu desktop.

| Machine | Profile | What it gets |
|---|---|---|
| Omarchy box 1 | `omarchy` | bash, Arch/Omarchy packages, Hyprland, Omarchy shell, agent and Neovim config |
| Omarchy box 2 | `omarchy` | same, with its own monitor layout |
| Ubuntu desktop | `ubuntu` | zsh, Ubuntu packages, agents, Neovim; no Hyprland/Omarchy trees |

Profiles are auto-detected in `.chezmoi.toml.tmpl`. The profile drives
`.chezmoiignore.tmpl`, the package installer, and the shell setup.

This repo is public as a reference. It contains no API keys or private keys.
The git identity and signing-key id in `dot_gitconfig` are real; change them if
you fork. The Spark gateway URL in `.chezmoidata/agents.yaml` is specific to my
network — replace it with your own endpoint.

## Current status

Validated on a disposable **Omarchy 4.0.4** guest (the Try Omarchy Linux image)
with Neovim 0.12.6:

- `chezmoi apply`, `verify`, and `status` are clean.
- The `omarchy` profile applies the Hyprland/Omarchy trees and system skills.
- Neovim starts without configuration errors; all 15 treesitter parsers install
  and highlight Lua, Go, and Python.
- `markdown-preview.nvim` builds, Mason skips Go/Rust/Python LSP installs when
  their toolchains are absent, and `ghostty +show-config` loads the repo config.
- `scripts/check.sh` passes.

Still pending before calling the whole matrix done: a clean Omarchy **4.0.6**
ISO install, an Ubuntu VM, Bitwarden/GPG validation, the full opt-in package
list, and a GUI/Hyprland session. See [docs/TESTING.md](docs/TESTING.md).

## Fresh machine

The quick path installs chezmoi if needed and applies the repo:

```sh
curl -fsLS https://raw.githubusercontent.com/devopsfortunato/devpod-dotfiles-chezmoi/main/.startup.sh | sh
```

Or use chezmoi directly:

```sh
chezmoi init --apply https://github.com/devopsfortunato/devpod-dotfiles-chezmoi
```

`chezmoi init --apply` writes to `$HOME`. On a real machine, inspect first:

```sh
chezmoi init https://github.com/devopsfortunato/devpod-dotfiles-chezmoi.git
chezmoi cd                 # optional: inspect the source, then exit
chezmoi diff
chezmoi apply --dry-run
chezmoi apply
```

On a disposable VM, snapshot before `chezmoi apply`. Current chezmoi (2.73+)
no longer has `--backup`; the VM snapshot is the rollback point. See the
slower checklist in [docs/TESTING.md](docs/TESTING.md).

To test a branch rather than `main`, pass `--branch`:

```sh
chezmoi init --apply --branch <branch> \
  https://github.com/devopsfortunato/devpod-dotfiles-chezmoi.git
```

Or use the branch's bootstrap script and pass the same branch name:

```sh
branch=readme-fresh-omarchy
curl -fsLS "https://raw.githubusercontent.com/devopsfortunato/devpod-dotfiles-chezmoi/$branch/.startup.sh" \
  | DOTFILES_BRANCH="$branch" sh
```

If you test an unpublished local checkout, `chezmoi init --source "$PWD"` does
not persist the source directory. Pass `--source "$PWD"` to every command, or
add `sourceDir = "/absolute/path"` at the top of
`~/.config/chezmoi/chezmoi.toml`.

Then, optionally:

```sh
# Install the package list for this profile.
DOTFILES_INSTALL_PACKAGES=1 chezmoi apply

# Fetch the API key from Bitwarden into ~/.config/agents/secrets.env (0600).
export BW_SESSION="$(bw unlock --raw)"
chezmoi apply
```

## Daily workflow

```sh
chezmoi diff                 # what would change
chezmoi apply                # apply the repo to $HOME
chezmoi add ~/.config/foo    # start tracking a file
chezmoi cd                   # shell in the source repo
chezmoi update               # git pull + apply
```

`autoCommit` and `autoPush` are deliberately off. Commit and push by hand.

## Adding and syncing files

Chezmoi has two states: the **source** (this repo) and the **target** (`$HOME`).
`chezmoi add` copies a target file into the source; `chezmoi apply` goes the
other way.

### Find the source

```sh
chezmoi source-path
```

If it is not this working repo, pass the repo explicitly or set `sourceDir` in
`~/.config/chezmoi/chezmoi.toml`:

```sh
chezmoi --source ~/devpod-dotfiles-chezmoi add ~/.config/newtool/config.toml
```

The examples below assume this repo is the configured source. If it is not,
add `--source ~/devpod-dotfiles-chezmoi` to each command.

### Add a new file

Create or edit the real file first, then add it:

```sh
mkdir -p ~/.config/newtool
$EDITOR ~/.config/newtool/config.toml

chezmoi add ~/.config/newtool/config.toml
chezmoi diff
chezmoi apply
```

That creates `dot_config/newtool/config.toml`. Adding a directory recurses by
default:

```sh
chezmoi add ~/.config/newtool
```

The common filename mappings are:

| Target | Source |
|---|---|
| `~/.bashrc` | `dot_bashrc` |
| `~/.config/foo/bar` | `dot_config/foo/bar` |
| executable file | `executable_` prefix |
| private file | `private_` prefix |
| symlink | `symlink_` file containing the target |
| Go template | `.tmpl` suffix |

Use `chezmoi chattr` when you do not want to rename by hand:

```sh
chezmoi chattr +private ~/.ssh/config
chezmoi chattr +executable ~/.local/bin/tool
```

### Templates are different

Check the source path before adding:

```sh
chezmoi source-path ~/.config/opencode/opencode.json
# .../dot_config/opencode/opencode.json.tmpl
```

The `.tmpl` suffix means the source is a template. Do **not** run plain
`chezmoi add` on it; that replaces the template with literal content. Edit the
source instead:

```sh
chezmoi edit ~/.config/opencode/opencode.json
chezmoi apply ~/.config/opencode/opencode.json
```

For opencode, model and provider values live in `.chezmoidata/agents.yaml`.
Edit that file rather than duplicating those values in the JSON template.

### Commit and sync

```sh
cd ~/devpod-dotfiles-chezmoi
scripts/check.sh

git diff
git add dot_config/newtool
git commit -m "Add newtool config"
git push
```

On the other machines:

```sh
chezmoi update          # git pull + apply
```

Or pull and apply separately if you want to inspect the diff first:

```sh
chezmoi cd
git pull
chezmoi diff
chezmoi apply
```

Do not add secrets, OAuth tokens, VM images, VM keys, or per-machine state.
Use the Bitwarden/template flow in [Secrets](#secrets) for credentials.

## Layout

```text
.chezmoidata/agents.yaml     providers + model choices for every harness
.chezmoidata/packages.yaml   pacman / AUR / apt / brew lists
.chezmoi.toml.tmpl           profile detection
.chezmoiignore.tmpl          profile gating; Omarchy nvim lock stays local
dot_agents/                  canonical instructions + skills
dot_claude/                  Claude settings, CLAUDE.md, per-skill symlinks
dot_omp/agent/               omp config + providers
dot_hermes/                  Hermes config + shared skills link
dot_config/shell/            env/aliases/functions shared by bash and zsh
dot_config/opencode/         opencode config + AGENTS.md symlink
dot_config/{hypr,omarchy}/   Omarchy only
dot_config/{nvim,starship,ghostty,herdr}/
dot_bashrc dot_zshrc dot_zprofile dot_gitconfig dot_wezterm.lua
run_onchange_after_30-packages.sh.tmpl
run_onchange_after_50-secrets.sh.tmpl
run_onchange_after_60-omarchy-agent-links.sh.tmpl
scripts/check.sh             repo checks (not applied to $HOME)
docs/TESTING.md              fresh-VM test plan
```

## Neovim

The config uses the current `nvim-treesitter` main branch and needs:

- Neovim **0.12.6**
- tree-sitter CLI **0.26.9**
- Node/npm for `markdown-preview.nvim`

All three are pinned in `dot_config/mise/config.toml`:

```sh
mise install
nvim --version | head -1          # NVIM v0.12.6
tree-sitter --version             # tree-sitter 0.26.9
```

On first launch Lazy installs the plugins. For a reproducible setup use:

```sh
nvim --headless +qa
nvim --headless "+Lazy! install" +qa
nvim --headless "+Lazy! restore" +qa
nvim --headless "+MasonUpdate" +qa
```

Do not use `:Lazy sync` during a fresh-install test; it updates plugins past
the lock. `:Lazy sync` is only for deliberate plugin updates.

The config installs 15 parsers, including Lua, Go, Python, JavaScript, Rust,
and Markdown. It also seeds `g:db_ui_icons` so `vim-dadbod-ui` does not emit
`E716` on a fresh machine, and it only asks Mason for `gopls`, `goimports`,
`golines`, `rust_analyzer`, or `pylsp` when the matching toolchain is present.
That keeps a fresh Neovim startup free of failed-install noise.

### Neovim lock on Omarchy

Omarchy's default Neovim config imports its own theme plugins, so its generated
`~/.config/nvim/lazy-lock.json` contains plugins that are not part of this
shared config. The lock is therefore machine-local on Omarchy and ignored by
chezmoi. The shared lock in `dot_config/nvim/lazy-lock.json` still applies on
Ubuntu. Do not copy an Omarchy-generated lock back into the repo.

### SSH and the TUI

The VM test runs headless. If you SSH in to use Neovim interactively, allocate
a TTY and set a real terminal type:

```sh
ssh -t -i ~/vm/omarchy-test/vm_key -p 2222 tester@127.0.0.1
export TERM=xterm-256color
export LANG=C.UTF-8
nvim
```

Without `ssh -t`, `TERM` can be `dumb` and the TUI will look broken even though
the config is fine.

### Dangling Omarchy theme link

On a fresh Omarchy guest, `~/.config/nvim/lua/plugins/theme.lua` can point at a
theme state file that does not exist yet. If Neovim reports `plugins.theme`
missing, select a theme once:

```sh
OMARCHY_PATH=/usr/share/omarchy omarchy-theme-set tokyo-night
```

## The agent layer

One canonical instructions file and one canonical skills directory, wired into
every harness:

| Harness | Instructions | Skills | Config |
|---|---|---|---|
| opencode | `~/.config/opencode/AGENTS.md` → `~/.agents/AGENTS.md` | reads `~/.claude/skills` (Claude compat) | `~/.config/opencode/opencode.json` |
| Claude Code | `~/.claude/CLAUDE.md` → `~/.agents/AGENTS.md` | `~/.claude/skills`: one symlink per skill | `~/.claude/settings.json` |
| omp | reads `~/.config/opencode/AGENTS.md` and `~/.agents/` | reads `~/.agents/skills` directly | `~/.omp/agent/{config.yml,models.yml}` |
| Hermes | `~/.hermes/SOUL.md` (not shared) | `~/.hermes/skills/shared` → `~/.agents/skills` | `~/.hermes/config.yaml` |

Edit `dot_agents/AGENTS.md` and `dot_agents/skills/` once. Edit model choices in
`.chezmoidata/agents.yaml`, then run `chezmoi apply`.

**Why symlinks only for instructions and skills:** harnesses never rewrite those.
Claude gets one symlink per skill rather than a symlink for the whole
`~/.claude/skills` directory, so its own `synced/` skills survive. The config
files they *do* rewrite (`settings.json`, `opencode.json`, `config.yml`,
`config.yaml`) are applied as real files, because an atomic write replaces a
symlink with a plain file and silently breaks sync.

### Not tracked

Machine state and credentials: `~/.claude.json`, `~/.claude/.credentials.json`,
`~/.codex/auth.json`, `~/.hermes/auth.json`, `~/.hermes/state.db*`,
`~/.omp/agent/*.db`, sessions, logs, `node_modules`,
`~/.local/share/chezmoi`, and `~/.config/hypr/monitors.lua` (per machine).

## Secrets

Nothing secret is committed.

- `SPARK_API_KEY` is written to `~/.config/agents/secrets.env` (mode 0600) from
  Bitwarden by `run_onchange_after_50-secrets.sh.tmpl`, then sourced by
  `~/.config/shell/env.sh`.
- omp reads it through the env-var **name** in `models.yml`
  (`apiKey: SPARK_API_KEY`), so the key never appears in a managed file.
- opencode reads it as `{env:SPARK_API_KEY}`.
- The GPG signing key is imported from Bitwarden if it is not already present.
- OAuth tokens are per-machine. Never sync them.

If Bitwarden is locked, the script prints instructions and leaves an existing
`secrets.env` untouched; `chezmoi apply` still succeeds.

## Packages

`.chezmoidata/packages.yaml` holds the reference lists. Installation is opt-in:

```sh
DOTFILES_INSTALL_PACKAGES=1 chezmoi apply
```

- Omarchy: `omarchy pkg add` + `omarchy pkg aur add` (idempotent).
- Arch: `pacman -S --needed`.
- Ubuntu: `apt-get install -y`; intentionally a small CLI-only list.
- macOS: `brew bundle` from the same file.

The pacman list is a snapshot of the reference Omarchy machine and includes
hardware-specific entries. They are harmless where the hardware is absent, but
a first install may print warnings. The full list is large; run it only on a
disposable VM or a machine you are prepared to change.

## Tools

Versions are pinned in `dot_config/mise/config.toml`:

- Claude Code 2.1.296, Codex 0.153.4, Copilot 1.0.96, GitHub CLI 2.100.0
- Java 27.0.0, Node 26.8.1, opencode 2.1.0
- oh-my-pi 18.10.3
- Neovim 0.12.6, tree-sitter 0.26.9

`mise install` installs them. Hermes is the exception: it installs and updates
itself under `~/.hermes/hermes-agent`, so it is not managed by mise.

## Checks

```sh
scripts/check.sh
git config core.hooksPath .githooks   # enable the pre-commit hook
```

`scripts/check.sh` requires `chezmoi` and `python3`; `zsh`, `shellcheck`, and
PyYAML enable extra checks when present. It renders every template for
`omarchy`, `arch`, `ubuntu`, and `darwin`, validates JSON/TOML/YAML and shell
syntax, and verifies the skill symlinks. CI runs the same script on every push
and pull request.

## Testing

Use [docs/TESTING.md](docs/TESTING.md) for the fresh Ubuntu/Omarchy checklist.
It covers:

- creating the VMs with virt-manager/libvirt or Try Omarchy
- inspecting the profile before writing
- the Neovim `:Lazy install` / `:Lazy restore` / `:MasonUpdate` /
  `:checkhealth` pass
- agent instructions and skill links
- Git signing, secrets, and the opt-in package install
- rollback via VM snapshot

The current test status is the one in [Current status](#current-status). Do not
treat the Ubuntu and 4.0.6 ISO rows as tested until they are checked off in
`docs/TESTING.md`.

## Notes and gotchas

- **Shell strategy:** bash is the daily shell on Omarchy; zsh is used on Ubuntu.
  Both source the shared `dot_config/shell/` layer.
- **Neovim needs 0.12.6 and tree-sitter 0.26.9** from `mise`. Run
  `mise install` before the first launch, then use `:Lazy install` and
  `:Lazy restore`; `:Lazy sync` is only for deliberate plugin updates.
- **Omarchy keeps its own Neovim lock.** Omarchy's default config imports its
  theme plugins, so `~/.config/nvim/lazy-lock.json` is machine-local on
  Omarchy and ignored by chezmoi. The shared lock applies on Ubuntu.
- **GitHub URLs stay HTTPS.** `dot_gitconfig` no longer rewrites them to SSH,
  so plugin installs work on a fresh VM. Add the rewrite to
  `~/.gitconfig.local` if you prefer SSH for your own git operations.
- **opencode may exist twice.** The repo pins 2.1.0 in mise, and
  `~/.opencode/bin` may also hold 2.1.0. `~/.opencode/bin` wins in `PATH`; keep
  both at the same version or remove one.
- `syncClaudeAiSkills` is off; otherwise Claude writes a `synced/` directory
  into the symlinked skills tree.
- Omarchy can regenerate `~/.config/omarchy/*` during updates. Re-run
  `chezmoi apply` afterwards.
- Omarchy's `~/.bashrc` layer is imported before our exports, so Omarchy
  aliases keep working. Override, don't replace.
- Hermes rewrites `~/.hermes/config.yaml` on some operations. Run
  `chezmoi add ~/.hermes/config.yaml` if you keep the change, or
  `chezmoi apply` to revert to the repo version.
- `~/.config/git/config` from the old `dotfile-omarchy` repo is redundant with
  `~/.gitconfig`; delete it after switching.
- **Current chezmoi has no `--backup` flag.** Snapshot the VM or back up the
  target yourself before applying.

## Migration from dotfile-omarchy

The Hyprland/Omarchy/herdr files were imported here, minus
`hypr/monitors.lua` (per machine) and `btop/themes/current.theme` (an absolute
symlink into Omarchy's per-machine state). The old repo also tracked
`config/ghostty/config` and `config/git/config`, which were byte-identical to
the files here; they were not duplicated.

After the first successful apply on each Omarchy machine, archive
`~/dotfile-omarchy` so there is one source of truth.
