#!/usr/bin/env bash
# Pushes SPECIFIC files to the unpublished work copy of V2 (environment "work" in shopify.theme.toml), never to the live
# theme: scripts/theme-guard.sh refuses the published theme (owner rule 2026-12-05). --only is required.
# Refuses when the work copy's file is no longer the repo's version at <base> (default HEAD): it was changed in the theme
# editor or by someone else, or the repo is behind. Pull it, merge, commit, then push. JSON files are compared as data.
#   bash scripts/push.sh --only sections/hero.liquid --only locales/en.default.json
#   bash scripts/push.sh --base <commit> --only <file> ...
set -e
cd "$(dirname "$0")/.."
STORE=dezrva-2z.myshopify.com
base=HEAD
if [ "$1" = "--base" ]; then base=$2; shift 2; fi
case " $* " in *" --only "*) ;; *) echo "refusing: pass --only <file> (never push a whole theme)"; exit 1;; esac
THEME=$(bash scripts/theme-guard.sh) || exit 1
files=(); prev=""; for a in "$@"; do [ "$prev" = "--only" ] && files+=("$a"); prev=$a; done
TMP=$(mktemp -d)
shopify theme pull --store "$STORE" --theme "$THEME" --path "$(cygpath -w "$TMP")" --nodelete "$@" >/dev/null 2>&1
BASE=$base TMPD="$(cygpath -w "$TMP")" python - "${files[@]}" <<'PY'
import json, os, re, subprocess, sys
bad = []
strip = lambda t: re.sub(r'^\s*/\*.*?\*/', '', t.replace('\r\n', '\n'), flags=re.S).strip()
for f in sys.argv[1:]:
    old = subprocess.run(['git', 'show', f"{os.environ['BASE']}:{f}"], capture_output=True)
    path = os.path.join(os.environ['TMPD'], f)
    if old.returncode:
        if os.path.exists(path): bad.append(f + ' (the copy has it, the repo does not)')
        continue
    if not os.path.exists(path): bad.append(f + ' (missing on the copy)'); continue
    a, b = old.stdout.decode('utf-8'), open(path, encoding='utf-8').read()
    try:
        same = json.loads(strip(a)) == json.loads(strip(b)) if f.endswith('.json') else a.replace('\r\n', '\n').rstrip() == b.replace('\r\n', '\n').rstrip()
    except ValueError:
        same = False
    if not same: bad.append(f)
if bad:
    sys.exit('refusing: the work copy differs from the repo, nothing pushed: ' + ', '.join(bad))
PY
bash scripts/check-traces.sh
shopify theme push --store "$STORE" --theme "$THEME" --nodelete "$@" 2>&1 | grep -iE "success|error|warning|pushed" | head -8
