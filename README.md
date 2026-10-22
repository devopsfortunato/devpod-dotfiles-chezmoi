# devpod-dotfiles-chezmoi

One public reference repo for shell, terminal, editor, and **agent harness**
config across three machines:

| Machine | Profile | Notes |
|---|---|---|
| Omarchy box 1 | `omarchy` | Arch + Hyprland, Omarchy shell |
| Omarchy box 2 | `omarchy` | same, different monitor layout |
| Ubuntu desktop | `ubuntu` | no Hyprland/Omarchy trees applied |

Profiles are auto-detected in `.chezmoi.toml.tmpl` and drive
`.chezmoiignore.tmpl` and the package installer.

This repo is public as a reference. It contains no API keys. The git identity
and signing-key id in `dot_gitconfig` are real; change them if you fork. The
Spark gateway URL in `.chezmoidata/agents.yaml` is machine-specific — replace it
with your own endpoint.

## Fresh machine

```sh
curl -fsLS https://raw.githubusercontent.com/devopsfortunato/devpod-dotfiles-chezmoi/main/.startup.sh | sh
```

or, from a clone:

```sh
chezmoi init --apply https://github.com/devopsfortunato/devpod-dotfiles-chezmoi
```

For a disposable VM, use the slower path in [docs/TESTING.md](docs/TESTING.md):
initialize without applying, inspect the diff, then apply with backups.

Then, optionally:

```sh
# install the package list for this profile
DOTFILES_INSTALL_PACKAGES=1 chezmoi apply

# fetch API keys from Bitwarden into ~/.config/agents/secrets.env (0600)
export BW_SESSION="$(bw unlock --raw)"
chezmoi apply
```

## Daily workflow

```sh
chezmoi diff          # what would change
chezmoi apply         # apply the repo to $HOME
chezmoi add ~/.config/foo   # start tracking a file
chezmoi cd            # shell in the source repo
git commit -am '...' && git push
```

Pull on the other machines:

```sh
chezmoi update        # git pull + apply
```

`autoCommit` and `autoPush` are deliberately off.

## Layout

```
.chezmoidata/agents.yaml     providers + model choices for every harness
.chezmoidata/packages.yaml   pacman / aur / apt / brew lists
.chezmoi.toml.tmpl           profile detection
.chezmoiignore.tmpl          Omarchy trees skipped off Omarchy
dot_agents/                  canonical instructions + skills
dot_claude/                  Claude Code settings, CLAUDE.md and skills symlinks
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
scripts/check.sh            repo checks (not applied to $HOME)
docs/TESTING.md             fresh-VM test plan
```

## Checks

```sh
scripts/check.sh
git config core.hooksPath .githooks   # enable the pre-commit hook
```

The script renders every template for `omarchy`, `arch`, `ubuntu`, and `darwin`,
validates JSON/TOML/YAML and shell syntax, and verifies the skill symlinks. CI
runs the same script on every push and pull request.

## Testing

See [docs/TESTING.md](docs/TESTING.md) for a fresh Ubuntu/Omarchy VM checklist,
including the Neovim `:Lazy install` / `:Lazy restore` / `:checkhealth` pass.

## The agent layer

One canonical file and one canonical skills directory, wired into every harness:

| Harness | Instructions | Skills | Config |
|---|---|---|---|
| opencode | `~/.config/opencode/AGENTS.md` → `~/.agents/AGENTS.md` | reads `~/.claude/skills` (Claude compat) | `~/.config/opencode/opencode.json` |
| Claude Code | `~/.claude/CLAUDE.md` → `~/.agents/AGENTS.md` | `~/.claude/skills`: one symlink per skill | `~/.claude/settings.json` |
| omp | reads `~/.config/opencode/AGENTS.md` and `~/.agents/` | reads `~/.agents/skills` directly | `~/.omp/agent/{config.yml,models.yml}` |
| Hermes | `~/.hermes/SOUL.md` (not shared) | `~/.hermes/skills/shared` → `~/.agents/skills` | `~/.hermes/config.yaml` |

Edit `dot_agents/AGENTS.md` and `dot_agents/skills/` once. Edit model choices in
`.chezmoidata/agents.yaml`, then `chezmoi apply`.

**Why symlinks only for instructions and skills:** harnesses never rewrite those.
Claude gets one symlink per skill rather than a symlink for the whole
`~/.claude/skills` directory, so its own `synced/` skills survive. The config
files they *do* rewrite (`settings.json`, `opencode.json`, `config.yml`,
`config.yaml`) are applied as real files, because an atomic write replaces a
symlink with a plain file and silently breaks sync.

### Not tracked

Machine state and credentials: `~/.claude.json`, `~/.claude/.credentials.json`,
`~/.codex/auth.json`, `~/.hermes/auth.json`, `~/.hermes/state.db*`,
`~/.omp/agent/*.db`, sessions, logs, `node_modules`, `~/.local/share/chezmoi`,
and `~/.config/hypr/monitors.lua` (per machine).

## Secrets

Nothing secret is committed.

- `SPARK_API_KEY` is written to `~/.config/agents/secrets.env` (mode 0600) from
  Bitwarden by `run_onchange_after_50-secrets.sh.tmpl`, and sourced by
  `~/.config/shell/env.sh`.
- omp reads it via the env var **name** in `models.yml` (`apiKey: SPARK_API_KEY`),
  so the key never appears in a managed file.
- opencode reads it as `{env:SPARK_API_KEY}`.
- OAuth tokens are per-machine. Never sync them.

If Bitwarden is locked the script prints instructions and leaves the existing
file untouched; `chezmoi apply` still succeeds.

## Packages

`.chezmoidata/packages.yaml` holds the reference lists. Installation is opt-in:

```sh
DOTFILES_INSTALL_PACKAGES=1 chezmoi apply
```

- Omarchy: `omarchy pkg add` + `omarchy pkg aur add` (idempotent).
- Arch: `pacman -S --needed`.
- Ubuntu: `apt-get install -y`. This is intentionally a small CLI-only list;
  GUI apps are per machine.
- macOS: `brew bundle` from the same file.

The pacman list is a snapshot of the reference Omarchy machine and includes a
few hardware-specific entries. They are harmless where the hardware is absent,
but a first install may print warnings.

## Tools

Versions are pinned in `dot_config/mise/config.toml`. `mise install` on each
machine produces the same versions.

Hermes is the exception: it installs and updates itself under
`~/.hermes/hermes-agent`, so it is not managed by mise.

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
- **Opencode exists twice on the reference machine** (mise 1.19.3 and
  `~/.opencode/bin` 2.1.0). `~/.opencode/bin` wins in `PATH`; this repo pins
  2.1.0 so the two agree. Pick one if you clean this up.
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

## Migration from dotfile-omarchy

The Hyprland/Omarchy/herdr files were imported here, minus `hypr/monitors.lua`
(per machine) and `btop/themes/current.theme` (an absolute symlink into
Omarchy's per-machine state). The old repo also tracked `config/ghostty/config`
and `config/git/config`, which were byte-identical to the files here; they were
not duplicated.

After the first successful apply on each Omarchy machine, archive
`~/dotfile-omarchy` so there is one source of truth.
