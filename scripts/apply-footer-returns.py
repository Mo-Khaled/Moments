"""Footer menu (owner decision 2026-11-28): keep only the link to Shopify's Refund policy, named "Returns policy", and
remove the "Returns & Exchange Policy" page link. The menu as it was is saved first.
usage: python scripts/apply-footer-returns.py [--apply | --rollback <backup>]   (without a flag: shows the change only)"""
import datetime
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MENU = 'gid://shopify/Menu/256434634943'
DROP = 'gid://shopify/MenuItem/645255397567'
RENAME = {'gid://shopify/MenuItem/654711521471': 'Returns policy'}
UPDATE = """mutation($id: ID!, $title: String!, $handle: String!, $items: [MenuItemUpdateInput!]!) {
  menuUpdate(id: $id, title: $title, handle: $handle, items: $items) { userErrors { field message } } }"""


def read():
    m = gql('query($id: ID!) { menu(id: $id) { id title handle items { id title type url resourceId items { id } } } }', {'id': MENU})['menu']
    assert all(not i['items'] for i in m['items']), 'nested items: not handled'
    return m


def write(menu, items):
    out = []
    for i in items:
        item = {'title': i['title'], 'type': i['type']}
        if i.get('id'):
            item['id'] = i['id']
        if i.get('resourceId'):
            item['resourceId'] = i['resourceId']
        else:
            item['url'] = i['url']
        out.append(item)
    r = gql(UPDATE, {'id': menu['id'], 'title': menu['title'], 'handle': menu['handle'], 'items': out}, mutation=True)['menuUpdate']
    assert not r['userErrors'], r['userErrors']


menu = read()
if '--rollback' in sys.argv:
    saved = json.load(open(sys.argv[sys.argv.index('--rollback') + 1], encoding='utf-8'))
    current = {i['id'] for i in menu['items']}
    write(saved, [i if i['id'] in current else {k: v for k, v in i.items() if k != 'id'} for i in saved['items']])
    print('menu restored (re-register the Arabic link titles with scripts/apply-arabic.py if needed)')
    sys.exit()

new = [dict(i, title=RENAME.get(i['id'], i['title'])) for i in menu['items'] if i['id'] != DROP]
print('before:', [i['title'] for i in menu['items']])
print('after: ', [i['title'] for i in new])
if '--apply' not in sys.argv:
    print('shown only; nothing written')
    sys.exit()
stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M')
backup = os.path.join(ROOT, 'data', 'backups', f'footer-menu-before-{stamp}.json')
json.dump(menu, open(backup, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
write(menu, new)
print('now:   ', [i['title'] for i in read()['items']], '| backup', backup)
