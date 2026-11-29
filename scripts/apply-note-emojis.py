"""Removes emojis from note names: the layered note fields (custom.top/heart/base_notes_N), their Arabic, and the note
fields' other copies (note: tags, filter.notes). DRY RUN by default: writes the change list to
docs/dry-runs/note-emojis.md and data/products/note-emoji-rows.json; --apply only after the owner's yes (reads the store
again, skips what changed, backs up). usage: python scripts/apply-note-emojis.py [--apply] | --rollback <backup>"""
import datetime
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
path = lambda *p: os.path.join(ROOT, *p)
EMOJI = re.compile('[\U0001F000-\U0001FAFF☀-➿⬀-⯿⌀-⏿️‍⃣\U000E0000-\U000E007F]+')
NOTE = re.compile(r'(top|heart|base)_notes_\d')
clean = lambda v: re.sub(r'\s+', ' ', EMOJI.sub(' ', v)).strip()
ROWS = path('data', 'products', 'note-emoji-rows.json')
SET = 'mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { message } } }'
REGISTER = 'mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { message } } }'


def read(ids):
    out = {}
    for i in range(0, len(ids), 25):
        q = ('query($ids: [ID!]!) { translatableResourcesByIds(first: 25, resourceIds: $ids) { nodes { resourceId '
             'translatableContent { key digest value } translations(locale: "ar") { key value outdated } } } }')
        for n in gql(q, {'ids': ids[i:i + 25]})['translatableResourcesByIds']['nodes']:
            content = next((c for c in n['translatableContent'] if c['key'] == 'value'), None)
            arabic = next((t for t in n['translations'] if t['key'] == 'value'), None)
            if content:
                out[n['resourceId']] = {'en': content['value'], 'digest': content['digest'], 'ar': arabic['value'] if arabic else ''}
    return out


def write(changes):
    """changes: [{owner, key, metafield, en, ar}] -> sets the English value when it differs, then the Arabic"""
    current = read([c['metafield'] for c in changes])
    english = [c for c in changes if c['en'] != current[c['metafield']]['en']]
    for i in range(0, len(english), 25):
        r = gql(SET, {'m': [{'ownerId': c['owner'], 'namespace': 'custom', 'key': c['key'], 'type': 'single_line_text_field', 'value': c['en']} for c in english[i:i + 25]]},
                mutation=True)['metafieldsSet']
        if r['userErrors']:
            raise RuntimeError(r['userErrors'])
    current = read([c['metafield'] for c in changes])
    for c in changes:
        if c['ar']:
            r = gql(REGISTER, {'id': c['metafield'], 't': [{'key': 'value', 'locale': 'ar', 'value': c['ar'], 'translatableContentDigest': current[c['metafield']]['digest']}]},
                    mutation=True)['translationsRegister']
            if r['userErrors']:
                raise RuntimeError(r['userErrors'])
    return current


if '--rollback' in sys.argv:
    write(json.load(open(sys.argv[2], encoding='utf-8')))
    print('restored')
    sys.exit()

if '--apply' not in sys.argv:
    raw = json.load(open(path('data', 'products', 'audit-raw.json'), encoding='utf-8'))
    T = raw['translations']
    candidates = [(p, m) for p in raw['products'] for m in p['metafields']['nodes'] if m['namespace'] == 'custom' and NOTE.fullmatch(m['key'])
                  and (EMOJI.search(m['value']) or EMOJI.search(T.get(m['id'], {}).get('ar', {}).get('value', {}).get('value', '')))]
    fresh = read([m['id'] for _, m in candidates])
    rows = []
    for p, m in candidates:
        f = fresh[m['id']]
        if EMOJI.search(f['en']) or EMOJI.search(f['ar']):
            rows.append({'handle': p['handle'], 'status': p['status'], 'owner': p['id'], 'key': m['key'], 'metafield': m['id'],
                         'en': f['en'], 'en_new': clean(f['en']), 'ar': f['ar'], 'ar_new': clean(f['ar'])})
    # other places a note name is stored
    elsewhere = [(p['handle'], 'tag', t) for p in raw['products'] for t in p['tags'] if t.lower().startswith('note:') and EMOJI.search(t)]
    for p in raw['products']:
        for m in p['metafields']['nodes']:
            if m['namespace'] == 'filter' and m['key'] == 'notes':
                for v in (m['value'], T.get(m['id'], {}).get('ar', {}).get('value', {}).get('value', '')):
                    if EMOJI.search(v):
                        elsewhere.append((p['handle'], 'filter.notes', v))
    rows.sort(key=lambda r: (r['handle'], r['key']))
    json.dump(rows, open(ROWS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(path('docs', 'dry-runs', 'note-emojis.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# Emojis in note names: dry run (nothing written)\n\n{len(rows)} note fields on {len({r["handle"] for r in rows})} products. '
                f'English with an emoji: {sum(bool(EMOJI.search(r["en"])) for r in rows)}; Arabic with an emoji: {sum(bool(EMOJI.search(r["ar"])) for r in rows)}. '
                f'Note tags and filter values with an emoji: {len(elsewhere)}.\n\n'
                '| Product | Status | Field | English before → after | Arabic before → after |\n|---|---|---|---|---|\n')
        for r in rows:
            show = lambda a, b: f'{a} → {b}' if a != b else f'{a} (no change)'
            f.write(f"| {r['handle']} | {r['status'].lower()} | {r['key']} | {show(r['en'], r['en_new'])} | {show(r['ar'], r['ar_new'])} |\n")
        for h, kind, v in elsewhere:
            f.write(f'| {h} | | {kind} | {v} | |\n')
    print(len(rows), 'fields,', len({r['handle'] for r in rows}), 'products | English', sum(bool(EMOJI.search(r['en'])) for r in rows),
          '| Arabic', sum(bool(EMOJI.search(r['ar'])) for r in rows), '| elsewhere', len(elsewhere))
    print('empty after cleaning:', [(r['handle'], r['key']) for r in rows if (r['en'] and not r['en_new']) or (r['ar'] and not r['ar_new'])])
    for r in rows[:12]:
        print(' ', r['handle'], r['key'], '|', r['en'], '->', r['en_new'], '|', r['ar'], '->', r['ar_new'])
    sys.exit()

rows = json.load(open(ROWS, encoding='utf-8'))
current = read([r['metafield'] for r in rows])
ready = [r for r in rows if current.get(r['metafield'], {}).get('en') == r['en'] and current[r['metafield']]['ar'] == r['ar']]
print(len(ready), 'ready,', len(rows) - len(ready), 'changed since the dry run (left alone)')
backup = path('data', 'backups', f'note-emojis-before-{datetime.datetime.now():%Y%m%d-%H%M%S}.json')
json.dump([{'owner': r['owner'], 'key': r['key'], 'metafield': r['metafield'], 'en': r['en'], 'ar': r['ar']} for r in ready], open(backup, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
write([{'owner': r['owner'], 'key': r['key'], 'metafield': r['metafield'], 'en': r['en_new'], 'ar': r['ar_new']} for r in ready])
after = read([r['metafield'] for r in ready])
left = [r for r in ready if after[r['metafield']]['en'] != r['en_new'] or after[r['metafield']]['ar'] != r['ar_new']]
print('written', len(ready) - len(left), 'not matching after read-back', len(left), '| rollback: python scripts/apply-note-emojis.py --rollback', backup)
