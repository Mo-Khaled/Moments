"""Owner 2026-11-29 (second round): (1) the Arabic spellings of pictured notes that showed a letter, also in the form they
take once the emoji is removed; (4) single-product notes: a close picture where one exists, a letter for the abstract
ones. Writes scripts/note-aliases-arabic.json and scripts/note-aliases-singles.json, the list for the owner
(docs/note-aliases.md) and trims docs/note-images-prompts.md. Run once, before scripts/build-note-alternates.py.
usage: python scripts/add-note-aliases-1129b.py"""
import collections
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
usage = import_module('notes-usage')
ROOT = usage.ROOT
path = lambda *p: os.path.join(ROOT, *p)
EMOJI = re.compile('[\U0001F000-\U0001FAFF☀-➿️‍]+')

# (1) Arabic names the store uses mostly for a pictured note, which the page cannot match yet
raw, T = usage.raw, usage.T
miss, meanings = collections.defaultdict(set), collections.defaultdict(collections.Counter)
for p in raw['products']:
    if p['status'] != 'ACTIVE':
        continue
    for m in p['metafields']['nodes']:
        if m['namespace'] == 'custom' and re.fullmatch(r'(top|heart|base)_notes_\d', m['key']):
            slug = usage.table.get(m['value'].strip().lower())
            arabic = T.get(m['id'], {}).get('ar', {}).get('value', {}).get('value')
            if slug in usage.known and arabic:
                arabic = arabic.strip().lower()
                meanings[arabic][slug] += 1
                if usage.table.get(arabic) not in usage.known:
                    miss[(arabic, slug)].add(p['handle'])
spellings = {a: (s, len(h)) for (a, s), h in miss.items() if meanings[a][s] * 2 > sum(meanings[a].values())}
arabic_aliases = {a: s for a, (s, _) in spellings.items()}
for a, (s, _) in spellings.items():
    clean = re.sub(r'\s+', ' ', EMOJI.sub(' ', a)).strip()
    if clean != a and usage.table.get(clean) not in usage.known:
        arabic_aliases[clean] = s
json.dump(arabic_aliases, open(path('scripts', 'note-aliases-arabic.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)

# (4) single-product notes
SINGLES = {
    'white tea': 'green-tea', 'matcha': 'green-tea', 'mate': 'green-tea', 'rooibos tea': 'black-tea', 'star anise': 'anise', 'chili': 'black-pepper',
    'ea water': 'aquatic-notes', 'aloe': 'green-notes', 'angelica seeds': 'herbal', 'arabian moringa': 'green-notes', 'bay leaf': 'herbal',
    'black grape': 'fruity-notes', 'bougainvillea': 'floral-notes', 'cade': 'smoke', 'cannabis': 'green-notes', 'caraway': 'spicy-notes',
    'celery seed': 'herbal', 'cotton accord': 'musk', 'cumin': 'spicy-notes', 'eucalyptus': 'herbal', 'frozen rose petals': 'rose',
    'galbanum': 'green-notes', 'golden marshmallow': 'marshmallow', 'gooseberry': 'fruity-notes', 'kumquat': 'orange', 'mahonia': 'floral-notes',
    'maple syrup': 'caramel', 'meringue': 'sugar', 'narcissus': 'white-flowers', 'nectarine': 'peach', 'passionflower': 'floral-notes',
    'red currant': 'red-berries', 'tomato leaves': 'green-notes', 'turmeric': 'spicy-notes',
}
LETTER = ['accord', 'stardust', 'metallic notes', 'mineral notes']
OWN = {'anise': 'star anise uses it too'}
prompts = open(path('docs', 'note-images-prompts.md'), encoding='utf-8').read()
rows = re.findall(r'^\d+\. (\*\*note-(.+?)\.webp\*\* \((\d+) products?(?:; also [^)]*)?\): .*)$', prompts, re.M)
singles = [slug.replace('-', ' ') for _, slug, n in rows if int(n) == 1]
unplaced = [s for s in singles if s not in SINGLES and s not in LETTER and s not in OWN]
assert not unplaced, unplaced
json.dump(SINGLES, open(path('scripts', 'note-aliases-singles.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
keep = [(line, slug, int(n)) for line, slug, n in rows if int(n) >= 2 or slug.replace('-', ' ') in OWN]
many = sum(n >= 2 for _, _, n in keep)
with open(path('docs', 'note-images-prompts.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(f'# Note pictures to make (2026-11-29)\n\n{many} notes used by two or more products, most used first, plus anise (one product, and star anise '
            'uses the same picture). 800 × 800 WebP, exactly the file name shown. The other single-product notes use a close picture or keep the letter '
            '(note-aliases.md).\n\n')
    for i, (line, slug, n) in enumerate(keep, 1):
        if slug == 'anise':
            line = line.replace('(1 product)', '(1 product; also star anise)')
        f.write(f'{i}. {line}\n')
doc = open(path('docs', 'note-aliases.md'), encoding='utf-8').read().split('\n## Arabic spellings')[0].rstrip()
lines = ['## Arabic spellings linked (2026-11-29, staging)', '', '| Arabic name | Picture | Products |', '|---|---|---|']
lines += [f'| {a} | {s} | {n} |' for a, (s, n) in sorted(spellings.items(), key=lambda x: -x[1][1])]
lines += ['', f'## Single-product notes (2026-11-29, staging): {len(SINGLES)} linked', '', '| Note | Picture |', '|---|---|']
lines += [f"| {k} | {v}{' (picture still to be made)' if v not in usage.known else ''} |" for k, v in SINGLES.items()]
lines += ['', f"Kept on the letter circle: {', '.join(LETTER)}. Own picture: anise."]
open(path('docs', 'note-aliases.md'), 'w', encoding='utf-8', newline='\n').write(doc + '\n\n' + '\n'.join(lines) + '\n')
print('Arabic spellings', len(spellings), [(a, s, n) for a, (s, n) in spellings.items()], '| extra clean forms', len(arabic_aliases) - len(spellings))
print('single notes', len(singles), '= linked', len(SINGLES), '+ letter', len(LETTER), '+ own', len(OWN), '| prompts kept', len(keep), 'of which 2+', many)
