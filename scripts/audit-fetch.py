"""Read-only: every product with the fields the product page shows, plus the Arabic translations.
usage: python scripts/audit-fetch.py   -> data/products/audit-raw.json"""
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

PRODUCTS = ('query($a: String) { products(first: 25, after: $a) { pageInfo { hasNextPage endCursor } nodes { '
            'id handle title vendor productType status publishedAt tags descriptionHtml templateSuffix totalInventory '
            'collections(first: 40) { nodes { handle } } variants(first: 10) { nodes { title } } '
            'metafields(first: 80) { nodes { id namespace key type value } } } } }')
TRANSLATIONS = ('query($a: String, $t: TranslatableResourceType!) { translatableResources(first: 50, after: $a, resourceType: $t) { '
                'pageInfo { hasNextPage endCursor } nodes { resourceId translatableContent { key digest value } '
                'translations(locale: "ar") { key value outdated } } } }')


def pages(query, root, variables=None):
    after = None
    while True:
        d = gql(query, dict(variables or {}, a=after))[root]
        yield from d['nodes']
        if not d['pageInfo']['hasNextPage']:
            return
        after = d['pageInfo']['endCursor']


products = []
for p in pages(PRODUCTS, 'products'):
    products.append(p)
    if len(products) % 100 == 0:
        print('products', len(products), flush=True)
print('products', len(products), flush=True)
translations = {}
for kind in ('PRODUCT', 'METAFIELD'):
    n = 0
    for r in pages(TRANSLATIONS, 'translatableResources', {'t': kind}):
        translations[r['resourceId']] = {
            'content': {c['key']: {'digest': c['digest'], 'value': c['value']} for c in r['translatableContent']},
            'ar': {t['key']: {'value': t['value'], 'outdated': t['outdated']} for t in r['translations']},
        }
        n += 1
        if n % 500 == 0:
            print(kind, n, flush=True)
    print(kind, n, flush=True)
path = os.path.join(ROOT, 'data', 'products', 'audit-raw.json')
json.dump({'products': products, 'translations': translations}, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
print('saved', path)
