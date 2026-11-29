"""Writes the "Product data only you can give" section of docs/needs-from-owner.md from data/products/gap-needs.json
(scripts/audit-products.py), grouped by what is missing, Best Sellers first. usage: python scripts/build-owner-needs.py"""
import collections
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
path = lambda *p: os.path.join(ROOT, *p)
needs = json.load(open(path('data', 'products', 'gap-needs.json'), encoding='utf-8'))
raw = json.load(open(path('data', 'products', 'audit-raw.json'), encoding='utf-8'))
P = {p['handle']: p for p in raw['products']}
best = [n['handle'] for n in gql('{ collectionByIdentifier(identifier: {handle: "best-sellers"}) { products(first: 100) { nodes { handle } } } }')['collectionByIdentifier']['products']['nodes']]
rank = {h: i for i, h in enumerate(best)}
# most important first: what the product page shows to every shopper, then discovery
GROUPS = [('Size', 'the line under the name', {'Size'}), ('Description', 'there is none', {'Description (English and Arabic)'}),
          ('Notes (top, heart, base)', 'the description has no labelled line for that level', {'Notes (top)', 'Notes (heart)', 'Notes (base)'}),
          ('Gender', 'not stated anywhere, or two places disagree', {'Gender'}), ('Moment', 'in no moment collection', {'Moment'}),
          ('Season', 'no source', {'Season'}), ('Day or night', 'no source', {'Day/night'}), ('Scent family', 'no source', {'Families'}),
          ('Arabic wording', 'a name I could not translate safely', None)]
known = set().union(*[g[2] for g in GROUPS if g[2]])


def sort_key(h):
    return (rank.get(h, 999), 0 if P[h].get('totalInventory', 0) > 0 else 1, P[h]['vendor'], h)


out = ['## Product data only you can give (2026-11-29)', '',
       f'{len({n[0] for n in needs})} active products still miss something that nothing in the store says. Send the values (or fix them in '
       'Shopify admin). Groups are in order of importance. Inside each group: **Best Sellers first** (in that collection\'s order, '
       'marked ★), then products in stock, then the rest. The store has a single order so far and I cannot read view counts, so '
       'Best Sellers is the only popularity ranking available.', '']
summary, bodies = [], []
for title, why, fields in GROUPS:
    items = collections.defaultdict(list)
    for handle, field, reason in needs:
        if (fields and field in fields) or (fields is None and field not in known):
            items[handle].append((field, reason))
    if not items:
        continue
    handles = sorted(items, key=sort_key)
    summary.append(f'| {title} | {len(handles)} | {sum(h in rank for h in handles)} |')
    bodies.append(f'\n### {title}: {len(handles)} products ({why})\n')
    for h in handles:
        detail = ''
        if title.startswith('Notes'):
            levels = [f.split('(')[1].strip(')') for f, _ in items[h]]
            detail = ': ' + ', '.join(levels) + (' (page shows one note list)' if 'note list shown' in items[h][0][1] else '')
        elif title in ('Size', 'Gender', 'Arabic wording'):
            detail = ': ' + '; '.join(f'{f} ({r})' if title == 'Arabic wording' else r for f, r in items[h])
        bodies.append(f"- [ ] {'★ ' if h in rank else ''}{P[h]['title']} (`{h}`){detail}")
out += ['| Missing | Products | Of them best sellers |', '|---|---|---|', *summary, *bodies, '']
doc_path = path('docs', 'needs-from-owner.md')
doc = open(doc_path, encoding='utf-8').read()
start = doc.find('## Product data only you can give')
if start >= 0:
    end = doc.find('\n## ', start + 5)
    doc = doc[:start] + (doc[end + 1:] if end >= 0 else '')
first = doc.find('\n## ')
doc = doc[:first + 1] + '\n'.join(out) + '\n' + doc[first + 1:]
open(doc_path, 'w', encoding='utf-8', newline='\n').write(doc)
print(len({n[0] for n in needs}), 'products')
print('\n'.join(summary))
