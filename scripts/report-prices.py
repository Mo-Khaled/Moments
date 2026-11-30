"""A1 and A2 (conversion plan, 2026-11-30): reports only, nothing written to the store. Reads data/products/prices.json.
-> data/reports/compare-at-fix.csv, data/reports/missing-costs.csv, data/reports/margins.csv, data/reports/margins.md
usage: python scripts/report-prices.py"""
import collections
import csv
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
path = lambda *p: os.path.join(ROOT, *p)
products = json.load(open(path('data', 'products', 'prices.json'), encoding='utf-8'))
os.makedirs(path('data', 'reports'), exist_ok=True)
rows = []
for p in products:
    bundle = any(c['handle'] == 'bundle-perfumes' for c in p['collections']['nodes'])
    for v in p['variants']['nodes']:
        cost = v['inventoryItem']['unitCost']
        rows.append({'product': p['title'], 'handle': p['handle'], 'status': p['status'], 'vendor': p['vendor'], 'variant': v['title'], 'id': v['id'], 'product_id': p['id'],
                     'price': float(v['price']), 'compare': None if v['compareAtPrice'] is None else float(v['compareAtPrice']),
                     'cost': float(cost['amount']) if cost else None, 'stock': v['inventoryQuantity'] or 0, 'bundle': bundle})
rows.sort(key=lambda r: (r['vendor'].lower(), r['product'].lower(), r['variant']))


def save(name, header, lines):
    with open(path('data', 'reports', name), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(lines)


wrong = [r for r in rows if r['compare'] is not None and (r['compare'] == 0 or r['compare'] <= r['price'])]
save('compare-at-fix.csv', ['product', 'variant', 'vendor', 'status', 'price', 'compare-at now', 'compare-at after', 'why', 'variant_id'],
     [[r['product'], r['variant'], r['vendor'], r['status'].lower(), r['price'], r['compare'], '(cleared)',
       'zero' if r['compare'] == 0 else 'equal to the price' if r['compare'] == r['price'] else 'lower than the price', r['id']] for r in wrong])
nocost = [r for r in rows if r['cost'] is None or r['cost'] == 0]
save('missing-costs.csv', ['product', 'variant', 'vendor', 'price', 'cost'], [[r['product'], r['variant'], r['vendor'], r['price'], ''] for r in nocost])
json.dump([{'product': r['product'], 'variant': r['variant'], 'vendor': r['vendor'], 'id': r['id']} for r in nocost],
          open(path('data', 'reports', 'missing-costs-ids.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

margins = []
for r in rows:
    gross = after = None
    if r['cost'] and r['price']:
        gross = 100 * (r['price'] - r['cost']) / r['price']
        after = 100 * (0.9 * r['price'] - r['cost']) / (0.9 * r['price'])
    margins.append(dict(r, gross=gross, after=after, flag=r['bundle'] and after is not None and after < 30))
fmt = lambda v: '' if v is None else round(v, 1)
save('margins.csv', ['product', 'variant', 'vendor', 'price', 'cost', 'gross margin %', 'margin after 10% bundle discount %'],
     [[r['product'], r['variant'], r['vendor'], r['price'], '' if r['cost'] is None else r['cost'], fmt(r['gross']), fmt(r['after'])] for r in margins])
flagged = sorted((r for r in margins if r['flag'] and r['status'] == 'ACTIVE'), key=lambda r: r['after'])
save('margins-flagged.csv', ['product', 'variant', 'vendor', 'price', 'cost', 'gross margin %', 'margin after 10% bundle discount %', 'in stock', 'product_id'],
     [[r['product'], r['variant'], r['vendor'], r['price'], r['cost'], fmt(r['gross']), fmt(r['after']), r['stock'], r['product_id']] for r in flagged])

active = [r for r in margins if r['status'] == 'ACTIVE']
by = collections.defaultdict(list)
for r in flagged:
    by[r['vendor']].append(r)
bundle = [r for r in active if r['bundle']]
with open(path('data', 'reports', 'margins.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# Margins and the bundle discount (2026-11-30, nothing written)\n\n'
            '## How the 10% works today\n\n'
            'One automatic discount in Shopify admin, "خصم ١٠٪ على ٣ زجاجات · 10% off 3+ bottles": 10% off products of the collection '
            '**bundle-perfumes** when at least 3 are in the cart. It does not combine with other discounts. The collection is automatic: any product '
            'whose type is Perfume, Extrait de Parfum or Perfume Oil. The bundle page and the product page only help the shopper reach three; '
            'the money comes off at the cart and checkout through that discount, with no theme logic.\n\n'
            '## Figures\n\nMargins use the unit cost stored in Shopify; they leave out courier, COD fees, packaging and tax.\n\n'
            f'- Active variants: {len(active)}; with a cost: {sum(r["after"] is not None for r in active)}; without: {sum(r["after"] is None for r in active)}.\n'
            f'- In the bundle collection and under 30% after the discount: **{len(flagged)}** variants ({len({r["product_id"] for r in flagged})} products).\n'
            f'- Of those, selling at a loss after the discount: {sum(r["after"] < 0 for r in flagged)}.\n'
            f'- Bundle variants with no cost, so unknown: {sum(r["after"] is None for r in bundle)}.\n\n'
            '### How many the limit catches\n\nThe plan\'s examples (FAAN 200 ml about 23%, Assaf at 2,800 about 9%) are margins **before** the discount; '
            'after it they are lower. The limit decides how much of the bundle disappears:\n\n'
            '| Excluded if the margin after the discount is under | Active bundle variants | In stock | Left in the bundle |\n|---|---|---|---|\n'
            + ''.join(f'| {limit}% | {sum(r["after"] is not None and r["after"] < limit for r in bundle)} | '
                      f'{sum(r["after"] is not None and r["after"] < limit and r["stock"] > 0 for r in bundle)} | '
                      f'{sum(r["after"] is None or r["after"] >= limit for r in bundle)} of {len(bundle)} |\n' for limit in (0, 10, 15, 20, 25, 30))
            + '\nSelling at a loss after the discount (check these costs first): '
            + (', '.join(f'{r["product"]} (price {r["price"]:.0f}, cost {r["cost"]:.0f})' for r in flagged if r['after'] < 0) or 'none')
            + '.\n\n### Vendors under 30%\n\n| Vendor | Flagged | Lowest after discount |\n|---|---|---|\n')
    for vendor, items in sorted(by.items(), key=lambda x: -len(x[1])):
        f.write(f'| {vendor} | {len(items)} | {min(i["after"] for i in items):.1f}% |\n')
    f.write('\n## Proposal: keeping flagged products out of the discount\n\n'
            'A `no-bundle-discount` tag alone cannot remove a product from an automatic collection that matches by product type (Shopify has no "tag is not" rule). So:\n\n'
            '1. Tag every product that may be discounted `bundle-eligible`; tag the flagged ones `no-bundle-discount` instead.\n'
            '2. New automatic collection **bundle-eligible** (rule: tag is bundle-eligible).\n'
            '3. Point the discount at it, and set the bundle page to build from it, so flagged bottles are not offered there.\n'
            '4. Product page: hide the "In a 3-bottle bundle" choice on flagged products, and say so in the bundle page text.\n'
            '5. A check script lists new perfumes that have neither tag (new products are not discounted until tagged).\n\n'
            'Rollback: point the discount back at bundle-perfumes.\n\n## Flagged variants\n\n| Product | Vendor | Price | Cost | After discount | Stock |\n|---|---|---|---|---|---|\n')
    for r in flagged:
        f.write(f'| {r["product"]} | {r["vendor"]} | {r["price"]:.0f} | {r["cost"]:.0f} | {r["after"]:.1f}% | {r["stock"]} |\n')
print('variants', len(rows), '| compare-at wrong', len(wrong), collections.Counter(r['status'] for r in wrong), '| zero', sum(r['compare'] == 0 for r in wrong), 'equal', sum(r['compare'] == r['price'] for r in wrong), 'lower', sum(0 < r['compare'] < r['price'] for r in wrong))
print('missing cost', len(nocost), collections.Counter(r['status'] for r in nocost))
print('flagged', len(flagged), '| loss', sum(r['after'] < 0 for r in flagged), '| in stock', sum(r['stock'] > 0 for r in flagged))
for v, items in sorted(by.items(), key=lambda x: -len(x[1])):
    print(f'  {v}: {len(items)} (low {min(i["after"] for i in items):.1f}%, high {max(i["after"] for i in items):.1f}%)')
for name, test in (('Opulent Musk', 'opulent musk'), ('Raghba', 'raghba'), ('FAAN 200', None)):
    hits = [r for r in margins if (test and test in r['product'].lower()) or (not test and r['vendor'] == 'FAAN' and '200' in r['product'])]
    print(name, [(r['product'], r['price'], r['compare'], fmt(r['after'])) for r in hits[:4]])
print([(r['product'], r['price'], fmt(r['after'])) for r in flagged if r['price'] in (2800, 2250) or 'prestige' in r['vendor'].lower()][:8])
