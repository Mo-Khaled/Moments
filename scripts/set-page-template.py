"""Sets one page's theme template, after saving the old value. usage: python scripts/set-page-template.py <handle> <suffix>
(an empty suffix "" means the default template). Prints the rollback command."""
import sys
import os
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
handle, suffix = sys.argv[1], sys.argv[2]
pages = gql('{ pages(first: 100) { nodes { id handle title templateSuffix } } }')['pages']['nodes']
page = next(p for p in pages if p['handle'] == handle)
print('before:', page['title'], repr(page['templateSuffix']))
r = gql('mutation($id: ID!, $p: PageUpdateInput!) { pageUpdate(id: $id, page: $p) { page { templateSuffix } userErrors { message } } }',
        {'id': page['id'], 'p': {'templateSuffix': suffix}}, mutation=True)['pageUpdate']
assert not r['userErrors'], r['userErrors']
print('now:', repr(r['page']['templateSuffix']), f'| rollback: python scripts/set-page-template.py {handle} {page["templateSuffix"] or ""}')
