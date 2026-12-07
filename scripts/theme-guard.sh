#!/usr/bin/env bash
# Prints the work theme's id (environment "work" in shopify.theme.toml) and stops every caller that would write to the
# published theme. Owner rule 2026-12-05: the live theme "MOMENTS — V2" #162968961215 is the partner's work and the
# source of truth; nothing is ever pushed, edited or published on it, not even one file. Website work goes to an
# unpublished copy only. If something can only be fixed on the live theme: stop and tell the owner.
#   THEME=$(bash scripts/theme-guard.sh) || exit 1           the work theme, checked
#   bash scripts/theme-guard.sh <id>                          checks another theme id the same way
set -e
cd "$(dirname "$0")/.."
STORE=dezrva-2z.myshopify.com
NEVER=162968961215
id=${1:-$(sed -n '/^\[environments.work\]/,/^\[/{s/^theme = "\([0-9]*\)"/\1/p}' shopify.theme.toml)}
[ -n "$id" ] || { echo "refusing: no [environments.work] theme in shopify.theme.toml" >&2; exit 1; }
[ "$id" != "$NEVER" ] || { echo "refusing: #$id is the live theme MOMENTS — V2 (never written to)" >&2; exit 1; }
published=$(shopify theme list --store "$STORE" --role live --json | grep -o '"id": *[0-9]*' | grep -o '[0-9]*' | head -1)
[ -n "$published" ] || { echo "refusing: could not read the published theme" >&2; exit 1; }
[ "$id" != "$published" ] || { echo "refusing: #$id is the published theme" >&2; exit 1; }
role=$(shopify theme list --store "$STORE" --json | python -c "import json,sys; print(next((t['role'] for t in json.load(sys.stdin) if str(t['id'])=='$id'),'missing'))")
[ "$role" = "unpublished" ] || { echo "refusing: #$id is '$role', not an unpublished theme" >&2; exit 1; }
echo "$id"
