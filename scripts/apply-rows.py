"""Registers a prepared list of Arabic translations (data/translations/brands-latin.json or alt-ar.json). DRY RUN unless
--apply (only after the owner's yes). Run without --apply, it counts what is already registered. Reads each field first, saves what it replaces, and skips a field whose Arabic is
no longer the one the dry run showed. usage: python scripts/apply-rows.py <rows.json> [--apply]
       python scripts/apply-rows.py --rollback <backup.json>"""
import datetime
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
READ = 'query($ids: [ID!]!) { translatableResourcesByIds(first: 25, resourceIds: $ids) { nodes { resourceId translatableContent { key digest } translations(locale: "ar") { key value } } } }'
WRITE = 'mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { message } } }'

if sys.argv[1] == '--rollback':
    for b in json.load(open(sys.argv[2], encoding='utf-8')):
        if b['old']:
            gql(WRITE, {'id': b['id'], 't': [{'key': b['key'], 'locale': 'ar', 'value': b['old'], 'translatableContentDigest': b['digest']}]}, mutation=True)
        else:
            gql('mutation($id: ID!, $k: [String!]!) { translationsRemove(resourceId: $id, translationKeys: $k, locales: ["ar"]) { userErrors { message } } }', {'id': b['id'], 'k': [b['key']]}, mutation=True)
        print('restored', b['id'], b['key'])
    sys.exit()

rows = json.load(open(sys.argv[1], encoding='utf-8'))
by_id = {}
for r in rows:
    by_id.setdefault(r['id'], []).append(r)
ids = list(by_id)
ready, skipped, applied = [], [], 0
for i in range(0, len(ids), 25):
    for node in gql(READ, {'ids': ids[i:i + 25]})['translatableResourcesByIds']['nodes']:
        digest = {c['key']: c['digest'] for c in node['translatableContent']}
        current = {t['key']: t['value'] for t in node['translations']}
        for r in by_id[node['resourceId']]:
            if current.get(r['key'], '') == r['new']:
                applied += 1
            elif r['key'] not in digest or current.get(r['key'], '') != r.get('old', ''):
                skipped.append(r)
            else:
                ready.append({'id': r['id'], 'key': r['key'], 'old': current.get(r['key'], ''), 'new': r['new'], 'digest': digest[r['key']]})
print(applied, 'already applied,', len(ready), 'ready,', len(skipped), 'changed since the dry run (left alone), of', len(rows))
for r in skipped[:20]:
    print('  left', r['id'], r['key'])
if '--apply' not in sys.argv:
    print('DRY RUN: nothing written.')
    sys.exit()
backup = os.path.join(ROOT, 'data', 'backups', f"rows-before-{os.path.splitext(os.path.basename(sys.argv[1]))[0]}-{datetime.datetime.now():%Y%m%d-%H%M%S}.json")
json.dump(ready, open(backup, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
grouped = {}
for r in ready:
    grouped.setdefault(r['id'], []).append({'key': r['key'], 'locale': 'ar', 'value': r['new'], 'translatableContentDigest': r['digest']})
failed = 0
for n, (rid, t) in enumerate(grouped.items(), 1):
    errors = gql(WRITE, {'id': rid, 't': t}, mutation=True)['translationsRegister']['userErrors']
    if errors:
        failed += 1
        print('ERR', rid, errors)
    if n % 50 == 0:
        print(n, 'of', len(grouped), flush=True)
print('done, failed', failed, '| rollback: python scripts/apply-rows.py --rollback', backup)
