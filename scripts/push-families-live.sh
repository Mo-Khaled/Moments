#!/usr/bin/env bash
# The one live push of the family pictures, the note aliases and the zoom (prepared 2026-11-29; run only after the
# owner's yes). Pushes the four files exactly as in the given commit. Refuses when the published theme is not the one in
# shopify.theme.toml, or when a live file is no longer what was saved when the push was prepared.
#   bash scripts/push-families-live.sh <commit>              push
#   bash scripts/push-families-live.sh <commit> --rollback   put the saved live files back (only if live equals <commit>)
set -e
cd "$(dirname "$0")/.."
commit=$1
saved=data/backups/live-before-families-1129
files="snippets/scent-guide-panel.liquid snippets/moments-note-lookup.liquid blocks/moments-product-tabs.liquid snippets/moments-note-tile.liquid"
expected=$(sed -n '/^\[environments.live\]/,/^\[/{s/^theme = "\([0-9]*\)"/\1/p}' shopify.theme.toml)
published=$(shopify theme list --store dezrva-2z.myshopify.com --role live --json | grep -o '"id": *[0-9]*' | grep -o '[0-9]*' | head -1)
[ "$published" = "$expected" ] || { echo "refusing: published #$published, toml #$expected"; exit 1; }
L=$(mktemp -d); T=$(mktemp -d); only=""
for f in $files; do only="$only --only $f"; mkdir -p "$T/$(dirname "$f")"; done
shopify theme pull --store dezrva-2z.myshopify.com --theme "$expected" --path "$L" $only >/dev/null 2>&1
for f in $files; do
  if [ "$2" = "--rollback" ]; then now=$(git show "$commit:$f" | tr -d '\r'); else now=$(tr -d '\r' < "$saved/$f"); fi
  [ "$now" = "$(tr -d '\r' < "$L/$f")" ] || { echo "refusing: live $f is not the expected version"; exit 1; }
  if [ "$2" = "--rollback" ]; then cp "$saved/$f" "$T/$f"; else git show "$commit:$f" > "$T/$f"; fi
done
shopify theme push --store dezrva-2z.myshopify.com --path "$T" --theme "$expected" --allow-live --nodelete $only 2>&1 | grep -iE "success|error" | head -2
echo "done: $files"
