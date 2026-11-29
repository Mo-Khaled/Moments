"""Proves the note aliases match full note names only. Compares the generated lookup (snippets/moments-note-lookup) and the
handle aliases (snippets/scent-guide-panel) with their versions in git HEAD for every note name the store uses, and tries
names that contain an alias word. usage: python scripts/check-note-aliases.py"""
import json
import os
import re
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
now = lambda f: open(os.path.join(ROOT, f), encoding='utf-8').read()
head = lambda f: subprocess.run(['git', '-C', ROOT, 'show', f'HEAD:{f}'], capture_output=True, text=True, encoding='utf-8').stdout
table = lambda t: dict(p.split('=', 1) for p in re.search(r"assign table = '~(.*?)~'", t).group(1).split('~'))
aliases = lambda t: [tuple(p.split(':')) for p in re.search(r"assign note_aliases = '([^']+)'", t).group(1).split(',')]
LOOKUP, PANEL = 'snippets/moments-note-lookup.liquid', 'snippets/scent-guide-panel.liquid'
new, old = table(now(LOOKUP)), table(head(LOOKUP))
pairs = aliases(now(PANEL))
approved = json.load(open(os.path.join(ROOT, 'scripts', 'note-aliases-approved.json'), encoding='utf-8'))

raw = json.load(open(os.path.join(ROOT, 'data', 'products', 'audit-raw.json'), encoding='utf-8'))
english = set()
for p in raw['products']:
    for m in p['metafields']['nodes']:
        if m['namespace'] == 'custom' and re.fullmatch(r'(top|heart|base)_notes_\d', m['key']):
            english |= {x.strip().lower() for x in m['value'].replace('،', ',').split(',') if x.strip()}
    english |= {t[5:].strip().lower() for t in p['tags'] if t.startswith('note:')}
changed = sorted(n for n in english if new.get(n) != old.get(n))
stray = [n for n in changed if re.sub(r'\s+', ' ', n).strip(' .') not in approved]
print('store note names', len(english), '| newly pictured', len(changed), '| changed without being on the approved list:', stray)
wrong = [n for n in approved if n in new and new[n] != approved[n]]
print('approved names that resolve to another picture:', wrong)
moved = sorted((k, old[k], new.get(k)) for k in old if old[k] != new.get(k))
print('earlier lookups that changed:', moved)
chained = [(k, v) for k, v in pairs if any(v == k2 and v2 != v for k2, v2 in pairs)]
print('handle aliases that chain into another alias:', chained)
tests = ['dark', 'wild', 'dried', 'white', 'dark amber', 'wild musk', 'dried rose', 'white musk', 'green tea', 'wild strawberry', 'cream soda', 'dark chocolate', 'white chocolate',
         'wild berries', 'dried fruits', 'tea', 'sweet', 'sweet amber', 'fresh mint', 'blue chocolate']
for name in tests:
    handle = name.replace(' ', '-')
    for k, v in pairs:  # the panel's own loop, for the note: tag path
        if k == handle:
            handle = v
    print(f'  {name!r}: lookup -> {new.get(name) or "no picture"}; as a tag -> {handle}')
