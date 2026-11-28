"""Rows for the 2026-11-29 name fixes, from the names scan (scripts/scan-arabic-names.py); writes nothing to the store.
1. the six moments' collection titles follow the glossary, 2. five menu links lose the doubled «عطور», 3. brands still
written in Arabic (collections, theme template texts, products) become Latin.
-> data/translations/names-1129.json and docs/dry-runs/names-1129.md; apply with scripts/apply-rows.py"""
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
scan = json.load(open(os.path.join(ROOT, 'data', 'translations', 'names-scan.json'), encoding='utf-8'))
rows = []


def add(group, kind, node, key, old, new):
    if new != old:
        rows.append({'group': group, 'type': kind, 'id': node['resourceId'], 'key': key, 'old': old, 'new': new})


MOMENTS = {'لحظات منعشة': 'لحظات فريش', 'لحظات الحب': 'لحظات حب', 'لحظات المساء': 'لحظات سهر', 'لحظات الهدايا': 'لحظات تهادي', 'لحظات العناية بالذات': 'لحظات لنفسك'}
for kind in ('COLLECTION', 'LINK'):
    for node in scan[kind]:
        english = {c['key']: c['value'] or '' for c in node['translatableContent']}
        for t in node['translations']:
            new = t['value']
            if t['key'] in ('title', 'meta_title') and 'Moment' in english.get('title', ''):
                for old_name, name in MOMENTS.items():
                    new = new.replace(old_name, name)
                add('moment', kind, node, t['key'], t['value'], new)
for node in scan['LINK']:
    for t in node['translations']:
        add('menu', 'LINK', node, t['key'], t['value'], re.sub(r'^عطور (?=[A-Z][A-Z &]*PERFUMES$)', '', t['value']))

# brand spellings, longest first; each is replaced only in the fields listed for it, so ordinary words stay Arabic
BRANDS = [('عطور رصاصي', 'RASASI PERFUMES'), ('رصاصي', 'RASASI'), ('أفنان', 'AFNAN'), ('عساف', 'ASSAF'), ('إبراق', 'IBRAQ'), ('خدلج', 'KHADLAJ'),
          ('نبيل', 'NABEEL'), ('والماس', 'و ALMAS'), ('لطافة', 'LATTAFA'), ('أصداف', 'ASDAF')]


def latin(value):
    for form, name in BRANDS:
        value = re.sub(r'(?<![؀-ۿ])(و?)' + form + r'(?![؀-ۿ])', lambda m: (m.group(1) + ' ' if m.group(1) else '') + name, value)
    return value


def brand_field(kind, english, key, value):
    """The fields the scan reported as carrying a brand: only these are rewritten."""
    if kind == 'COLLECTION':
        return key in ('title', 'meta_title') and any(f in value for f, _ in BRANDS) or key == 'body_html' and 'خدلج' in value
    if kind == 'ONLINE_STORE_THEME_JSON_TEMPLATE':
        return any(f in value for f in ('خدلج', 'أصداف'))
    vendor_words = ('AFNAN', 'ASSAF', 'IBRAQ', 'LATTAFA', 'ASDAF', 'RASASI')
    all_english = ' '.join(english.values()).upper()
    if key == 'meta_title':
        return ('رصاصي' in value and 'RASASI' in all_english) or ('أصداف' in value and 'ASDAF' in all_english)
    if key in ('title', 'body_html', 'meta_description'):
        return any(re.search(r'(من|عطور|هدايا|حقيبة هدايا) (' + f + r')(?![؀-ۿ])', value) for f in ('أفنان', 'عساف', 'إبراق', 'لطافة')) and any(w in all_english for w in vendor_words)
    return False


for kind in ('COLLECTION', 'ONLINE_STORE_THEME_JSON_TEMPLATE', 'PRODUCT'):
    for node in scan[kind]:
        english = {c['key']: c['value'] or '' for c in node['translatableContent']}
        for t in node['translations']:
            if t['value'] and brand_field(kind, english, t['key'], t['value']) and not any(r['id'] == node['resourceId'] and r['key'] == t['key'] for r in rows):
                add('brand', kind, node, t['key'], t['value'], latin(t['value']))

json.dump(rows, open(os.path.join(ROOT, 'data', 'translations', 'names-1129.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def around(old, new):
    a = next(i for i in range(min(len(old), len(new)) + 1) if i == min(len(old), len(new)) or old[i] != new[i])
    cut = lambda v: re.sub(r'\s+', ' ', re.sub(r'<[^>]*>?', ' ', v[max(0, a - 35):a + 55])).replace('|', '/').strip()
    return cut(old), cut(new)


with open(os.path.join(ROOT, 'docs', 'dry-runs', 'names-1129.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(f'# Moment names, menu links and brand names (2026-11-29)\n\n{len(rows)} Arabic fields.\n\n| Group | Where | Field | Old (part) | New (part) |\n|---|---|---|---|---|\n')
    for r in rows:
        o, n = around(r['old'], r['new'])
        f.write(f"| {r['group']} | {r['type']} {r['id'].split('/')[-1][:45]} | {r['key'][:40]} | {o} | {n} |\n")
counts = {}
for r in rows:
    counts[(r['group'], r['type'], r['key'].split('.')[0])] = counts.get((r['group'], r['type'], r['key'].split('.')[0]), 0) + 1
print(len(rows), counts)
