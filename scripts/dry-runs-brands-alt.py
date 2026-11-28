"""Builds two dry runs from the translation backup and the live product list; writes nothing to the store.
1. Brand names in Latin letters (owner 2026-11-28): Arabic translations where the product's own brand is written in
   Arabic, plus brand menu links and brand collection titles. Only the product's own brand is replaced, and for words
   that are also ordinary Arabic words only where the sentence names a brand («من X», «— X», or the whole value).
2. Arabic alt text for images without it, from each product's Arabic name.
-> data/translations/brands-latin.json, data/translations/alt-ar.json, docs/dry-runs/brands-latin.md,
   docs/dry-runs/alt-text.md, docs/search-synonyms.md
usage: python scripts/dry-runs-brands-alt.py"""
import glob
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BACKUP = sorted(p for p in glob.glob(os.path.join(ROOT, 'data', 'backups', 'translations-*')) if os.path.isdir(p))[-1]
load = lambda n: json.load(open(os.path.join(BACKUP, n + '.json'), encoding='utf-8'))

# brand as written on the site (Latin) -> the Arabic spellings found in the store
BRANDS = {
    'AFNAN': ['أفنان', 'افنان'], 'AJMAL': ['أجمل', 'اجمل'], 'ALMAS PERFUMES': ['عطور ألماس', 'عطور الماس', 'ألماس'],
    'AMARAH PERFUMES': ['عطور أمارة', 'أمارة'], 'ARABIYAT SUGAR': ['عربيات شوجر', 'عربيات سكر'], 'ARABIYAT PRESTIGE': ['عربيات بريستيج'],
    'ARMAF': ['أرماف', 'ارماف'], 'ASDAF': ['أصداف', 'أسداف', 'اصداف'], 'ASSAF': ['عساف'], 'AL EZZ FOR OUD': ['العز للعود'],
    'BANAFA FOR OUD': ['بنافع للعود', 'بنافة للعود'], 'DKHOON EMIRATES': ['دخون الإمارات', 'دخون الامارات'], 'FAAN': ['فان', 'فأن'],
    'FRENCH AVENUE': ['فرنش أفينيو', 'فرينش أفينيو'], 'GULF ORCHID': ['جلف أوركيد', 'غلف أوركيد'], 'IBRAQ': ['إبراق', 'ابراق'],
    'JEAN ANTOINE': ['جان أنطوان'], 'KHADLAJ': ['خدلج', 'خدلاج'], 'LATTAFA': ['لطافة', 'لطافه'], 'LATTAFA PRIDE': ['لطافة برايد'],
    'LAVERNE': ['لافيرن'], 'LE BONHEUR': ['لو بونور'], 'LE FALCONE': ['لو فالكون'], 'MAISON ALHAMBRA': ['ميزون الحمراء', 'ميزون الهمبرا'],
    'MAISON ASRAR': ['ميزون أسرار'], 'NABEEL PERFUMES': ['عطور نبيل', 'نبيل'], 'NASEEM': ['نسيم'], 'RASASI PERFUMES': ['عطور الرصاصي', 'الرصاصي', 'رصاصي'],
    'SAINTE VALERE': ['سانت فاليري'], 'ZIMAYA': ['زيمايا'],
}
# how the Latin name is shown (the store's own spelling of the vendor)
AMBIGUOUS = {'أجمل', 'اجمل', 'ألماس', 'أمارة', 'نبيل', 'نسيم', 'فان', 'فأن', 'أصداف', 'اصداف', 'لطافة', 'لطافه', 'رصاصي'}
EDGE = r'(?<![؀-ۿ]){}(?![؀-ۿ])'


def latin(value, vendor_key, shown):
    out = value
    for form in sorted(BRANDS.get(vendor_key, []), key=len, reverse=True):
        if form in AMBIGUOUS:
            out = re.sub(r'(?<![؀-ۿ])(من |ماركة |علامة )' + re.escape(form) + r'(?![؀-ۿ])', lambda m: m.group(1) + shown, out)
            out = re.sub(r'([—–|-]\s*)' + re.escape(form) + r'(?![؀-ۿ])', lambda m: m.group(1) + shown, out)
            if out.strip() == form:
                out = shown
        else:
            out = re.sub(EDGE.format(re.escape(form)), shown, out)
    return out


def key_for(name):
    n = name.strip().upper()
    if n in BRANDS:
        return n
    for k in BRANDS:
        if k.replace(' PERFUMES', '') == n.replace(' PERFUMES', ''):
            return k
    return None


products, after = {}, None
while True:
    d = gql('query($a: String) { products(first: 100, after: $a) { pageInfo { hasNextPage endCursor } nodes { id handle title vendor media(first: 20) { nodes { id } } } } }', {'a': after})['products']
    for p in d['nodes']:
        products[p['id']] = p
    if not d['pageInfo']['hasNextPage']:
        break
    after = d['pageInfo']['endCursor']

rows = []


def consider(kind, rid, translations, vendor_key, shown):
    for t in translations:
        new = latin(t['value'], vendor_key, shown)
        if new != t['value']:
            rows.append({'type': kind, 'id': rid, 'key': t['key'], 'vendor': vendor_key, 'shown': shown, 'old': t['value'], 'new': new})


for node in load('PRODUCT'):
    p = products.get(node['resourceId'])
    key = p and key_for(p['vendor'])
    if key:
        consider('PRODUCT', node['resourceId'], node['translations'], key, p['vendor'])
for kind in ('LINK', 'COLLECTION', 'MENU'):
    for node in load(kind):
        en = next((c['value'] for c in node['translatableContent'] if c['key'] == 'title'), '')
        key = key_for(en)
        if key:
            consider(kind, node['resourceId'], [t for t in node['translations'] if t['key'] in ('title', 'meta_title')], key, en)

os.makedirs(os.path.join(ROOT, 'data', 'translations'), exist_ok=True)
json.dump(rows, open(os.path.join(ROOT, 'data', 'translations', 'brands-latin.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
count = {}
for r in rows:
    count[(r['type'], r['key'])] = count.get((r['type'], r['key']), 0) + 1


def cut(s, at=None, n=110):
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip().replace('|', '/')
    if at and at in s:
        i = s.index(at)
        s = s[max(0, i - 40):]
    return s[:n]


with open(os.path.join(ROOT, 'docs', 'dry-runs', 'brands-latin.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(f'# Brand names in Latin letters: dry run\n\n{len(rows)} Arabic fields change. Nothing is written. Only the product\'s own brand '
            'is replaced; the full old and new text of every row is in `data/translations/brands-latin.json`.\n\n| Type | Field | Rows |\n|---|---|---|\n')
    for (t, k), n in sorted(count.items()):
        f.write(f'| {t} | {k} | {n} |\n')
    f.write('\n## Sample (two per brand)\n\n| Brand | Field | Old (part) | New (part) |\n|---|---|---|---|\n')
    seen = {}
    for r in rows:
        if seen.get(r['vendor'], 0) < 2:
            seen[r['vendor']] = seen.get(r['vendor'], 0) + 1
            form = next((x for x in sorted(BRANDS[r['vendor']], key=len, reverse=True) if x in r['old']), None)
            f.write(f"| {r['shown']} | {r['key']} | {cut(r['old'], form)} | {cut(r['new'], r['shown'])} |\n")

# 2. alt text
title_ar = {}
for node in load('PRODUCT'):
    t = next((x['value'] for x in node['translations'] if x['key'] == 'title'), None)
    if t:
        title_ar[node['resourceId']] = t
for r in rows:
    if r['type'] == 'PRODUCT' and r['key'] == 'title':
        title_ar[r['id']] = r['new']
owner_of = {m['id']: p for p in products.values() for m in p['media']['nodes']}
alts, skipped = [], []
notes_ar = {n['name_en'].lower(): n['name_ar'] for n in json.load(open(os.path.join(ROOT, 'assets', 'notes-data.json'), encoding='utf-8'))['notes']}
for node in load('MEDIA_IMAGE'):
    c = next((x for x in node['translatableContent'] if x['key'] == 'alt'), None)
    if not c or not (c['value'] or '').strip() or any(t['key'] == 'alt' and t['value'] for t in node['translations']):
        continue
    if re.search('[؀-ۿ]', c['value']):
        continue
    p = owner_of.get(node['resourceId'])
    note = re.match(r'(.+) \(fragrance note\)$', c['value'])
    if note and notes_ar.get(note.group(1).lower()):
        alts.append({'id': node['resourceId'], 'key': 'alt', 'en': c['value'], 'new': notes_ar[note.group(1).lower()] + ' (نوتة عطرية)', 'handle': 'note picture'})
        continue
    name = p and title_ar.get(p['id'])
    if not name:
        skipped.append((node['resourceId'], c['value'], p['handle'] if p else 'not a product image'))
        continue
    new = name + (' - العلبة' if re.search(r'\bbox\b', c['value'], re.I) else '')
    alts.append({'id': node['resourceId'], 'key': 'alt', 'en': c['value'], 'new': new, 'handle': p['handle']})
json.dump(alts, open(os.path.join(ROOT, 'data', 'translations', 'alt-ar.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open(os.path.join(ROOT, 'docs', 'dry-runs', 'alt-text.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(f'# Arabic alt text for images: dry run\n\n{len(alts)} images get Arabic alt text (the product\'s Arabic name, «- العلبة» for box photos). '
            f'{len(skipped)} have no product with an Arabic name and are left out. Nothing is written.\n\n| Product | English alt | Proposed Arabic |\n|---|---|---|\n')
    for a in alts:
        f.write(f"| {a['handle']} | {a['en'].replace('|', '/')} | {a['new'].replace('|', '/')} |\n")
    f.write('\n## Left out\n\n| Image | English alt | Why |\n|---|---|---|\n')
    for rid, en, why in skipped:
        f.write(f"| {rid.split('/')[-1]} | {en.replace('|', '/')} | {why} |\n")

with open(os.path.join(ROOT, 'docs', 'search-synonyms.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# Brand search synonyms (paste into the Search & Discovery app)\n\nShopify admin, Apps, Search & Discovery, Synonyms, Add synonym group: one group per row, '
            'terms separated by commas. This keeps Arabic searches finding a brand after its name is written in Latin letters.\n\n| Group name | Terms |\n|---|---|\n')
    for k, forms in BRANDS.items():
        f.write(f"| {k.title()} | {', '.join([k.title()] + forms)} |\n")
print('brand rows', len(rows), count)
print('alt rows', len(alts), 'left out', len(skipped))
