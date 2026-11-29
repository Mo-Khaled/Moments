"""Owner 2026-11-29: the note typed "Ea Water" is "Sea Water" (Arabic «ماء بحري», the pattern of «ملح بحري», sea salt).
Fixes every note field holding it. Backup first.
usage: python scripts/apply-sea-water.py [--apply] | --rollback <backup>"""
import datetime
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ENGLISH, ARABIC = 'Sea Water', 'ماء بحري'


def translation(resource):
    t = gql('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest value } translations(locale: "ar") { key value } } }',
            {'id': resource})['translatableResource']
    content = next(c for c in t['translatableContent'] if c['key'] == 'value')
    return content, next((x['value'] for x in t['translations'] if x['key'] == 'value'), '')


def write(row, english, arabic):
    errors = gql('mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { message } } }',
                 {'m': [{'ownerId': row['owner'], 'namespace': 'custom', 'key': row['key'], 'type': 'single_line_text_field', 'value': english}]},
                 mutation=True)['metafieldsSet']['userErrors']
    if errors:
        raise RuntimeError(errors)
    content, _ = translation(row['metafield'])
    if arabic:
        errors = gql('mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { message } } }',
                     {'id': row['metafield'], 't': [{'key': 'value', 'locale': 'ar', 'value': arabic, 'translatableContentDigest': content['digest']}]},
                     mutation=True)['translationsRegister']['userErrors']
    else:
        errors = gql('mutation($id: ID!) { translationsRemove(resourceId: $id, translationKeys: ["value"], locales: ["ar"]) { userErrors { message } } }',
                     {'id': row['metafield']}, mutation=True)['translationsRemove']['userErrors']
    if errors:
        raise RuntimeError(errors)


if '--rollback' in sys.argv:
    for row in json.load(open(sys.argv[2], encoding='utf-8')):
        write(row, row['en'], row['ar'])
    print('restored')
    sys.exit()

raw = json.load(open(os.path.join(ROOT, 'data', 'products', 'audit-raw.json'), encoding='utf-8'))
rows = []
for p in raw['products']:
    for m in p['metafields']['nodes']:
        if m['namespace'] == 'custom' and re.fullmatch(r'(top|heart|base)_notes_\d', m['key']) and re.fullmatch(r'\s*ea water\s*', m['value'], re.I):
            content, arabic = translation(m['id'])
            if re.fullmatch(r'\s*ea water\s*', content['value'], re.I):
                rows.append({'handle': p['handle'], 'owner': p['id'], 'key': m['key'], 'metafield': m['id'], 'en': content['value'], 'ar': arabic})
for r in rows:
    print(r['handle'], r['key'], '|', r['en'], '->', ENGLISH, '| Arabic', repr(r['ar']), '->', ARABIC)
if '--apply' not in sys.argv:
    print('DRY RUN: nothing written.', len(rows))
    sys.exit()
path = os.path.join(ROOT, 'data', 'backups', f'sea-water-before-{datetime.datetime.now():%Y%m%d-%H%M%S}.json')
json.dump(rows, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for r in rows:
    write(r, ENGLISH, ARABIC)
    content, arabic = translation(r['metafield'])
    print('read back', r['handle'], content['value'], arabic)
print('rollback: python scripts/apply-sea-water.py --rollback', path)
