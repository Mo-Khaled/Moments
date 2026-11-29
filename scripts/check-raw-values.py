"""No product may show a raw stored value. Scans every product (any status) in data/products/audit-raw.json: field values
and their Arabic, titles and descriptions, for JSON objects/lists in a shown field and for HTML entities that would show
as text. Read only. usage: python scripts/check-raw-values.py"""
import html
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
raw = json.load(open(os.path.join(ROOT, 'data', 'products', 'audit-raw.json'), encoding='utf-8'))
T = raw['translations']
JSONISH = re.compile(r'\{\s*"(value|unit)"|"unit"\s*:|^\s*[\[{]"')
found, entities, shown = [], [], 0
for p in raw['products']:
    values = []
    for m in p['metafields']['nodes']:
        # the fields the theme prints as text (list-type filter fields are real lists, read as lists)
        if m['namespace'] == 'custom' and not m['type'].startswith('list.'):
            values.append((f"custom.{m['key']}", m['value']))
            values.append((f"custom.{m['key']} (Arabic)", T.get(m['id'], {}).get('ar', {}).get('value', {}).get('value', '')))
    for key in ('title', 'body_html'):
        values.append((f'{key} (Arabic)', T.get(p['id'], {}).get('ar', {}).get(key, {}).get('value', '')))
    values += [('title', p['title']), ('description', p['descriptionHtml'])] + [('tag', t) for t in p['tags']]
    for field, v in values:
        if not v:
            continue
        shown += 1
        text = html.unescape(re.sub(r'<[^>]+>', ' ', v))
        if JSONISH.search(text):
            found.append((p['status'], p['handle'], field, text[:70]))
        m = re.search(r'&(amp|quot|nbsp|lt|gt|#\d+);', text)
        if m:
            entities.append((p['status'], p['handle'], field, text[max(0, m.start() - 20):m.end() + 20].strip()))
print('checked', len(raw['products']), 'products,', shown, 'values')
print('raw JSON values:', len(found))
for f in found:
    print('  ', f)
print('entities that show as text:', len(entities), 'in', len({e[1] for e in entities}), 'products')
for e in entities[:25]:
    print('  ', e)
