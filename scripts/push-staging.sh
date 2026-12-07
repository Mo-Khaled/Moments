#!/usr/bin/env bash
# Kept for old notes: the staging theme is now the unpublished work copy of V2 (shopify.theme.toml, environment "work").
#   bash scripts/push-staging.sh <base commit> <file>...   (same as scripts/push.sh --base <commit> --only <file>...)
set -e
cd "$(dirname "$0")/.."
base=$1; shift
args=(); for f in "$@"; do args+=(--only "$f"); done
bash scripts/push.sh --base "$base" "${args[@]}"
