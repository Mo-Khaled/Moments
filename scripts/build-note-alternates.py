"""Alternate spellings of notes that already have a picture (owner 2026-11-29). Writes scripts/note-alternates.json (name ->
picture handle, with the Arabic names the store uses for it) and the matching handle aliases in
snippets/scent-guide-panel.liquid; then run scripts/build-note-lookup.py. An Arabic name that the store mostly uses for a
different note is left out, so no picture lands on the wrong note. usage: python scripts/build-note-alternates.py"""
import collections
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
usage = import_module('notes-usage')
ROOT = usage.ROOT

GROUPS = {
    'cedarwood': 'cedar, virginia cedar, virginia cedarwood, chinese cedarwood, spanish cedar, white cedarwood',
    'oud': 'agarwood, natural oud, white oud, oud oil',
    'black-pepper': 'pepper',
    'pink-pepper': 'pink peppercorn',
    'incense': 'olibanum, frankincense, luban',
    'rose': 'turkish rose, bulgarian rose, damask rose, damascus rose, turkish damask rose, red rose, white rose',
    'jasmine': 'jasmine sambac, egyptian jasmine, moroccan jasmine, indian jasmine, indian jasmine sambac',
    'apple': 'green apple, red apple, golden apple, granny smith apple',
    'vanilla': 'bourbon vanilla, madagascar vanilla, vanilla absolute, vanilla bean, vanilla bourbon, vanilla caviar',
    'tonka-bean': 'tonka, roasted tonka',
    'bergamot': 'italian bergamot, calabrian bergamot',
    'lemon': 'sicilian lemon, italian lemon, green lemon, sweet lemon',
    'mandarin': 'mandarin orange, green mandarin, green tangerine',
    'orange': 'blood orange, sweet orange, bitter orange',
    'grapefruit': 'pink grapefruit',
    'vetiver': 'haitian vetiver, haiti vetiver, bourbon vetiver',
    'patchouli': 'indonesian patchouli, patchouli leaf',
    'woody-notes': 'wood, woods, woody, dry woods, soft woods, softwood, warm woods, ancient woods, woody accords',
    'spicy-notes': 'spices, spicy, fresh spices, fresh spicy, warm spicy, oriental spices, dark spices, refreshing spices',
    'floral-notes': 'floral, fresh floral, fresh florals, blooming flowers',
    'white-flowers': 'white floral, white blossom',
    'fruity-notes': 'fruity, fruits, fruity accord, fruity accords',
    'citrus': 'citrus notes, citruses',
    'green-notes': 'green accords',
    'oriental-notes': 'oriental',
    'aquatic-notes': 'sea notes, marine notes, marine accord, iced marine accord, aquatic accord',
    'sea-salt': 'salt, salty notes',
    'clove': 'cloves',
    'clary-sage': 'french clary sage',
    'leather': 'leather accord, saffiano leather',
    'suede': 'suede leather',
    'ambergris': 'grey amber',
    'amber': 'white amber, sweet amber, mineral amber',
    'ambroxan': 'ambrox',
    'cashmeran': 'cashmere wood, cashmirwood',
    'juniper': 'juniper berries',
    'violet-leaf': 'violet leaves',
    'benzoin': 'siam benzoin',
    'geranium': 'geranium accord',
    'sugar': 'cooked sugar, brown sugar, powdered sugar, caramelized sugar',
    'dates': 'dates accord',
    'almond': 'sweet almond, bitter almond, candied almond',
    'coffee': 'coffee arabica',
    'cardamom': 'ceylon cardamom',
    'tobacco': 'brazilian tobacco, spanish tobacco, green french tobacco',
    'basil': 'thai basil',
    'thyme': 'red thyme',
    'saffron': 'bark saffron',
    'cherry-blossom': 'japanese cherry blossom',
    'cherry': 'black cherry, sour cherry, red cherry',
    'peach': 'white peach',
    'pear': 'green pear',
    'raspberry': 'black raspberry',
    'red-berries': 'red fruits',
    'tagete': 'tagetes, tagetes flower',
    'lavender': 'wild lavender, marine lavender, lavandin',
    'labdanum': 'ciste',
    'musk': 'cashmere musk',
    'orange-blossom': 'orange blossom bud',
    'lily': 'white lily',
    'sandalwood': 'sandalwood milk',
    'coconut': 'coconut milk, coconut water, tropical coconut',
}
ALTERNATES = {name.strip(): slug for slug, names in GROUPS.items() for name in names.split(',')}
# the 112 accords, blends, spellings and synonyms the owner approved on 2026-11-29 (full note names only)
ALTERNATES.update(json.load(open(os.path.join(ROOT, 'scripts', 'note-aliases-approved.json'), encoding='utf-8')))
load = lambda name: json.load(open(os.path.join(ROOT, 'scripts', name), encoding='utf-8'))
ALTERNATES.update(load('note-aliases-singles.json'))
# pictures the owner is still making: the page keeps the letter until the file is added
# the pictures in docs/note-images-prompts.md: read from Shopify Files (note-<handle>.webp) as soon as they are uploaded
ALTERNATES.update(load('note-files.json'))
PENDING = set(load('note-files.json').values())

# every Arabic name the store shows for each note name
raw = usage.raw
arabic = collections.defaultdict(set)
for p in raw['products']:
    for x in p['metafields']['nodes']:
        if re.fullmatch(r'(top|heart|base)_notes_\d', x['key']) and x['namespace'] == 'custom':
            a = usage.T.get(x['id'], {}).get('ar', {}).get('value', {}).get('value')
            if a:
                arabic[x['value'].strip(' .').lower()].add(a.strip().lower())
owners = collections.defaultdict(collections.Counter)
for p in raw['products']:
    for x in p['metafields']['nodes']:
        if x['namespace'] == 'custom' and re.fullmatch(r'(top|heart|base)_notes_\d', x['key']):
            a = usage.T.get(x['id'], {}).get('ar', {}).get('value', {}).get('value')
            if a:
                name = x['value'].strip(' .').lower()
                owners[a.strip().lower()][ALTERNATES.get(name) or usage.table.get(name) or name] += 1
out, skipped = {}, []
for name, slug in sorted(ALTERNATES.items()):
    assert slug in usage.known or slug in PENDING, slug
    # the Arabic name counts for this note only when most of its uses in the store mean this note
    good = sorted(a for a in arabic.get(name, ()) if owners[a][slug] * 2 > sum(owners[a].values()))
    skipped += [(name, a, dict(owners[a])) for a in arabic.get(name, ()) if a not in good]
    out[name] = {'slug': slug, 'ar': good}
# Arabic spellings of pictured notes (full names)
for arabic_name, slug in load('note-aliases-arabic.json').items():
    out[arabic_name] = {'slug': slug, 'ar': []}
json.dump(out, open(os.path.join(ROOT, 'scripts', 'note-alternates.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)

panel_path = os.path.join(ROOT, 'snippets', 'scent-guide-panel.liquid')
panel = open(panel_path, 'rb').read().decode('utf-8')
m = re.search(r"assign note_aliases = '([^']+)'", panel)
current = dict(p.split(':') for p in m.group(1).split(','))
for name, slug in ALTERNATES.items():
    handle = name.replace(' ', '-')
    if handle not in usage.known:
        current.setdefault(handle, slug)
joined = ','.join(f'{k}:{v}' for k, v in current.items())
open(panel_path, 'wb').write((panel[:m.start(1)] + joined + panel[m.end(1):]).encode('utf-8'))
print(len(out), 'alternate names,', len(current), 'handle aliases')
print('Arabic names left out because the store uses them for another note too:')
for s in skipped:
    print(' ', s)
