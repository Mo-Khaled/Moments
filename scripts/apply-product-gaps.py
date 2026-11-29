"""Writes the approved product gap rows (data/products/gap-rows.json, made by scripts/audit-products.py): fields, tags,
Arabic translations and the one description. DRY RUN unless --apply. Reads each value first, skips whatever no longer
matches the dry run, saves what it replaces, and can be run again (what is already written is skipped).
usage: python scripts/apply-product-gaps.py [--apply] [--groups ABCDEFGH]
       python scripts/apply-product-gaps.py --rollback data/backups/gaps-before-<time>.json [...]"""
import datetime
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
chunks = lambda items, n: (items[i:i + n] for i in range(0, len(items), n))


def aliased(kind, items, build, size):
    """Runs one mutation for each item, `size` to a request. build(item) -> (field, {argument: (type, value)})."""
    for batch in chunks(items, size):
        declarations, parts, variables = [], [], {}
        for i, item in enumerate(batch):
            field, arguments = build(item)
            inner = []
            for name, (type_, value) in arguments.items():
                declarations.append(f'${name}{i}: {type_}')
                variables[f'{name}{i}'] = value
                inner.append(f'{name}: ${name}{i}')
            parts.append(f'm{i}: {field}({", ".join(inner)}) {{ userErrors {{ message }} }}')
        result = gql(f'mutation({", ".join(declarations)}) {{ {" ".join(parts)} }}', variables, mutation=True)
        errors = [(batch[i], result[f'm{i}']['userErrors']) for i in range(len(batch)) if result[f'm{i}']['userErrors']]
        for item, error in errors:
            print('ERR', kind, str(item)[:120], error)
        print(kind, len(batch), 'sent', flush=True)


def read_products(ids):
    out = {}
    q = ('query($ids: [ID!]!) { nodes(ids: $ids) { ... on Product { id handle tags descriptionHtml '
         'metafields(first: 80) { nodes { id namespace key value } } } } }')
    for batch in chunks(ids, 15):
        for n in gql(q, {'ids': batch})['nodes']:
            if n:
                out[n['id']] = n
    return out


def read_translations(ids):
    out = {}
    q = ('query($ids: [ID!]!) { translatableResourcesByIds(first: 25, resourceIds: $ids) { nodes { resourceId '
         'translatableContent { key digest value } translations(locale: "ar") { key value outdated } } } }')
    for batch in chunks(ids, 25):
        for n in gql(q, {'ids': batch})['translatableResourcesByIds']['nodes']:
            out[n['resourceId']] = {'content': {c['key']: c for c in n['translatableContent']}, 'ar': {t['key']: t for t in n['translations']}}
    return out


def register(wanted):
    """wanted: [(resource id, key, Arabic, digest)]"""
    aliased('translation', wanted, lambda w: ('translationsRegister', {
        'resourceId': ('ID!', w[0]), 'translations': ('[TranslationInput!]!', [{'key': w[1], 'locale': 'ar', 'value': w[2], 'translatableContentDigest': w[3]}])}), 15)


def rollback(path):
    b = json.load(open(path, encoding='utf-8'))
    current = read_translations(sorted({t['resource'] for t in b['translations']}))
    if b['body']:
        for x in b['body']:
            gql('mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { userErrors { message } } }',
                {'p': {'id': x['id'], 'descriptionHtml': x['old']}}, mutation=True)
    old_values = [m for m in b['metafields'] if m['old'] is not None]
    for batch in chunks(old_values, 25):
        gql('mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { message } } }',
            {'m': [{'ownerId': m['owner'], 'namespace': m['namespace'], 'key': m['key'], 'type': 'single_line_text_field', 'value': m['old']} for m in batch]}, mutation=True)
    for batch in chunks([m for m in b['metafields'] if m['old'] is None], 25):
        gql('mutation($m: [MetafieldIdentifierInput!]!) { metafieldsDelete(metafields: $m) { userErrors { message } } }',
            {'m': [{'ownerId': m['owner'], 'namespace': m['namespace'], 'key': m['key']} for m in batch]}, mutation=True)
    if b['tags']:
        aliased('tags removed', b['tags'], lambda t: ('tagsRemove', {'id': ('ID!', t['id']), 'tags': ('[String!]!', t['added'])}), 15)
    current = read_translations(sorted({t['resource'] for t in b['translations']}))
    back = [(t['resource'], t['key'], t['old'], current[t['resource']]['content'][t['key']]['digest'])
            for t in b['translations'] if t['old'] and t['key'] in current.get(t['resource'], {}).get('content', {})]
    register(back)
    gone = [t for t in b['translations'] if not t['old'] and t['resource'] in current]
    if gone:
        aliased('translation removed', gone, lambda t: ('translationsRemove', {
            'resourceId': ('ID!', t['resource']), 'translationKeys': ('[String!]!', [t['key']]), 'locales': ('[String!]!', ['ar'])}), 15)
    print('rolled back', path)


if '--rollback' in sys.argv:
    for p in sys.argv[sys.argv.index('--rollback') + 1:]:
        rollback(p)
    sys.exit()

groups = sys.argv[sys.argv.index('--groups') + 1] if '--groups' in sys.argv else 'ABCDEFGH'
rows = [r for r in json.load(open(os.path.join(ROOT, 'data', 'products', 'gap-rows.json'), encoding='utf-8')) if r['group'][0] in groups]
products = read_products(sorted({r['id'] for r in rows}))
translations = read_translations(sorted({r['resource'] for r in rows if r.get('resource')}))
fields, tags, texts, body, done, skipped = [], {}, [], [], 0, []
for r in rows:
    p = products.get(r['id'])
    if not p:
        skipped.append((r, 'product gone'))
        continue
    if r['kind'] == 'metafield':
        namespace, key = r['field'].split('.', 1)
        now = next((m['value'] for m in p['metafields']['nodes'] if m['namespace'] == namespace and m['key'] == key), None)
        if now is not None and now.strip() == r['proposed']:
            fields.append(dict(row=r, namespace=namespace, key=key, old=now, write=False))
        elif (now or '').strip() == r['current']:
            fields.append(dict(row=r, namespace=namespace, key=key, old=now, write=True))
        else:
            skipped.append((r, f'now "{now}"'))
    elif r['kind'] == 'tag':
        if r['proposed'].lower() in [t.lower() for t in p['tags']]:
            done += 1
        else:
            tags.setdefault(r['id'], []).append(r['proposed'])
    elif r['kind'] == 'body':
        if p['descriptionHtml'] == r['proposed']:
            done += 1
        else:
            body.append(r)
    else:
        key = 'body_html' if r['field'] == 'body_html' else 'value'
        t = translations.get(r['resource'])
        if not t or key not in t['content']:
            skipped.append((r, 'nothing to translate'))
            continue
        now = t['ar'].get(key, {}).get('value', '')
        outdated = t['ar'].get(key, {}).get('outdated')
        stardust = r['group'].startswith('F')
        if now == r['proposed'] and not outdated:
            done += 1
        elif key == 'body_html' and (stardust or now == r['current']):
            texts.append((r, key, now))
        elif key == 'value' and t['content'][key]['value'].strip() == r['current'] and now == r.get('old_ar', ''):
            texts.append((r, key, now))
        else:
            skipped.append((r, 'changed since the dry run'))
writes = [f for f in fields if f['write']]
print(f'fields to write {len(writes)} (already written {len(fields) - len(writes)}), products to tag {len(tags)} ({sum(map(len, tags.values()))} tags), '
      f'translations {len(texts)}, descriptions {len(body)}, already done {done}, skipped {len(skipped)}')
for r, why in skipped[:30]:
    print('  skip', r['handle'], r['field'], why)
if '--apply' not in sys.argv:
    print('DRY RUN: nothing written.')
    sys.exit()

stamp = f'{datetime.datetime.now():%Y%m%d-%H%M%S}'
backup_path = os.path.join(ROOT, 'data', 'backups', f'gaps-before-{stamp}.json')
# Arabic that exists today on every field this run touches
field_ids = {}
for f in fields:
    m = next((m for m in products[f['row']['id']]['metafields']['nodes'] if m['namespace'] == f['namespace'] and m['key'] == f['key']), None)
    if m:
        field_ids[(f['row']['id'], f['namespace'], f['key'])] = m['id']
before = read_translations(sorted(set(field_ids.values())))
backup = {
    'metafields': [{'owner': f['row']['id'], 'namespace': f['namespace'], 'key': f['key'], 'old': f['old']} for f in writes],
    'tags': [{'id': i, 'added': a} for i, a in tags.items()],
    'body': [{'id': r['id'], 'old': products[r['id']]['descriptionHtml']} for r in body],
    'translations': [{'resource': r['resource'], 'key': k, 'old': old} for r, k, old in texts]
    + [{'resource': i, 'key': 'value', 'old': t['ar']['value']['value']} for i, t in before.items() if 'value' in t['ar']],
}
json.dump(backup, open(backup_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('backup', backup_path, flush=True)

for batch in chunks(writes, 25):
    result = gql('mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { field message } } }',
                 {'m': [{'ownerId': f['row']['id'], 'namespace': f['namespace'], 'key': f['key'], 'type': 'single_line_text_field', 'value': f['row']['proposed']} for f in batch]},
                 mutation=True)['metafieldsSet']
    if result['userErrors']:
        print('ERR fields', result['userErrors'], [f['row']['handle'] for f in batch])
    print('fields', len(batch), 'sent', flush=True)
if tags:
    aliased('tags', list(tags.items()), lambda t: ('tagsAdd', {'id': ('ID!', t[0]), 'tags': ('[String!]!', t[1])}), 15)
for r in body:
    result = gql('mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { userErrors { message } } }',
                 {'p': {'id': r['id'], 'descriptionHtml': r['proposed']}}, mutation=True)['productUpdate']
    print('description', r['handle'], result['userErrors'] or 'written')

# Arabic for the new field values, then the other translations
products = read_products(sorted({f['row']['id'] for f in fields}))
new_fields = []
for f in fields:
    m = next((m for m in products.get(f['row']['id'], {}).get('metafields', {}).get('nodes', []) if m['namespace'] == f['namespace'] and m['key'] == f['key']), None)
    if m and m['value'] == f['row']['proposed'] and f['row'].get('ar'):
        new_fields.append((m['id'], f['row']['ar']))
fresh = read_translations(sorted({i for i, _ in new_fields} | {r['resource'] for r, _, _ in texts}))
wanted = []
for i, arabic in new_fields:
    t = fresh.get(i)
    if t and 'value' in t['content'] and (t['ar'].get('value', {}).get('value') != arabic or t['ar']['value'].get('outdated')):
        wanted.append((i, 'value', arabic, t['content']['value']['digest']))
for r, key, _ in texts:
    wanted.append((r['resource'], key, r['proposed'], fresh[r['resource']]['content'][key]['digest']))
print('translations to send', len(wanted), flush=True)
register(wanted)
print('finished | rollback: python scripts/apply-product-gaps.py --rollback', backup_path)
