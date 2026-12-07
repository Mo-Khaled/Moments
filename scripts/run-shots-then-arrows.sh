#!/usr/bin/env bash
# Waits out the rate limit, resumes the review screenshots, then: note card "before" shots, checks that staging's copies of
# the arrow files have no editor changes, pushes them to staging, "after" shots. Stops at the first failure.
set -e
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
FILES="snippets/note-card.liquid sections/moments-notes.liquid locales/ar.json locales/en.default.json"
sleep "${1:-1800}"
echo "== review shots"; node scripts/review-shots.mjs | cut -c1-200
echo "== arrow before"; sleep 20; node scripts/check-note-arrow.mjs before
echo "== staging compare"
TMP=$(mktemp -d)
args=(); for f in $FILES; do args+=(--only "$f"); done
shopify theme pull --store dezrva-2z.myshopify.com --theme "$(bash scripts/theme-guard.sh)" --path "$(cygpath -w "$TMP")" "${args[@]}" >/dev/null
for f in $FILES; do
  if ! diff -q --strip-trailing-cr <(git show "182a681:$f") "$TMP/$f" >/dev/null; then echo "staging differs from the repo: $f (not pushed)"; exit 3; fi
done
shopify theme push --store dezrva-2z.myshopify.com --theme "$(bash scripts/theme-guard.sh)" --nodelete "${args[@]}"
echo "== arrow after"; sleep 30; node scripts/check-note-arrow.mjs after
echo "== done"
