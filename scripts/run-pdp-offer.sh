#!/usr/bin/env bash
# Runs the product page offer checks on staging, with the add-on setting filled in for the add-on test only and the
# staging settings restored afterwards (also when a check fails).
set -u
cd "$(dirname "$0")/.."
STORE=dezrva-2z.myshopify.com; THEME=162401091775
T=$(mktemp -d)
sleep "${1:-0}"
export MSYS_NO_PATHCONV=1
echo "=== cart"; node scripts/check-pdp-offer.mjs cart || exit 1
sleep 120
echo "=== layout"; node scripts/check-pdp-offer.mjs layout || exit 1
sleep 150
shopify theme pull --store $STORE --theme $THEME --path "$T" --only config/settings_data.json >/dev/null 2>&1
cp "$T/config/settings_data.json" "$T/original.json"
restore() { cp "$T/original.json" "$T/config/settings_data.json"; shopify theme push --store $STORE --theme $THEME --nodelete --path "$T" --only config/settings_data.json 2>&1 | grep -iE "success|error" | head -1; echo "staging settings restored"; }
trap restore EXIT
python - "$T/config/settings_data.json" <<'PY'
import json, re, sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
head = re.match(r'^\s*/\*.*?\*/\s*', s, flags=re.S)
head = head.group(0) if head else ''
j = json.loads(s[len(head):])
current = j['current'] if isinstance(j['current'], dict) else j['presets'][j['current']]
current['moments_addon_products'] = ['afnan-gift-bag', 'afnan-orange-gift-bag']
open(p, 'w', encoding='utf-8').write(head + json.dumps(j, ensure_ascii=False, indent=2) + '\n')
PY
shopify theme push --store $STORE --theme $THEME --nodelete --path "$T" --only config/settings_data.json 2>&1 | grep -iE "success|error" | head -1
echo "=== addon"; node scripts/check-pdp-offer.mjs addon
