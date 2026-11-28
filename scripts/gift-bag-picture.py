"""Adds gift-bag.png to the existing "MOMENTS gift bag" product (owner approved 2026-11-28), with English alt text and its
Arabic translation. Creates no product. Skips the upload when the product already has a picture.
usage: python scripts/gift-bag-picture.py <png>"""
import os
import sys
import time
import urllib.request
import uuid
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
PRODUCT = 'gid://shopify/Product/15509492990143'
ALT, ALT_AR = 'MOMENTS gift bag', 'كيس هدايا لحظات'
path = sys.argv[1]
READ = 'query($id: ID!) { product(id: $id) { title media(first: 5) { nodes { id alt ... on MediaImage { status image { url width height } } } } } }'
p = gql(READ, {'id': PRODUCT})['product']
assert p['title'] == 'MOMENTS gift bag', p['title']
if not p['media']['nodes']:
    q = """mutation($input: [StagedUploadInput!]!) { stagedUploadsCreate(input: $input) {
      stagedTargets { url resourceUrl parameters { name value } } userErrors { message } } }"""
    t = gql(q, {'input': [{'resource': 'IMAGE', 'filename': 'moments-gift-bag.png', 'mimeType': 'image/png', 'httpMethod': 'POST'}]}, mutation=True)['stagedUploadsCreate']
    assert not t['userErrors'], t['userErrors']
    target = t['stagedTargets'][0]
    boundary = uuid.uuid4().hex
    body = b''.join(f'--{boundary}\r\nContent-Disposition: form-data; name="{x["name"]}"\r\n\r\n{x["value"]}\r\n'.encode() for x in target['parameters'])
    body += f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="moments-gift-bag.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
    body += open(path, 'rb').read() + f'\r\n--{boundary}--\r\n'.encode()
    urllib.request.urlopen(urllib.request.Request(target['url'], data=body, headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}), timeout=90)
    r = gql("""mutation($id: ID!, $m: [CreateMediaInput!]!) { productCreateMedia(productId: $id, media: $m) { media { ... on MediaImage { id } } mediaUserErrors { message } } }""",
            {'id': PRODUCT, 'm': [{'originalSource': target['resourceUrl'], 'mediaContentType': 'IMAGE', 'alt': ALT}]}, mutation=True)['productCreateMedia']
    assert not r['mediaUserErrors'], r['mediaUserErrors']
for _ in range(15):
    media = gql(READ, {'id': PRODUCT})['product']['media']['nodes']
    if media and media[0].get('status') == 'READY':
        break
    time.sleep(6)
m = media[0]
print('media', m['id'], m['status'], m['alt'], (m.get('image') or {}).get('width'))
mid = m['id']
c = gql('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key value digest } translations(locale: "ar") { key value } } }', {'id': mid})['translatableResource']
alt = next(x for x in c['translatableContent'] if x['key'] == 'alt')
res = gql('mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { message } } }',
          {'id': mid, 't': [{'key': 'alt', 'locale': 'ar', 'value': ALT_AR, 'translatableContentDigest': alt['digest']}]}, mutation=True)['translationsRegister']
print('arabic alt', res['userErrors'] or 'ok')
