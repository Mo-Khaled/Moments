"""Owner request 2026-11-29: first the further aliases (accords, blends, spelling variants, synonyms of pictured notes)
as a DRY RUN appended to docs/note-aliases.md (the theme is not changed), then one prompt per true new ingredient in
docs/note-images-prompts.md, most used first. Needs data/products/notes-without-picture.json (scripts/notes-usage.py).
usage: python scripts/build-note-prompts.py"""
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

# picture -> (names that would use it, why)
PROPOSED = [
    ('red-berries', 'berries, berry, wild berries, pink berries', 'blend of red berries'),
    ('musk', 'ambrette, ambrette absolute, ambrettolide, cotton musk, rum musk, pomegranate musk', 'musk blends; ambrette is a musk seed'),
    ('caramel', 'caramel cream, salted caramel, gourmand', 'caramel blends'),
    ('oud', 'caramel oud', 'oud blend'),
    ('cocoa', 'chocolate, dark chocolate, white chocolate', 'chocolate is made from cocoa'),
    ('milk', 'cream, creamy notes, cream accord, whipped cream, buttercream, pastry cream, lactones, mascarpone', 'creamy, milky accords'),
    ('vanilla', 'vanilla cream, vanilla syrup', 'vanilla blends'),
    ('almond', 'almond cream, almond milk, amaretto', 'almond blends'),
    ('pistachio', 'pistachio cream, pistachio gelato, toasted pistachio', 'pistachio blends'),
    ('sugar', 'sweet notes, sweet, sweet accord, candy, cotton candy', 'sugary accords'),
    ('fruity-notes', 'candied fruits, dried fruits, dry fruits, sweet fruits, tropical fruits, tropical notes, tutti frutti', 'fruit blends'),
    ('lemon', 'candied lemon, caramelized lemon, lemon zest, lemon blossom, lemon meringue pie, limoncello', 'lemon variants'),
    ('citrus', 'citrus peel', 'citrus accord'),
    ('orange', 'orange dew, orange essence', 'orange variants'),
    ('neroli', 'egyptian neroli', 'neroli variety'),
    ('apple', 'apple shisha, frozen apple', 'apple accords'),
    ('cherry', 'cherry jam, cherry liqueur', 'cherry blends'),
    ('plum', 'plum liquor, plum blossom, mirabelle plum', 'plum variants'),
    ('peach', 'peach blossom', 'peach variant'),
    ('pear', 'pear blossom', 'pear variant'),
    ('strawberry', 'strawberry fizz', 'strawberry accord'),
    ('cognac', 'bourbon, whiskey, liquor', 'closest drink picture'),
    ('honey', 'beeswax', 'honeycomb'),
    ('aquatic-notes', 'ozonic, ozonic accord, ozonic notes, ozonic florals, calone, dewdrop, algae', 'watery, airy accords'),
    ('herbal', 'aromatic, aromatic notes, nepeta notes', 'herb accords'),
    ('artemisia', 'armoise, mugwort, wormwood', 'the same plant family, other names'),
    ('green-notes', 'fresh', 'fresh green accord'),
    ('iris', 'powdery notes', 'powdery accord'),
    ('patchouli', 'earthy notes', 'earthy accord'),
    ('benzoin', 'balsam, balsamic, resins', 'balsamic resin accord'),
    ('myrrh', 'opoponax', 'sweet myrrh'),
    ('oakmoss', 'crystal moss', 'moss accord'),
    ('woody-notes', 'georgian wood, georgywood, velvet wood, maple wood, driftwood', 'wood accords'),
    ('incense', 'incense wood', 'incense blend'),
    ('birch', 'birch wood, dry birch, birch flower', 'birch variants'),
    ('black-pepper', 'white pepper', 'pepper variety'),
    ('spicy-notes', 'smoked spices', 'spice accord'),
    ('rose', 'orange rose, peony rose, pomarose, rose milk', 'rose variants'),
    ('jasmine', 'hedione', 'jasmine molecule'),
    ('coumarin', 'blue coumarin', 'coumarin variant'),
    ('floral-notes', 'petalia, tropical flowers, flower prism', 'floral accords'),
    ('white-flowers', 'blossom', 'blossom accord'),
    ('black-tea', 'tea', 'plain tea'),
]
source = open(path('scripts', 'build-image-lists.py'), encoding='utf-8').read()
SUBJECTS, GROUP = {}, {}
for line in re.search(r'SUBJECTS = """\n(.*?)"""', source, re.S).group(1).strip().split('\n'):
    name, subject, others = line.split('|')
    SUBJECTS.setdefault(name, subject)
    for n in [name] + [o.strip() for o in others.split(',') if o.strip()]:
        GROUP.setdefault(n, name)
SUBJECTS.update({'mate': 'small gourd cup of green mate leaves with a metal straw', 'meringue': 'few crisp white meringue kisses'})
STYLE = ('Single subject, centered, filling about 60% of the frame, on a plain off-white background (#FCFCFA). Hand-painted gouache and '
         'watercolor look, fine pigment grain, muted natural colors, very soft berry-plum shadow (#542747) at low opacity. No text, no labels, '
         'no frame, no border. Square 1:1.')

used, names, arabic = usage.usage()
without = json.load(open(path('data', 'products', 'notes-without-picture.json'), encoding='utf-8'))
missing = {r['key']: r for r in without}
linked = {}
for slug, text, why in PROPOSED:
    assert slug in usage.known, slug
    for n in [x.strip() for x in text.split(',')]:
        if n in missing:
            linked[n] = (slug, why)

# aliases dry run, appended under what is already on staging
doc = open(path('docs', 'note-aliases.md'), encoding='utf-8').read().split('\n## Proposed')[0].rstrip()
by = collections.defaultdict(list)
for n, (slug, why) in linked.items():
    by[(slug, why)].append((n, len(used[(n, False)])))
lines = [f'## Proposed, dry run (2026-11-29): {len(linked)} more names, NOT in the theme yet', '',
         '"White Floral" already uses the white-flowers picture (a closer match than jasmine); "Oak Moss" and "Grey Amber" are linked above.', '',
         '| Picture | Names (products) | Why |', '|---|---|---|']
for (slug, why), items in sorted(by.items(), key=lambda x: -sum(c for _, c in x[1])):
    lines.append(f"| {slug} | {', '.join(f'{n} ({c})' for n, c in sorted(items, key=lambda x: (-x[1], x[0])))} | {why} |")
if linked:  # after approval nothing is left to propose: keep the approved section as it is
    open(path('docs', 'note-aliases.md'), 'w', encoding='utf-8', newline='\n').write(doc + '\n\n' + '\n'.join(lines) + '\n')

# prompts: what is left
groups = collections.defaultdict(lambda: {'products': set(), 'names': []})
for n, r in missing.items():
    if n in linked:
        continue
    g = GROUP.get(n, n)
    g = n if g in linked else g
    groups[g]['products'] |= used[(n, False)]
    groups[g]['names'].append(n)
order = sorted(groups.items(), key=lambda x: (-len(x[1]['products']), x[0]))
no_subject = [g for g, _ in order if g not in SUBJECTS]
with open(path('docs', 'note-images-prompts.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(f'# Note pictures to make (2026-11-29)\n\n{len(order)} new ingredients, most used first. 800 × 800 WebP, exactly the file name shown. '
            'The aliases in note-aliases.md are approved. This list replaces note-images-needed.md.\n\n')
    for i, (g, v) in enumerate(order, 1):
        slug = re.sub(r'[^a-z0-9]+', '-', g.encode('ascii', 'ignore').decode()).strip('-')
        subject = SUBJECTS.get(g, g)
        also = [n for n in v['names'] if n != g]
        extra = f"; also {', '.join(also)}" if also else ''
        count = len(v['products'])
        f.write(f"{i}. **note-{slug}.webp** ({count} product{'s' if count != 1 else ''}{extra}): {subject[0].upper() + subject[1:]}. {STYLE}\n")
print('missing names', len(missing), '| proposed aliases', len(linked), '| new ingredient pictures', len(order), '| without a written subject', no_subject)
print('top aliases', sorted(((n, len(used[(n, False)]), s) for n, (s, _) in linked.items()), key=lambda x: -x[1])[:25])
print('top new', [(g, len(v['products'])) for g, v in order[:20]])
