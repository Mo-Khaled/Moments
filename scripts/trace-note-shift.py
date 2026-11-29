"""Read only. How did some Arabic note names come to sit next to the wrong English note? Compares, for every note field,
the saved snapshots: 2026-11-06 (product export + translation export), 2026-11-20 (pyramid backup), 2026-11-28
(translation backup) and now (with the store's own change times).
usage: python scripts/trace-note-shift.py"""
import collections
import csv
import glob
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
path = lambda *p: os.path.join(ROOT, *p)
NOTE = re.compile(r'(top|heart|base)_notes_\d')
csv.field_size_limit(10 ** 9)

raw = json.load(open(path('data', 'products', 'audit-raw.json'), encoding='utf-8'))
now = {}
for p in raw['products']:
    for m in p['metafields']['nodes']:
        if m['namespace'] == 'custom' and NOTE.fullmatch(m['key']):
            a = raw['translations'].get(m['id'], {}).get('ar', {}).get('value', {})
            now[m['id']] = {'handle': p['handle'], 'status': p['status'], 'key': m['key'], 'en': m['value'], 'ar': a.get('value', ''), 'outdated': a.get('outdated')}

nov6 = {}
for r in csv.DictReader(open(path('data', 'backups', 'translations-ar-2026-11-06.csv'), encoding='utf-8-sig')):
    if r['Type'] == 'METAFIELD':
        nov6['gid://shopify/Metafield/' + r['Identification'].lstrip("'")] = (r['Default content'], r['Translated content'])
export = collections.defaultdict(dict)
for r in csv.DictReader(open(path('data', 'backups', 'products_export-2026-11-06.csv'), encoding='utf-8-sig')):
    for column, v in r.items():
        m = re.search(r'product\.metafields\.custom\.((top|heart|base)_notes_\d)', column or '')
        if m and v:
            export[r['Handle']][m.group(1)] = v
nov28_file = path('data', 'backups', 'translations-2026-11-28', 'METAFIELD.json')
nov28 = json.load(open(nov28_file, encoding='utf-8'))
print('2026-11-06 translation rows', len(nov6), '| 2026-11-28 backup shape', type(nov28).__name__, str(nov28[0] if isinstance(nov28, list) else list(nov28.items())[:1])[:300])

# rows whose Arabic means a different note: the store's usual Arabic for this English differs, and this Arabic usually belongs to another note
by_en, by_ar = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
for r in now.values():
    if r['ar']:
        by_en[r['en'].strip().lower()][r['ar'].strip()] += 1
        by_ar[r['ar'].strip()][r['en'].strip().lower()] += 1
bad = {i: r for i, r in now.items() if r['ar'] and r['ar'].strip() != by_en[r['en'].strip().lower()].most_common(1)[0][0]
       and by_en[r['en'].strip().lower()][r['ar'].strip()] <= 2 and by_ar[r['ar'].strip()].most_common(1)[0][0] != r['en'].strip().lower()
       and by_ar[r['ar'].strip()].most_common(1)[0][1] >= 5}
print('rows that look wrong', len(bad), 'on', len({r['handle'] for r in bad.values()}), 'products')
times = {}
ids = list(bad)
for k in range(0, len(ids), 25):
    d = gql('query($ids: [ID!]!) { nodes(ids: $ids) { ... on Metafield { id createdAt updatedAt } } translatableResourcesByIds(first: 25, resourceIds: $ids) '
            '{ nodes { resourceId translations(locale: "ar") { key updatedAt outdated } } } }', {'ids': ids[k:k + 25]})
    for n in d['nodes']:
        if n:
            times[n['id']] = {'created': n['createdAt'], 'updated': n['updatedAt']}
    for n in d['translatableResourcesByIds']['nodes']:
        for t in n['translations']:
            times.setdefault(n['resourceId'], {})['translated'] = t['updatedAt']
per = collections.defaultdict(list)
for i, r in sorted(bad.items(), key=lambda x: (x[1]['handle'], x[1]['key'])):
    per[r['handle']].append(i)
for handle, items in per.items():
    print('\n##', handle)
    for i in items:
        r, t = now[i], times.get(i, {})
        old = nov6.get(i)
        print(f"  {r['key']:14} now EN {r['en']!r} AR {r['ar']!r} | created {t.get('created', '')[:16]} changed {t.get('updated', '')[:16]} translated {t.get('translated', '')[:16]}"
              f" | 11-06 field export {export.get(handle, {}).get(r['key'])!r} translation {old}")
json.dump({i: dict(now[i], **times.get(i, {}), nov6=nov6.get(i)) for i in bad}, open(path('data', 'products', 'note-shift-trace.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
