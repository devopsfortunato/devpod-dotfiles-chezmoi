 <p align="center">
  <a href="https://alfonsofortunato.com">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://alfonsofortunato.com/img/logo.png">
      <img src="https://alfonsofortunato.com/img/logo.png" height="90">
    </picture>
    <h1 align="center">Dotfiles MacOS and Linux</h1>
  </a>
</p>

<p align="center">
  <a href="https://github.com/MovieMaker93/devpod-dotfiles-chezmoi/commit">
    <img alt="LastCommit" src="https://img.shields.io/github/last-commit/MovieMaker93/devpod-dotfiles-chezmoi/main?style=for-the-badge&logo=github&color=%237dcfff">
  </a>
  <!-- <a href="https://github.com/MovieMaker93/devpod-dotfiles-chezmoi/actions/workflows/"> -->
  <!-- </a> -->
  <a href="https://github.com/MovieMaker93/devpod-dotfiles-chezmoi/blob/main/LICENSE">
    <img alt="License" src="https://img.shields.io/github/license/MovieMaker93/devpod-dotfiles-chezmoi?style=for-the-badge&logo=github">
  </a>
  <a href="https://github.com/MovieMaker93/devpod-dotfiles-chezmoi/stars">
    <img alt="stars" src="https://img.shields.io/github/stars/MovieMaker93/devpod-dotfiles-chezmoi?style=for-the-badge&logo=github&color=%23f7768e">
  </a>
</p>

<p align="center">
  <a href="https://huggingface.co/devopsfortunato"><img src="https://img.shields.io/badge/Hugging%20Face-Models-FFD21E?style=for-the-badge&amp;logo=huggingface&amp;logoColor=white" alt="Hugging Face models"></a>
  <a href="https://ko-fi.com/devopsfortunato"><img src="https://img.shields.io/badge/Ko--fi-Support%20my%20work-FF5E5B?style=for-the-badge&amp;logo=ko-fi&amp;logoColor=white" alt="Support my work on Ko-fi"></a>
  <a href="https://x.com/devopsfortunato"><img src="https://img.shields.io/badge/X-%40devopsfortunato-000000?style=for-the-badge&amp;logo=x&amp;logoColor=white" alt="Follow @devopsfortunato on X"></a>
</p>

<p align="center">
  <a href="https://alfonsofortunato.com/"><img src="https://img.shields.io/badge/Website-alfonsofortunato.com-111111?style=for-the-badge&amp;logo=googlechrome&amp;logoColor=white" alt="Website of Alfonso Fortunato"></a>
  <a href="mailto:fortunato.alfonso@proton.me"><img src="https://img.shields.io/badge/Email-fortunato.alfonso%40proton.me-6D4AFF?style=for-the-badge&amp;logo=protonmail&amp;logoColor=white" alt="Email Alfonso Fortunato"></a>
</p>

# Dotfiles

This repository contains my dotfiles for configuring new machines or initializing development containers using the Chezmoi tool.
It provides cross-platform dotfiles compatible with macOS and various Linux distributions.

## Requirements

- Chezmoi (must be installed)

## Installation

The `startup.sh` script will install the appropriate package manager (Homebrew for macOS, Nix for Linux) and set up the dotfiles:

```bash
curl -sfL https://raw.githubusercontent.com/MovieMaker93/devpod-dotfiles-chezmoi/main/.startup.sh | bash
```

This script initializes and applies Chezmoi with this GitHub repository.

## Adding New Dotfiles

If you want to add new dotfiles or modify the existing ones:

```bash
chezmoi add <name_of_the_file>
```

Then navigate to .local/share/chezmoi to push changes to git.

## Updating Dotfiles

To pull latest changes:

```bash
chezmoi git pull -- --autostash --rebase && chezmoi diff
```

If you're satisfied with the changes, apply them:

```bash
chezmoi apply
```

---

<p align="center">
  <a href="https://alfonsofortunato.com/posts/dotfile/">
    <img alt="Static Badge" src="https://img.shields.io/badge/Blog_Posts-Go?style=for-the-badge&label=%F0%9F%92%ADRead&color=%237aa2f7">
  </a>
</p>
