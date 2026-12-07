#!/usr/bin/env bash
# Pushes the theme files of ONE commit, exactly as they are in that commit, to the unpublished work copy of V2, never
# to the live theme (scripts/theme-guard.sh refuses it; owner rule 2026-12-05).
#   bash scripts/push-commit.sh <commit> [file ...]      (default: every theme file the commit changed)
# Each file on the copy must equal the commit's parent version first, otherwise it stops (someone changed it outside git).
set -e
cd "$(dirname "$0")/.."
c=$1; shift
files=${*:-$(git diff --name-only "$c^" "$c" | grep -E '^(assets|blocks|config|layout|locales|sections|snippets|templates)/')}
expected=$(bash scripts/theme-guard.sh) || exit 1   # the unpublished work copy; never the live theme
T=$(mktemp -d); L=$(mktemp -d)
only=""; for f in $files; do only="$only --only $f"; done
shopify theme pull --store dezrva-2z.myshopify.com --theme "$expected" --path "$L" $only >/dev/null 2>&1 || true
for f in $files; do
  mkdir -p "$T/$(dirname "$f")"; git show "$c:$f" > "$T/$f"
  if git cat-file -e "$c^:$f" 2>/dev/null; then
    if ! cmp -s <(git show "$c^:$f" | tr -d '\r') <(tr -d '\r' < "$L/$f" 2>/dev/null); then echo "refusing: live $f is not the parent version"; exit 1; fi
  elif [ -f "$L/$f" ] && ! cmp -s <(tr -d '\r' < "$T/$f") <(tr -d '\r' < "$L/$f"); then
    echo "refusing: live already has a different $f (made in the editor?)"; exit 1
  fi
done
shopify theme push --store dezrva-2z.myshopify.com --path "$T" --theme "$expected" $only 2>&1 | grep -iE "success|error" | head -1
echo "pushed $c: $files"
