"""Arabic store content (Step 2): DRY RUN unless --apply. Rows come from data/translations/arabic-dry-run.py.
usage: python scripts/apply-arabic.py              -> docs/dry-runs/arabic-store.md, writes nothing to the store
       python scripts/apply-arabic.py --apply      -> only after the owner's yes: backs up the current Arabic of every
                                                     row to data/backups/arabic-before-<time>.json, then registers
       python scripts/apply-arabic.py --rollback <backup file>   -> puts the backed-up Arabic back (removes added ones)
"""
import datetime
import glob
import html
import json
import os
import re
import runpy
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SPEC = runpy.run_path(os.path.join(ROOT, 'data', 'translations', 'arabic-dry-run.py'))
BACKUP = sorted(p for p in glob.glob(os.path.join(ROOT, 'data', 'backups', 'translations-*')) if os.path.isdir(p))[-1]
READ = """query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key value digest }
  translations(locale: "ar") { key value } } }"""
WRITE = """mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) {
  userErrors { field message } } }"""


def plain(v):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', v or ''))).strip()


def theme_rows():
    """THEME_TEXT rows resolved against the backup: every live-theme template text whose key and template match."""
    templates = json.load(open(os.path.join(BACKUP, 'ONLINE_STORE_THEME_JSON_TEMPLATE.json'), encoding='utf-8'))
    out = []
    for fragment, template, value, why in SPEC['THEME_TEXT']:
        for node in templates:
            name = node['resourceId'].split('/')[-1].split('?')[0]
            if template != 'page' and name != template:
                continue
            for c in node['translatableContent']:
                if fragment in c['key'] and (template != 'page' or plain(c['value']).startswith('100% original, sealed. Find')):
                    out.append((node['resourceId'], c['key'], value, why))
    return out


rows = SPEC['ROWS'] + theme_rows()

if '--rollback' in sys.argv:
    saved = json.load(open(sys.argv[sys.argv.index('--rollback') + 1], encoding='utf-8'))
    for b in saved:
        if b['ar']:
            r = gql(WRITE, {'id': b['id'], 't': [{'key': b['key'], 'locale': 'ar', 'value': b['ar'], 'translatableContentDigest': b['digest']}]}, mutation=True)
        else:
            r = gql('mutation($id: ID!, $k: [String!]!) { translationsRemove(resourceId: $id, translationKeys: $k, locales: ["ar"]) { userErrors { message } } }',
                    {'id': b['id'], 'k': [b['key']]}, mutation=True)
        print('restored', b['id'], b['key'], r)
    sys.exit()

# 1. English page text first (owner-approved changes to the English itself), so the Arabic is not outdated at once
PAGE_UPDATE = 'mutation($p: PageUpdateInput!, $id: ID!) { pageUpdate(id: $id, page: $p) { userErrors { message } } }'
if '--apply' in sys.argv:
    for pid, body in SPEC.get('PAGE_EN', {}).items():
        before = gql('query($id: ID!) { page(id: $id) { body } }', {'id': pid})['page']['body']
        stamp0 = datetime.datetime.now().strftime('%Y%m%d-%H%M')
        json.dump({'id': pid, 'body': before}, open(os.path.join(ROOT, 'data', 'backups', f'page-en-before-{stamp0}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        r = gql(PAGE_UPDATE, {'id': pid, 'p': {'body': body}}, mutation=True)['pageUpdate']
        print('English page', pid, r['userErrors'] or 'ok')

current = []
for rid, key, value, why in rows:
    r = gql(READ, {'id': rid})['translatableResource']
    content = next((c for c in r['translatableContent'] if c['key'] == key), None)
    if not content:
        raise SystemExit(f'no field {key} on {rid}')
    ar = next((t['value'] for t in r['translations'] if t['key'] == key), '')
    current.append({'id': rid, 'key': key, 'digest': content['digest'], 'en': content['value'], 'ar': ar, 'new': value, 'why': why})

doc = os.path.join(ROOT, 'docs', 'dry-runs', 'arabic-store.md')
with open(doc, 'w', encoding='utf-8', newline='\n') as f:
    f.write(f'# Arabic store content: dry run ({datetime.date.today()})\n\n{len(current)} fields. Nothing has been written. '
            'Returns wording is frozen and not in this list. Read from the store just now.\n\n')
    for pid in SPEC.get('PAGE_EN', {}):
        f.write(f'**Step 0, English first:** {pid.split("/", 3)[-1]} body_html. The shipping page follows the English shipping '
                'policy: fee 118 EGP (was 80), free over 3,000 EGP (was 2,500), the same-day option removed, delivery "2–5 business '
                'days after your order is confirmed". The Returns paragraph is unchanged.\n\n')
    f.write('| # | Resource | Field | Why | Current Arabic | Proposed Arabic |\n|---|---|---|---|---|---|\n')
    cut = lambda s: plain(s)[:160].replace('|', '/') + ('…' if len(plain(s)) > 160 else '')
    for i, c in enumerate(current, 1):
        f.write(f"| {i} | {c['id'].split('/', 3)[-1]} | {c['key'][-40:]} | {c['why']} | {cut(c['ar']) or '(none)'} | {cut(c['new'])} |\n")
print(len(current), 'rows ->', doc)

if '--apply' not in sys.argv:
    print('DRY RUN: nothing written.')
    sys.exit()

stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M')
backup = os.path.join(ROOT, 'data', 'backups', f'arabic-before-{stamp}.json')
json.dump(current, open(backup, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for c in current:
    r = gql(WRITE, {'id': c['id'], 't': [{'key': c['key'], 'locale': 'ar', 'value': c['new'], 'translatableContentDigest': c['digest']}]}, mutation=True)['translationsRegister']
    print('ok ' if not r['userErrors'] else 'ERR', c['id'], c['key'], r['userErrors'] or '')
print('backup:', backup, '| rollback: python scripts/apply-arabic.py --rollback', backup)
