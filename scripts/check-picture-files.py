"""Read only: the 53 pictures of docs/pictures-hookup.txt in Shopify Files (43 notes, 2 families, 8 moments), also under
names Shopify suffixed on a second upload. Writes data/products/picture-files.json. usage: python scripts/check-picture-files.py"""
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
text = open(os.path.join(ROOT, 'docs', 'pictures-hookup.txt'), encoding='utf-8').read()
notes_block = text[text.index('NOTES (43):'):text.index('FAMILIES (')]
moments_block = text[text.index('MOMENTS (8'):text.index('Collections they belong')]
NOTES = sorted(set(re.findall(r'note-[a-z]+(?:-[a-z]+)*', notes_block)))
FAMILIES = ['family-leather-tobacco', 'family-fresh-aquatic']
MOMENTS = sorted(set(re.findall(r'moment-(?:fresh|winter|love|night|gift|self-care|luxury|all-day)', moments_block)))
assert len(NOTES) == 43 and len(MOMENTS) == 8, (len(NOTES), MOMENTS)
Q = ('query($q: String, $a: String) { files(first: 100, query: $q, after: $a) { pageInfo { hasNextPage endCursor } nodes { id fileStatus createdAt '
     '... on MediaImage { mimeType image { url width height } originalSource { fileSize } } } } }')
files = []
for prefix in ('note-*', 'family-*', 'moment-*'):
    after = None
    while True:
        d = gql(Q, {'q': f'filename:{prefix}', 'a': after})['files']
        files += d['nodes']
        if not d['pageInfo']['hasNextPage']:
            break
        after = d['pageInfo']['endCursor']
by_name = {}
for f in files:
    url = (f.get('image') or {}).get('url') or ''
    name = url.split('?')[0].split('/')[-1]
    by_name[name] = f
found, missing = {}, []
for wanted in NOTES + FAMILIES + MOMENTS:
    matches = sorted(((f['createdAt'], n, f) for n, f in by_name.items()
                      if re.fullmatch(re.escape(wanted) + r'(?:_[0-9a-f]{4,}(?:-[0-9a-f]+)*|_\d+)?\.(webp|png|jpe?g)', n)), reverse=True)
    if not matches:
        missing.append(wanted)
        continue
    newest = matches[0][2]
    found[wanted] = {'file': matches[0][1], 'exact': matches[0][1] == wanted + '.webp', 'width': newest['image']['width'], 'height': newest['image']['height'],
                     'mime': newest.get('mimeType'), 'status': newest['fileStatus'], 'url': newest['image']['url'], 'created': matches[0][0],
                     'others': [{'file': m[1], 'created': m[0]} for m in matches[1:]]}
json.dump({'found': found, 'missing': missing}, open(os.path.join(ROOT, 'data', 'products', 'picture-files.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('wanted', len(NOTES) + len(FAMILIES) + len(MOMENTS), '| found', len(found), '| missing', len(missing), missing)
print('not under the exact name:', [(k, v['file']) for k, v in found.items() if not v['exact']])
print('with duplicates:', [(k, v['file'], [o['file'] for o in v['others']]) for k, v in found.items() if v['others']])
print('not ready / not webp:', [(k, v['status'], v['mime']) for k, v in found.items() if v['status'] != 'READY' or v['mime'] != 'image/webp'])
sizes = {}
for k, v in found.items():
    sizes.setdefault((v['width'], v['height']), []).append(k)
print('sizes', {str(k): len(v) for k, v in sizes.items()}, [v for k, v in sizes.items() if k[0] != k[1]])
# near misses for anything missing
for m in missing:
    stem = m.split('-', 1)[1][:5]
    print(' near', m, [n for n in by_name if stem in n and '-1024' not in n and '-512' not in n][:6])
