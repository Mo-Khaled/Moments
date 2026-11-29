"""Every Arabic note name against its English note (owner 2026-11-29). DRY RUN by default: reads the store, saves today's
values (backup), writes the before -> after list to docs/dry-runs/note-arabic.md and data/products/note-arabic-rows.json.
Nothing is written to the store without --apply (only after the owner's yes).
  A  wrong ingredient: the English note changed after it was translated (Shopify marks these "outdated")
  B  mistranslated or missing
  C  the right ingredient, but not the glossary's wording (locales ar.json scent.note.*, docs/arabic-glossary.md)
usage: python scripts/note-arabic-audit.py [--apply --groups ABC] | --rollback <backup>
       python scripts/note-arabic-audit.py --check     read only; fails if any Arabic note name is outdated or missing.
                                                       Run it after every change to note fields (script or admin)."""
import collections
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
NOTE = re.compile(r'(top|heart|base)_notes_\d')
ROWS = path('data', 'products', 'note-arabic-rows.json')
REGISTER = 'mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { message } } }'

# B: English note -> correct Arabic where the store's wording means something else, is garbled, or is missing
MISTRANSLATED = {
    'candied fruits': ('فواكه مسكّرة', 'the Arabic says canned fruits'), 'cade': ('قطران العرعر', 'cade is juniper tar; the Arabic is a sound-alike'),
    'blackberry': ('توت أسود', 'the Arabic says raspberry'), 'blue coumarin': ('كومارين أزرق', 'spelling'),
    'cashmere musk': ('مسك الكشمير', 'the words are the wrong way round'), 'bourbon vetiver': ('نجيل الهند بوربون', 'the words are the wrong way round'),
    'driftwood': ('خشب طافٍ', 'grammar'), 'passion fruit': ('باشن فروت', 'a word-for-word translation that reads "fruit of emotion"'),
    'passionfruit': ('باشن فروت', 'a word-for-word translation that reads "fruit of emotion"'),
    'flower prism': ('موشور الزهور', 'no Arabic yet'), 'stardust': ('غبار النجوم', 'no Arabic yet'),
}
# C: glossary wording and one spelling for one note (the locale glossary is used where it has the note)
EXTRA_WORDING = {
    'oak': 'بلوط', 'moss': 'طحلب', 'cashmere': 'كشمير', 'opoponax': 'أوبوبانكس', 'vanilla bourbon': 'فانيليا بوربون', 'haiti vetiver': 'نجيل الهند الهايتي',
    'white amber': 'عنبر أبيض', 'mineral amber': 'عنبر معدني', 'carnation': 'قرنفل بستاني', 'cedrat': 'أترج', 'wild lavender': 'الخزامى البرية',
}
locale = lambda f: json.loads(re.sub(r'^\s*/\*.*?\*/', '', open(path('locales', f), encoding='utf-8').read(), flags=re.S))['scent']['note']
EN, AR = locale('en.default.json'), locale('ar.json')
GLOSSARY = {EN[s]['name'].lower(): AR[s]['name'] for s in EN if s in AR}


def read_store():
    """every note field: product, key, metafield id, English, Arabic, outdated, digest"""
    products, after = [], None
    while True:
        d = gql('query($a: String) { products(first: 50, after: $a) { pageInfo { hasNextPage endCursor } nodes { handle status metafields(first: 60, namespace: "custom") '
                '{ nodes { id key value } } } } }', {'a': after})['products']
        products += d['nodes']
        if not d['pageInfo']['hasNextPage']:
            break
        after = d['pageInfo']['endCursor']
    fields = [dict(handle=p['handle'], status=p['status'], key=m['key'], id=m['id'], en=m['value']) for p in products for m in p['metafields']['nodes'] if NOTE.fullmatch(m['key'])]
    found = {}
    for i in range(0, len(fields), 100):
        d = gql('query($ids: [ID!]!) { translatableResourcesByIds(first: 100, resourceIds: $ids) { nodes { resourceId translatableContent { key digest } '
                'translations(locale: "ar") { key value outdated } } } }', {'ids': [f['id'] for f in fields[i:i + 100]]})['translatableResourcesByIds']['nodes']
        for n in d:
            t = next((t for t in n['translations'] if t['key'] == 'value'), {})
            found[n['resourceId']] = (t.get('value', ''), t.get('outdated', False), next(c['digest'] for c in n['translatableContent'] if c['key'] == 'value'))
    for f in fields:
        f['ar'], f['outdated'], f['digest'] = found[f['id']]
    return fields


if '--rollback' in sys.argv:
    saved = json.load(open(sys.argv[2], encoding='utf-8'))
    for s in saved:
        digest = gql('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest } } }', {'id': s['id']})['translatableResource']['translatableContent']
        digest = next(c['digest'] for c in digest if c['key'] == 'value')
        if s['ar']:
            gql(REGISTER, {'id': s['id'], 't': [{'key': 'value', 'locale': 'ar', 'value': s['ar'], 'translatableContentDigest': digest}]}, mutation=True)
        else:
            gql('mutation($id: ID!) { translationsRemove(resourceId: $id, translationKeys: ["value"], locales: ["ar"]) { userErrors { message } } }', {'id': s['id']}, mutation=True)
    print('restored', len(saved))
    sys.exit()

if '--check' in sys.argv:
    bad = [f for f in read_store() if f['outdated'] or (f['status'] == 'ACTIVE' and f['en'].strip() and not f['ar'])]
    for f in bad:
        print(f['handle'], f['key'], f['en'], '|', f['ar'] or '(no Arabic)', '| outdated' if f['outdated'] else '')
    sys.exit(f'{len(bad)} note fields need their Arabic' if bad else 0)

if '--apply' in sys.argv:
    groups = sys.argv[sys.argv.index('--groups') + 1]
    rows = [r for r in json.load(open(ROWS, encoding='utf-8')) if r['group'] in groups]
    now = {f['id']: f for f in read_store()}
    ready = [r for r in rows if r['id'] in now and now[r['id']]['en'] == r['en'] and now[r['id']]['ar'] == r['ar']]
    print(len(ready), 'ready,', len(rows) - len(ready), 'changed since the dry run (left alone)')
    backup = path('data', 'backups', f'note-arabic-before-{datetime.datetime.now():%Y%m%d-%H%M%S}.json')
    json.dump([{'id': r['id'], 'ar': r['ar']} for r in ready], open(backup, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    failed = 0
    for i in range(0, len(ready), 15):
        batch = ready[i:i + 15]
        declare = ', '.join(f'$id{n}: ID!, $t{n}: [TranslationInput!]!' for n in range(len(batch)))
        parts = ' '.join(f'm{n}: translationsRegister(resourceId: $id{n}, translations: $t{n}) {{ userErrors {{ message }} }}' for n in range(len(batch)))
        variables = {}
        for n, r in enumerate(batch):
            variables[f'id{n}'] = r['id']
            variables[f't{n}'] = [{'key': 'value', 'locale': 'ar', 'value': r['new'], 'translatableContentDigest': now[r['id']]['digest']}]
        result = gql(f'mutation({declare}) {{ {parts} }}', variables, mutation=True)
        failed += sum(bool(result[f'm{n}']['userErrors']) for n in range(len(batch)))
    after = {f['id']: f for f in read_store()}
    wrong = [r for r in ready if after[r['id']]['ar'] != r['new'] or after[r['id']]['outdated']]
    print('written', len(ready) - len(wrong), '| errors', failed, '| not matching on read-back', len(wrong), '| rollback: python scripts/note-arabic-audit.py --rollback', backup)
    sys.exit()

fields = read_store()
backup = path('data', 'backups', f'note-arabic-all-{datetime.datetime.now():%Y%m%d-%H%M%S}.json')
json.dump([{'id': f['id'], 'handle': f['handle'], 'key': f['key'], 'en': f['en'], 'ar': f['ar']} for f in fields], open(backup, 'w', encoding='utf-8'), ensure_ascii=False)
# the store's usual Arabic for each English note, from the fields that are not outdated
usual = collections.defaultdict(collections.Counter)
for f in fields:
    if f['ar'] and not f['outdated']:
        usual[f['en'].strip().lower()][f['ar'].strip()] += 1
rows, unresolved = [], []
for f in fields:
    name = f['en'].strip(' .').lower()
    current = f['ar'].strip()
    wanted = GLOSSARY.get(name) or EXTRA_WORDING.get(name) or (MISTRANSLATED[name][0] if name in MISTRANSLATED else None) or (usual[name].most_common(1)[0][0] if usual.get(name) else None)
    other = next((n for n, c in usual.items() if n != name and c.get(current, 0) >= 5 and c.most_common(1)[0][0] == current), None)
    if f['outdated']:
        if not wanted:
            unresolved.append(f)
            continue
        group, why = 'A', 'the English note changed on 20 Nov; the Arabic is still the old note'
    elif name in MISTRANSLATED and current != MISTRANSLATED[name][0]:
        group, wanted, why = 'B', MISTRANSLATED[name][0], MISTRANSLATED[name][1]
    elif not current:
        group, why = 'B', 'no Arabic yet'
    elif other and current != wanted and usual[name].get(current, 0) <= 2 and name in GLOSSARY and GLOSSARY.get(other) == current:
        group, why = 'A', f'the Arabic names another note ({other})'
    elif (name in GLOSSARY or name in EXTRA_WORDING) and current != wanted:
        group, why = 'C', 'glossary wording' if name in GLOSSARY else 'one spelling for this note'
    else:
        continue
    if wanted:
        rows.append(dict(group=group, handle=f['handle'], status=f['status'], key=f['key'], id=f['id'], en=f['en'], ar=f['ar'], new=wanted, why=why))
    else:
        unresolved.append(f)
order = {'top': 0, 'heart': 1, 'base': 2}
rows.sort(key=lambda r: (r['group'], r['handle'], order[r['key'].split('_')[0]], r['key']))
json.dump(rows, open(ROWS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
TITLES = {'A': 'Wrong ingredient shown to Arabic shoppers', 'B': 'Mistranslated or missing', 'C': 'Right ingredient, wording differs from the glossary (optional)'}
with open(path('docs', 'dry-runs', 'note-arabic.md'), 'w', encoding='utf-8', newline='\n') as out:
    out.write(f'# Arabic note names: dry run (nothing written)\n\n{len(fields)} note fields checked. Backup of every current value: `{os.path.relpath(backup, ROOT)}`.\n\n'
              '| Group | Fields | Products |\n|---|---|---|\n')
    for g, title in TITLES.items():
        mine = [r for r in rows if r['group'] == g]
        out.write(f'| {g}. {title} | {len(mine)} | {len({r["handle"] for r in mine})} |\n')
    for g, title in TITLES.items():
        mine = [r for r in rows if r['group'] == g]
        out.write(f'\n## {g}. {title}\n')
        for handle in sorted({r['handle'] for r in mine}):
            items = [r for r in mine if r['handle'] == handle]
            out.write(f"\n### {handle}{'' if items[0]['status'] == 'ACTIVE' else ' (' + items[0]['status'].lower() + ')'}\n\n"
                      '| Field | English note | Current Arabic | Proposed Arabic |' + (' Why |' if g == 'B' else '') + '\n|---|---|---|---|' + ('---|' if g == 'B' else '') + '\n')
            for r in items:
                out.write(f"| {r['key'].replace('_notes_', ' ')} | {r['en']} | {r['ar'] or '(empty)'} | {r['new']} |" + (f" {r['why']} |" if g == 'B' else '') + '\n')
# every proposed name must still find the same picture on the Arabic page
table = dict(p.split('=', 1) for p in re.search(r"assign table = '~(.*?)~'", open(path('snippets', 'moments-note-lookup.liquid'), encoding='utf-8').read()).group(1).split('~'))
lost = sorted({(r['en'], r['new'], table.get(r['en'].strip().lower()), table.get(r['new'].lower())) for r in rows
               if table.get(r['en'].strip().lower()) and table.get(r['new'].lower()) != table.get(r['en'].strip().lower())})
json.dump(lost, open(path('data', 'products', 'note-arabic-lookup-gaps.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('fields', len(fields), '| outdated', sum(f['outdated'] for f in fields), '| rows', collections.Counter(r['group'] for r in rows),
      '| products', {g: len({r['handle'] for r in rows if r['group'] == g}) for g in 'ABC'}, '| unresolved', [(f['handle'], f['en']) for f in unresolved])
print('B', sorted({(r['en'], r['ar'], r['new']) for r in rows if r['group'] == 'B'}))
print('C', collections.Counter((r['en'].lower(), r['ar'], r['new']) for r in rows if r['group'] == 'C').most_common(40))
print('proposed names the picture lookup would not recognise yet:', lost)
print('backup', backup)
