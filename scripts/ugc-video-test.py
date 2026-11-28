"""A temporary test of the product page's customer videos: uploads a short test clip, puts it in custom.ugc_videos of the
unlisted gift bag product only, and removes both again. usage: python scripts/ugc-video-test.py add <clip.webm> | remove
(add writes its ids to data/backups/ugc-test.json; remove deletes exactly those)."""
import json
import os
import sys
import time
import urllib.request
import uuid
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module('apply-descriptions').gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
STATE = os.path.join(ROOT, 'data', 'backups', 'ugc-test.json')
PRODUCT = 'gid://shopify/Product/15509492990143'

if sys.argv[1] == 'add':
    path = sys.argv[2]
    ext = path.rsplit('.', 1)[1]
    name, mime = f'moments-test-clip.{ext}', {'mp4': 'video/mp4', 'webm': 'video/webm'}[ext]
    current = gql('query($id: ID!) { product(id: $id) { metafield(namespace: "custom", key: "ugc_videos") { id value } } }', {'id': PRODUCT})['product']['metafield']
    assert not current, 'the product already has customer videos: not touching them'
    q = """mutation($input: [StagedUploadInput!]!) { stagedUploadsCreate(input: $input) {
      stagedTargets { url resourceUrl parameters { name value } } userErrors { message } } }"""
    t = gql(q, {'input': [{'resource': 'VIDEO', 'filename': name, 'mimeType': mime, 'httpMethod': 'POST', 'fileSize': str(os.path.getsize(path))}]}, mutation=True)['stagedUploadsCreate']
    assert not t['userErrors'], t['userErrors']
    target = t['stagedTargets'][0]
    boundary = uuid.uuid4().hex
    body = b''.join(f'--{boundary}\r\nContent-Disposition: form-data; name="{x["name"]}"\r\n\r\n{x["value"]}\r\n'.encode() for x in target['parameters'])
    body += f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="moments-test-clip.webm"\r\nContent-Type: video/webm\r\n\r\n'.encode()
    body += open(path, 'rb').read() + f'\r\n--{boundary}--\r\n'.encode()
    urllib.request.urlopen(urllib.request.Request(target['url'], data=body, headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}), timeout=120)
    r = gql('mutation($f: [FileCreateInput!]!) { fileCreate(files: $f) { files { id fileStatus } userErrors { message } } }',
            {'f': [{'originalSource': target['resourceUrl'], 'contentType': 'VIDEO', 'alt': 'TEST clip (will be deleted)'}]}, mutation=True)['fileCreate']
    assert not r['userErrors'], r['userErrors']
    file_id = r['files'][0]['id']
    json.dump({'file': file_id}, open(STATE, 'w'))
    for _ in range(40):
        node = gql('query($id: ID!) { node(id: $id) { ... on Video { fileStatus } } }', {'id': file_id})['node']
        if node['fileStatus'] in ('READY', 'FAILED'):
            break
        time.sleep(8)
    print('video', file_id, node['fileStatus'])
    assert node['fileStatus'] == 'READY'
    s = gql('mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { message } } }',
            {'m': [{'ownerId': PRODUCT, 'namespace': 'custom', 'key': 'ugc_videos', 'type': 'list.file_reference', 'value': json.dumps([file_id])}]}, mutation=True)['metafieldsSet']
    print('metafield', s['userErrors'] or 'set')
else:
    state = json.load(open(STATE))
    d = gql('mutation($m: [MetafieldIdentifierInput!]!) { metafieldsDelete(metafields: $m) { userErrors { message } } }',
            {'m': [{'ownerId': PRODUCT, 'namespace': 'custom', 'key': 'ugc_videos'}]}, mutation=True)['metafieldsDelete']
    print('metafield removed', d['userErrors'] or 'ok')
    f = gql('mutation($ids: [ID!]!) { fileDelete(fileIds: $ids) { deletedFileIds userErrors { message } } }', {'ids': [state['file']]}, mutation=True)['fileDelete']
    print('file deleted', f['deletedFileIds'], f['userErrors'] or '')
    os.remove(STATE)
