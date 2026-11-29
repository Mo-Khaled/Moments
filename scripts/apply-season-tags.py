"""Shopify treats "season-summer" and "season:Summer" as one tag, so adding the second form to a product that has the
first changes nothing, and the product page (which reads "season:") shows no season. For the approved season rows this
replaces the old spelling with the page's spelling: same tag to Shopify, so collection membership does not change.
DRY RUN unless --apply. usage: python scripts/apply-season-tags.py [--apply] | --rollback <backup>"""
import datetime
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
handleize = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
REMOVE = 'mutation($id: ID!, $t: [String!]!) { tagsRemove(id: $id, tags: $t) { userErrors { message } } }'
ADD = 'mutation($id: ID!, $t: [String!]!) { tagsAdd(id: $id, tags: $t) { userErrors { message } } }'
COUNTS = '{ ' + ' '.join(f'c{i}: collectionByIdentifier(identifier: {{handle: "{h}"}}) {{ productsCount {{ count }} }}' for i, h in enumerate(
    ['summer-fragrances', 'winter-fragrances', 'scent-summer', 'scent-winter', 'winter-moment'])) + ' }'


def swap(product, old, new):
    for mutation, tag in ((REMOVE, old), (ADD, new)):
        result = gql(mutation, {'id': product, 't': [tag]}, mutation=True)
        errors = next(iter(result.values()))['userErrors']
        if errors:
            raise RuntimeError((product, tag, errors))


if '--rollback' in sys.argv:
    for b in json.load(open(sys.argv[2], encoding='utf-8')):
        swap(b['id'], b['new'], b['old'])
    print('restored')
    sys.exit()

rows = [r for r in json.load(open(os.path.join(ROOT, 'data', 'products', 'gap-rows.json'), encoding='utf-8')) if r['kind'] == 'tag' and r['field'] == 'season']
ids = sorted({r['id'] for r in rows})
tags = {}
for i in range(0, len(ids), 15):
    for n in gql('query($ids: [ID!]!) { nodes(ids: $ids) { ... on Product { id tags } } }', {'ids': ids[i:i + 15]})['nodes']:
        tags[n['id']] = n['tags']
plan, other = [], []
for r in rows:
    have = tags[r['id']]
    if r['proposed'] in have:
        continue
    old = [t for t in have if handleize(t) == handleize(r['proposed'])]
    if old:
        plan.append({'id': r['id'], 'handle': r['handle'], 'old': old[0], 'new': r['proposed']})
    else:
        other.append((r['handle'], r['proposed'], [t for t in have if 'season' in t.lower()]))
conflicts = [(r['handle'], r['proposed'], [t for t in tags[r['id']] if t.lower().startswith('season') and handleize(t) != handleize(r['proposed'])]) for r in rows]
conflicts = [c for c in conflicts if c[2]]
print(len(plan), 'to respell; unexplained', other[:10], '; products that also carry another season', conflicts[:20])
print('collection counts before', {k: v['productsCount']['count'] for k, v in gql(COUNTS).items()})
if '--apply' not in sys.argv:
    print('DRY RUN: nothing written.')
    sys.exit()
path = os.path.join(ROOT, 'data', 'backups', f'season-tags-before-{datetime.datetime.now():%Y%m%d-%H%M%S}.json')
json.dump(plan, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for p in plan:
    swap(p['id'], p['old'], p['new'])
print('done', len(plan), '| rollback: python scripts/apply-season-tags.py --rollback', path)
print('collection counts after', {k: v['productsCount']['count'] for k, v in gql(COUNTS).items()})
