"""To run with the live push, after the owner's yes (2026-11-30): All Day takes the moment page layout (template
"moment") and its collection is renamed "All Day Moments" to match the tile; the Arabic title «طوال اليوم» is saved
again so it does not show as outdated. The handle stays. DRY RUN unless --apply; backup first.
usage: python scripts/apply-allday.py [--apply] | --rollback <backup>"""
import datetime
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
READ = 'query { collectionByIdentifier(identifier: {handle: "all-day-moment"}) { id handle title templateSuffix } }'
TRANSLATION = ('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest value } '
               'translations(locale: "ar") { key value outdated } } }')
NEW_TITLE, NEW_TEMPLATE = 'All Day Moments', 'moment'


def arabic(collection):
    t = gql(TRANSLATION, {'id': collection})['translatableResource']
    return {c['key']: c for c in t['translatableContent']}, {x['key']: x for x in t['translations']}


def write(collection, title, template, arabic_title):
    r = gql('mutation($i: CollectionInput!) { collectionUpdate(input: $i) { collection { title handle templateSuffix } userErrors { message } } }',
            {'i': {'id': collection, 'title': title, 'templateSuffix': template}}, mutation=True)['collectionUpdate']
    if r['userErrors']:
        raise RuntimeError(r['userErrors'])
    if arabic_title:
        content, _ = arabic(collection)
        e = gql('mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { message } } }',
                {'id': collection, 't': [{'key': 'title', 'locale': 'ar', 'value': arabic_title, 'translatableContentDigest': content['title']['digest']}]},
                mutation=True)['translationsRegister']['userErrors']
        if e:
            raise RuntimeError(e)


if '--rollback' in sys.argv:
    b = json.load(open(sys.argv[2], encoding='utf-8'))
    write(b['id'], b['title'], b['templateSuffix'] or '', b['arabic'])
    print('restored', b)
    sys.exit()

now = gql(READ)['collectionByIdentifier']
_, ar = arabic(now['id'])
current_ar = ar.get('title', {}).get('value', '')
print('now', now['title'], '| template', now['templateSuffix'], '| Arabic', current_ar, '-> ', NEW_TITLE, '| template', NEW_TEMPLATE)
if '--apply' not in sys.argv:
    print('DRY RUN: nothing written.')
    sys.exit()
path = os.path.join(ROOT, 'data', 'backups', f'allday-before-{datetime.datetime.now():%Y%m%d-%H%M%S}.json')
json.dump(dict(now, arabic=current_ar), open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
write(now['id'], NEW_TITLE, NEW_TEMPLATE, current_ar)
after = gql(READ)['collectionByIdentifier']
print('read back', after, arabic(after['id'])[1].get('title'))
print('rollback: python scripts/apply-allday.py --rollback', path)
