# Global instructions

This file is mirrored into `~/.config/opencode/AGENTS.md` and
`~/.claude/CLAUDE.md`, and read directly by omp from `~/.agents/AGENTS.md`.
Keep it short: project-specific instructions belong in the project's own
`AGENTS.md`, personal preferences belong here.

# Environment

- Machines: two Omarchy boxes (Arch + Hyprland), one Ubuntu desktop.
- Shell: bash on Omarchy (Omarchy's own layer is sourced first), zsh elsewhere.
- Editor: neovim. Terminal: ghostty. Multiplexer: tmux.
- This repo (`~/.local/share/chezmoi`) is the source of truth for shell,
  terminal, editor and agent configuration. Do not edit live dotfiles without
  also updating the repo (`chezmoi add <path>`).
- Agents are pinned with mise. Do not upgrade a tool globally without saying so.

# Working style

- Be direct and concise. No filler, no restating the request.
- Ask before destructive or irreversible actions, especially anything touching
  `$HOME`, git history, or a running service.
- Prefer the smallest change that solves the problem. No drive-by refactors.
- When you claim something works, show the command and its output.
- If a task touches machine-specific config, check whether the change belongs
  in the repo (shared) or in `~/.config/shell/local.sh` (this machine only).

# Personal preferences

- Add your own rules below. Keep them imperative and testable.
