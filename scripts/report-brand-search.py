"""Reads the live search test (scripts/test-brand-search.mjs) against the product list and writes
docs/brand-search-test.md, plus the proposed search tags as a dry run: docs/dry-runs/brand-search-tags.md and
data/products/brand-tag-rows.json. Writes nothing to the store. usage: python scripts/report-brand-search.py"""
import collections
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding='utf-8'))
raw = load('data', 'products', 'audit-raw.json')
results = load('data', 'products', 'brand-search.json')
source = open(os.path.join(ROOT, 'scripts', 'test-brand-search.mjs'), encoding='utf-8').read()
BRANDS = eval(source[source.index('export const BRANDS = ') + 22:source.index('];\n', source.index('export const BRANDS = ')) + 1])
products = [p for p in raw['products'] if p['status'] == 'ACTIVE']
vendor = {p['handle']: p['vendor'].upper() for p in products}
# vendors that count as the searched brand
FAMILY = {'LATTAFA': {'LATTAFA', 'LATTAFA PRIDE'}, 'AFNAN': {'AFNAN', 'AFNAN & RASASI'}, 'RASASI PERFUMES': {'RASASI PERFUMES', 'AFNAN & RASASI'}}
mine = lambda brand: FAMILY.get(brand, {brand.upper()})
data = {(r['brand'], r['site'], r['spelling']): r for r in results}

table, failing = [], collections.defaultdict(set)
for b in BRANDS:
    brand = b[0]
    own = [p for p in products if p['vendor'].upper() == brand.upper()]
    for site in ('en', 'ar'):
        for spelling in ('latin', 'arabic'):
            r = data.get((brand, site, spelling))
            if not r:
                table.append((brand, site, spelling, None, len(own), None, 0, 'not tested'))
                continue
            shown = r['handles']
            good = sum(1 for h in shown if vendor.get(h) in mine(brand))
            total = r['total'] if r['total'] is not None else len(shown)  # a single result is worded without a number
            if not total:
                verdict = 'no results'
            elif good == 0:
                verdict = 'wrong results'
            elif good < min(len(shown), len(own)) * 0.8:
                verdict = 'mostly other products' if good * 2 < len(shown) else 'brand mixed with others'
            else:
                verdict = 'ok'
            if verdict in ('no results', 'wrong results', 'mostly other products'):
                failing[brand].add((site, spelling, verdict))
            table.append((brand, site, spelling, r['term'], len(own), total, f'{good} of {len(shown)}', verdict))

with open(os.path.join(ROOT, 'docs', 'brand-search-test.md'), 'w', encoding='utf-8', newline='\n') as f:
    summary = collections.Counter(t[7] for t in table)
    f.write('# Brand search on the live site (2026-11-29)\n\n' + f'{len(table)} searches: ' + ', '.join(f'{k}: {v}' for k, v in summary.most_common()) +
            '. "ok" means at least four in five of the first 24 results (or of all the brand\'s products, when it has fewer) are that brand.\n\n'
            '| Brand | Site | Spelling | Searched | Brand products | Results | Brand among the first page | Verdict |\n|---|---|---|---|---|---|---|---|\n')
    for t in table:
        f.write('| ' + ' | '.join('' if v is None else str(v) for v in t) + ' |\n')

# tags: the other spelling, on every product (any status that can be searched) of a brand that fails in that spelling
rows, latin_only = [], []
for b in BRANDS:
    brand = b[0]
    bad = failing.get(brand)
    if not bad:
        continue
    for spelling in ('arabic', 'latin'):
        if not any(s == spelling for _, s, _ in bad):
            continue
        if spelling == 'latin':
            latin_only.append((brand, '; '.join(sorted(f'{site}: {v}' for site, s, v in bad if s == 'latin'))))
            continue
        tag = b[1]
        own = [p for p in products if p['vendor'].upper() == brand.upper()]
        need = [p for p in own if tag.lower() not in [t.lower() for t in p['tags']]]
        rows.append({'brand': brand, 'tag': tag, 'spelling': spelling, 'brand_products': len(own), 'to_add': len(need), 'ids': [p['id'] for p in need],
                     'failed': sorted(f'{site}: {v}' for site, s, v in bad if s == spelling)})
json.dump(rows, open(os.path.join(ROOT, 'data', 'products', 'brand-tag-rows.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open(os.path.join(ROOT, 'docs', 'dry-runs', 'brand-search-tags.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# Search tags for brands: dry run (nothing written)\n\nA tag is added only where that spelling failed. "Already tagged" products are left as they are.\n\n'
            '| Brand | Tag to add | Products to tag | Of brand products | Failed searches |\n|---|---|---|---|---|\n')
    for r in rows:
        f.write(f"| {r['brand']} | {r['tag']} | {r['to_add']} | {r['brand_products']} | {'; '.join(r['failed'])} |\n")
    f.write(f"\n{len(rows)} tags, {sum(r['to_add'] for r in rows)} product tag additions, {len({i for r in rows for i in r['ids']})} products.\n")
print(len(table), collections.Counter(t[7] for t in table))
for t in table:
    if t[7] != 'ok':
        print(t[0], t[1], t[2], '| own', t[4], 'results', t[5], 'brand', t[6], t[7])
with open(os.path.join(ROOT, 'docs', 'dry-runs', 'brand-search-tags.md'), 'a', encoding='utf-8', newline='\n') as f:
    f.write('\n## Latin spellings that failed: no tag proposed\n\nThe Latin name is already on these products (as vendor), so a tag with the same word '
            'cannot be expected to help: the search ranks other matches above them.\n\n| Brand | Failed searches |\n|---|---|\n' + ''.join(f'| {a} | {c} |\n' for a, c in latin_only))
print('latin only', latin_only)
print('tags', [(r['brand'], r['tag'], r['to_add']) for r in rows])
