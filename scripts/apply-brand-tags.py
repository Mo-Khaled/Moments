"""Adds the approved Arabic brand search tags (data/products/brand-tag-rows.json). DRY RUN unless --apply. Reads back
afterwards. usage: python scripts/apply-brand-tags.py (--only <tag> | --except <tag>) [--apply]
       python scripts/apply-brand-tags.py --rollback data/backups/brand-tags-added-<time>.json"""
import datetime
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def run(mutation, items):
    for i in range(0, len(items), 15):
        batch = items[i:i + 15]
        declarations = ', '.join(f'$id{n}: ID!, $t{n}: [String!]!' for n in range(len(batch)))
        parts = ' '.join(f'm{n}: {mutation}(id: $id{n}, tags: $t{n}) {{ userErrors {{ message }} }}' for n in range(len(batch)))
        variables = {}
        for n, (product, tag) in enumerate(batch):
            variables[f'id{n}'], variables[f't{n}'] = product, [tag]
        result = gql(f'mutation({declarations}) {{ {parts} }}', variables, mutation=True)
        for n in range(len(batch)):
            if result[f'm{n}']['userErrors']:
                print('ERR', batch[n], result[f'm{n}']['userErrors'])


def tags_of(ids):
    out = {}
    for i in range(0, len(ids), 25):
        for node in gql('query($ids: [ID!]!) { nodes(ids: $ids) { ... on Product { id tags } } }', {'ids': ids[i:i + 25]})['nodes']:
            out[node['id']] = node['tags']
    return out


if '--rollback' in sys.argv:
    run('tagsRemove', [tuple(x) for x in json.load(open(sys.argv[2], encoding='utf-8'))])
    print('removed')
    sys.exit()

rows = json.load(open(os.path.join(ROOT, 'data', 'products', 'brand-tag-rows.json'), encoding='utf-8'))
flag = '--only' if '--only' in sys.argv else '--except'
named = sys.argv[sys.argv.index(flag) + 1]
rows = [r for r in rows if (r['tag'] == named) == (flag == '--only')]
current = tags_of(sorted({i for r in rows for i in r['ids']}))
todo = [(i, r['tag']) for r in rows for i in r['ids'] if r['tag'] not in current.get(i, [])]
print(len(rows), 'tags', [(r['brand'], r['tag'], len(r['ids'])) for r in rows], '| to add', len(todo))
if '--apply' not in sys.argv:
    print('DRY RUN: nothing written.')
    sys.exit()
path = os.path.join(ROOT, 'data', 'backups', f'brand-tags-added-{datetime.datetime.now():%Y%m%d-%H%M%S}.json')
json.dump(todo, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
run('tagsAdd', todo)
after = tags_of(sorted({i for i, _ in todo}))
missing = [(i, t) for i, t in todo if t not in after.get(i, [])]
print('added', len(todo) - len(missing), 'missing after read-back', len(missing), missing[:5], '| rollback: python scripts/apply-brand-tags.py --rollback', path)
