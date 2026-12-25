#!/bin/bash
# ./install.sh [--replace] [skill ...]    copies skills to ~/.claude/skills (or $SKILLS_DIR)
set -eu
here="$(cd "$(dirname "$0")" && pwd)"; to="${SKILLS_DIR:-$HOME/.claude/skills}"; replace=no; want=()
for a in "$@"; do if [ "$a" = --replace ]; then replace=yes; else want+=("$a"); fi; done
[ ${#want[@]} -gt 0 ] || want=(motion-studio promo-film reels-3d ai-shorts voiceover)
mkdir -p "$to"
for s in "${want[@]}"; do
  if [ ! -f "$here/skills/$s/SKILL.md" ]; then echo "no skill called $s"; exit 1; fi
  if [ -e "$to/$s" ]; then
    if [ "$replace" = no ]; then echo "kept      $s (already there, use --replace)"; continue; fi
    old="$to-backup/$s-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$to-backup"; mv "$to/$s" "$old"; echo "moved     your old $s to $old"
  fi
  cp -R "$here/skills/$s" "$to/$s"; echo "installed $s"
done
