"""Read-only: facts about products matching a title, and the orders that contain them (within the days the app can read).
usage: python scripts/product-info.py <title words>"""
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
words = ' '.join(sys.argv[1:])
found = gql('query($q: String) { products(first: 10, query: $q) { nodes { id handle title vendor productType status createdAt updatedAt totalInventory tags templateSuffix '
            'media(first: 5) { nodes { alt mediaContentType preview { image { url width height } } } } collections(first: 20) { nodes { handle } } '
            'variants(first: 10) { nodes { title sku barcode price inventoryQuantity } } } } }', {'q': f'title:*{words}*'})['products']['nodes']
print(json.dumps(found, ensure_ascii=False, indent=1))
ids = {p['id'] for p in found}
orders, after, seen, oldest = [], None, 0, None
while True:
    d = gql('query($a: String) { orders(first: 50, after: $a, sortKey: CREATED_AT, reverse: true) { pageInfo { hasNextPage endCursor } nodes { name createdAt cancelledAt displayFinancialStatus displayFulfillmentStatus test '
            'lineItems(first: 30) { nodes { quantity product { id } } } } } }', {'a': after})['orders']
    for o in d['nodes']:
        seen += 1
        oldest = o['createdAt']
        quantity = sum(l['quantity'] for l in o['lineItems']['nodes'] if (l.get('product') or {}).get('id') in ids)
        if quantity:
            orders.append({k: o[k] for k in ('name', 'createdAt', 'cancelledAt', 'displayFinancialStatus', 'displayFulfillmentStatus', 'test')} | {'quantity': quantity})
    if not d['pageInfo']['hasNextPage']:
        break
    after = d['pageInfo']['endCursor']
print('orders read:', seen, '| oldest:', oldest, '| containing it:', json.dumps(orders, indent=1))
