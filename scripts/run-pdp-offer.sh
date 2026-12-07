#!/usr/bin/env bash
# Runs the product page offer checks on staging, with the add-on setting filled in for the add-on test only and the
# staging settings restored afterwards (also when a check fails).
set -u
cd "$(dirname "$0")/.."
STORE=dezrva-2z.myshopify.com
THEME=$(bash scripts/theme-guard.sh) || exit 1   # the unpublished work copy; never the live theme
T=$(mktemp -d)
sleep "${1:-0}"
export MSYS_NO_PATHCONV=1
echo "=== cart"; node scripts/check-pdp-offer.mjs cart || exit 1
sleep 120
echo "=== layout"; node scripts/check-pdp-offer.mjs layout || exit 1
sleep 150
# only the add-on key is ever changed, each time on a copy pulled just before: app embeds and editor settings survive
addon() {
  shopify theme pull --store $STORE --theme $THEME --path "$T" --only config/settings_data.json >/dev/null 2>&1 || return 1
  python - "$T/config/settings_data.json" "$1" <<'PY' || return 1
import json, re, sys
p, action = sys.argv[1:3]
s = open(p, encoding='utf-8').read()
head = re.match(r'^\s*/\*.*?\*/\s*', s, flags=re.S)
head = head.group(0) if head else ''
j = json.loads(s[len(head):])
current = j['current'] if isinstance(j['current'], dict) else j['presets'][j['current']]
if action == 'set':
    current['moments_addon_products'] = ['moments-gift-bag']
else:
    current.pop('moments_addon_products', None)
open(p, 'w', encoding='utf-8').write(head + json.dumps(j, ensure_ascii=False, indent=2) + '\n')
PY
  shopify theme push --store $STORE --theme $THEME --nodelete --path "$T" --only config/settings_data.json 2>&1 | grep -iE "success|error" | head -1
}
restore() { addon remove && echo "staging add-on setting removed" || echo "WARNING: remove the add-on setting on staging by hand"; }
trap restore EXIT
addon set || exit 1
echo "=== addon"; node scripts/check-pdp-offer.mjs addon
