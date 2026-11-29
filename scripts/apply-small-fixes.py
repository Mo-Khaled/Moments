"""Owner approved 2026-11-29: (1) the four drafts whose size field holds raw JSON get "100ml"; (2) the double-written "&" in
two English descriptions (the Arabic is checked, and saved again so it is not marked outdated); (3) on eight products
whose old season tags disagree with the new "season:" tag, the old ones go. DRY RUN unless --apply; backup first.
usage: python scripts/apply-small-fixes.py [--apply]"""
import datetime
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
APPLY = '--apply' in sys.argv
DRAFTS = ['hawas-tropical', 'ighraa-black-men', 'ighraa-red-women', 'la-yuqawam']
ENTITY = ['odyssey-mega', 'odyssey-marshmallow']
SEASONS = ['al-majd-100-ml', 'am-9', 'aura-pista-dessert-100ml', 'intoxicate-blue-elixir-100-ml', 'khulood-100-ml',
           'mirsaal-valentine-100-ml', 'turathi-blue', 'turathi-brown']
SEASON_COLLECTIONS = ['summer-fragrances', 'winter-fragrances', 'scent-summer', 'scent-winter', 'scent-all-year', 'winter-moment']
PRODUCT = ('query($h: String!) { productByIdentifier(identifier: {handle: $h}) { id handle status tags descriptionHtml '
           'collections(first: 60) { nodes { handle } } metafields(first: 60, namespace: "custom") { nodes { id key value } } } }')
TRANSLATION = ('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest value } '
               'translations(locale: "ar") { key value outdated } } }')

product = lambda handle: gql(PRODUCT, {'h': handle})['productByIdentifier']


def translation(resource):
    t = gql(TRANSLATION, {'id': resource})['translatableResource']
    return {c['key']: c for c in t['translatableContent']}, {x['key']: x for x in t['translations']}


def register(resource, key, value, digest):
    errors = gql('mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { message } } }',
                 {'id': resource, 't': [{'key': key, 'locale': 'ar', 'value': value, 'translatableContentDigest': digest}]}, mutation=True)['translationsRegister']['userErrors']
    if errors:
        raise RuntimeError((resource, key, errors))


def checked(query, variables):
    result = next(iter(gql(query, variables, mutation=True).values()))
    if result['userErrors']:
        raise RuntimeError(result['userErrors'])


backup = {'volumes': [], 'descriptions': [], 'tags': []}
volumes, bodies, tags = [], [], []
for handle in DRAFTS:
    p = product(handle)
    m = next(x for x in p['metafields']['nodes'] if x['key'] == 'volume')
    found = re.fullmatch(r'\{"value":([\d.]+),"unit":"(\w+)"\}', m['value'].strip())
    _, arabic = translation(m['id'])
    if not found:
        print('size', handle, p['status'], 'already', m['value'])
        continue
    new = f'{int(float(found.group(1)))}{found.group(2)}'
    volumes.append((p, m, new, new.replace('ml', ' مل')))
    backup['volumes'].append({'handle': handle, 'owner': p['id'], 'metafield': m['id'], 'old': m['value'], 'old_ar': arabic.get('value', {}).get('value')})
    print('size', handle, p['status'], m['value'], '->', new, '| Arabic was', arabic.get('value', {}).get('value'))
for handle in ENTITY:
    p = product(handle)
    _, arabic = translation(p['id'])
    body_ar = arabic.get('body_html', {}).get('value', '')
    new = p['descriptionHtml'].replace('&amp;amp;', '&amp;')
    new_ar = body_ar.replace('&amp;amp;', '&amp;')
    print('description', handle, 'English doubled:', p['descriptionHtml'].count('&amp;amp;'), '| Arabic doubled:', body_ar.count('&amp;amp;'),
          '| other entities in Arabic:', sorted(set(re.findall(r'&[a-z]+;|&#\d+;', body_ar))))
    if new != p['descriptionHtml'] or new_ar != body_ar:
        bodies.append((p, new, new_ar))
        backup['descriptions'].append({'handle': handle, 'id': p['id'], 'old': p['descriptionHtml'], 'old_ar': body_ar})
before = {}
for handle in SEASONS:
    p = product(handle)
    season = [t for t in p['tags'] if re.match(r'season', t, re.I)]
    new_tags = [t for t in season if t.startswith('season:')]
    old = [t for t in season if not t.startswith('season:')]
    colls = sorted(c['handle'] for c in p['collections']['nodes'] if c['handle'] in SEASON_COLLECTIONS)
    before[handle] = (season, colls)
    custom = next((x['value'] for x in p['metafields']['nodes'] if x['key'] == 'season'), None)
    print('season', handle, '| tags', season, '| collections', colls, '| custom.season', custom)
    assert len(new_tags) == 1, (handle, new_tags)
    if old:
        tags.append((p, old))
        backup['tags'].append({'handle': handle, 'id': p['id'], 'removed': old})
if not APPLY:
    print('DRY RUN: nothing written.', len(volumes), 'sizes,', len(bodies), 'descriptions,', len(tags), 'products to untag')
    sys.exit()

path = os.path.join(ROOT, 'data', 'backups', f'small-fixes-before-{datetime.datetime.now():%Y%m%d-%H%M%S}.json')
json.dump(backup, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('backup', path)
for p, m, new, arabic in volumes:
    checked('mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { message } } }',
            {'m': [{'ownerId': p['id'], 'namespace': 'custom', 'key': 'volume', 'type': 'single_line_text_field', 'value': new}]})
    content, _ = translation(m['id'])
    register(m['id'], 'value', arabic, content['value']['digest'])
for p, new, new_ar in bodies:
    checked('mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { userErrors { message } } }', {'p': {'id': p['id'], 'descriptionHtml': new}})
    if new_ar:
        content, _ = translation(p['id'])
        register(p['id'], 'body_html', new_ar, content['body_html']['digest'])
for p, old in tags:
    checked('mutation($id: ID!, $t: [String!]!) { tagsRemove(id: $id, tags: $t) { userErrors { message } } }', {'id': p['id'], 't': old})
print('written; reading back')
for p, m, new, arabic in volumes:
    now = next(x for x in product(p['handle'])['metafields']['nodes'] if x['key'] == 'volume')
    print(' size', p['handle'], now['value'], '| Arabic', translation(now['id'])[1].get('value', {}).get('value'))
for p, new, new_ar in bodies:
    now = product(p['handle'])
    _, arabic = translation(p['id'])
    print(' description', p['handle'], 'English doubled left:', now['descriptionHtml'].count('&amp;amp;'), '| Arabic outdated:', arabic.get('body_html', {}).get('outdated'))
for handle in SEASONS:
    p = product(handle)
    print(' season', handle, '| tags', [t for t in p['tags'] if re.match(r'season', t, re.I)], '| collections',
          sorted(c['handle'] for c in p['collections']['nodes'] if c['handle'] in SEASON_COLLECTIONS))
