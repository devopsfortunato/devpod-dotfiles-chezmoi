#!/usr/bin/env bash
# Repository checks: render every template for every profile, validate syntax,
# and verify the skill symlinks stay in sync.
#
# Usage: scripts/check.sh
set -uo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo" || exit 1

fail=0
note() { printf '  %s\n' "$*"; }
bad() { printf 'FAIL: %s\n' "$*" >&2; fail=1; }

shell_kind() {
    local f="$1" first
    first="$(head -n 1 "$f" 2>/dev/null || true)"
    case "$f" in
        *.sh|*.bash|*run_onchange_*|*dot_bashrc|*dot_zprofile|*.startup.sh)
            echo bash
            return
            ;;
    esac
    case "$first" in
        '#!'*zsh*) echo zsh ;;
        '#!'*bash*|'#!'*'/sh'*|'#!'*' sh'*) echo bash ;;
        *) echo none ;;
    esac
}

for cmd in chezmoi python3; do
    command -v "$cmd" >/dev/null 2>&1 || {
        echo "error: $cmd is required" >&2
        exit 1
    }
done

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

# Whitespace errors in the working tree.
git diff --check 2>/dev/null || bad "git diff --check"

# --- shell syntax -----------------------------------------------------------
while IFS= read -r f; do
    kind="$(shell_kind "$f")"
    case "$kind" in
        zsh)
            if command -v zsh >/dev/null 2>&1; then
                zsh -n "$f" 2>"$tmp/err" || bad "zsh -n $f: $(tr '\n' ' ' < "$tmp/err")"
            fi
            ;;
        bash)
            bash -n "$f" 2>"$tmp/err" || bad "bash -n $f: $(tr '\n' ' ' < "$tmp/err")"
            ;;
    esac
done < <(find . -path ./.git -prune -o -path ./scripts -prune -o -type f ! -name '*.tmpl' \
    \( -name '*.sh' -o -name '*.bash' -o -name 'run_onchange_*' -o -name 'executable_*' \
       -o -name '.startup.sh' -o -name 'dot_bashrc' -o -name 'dot_zprofile' \) -print | sort)

if command -v zsh >/dev/null 2>&1; then
    zsh -n dot_zshrc 2>"$tmp/err" || bad "zsh -n dot_zshrc: $(tr '\n' ' ' < "$tmp/err")"
else
    note "zsh not installed; skipped zsh -n dot_zshrc"
fi

if command -v shellcheck >/dev/null 2>&1; then
    while IFS= read -r f; do
        [ "$(shell_kind "$f")" = "bash" ] || continue
        if head -n 1 "$f" | grep -q '^#!'; then
            shellcheck -S error -e SC1090,SC1091 "$f" || bad "shellcheck $f"
        else
            shellcheck --shell=bash -S error -e SC1090,SC1091 "$f" || bad "shellcheck $f"
        fi
    done < <(find . -path ./.git -prune -o -path ./scripts -prune -o -type f ! -name '*.tmpl' \
        \( -name '*.sh' -o -name 'run_onchange_*' -o -name 'executable_*' \
           -o -name '.startup.sh' -o -name 'dot_bashrc' -o -name 'dot_zprofile' \) -print | sort)
fi

# --- static data ------------------------------------------------------------
while IFS= read -r f; do
    python3 -m json.tool "$f" >/dev/null 2>&1 || bad "json $f"
done < <(find . -path ./.git -prune -o -name '*.json' -type f -print | sort)

if python3 -c 'import tomllib' 2>/dev/null; then
    while IFS= read -r f; do
        python3 -c 'import sys,tomllib; tomllib.load(open(sys.argv[1],"rb"))' "$f" >/dev/null 2>&1 \
            || bad "toml $f"
    done < <(find . -path ./.git -prune -o -name '*.toml' -type f -print | sort)
else
    note "tomllib unavailable; skipped TOML parse"
fi

if python3 -c 'import yaml' 2>/dev/null; then
    while IFS= read -r f; do
        python3 -c 'import sys,yaml; yaml.safe_load(open(sys.argv[1]))' "$f" >/dev/null 2>&1 \
            || bad "yaml $f"
    done < <(find . -path ./.git -prune -o \( -name '*.yaml' -o -name '*.yml' \) -type f -print | sort)
else
    note "PyYAML unavailable; skipped YAML parse"
fi

# --- templates --------------------------------------------------------------
profiles=(omarchy arch ubuntu darwin)
for profile in "${profiles[@]}"; do
    cfg="$tmp/chezmoi-$profile.toml"
    printf '[data]\n  profile = "%s"\n' "$profile" > "$cfg"

    if ! chezmoi --config "$cfg" --source "$repo" execute-template < .chezmoi.toml.tmpl \
        > "$tmp/chezmoi-$profile.out" 2>"$tmp/err"; then
        bad "render .chezmoi.toml.tmpl [$profile]: $(tr '\n' ' ' < "$tmp/err")"
    elif python3 -c 'import tomllib' 2>/dev/null; then
        python3 -c 'import sys,tomllib; tomllib.load(open(sys.argv[1],"rb"))' \
            "$tmp/chezmoi-$profile.out" >/dev/null 2>&1 \
            || bad "toml .chezmoi.toml.tmpl [$profile]"
    fi

    while IFS= read -r f; do
        [ "$f" = "./.chezmoi.toml.tmpl" ] && continue
        out="$tmp/render-$profile-$(printf '%s' "$f" | tr '/' '_')"
        if ! chezmoi --config "$cfg" --source "$repo" execute-template < "$f" \
            > "$out" 2>"$tmp/err"; then
            bad "render $f [$profile]: $(tr '\n' ' ' < "$tmp/err")"
            continue
        fi

        case "$f" in
            *.json.tmpl)
                python3 -m json.tool < "$out" >/dev/null 2>&1 || bad "json $f [$profile]"
                ;;
            *.toml.tmpl)
                python3 -c 'import sys,tomllib; tomllib.load(open(sys.argv[1],"rb"))' "$out" \
                    >/dev/null 2>&1 || bad "toml $f [$profile]"
                ;;
            *.yaml.tmpl|*.yml.tmpl)
                if python3 -c 'import yaml' 2>/dev/null; then
                    python3 -c 'import sys,yaml; yaml.safe_load(open(sys.argv[1]))' "$out" \
                        >/dev/null 2>&1 || bad "yaml $f [$profile]"
                fi
                ;;
            *.sh.tmpl)
                bash -n "$out" 2>"$tmp/err" || bad "bash -n $f [$profile]: $(tr '\n' ' ' < "$tmp/err")"
                if command -v shellcheck >/dev/null 2>&1; then
                    shellcheck -S error -e SC1090,SC1091 "$out" || bad "shellcheck $f [$profile]"
                fi
                ;;
        esac
    done < <(find . -path ./.git -prune -o -path ./scripts -prune -o -name '*.tmpl' -type f -print | sort)
done

# --- symlinks ---------------------------------------------------------------
while IFS= read -r f; do
    [ -s "$f" ] || bad "empty symlink target: $f"
    [ "$(tail -c 1 "$f" | od -An -t x1 | tr -d ' \n')" != "0a" ] \
        || bad "trailing newline in symlink target: $f"
done < <(find . -path ./.git -prune -o -name 'symlink_*' -type f -print | sort)

for d in dot_agents/skills/*/; do
    name="${d%/}"
    name="${name##*/}"
    [ -f "dot_claude/skills/symlink_$name" ] || bad "missing Claude symlink for skill: $name"
done

if [ "$fail" -ne 0 ]; then
    echo "checks failed" >&2
    exit 1
fi

echo "all checks passed"
