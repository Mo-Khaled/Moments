#!/usr/bin/env bash
# One prepared live push (run only after the owner's yes): pushes the files that were saved from live when it was
# prepared, as they are in the given commit. Refuses when the published theme is not the one in shopify.theme.toml, or
# when a live file is no longer the saved copy (JSON files are compared as data: the theme editor rewrites them).
#   bash scripts/push-set.sh <commit> <saved-live-folder>              push
#   bash scripts/push-set.sh <commit> <saved-live-folder> --rollback   put the saved files back (live must equal <commit>)
set -e
cd "$(dirname "$0")/.."
commit=$1; saved=$2
files=$(cd "$saved" && find . -type f | sed 's#^\./##' | sort)
expected=$(sed -n '/^\[environments.live\]/,/^\[/{s/^theme = "\([0-9]*\)"/\1/p}' shopify.theme.toml)
published=$(shopify theme list --store dezrva-2z.myshopify.com --role live --json | grep -o '"id": *[0-9]*' | grep -o '[0-9]*' | head -1)
[ "$published" = "$expected" ] || { echo "refusing: published #$published, toml #$expected"; exit 1; }
L=$(mktemp -d); T=$(mktemp -d); only=""
for f in $files; do only="$only --only $f"; mkdir -p "$T/$(dirname "$f")"; done
shopify theme pull --store dezrva-2z.myshopify.com --theme "$expected" --path "$L" $only >/dev/null 2>&1
COMMIT=$commit SAVED="$(cygpath -m "$saved")" LIVE="$(cygpath -m "$L")" OUT="$(cygpath -m "$T")" MODE="$3" python - $files <<'PY'
import json, os, re, subprocess, sys
env = os.environ
read = lambda root, f: open(os.path.join(env[root], f), 'rb').read()
committed = lambda f: subprocess.run(['git', 'show', f"{env['COMMIT']}:{f}"], capture_output=True, check=True).stdout


def same(a, b, f):
    if f.endswith('.json'):
        try:
            clean = lambda t: json.loads(re.sub(r'^\s*/\*.*?\*/', '', t.decode('utf-8').replace('\r\n', '\n'), flags=re.S))
            return clean(a) == clean(b)
        except ValueError:
            pass
    return a.replace(b'\r\n', b'\n').rstrip() == b.replace(b'\r\n', b'\n').rstrip()


back = env.get('MODE') == '--rollback'
for f in sys.argv[1:]:
    expected = committed(f) if back else read('SAVED', f)
    if not os.path.exists(os.path.join(env['LIVE'], f)) or not same(read('LIVE', f), expected, f):
        sys.exit(f'refusing: live {f} is not the expected version')
    open(os.path.join(env['OUT'], f), 'wb').write(read('SAVED', f) if back else committed(f))
PY
shopify theme push --store dezrva-2z.myshopify.com --path "$T" --theme "$expected" --allow-live --nodelete $only 2>&1 | grep -iE "success|error" | head -3
echo "done: $(echo $files | wc -w) files"
