#!/usr/bin/env bash
# Pushes the given theme files to staging only if staging's copies still equal <base commit> (no theme-editor changes
# would be lost). JSON files are compared as data. usage: bash scripts/push-staging.sh <base commit> <file>...
set -e
cd "$(dirname "$0")/.."
base=$1; shift
# staging since 2026-11-29: the old staging theme #162401091775 was published, so it is the live theme now
STAGING=162732081343
role=$(shopify theme info --store dezrva-2z.myshopify.com --theme "$STAGING" --json | grep -o '"role": *"[a-z]*"' | grep -o '[a-z]*"$' | tr -d '"')
[ "$role" = "unpublished" ] || { echo "refusing: theme #$STAGING is '$role', not an unpublished staging theme"; exit 1; }
TMP=$(mktemp -d)
args=(); for f in "$@"; do args+=(--only "$f"); done
shopify theme pull --store dezrva-2z.myshopify.com --theme "$STAGING" --path "$(cygpath -w "$TMP")" --nodelete "${args[@]}" >/dev/null 2>&1
BASE=$base TMPD="$(cygpath -w "$TMP")" python - "$@" <<'PY'
import json, os, re, subprocess, sys
bad = []
for f in sys.argv[1:]:
    old = subprocess.run(['git', 'show', f"{os.environ['BASE']}:{f}"], capture_output=True)
    path = os.path.join(os.environ['TMPD'], f)
    if old.returncode:
        if os.path.exists(path): bad.append(f)
        continue
    if not os.path.exists(path): bad.append(f); continue
    a, b = old.stdout.decode('utf-8'), open(path, encoding='utf-8').read()
    strip = lambda t: re.sub(r'^\s*/\*.*?\*/', '', t.replace('\r\n', '\n'), flags=re.S).strip()
    same = json.loads(strip(a)) == json.loads(strip(b)) if f.endswith('.json') else a.replace('\r\n', '\n').rstrip() == b.replace('\r\n', '\n').rstrip()
    if not same: bad.append(f)
if bad:
    sys.exit('staging differs from the repo, nothing pushed: ' + ', '.join(bad))
PY
shopify theme push --store dezrva-2z.myshopify.com --theme "$STAGING" --nodelete "${args[@]}" 2>&1 | grep -iE "success|error|warning|pushed" | head -8
