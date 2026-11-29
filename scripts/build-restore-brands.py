"""Rows that put the Arabic brand names back (owner 2026-11-29): every field the Latin brand batch changed returns to
what it said before, including the later brand and menu fixes of the same day; the moment names stay as they are. Image
descriptions that were built from a Latin product title get the Arabic one. Writes nothing to the store.
-> data/translations/brands-restore.json and docs/dry-runs/brands-restore.md; apply with scripts/apply-rows.py"""
import glob
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding='utf-8'))
backups = lambda name: [load(f) for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'backups', f'rows-before-{name}-*.json')))]

original, current = {}, {}
for batch in backups('brands-latin'):
    for r in batch:
        original.setdefault((r['id'], r['key']), r['old'])
for r in load('data', 'translations', 'brands-latin.json'):
    current[(r['id'], r['key'])] = r['new']
later = {(r['id'], r['key']): r for r in load('data', 'translations', 'names-1129.json')}
for batch in backups('names-1129'):
    for r in batch:
        row = later[(r['id'], r['key'])]
        if row['group'] != 'moment':
            original.setdefault((r['id'], r['key']), r['old'])
            current[(r['id'], r['key'])] = row['new']
rows = [{'group': 'brand', 'id': i, 'key': k, 'old': current[(i, k)], 'new': v} for (i, k), v in original.items() if current.get((i, k)) not in (None, v)]

# image descriptions: the ones written from a Latin product title
titles = {r['id']: r for r in rows if '/Product/' in r['id'] and r['key'] == 'title'}
alt = load('data', 'translations', 'alt-ar.json')
by_latin = {r['old']: r['new'] for r in titles.values()}
for a in alt:
    for latin_title, arabic_title in by_latin.items():
        if a['new'] == latin_title or a['new'].startswith(latin_title + ' - '):
            rows.append({'group': 'alt', 'id': a['id'], 'key': 'alt', 'old': a['new'], 'new': arabic_title + a['new'][len(latin_title):]})
            break

json.dump(rows, open(os.path.join(ROOT, 'data', 'translations', 'brands-restore.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def around(old, new):
    n = min(len(old), len(new))
    at = next((i for i in range(n) if old[i] != new[i]), n)
    cut = lambda v: re.sub(r'\s+', ' ', re.sub(r'<[^>]*>?', ' ', v[max(0, at - 30):at + 55])).replace('|', '/').strip()
    return cut(old), cut(new)


counts = {}
for r in rows:
    kind = r['id'].split('/')[-2]
    counts[(r['group'], kind, r['key'].split('.')[0])] = counts.get((r['group'], kind, r['key'].split('.')[0]), 0) + 1
with open(os.path.join(ROOT, 'docs', 'dry-runs', 'brands-restore.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(f'# Arabic brand names restored: dry run\n\n{len(rows)} Arabic fields return to their earlier text.\n\n| Where | Field | Rows |\n|---|---|---|\n')
    for (g, t, k), c in sorted(counts.items()):
        f.write(f'| {t} | {k} | {c} |\n')
    f.write('\n| Where | Field | Now (part) | Restored (part) |\n|---|---|---|---|\n')
    for r in rows:
        o, n = around(r['old'], r['new'])
        f.write(f"| {'/'.join(r['id'].split('/')[-2:])[:50]} | {r['key'][:40]} | {o} | {n} |\n")
print(len(rows), counts)
for t in ('LINK', 'COLLECTION', 'Product', 'Collection', 'Link', 'MediaImage'):
    sample = [r for r in rows if f'/{t}/' in r['id']][:3]
    for r in sample:
        print(t, r['key'], '|', *around(r['old'], r['new']), sep=' ')
