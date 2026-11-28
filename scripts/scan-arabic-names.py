"""Read-only scan of the store's Arabic translations: every text naming a moment (to compare with the glossary) and every
text still writing a brand in Arabic. -> data/translations/names-scan.json
Saved after each type; delete the file for a fresh scan. usage: python scripts/scan-arabic-names.py"""
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TYPES = ['COLLECTION', 'LINK', 'MENU', 'PAGE', 'METAOBJECT', 'FILTER', 'SHOP', 'ONLINE_STORE_THEME_JSON_TEMPLATE',
         'ONLINE_STORE_THEME_SETTINGS_DATA_SECTIONS', 'ONLINE_STORE_THEME_SECTION_GROUP', 'ONLINE_STORE_THEME_LOCALE_CONTENT', 'PRODUCT', 'PRODUCT_OPTION_VALUE', 'METAFIELD']
Q = '''query($t: TranslatableResourceType!, $a: String) { translatableResources(resourceType: $t, first: 100, after: $a) {
  pageInfo { hasNextPage endCursor } nodes { resourceId translatableContent { key value digest } translations(locale: "ar") { key value } } } }'''
SAVE = os.path.join(ROOT, 'data', 'translations', 'names-scan.json')
out = json.load(open(SAVE, encoding='utf-8')) if os.path.exists(SAVE) else {}
for kind in TYPES:
    if kind in out:
        continue
    nodes, after = [], None
    try:
        while True:
            d = gql(Q, {'t': kind, 'a': after})['translatableResources']
            nodes += d['nodes']
            if not d['pageInfo']['hasNextPage']:
                break
            after = d['pageInfo']['endCursor']
    except RuntimeError as e:
        print(kind, 'not read:', str(e)[:200])
        continue
    out[kind] = nodes
    json.dump(out, open(SAVE, 'w', encoding='utf-8'), ensure_ascii=False)
    print(kind, len(nodes), flush=True)
