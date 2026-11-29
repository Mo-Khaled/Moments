"""Which note names on product pages have a picture, using the theme's own rules (layered note fields, else note: tags;
snippets/moments-note-lookup, the alias list in snippets/scent-guide-panel, the pictured list in snippets/moments-note-tile).
Read only, from data/products/audit-raw.json. usage: python scripts/notes-usage.py
-> data/products/notes-without-picture.json: [{name, products, ar}] sorted by products"""
import collections
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
read = lambda *p: open(os.path.join(ROOT, *p), encoding='utf-8').read()
raw = json.loads(read('data', 'products', 'audit-raw.json'))
T = raw['translations']
table = dict(p.split('=', 1) for p in re.search(r"assign table = '~(.*?)~'", read('snippets', 'moments-note-lookup.liquid')).group(1).split('~'))
aliases = dict(p.split(':') for p in re.search(r"assign note_aliases = '([^']+)'", read('snippets', 'scent-guide-panel.liquid')).group(1).split(','))
known = set(re.search(r"assign known = ',(.*?),'", read('snippets', 'moments-note-tile.liquid')).group(1).split(','))
handleize = lambda s: re.sub(r'[^a-z0-9؀-ۿ]+', '-', s.lower()).strip('-')


def usage():
    used, names, arabic = collections.defaultdict(set), collections.defaultdict(collections.Counter), {}
    for p in raw['products']:
        if p['status'] != 'ACTIVE':
            continue
        m = {f"{x['namespace']}.{x['key']}": x for x in p['metafields']['nodes']}
        layered = [m[f'custom.{l}_notes_{i}'] for l in ('top', 'heart', 'base') for i in range(1, 7) if m.get(f'custom.{l}_notes_{i}', {}).get('value', '').strip()]
        found = []
        for x in layered:
            for part in x['value'].replace('،', ',').split(','):
                name = part.strip()
                if name:
                    found.append((name, table.get(name.lower().replace("'", '’'), ''), T.get(x['id'], {}).get('ar', {}).get('value', {}).get('value')))
        if not layered:
            for t in [t for t in p['tags'] if t.startswith('note:')][:12]:
                name = t[5:].strip()
                found.append((name, aliases.get(handleize(name), handleize(name)), None))
        for name, slug, ar in found:
            key = re.sub(r'\s+', ' ', name.lower()).strip(' .')
            used[(key, slug in known and bool(slug))].add(p['handle'])
            names[key][name] += 1
            if ar:
                arabic.setdefault(key, ar)
    return used, names, arabic


if __name__ == '__main__':
    used, names, arabic = usage()
    without = sorted(({'name': names[k].most_common(1)[0][0], 'key': k, 'products': len(h), 'ar': arabic.get(k, '')} for (k, ok), h in used.items() if not ok),
                     key=lambda r: (-r['products'], r['key']))
    json.dump(without, open(os.path.join(ROOT, 'data', 'products', 'notes-without-picture.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('names with a picture', sum(1 for k in used if k[1]), '| without', len(without), '| product uses without', sum(r['products'] for r in without))
    print('; '.join(f"{r['key']} {r['products']}" for r in without))
