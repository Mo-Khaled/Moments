"""Create the "MOMENTS gift bag" add-on product. DRY RUN unless --apply (only after the owner's yes).
usage: python scripts/create-gift-bag.py [--status unlisted|active]            -> shows the plan, writes nothing
       python scripts/create-gift-bag.py --status unlisted --apply             -> creates it
       python scripts/create-gift-bag.py --rollback                            -> archives it (and restores the rule)
unlisted (recommended): Shopify itself keeps it out of collections, search, recommendations and the sitemap.
active: also needs seo.hidden and a rule on "Under 300 EGP" (a smart collection by price), and the theme would have to
leave it out of recommendations. Publishing to the Online Store and Headless channels is the owner's step (the CLI has no
publications permission)."""
import json
import os
import sys
import urllib.request
import uuid
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module("apply-descriptions").gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IMAGE = os.path.join(ROOT, "data", "products", "moments-gift-bag-placeholder.png")
BACKUP = os.path.join(ROOT, "data", "backups", "gift-bag-before.json")
HANDLE = "moments-gift-bag"
TITLE, TITLE_AR = "MOMENTS gift bag", "كيس هدايا لحظات"
ALT = "MOMENTS gift bag (placeholder picture)"
STATUS = (sys.argv[sys.argv.index("--status") + 1] if "--status" in sys.argv else "unlisted").upper()
assert STATUS in ("UNLISTED", "ACTIVE")


def product_input(image_source):
    data = {
        "handle": HANDLE, "title": TITLE, "vendor": "MOMENTS", "productType": "Gift Bag", "status": STATUS, "tags": [],
        "productOptions": [{"name": "Title", "values": [{"name": "Default Title"}]}],
        "variants": [{"optionValues": [{"optionName": "Title", "name": "Default Title"}], "price": "80.00", "taxable": True,
                      "inventoryItem": {"tracked": False, "requiresShipping": True}}],
        "files": [{"originalSource": image_source, "contentType": "IMAGE", "alt": ALT}],
    }
    if STATUS == "ACTIVE":
        data["metafields"] = [{"namespace": "seo", "key": "hidden", "type": "number_integer", "value": "1"}]
    return data


def existing():
    return gql('query($h: String!) { productByHandle(handle: $h) { id status } }', {"h": HANDLE})["productByHandle"]


def price_collection():
    return gql('{ collectionByHandle(handle: "under-300-egp") { id ruleSet { appliedDisjunctively rules { column relation condition } } } }')["collectionByHandle"]


def upload():
    q = """mutation($input: [StagedUploadInput!]!) { stagedUploadsCreate(input: $input) {
      stagedTargets { url resourceUrl parameters { name value } } userErrors { message } } }"""
    t = gql(q, {"input": [{"resource": "IMAGE", "filename": os.path.basename(IMAGE), "mimeType": "image/png", "httpMethod": "POST"}]}, mutation=True)["stagedUploadsCreate"]
    assert not t["userErrors"], t["userErrors"]
    target = t["stagedTargets"][0]
    boundary = uuid.uuid4().hex
    body = b"".join(f'--{boundary}\r\nContent-Disposition: form-data; name="{p["name"]}"\r\n\r\n{p["value"]}\r\n'.encode() for p in target["parameters"])
    body += f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{os.path.basename(IMAGE)}"\r\nContent-Type: image/png\r\n\r\n'.encode()
    body += open(IMAGE, "rb").read() + f"\r\n--{boundary}--\r\n".encode()
    urllib.request.urlopen(urllib.request.Request(target["url"], data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}), timeout=60)
    return target["resourceUrl"]


def set_rules(collection_id, rule_set):
    r = gql("mutation($input: CollectionInput!) { collectionUpdate(input: $input) { userErrors { message } } }",
            {"input": {"id": collection_id, "ruleSet": rule_set}}, mutation=True)["collectionUpdate"]
    assert not r["userErrors"], r["userErrors"]


if "--rollback" in sys.argv:
    p = existing()
    if p:
        gql('mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { userErrors { message } } }', {"p": {"id": p["id"], "status": "ARCHIVED"}}, mutation=True)
        print("archived", p["id"])
    if os.path.exists(BACKUP):
        b = json.load(open(BACKUP, encoding="utf-8"))
        if b.get("under_300"):
            set_rules(b["under_300"]["id"], b["under_300"]["ruleSet"])
            print("restored the Under 300 EGP rules")
    sys.exit()

current, collection = existing(), price_collection()
print("existing product with this handle:", current or "none")
print(json.dumps(product_input("<uploaded " + os.path.basename(IMAGE) + ">"), ensure_ascii=False, indent=1))
print("Arabic title:", TITLE_AR)
if STATUS == "ACTIVE":
    print("also: add rule TYPE NOT_EQUALS 'Gift Bag' to the smart collection under-300-egp:", json.dumps(collection["ruleSet"]))
if "--apply" not in sys.argv:
    print("DRY RUN: nothing written.")
    sys.exit()
assert not current, "a product with this handle already exists"
os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
json.dump({"product": current, "under_300": collection if STATUS == "ACTIVE" else None}, open(BACKUP, "w", encoding="utf-8"), indent=1)
if STATUS == "ACTIVE":
    rules = collection["ruleSet"]
    set_rules(collection["id"], {"appliedDisjunctively": False, "rules": rules["rules"] + [{"column": "TYPE", "relation": "NOT_EQUALS", "condition": "Gift Bag"}]})
r = gql("""mutation($input: ProductSetInput!) { productSet(synchronous: true, input: $input) {
  product { id handle status } userErrors { field message } } }""", {"input": product_input(upload())}, mutation=True)["productSet"]
assert not r["userErrors"], r["userErrors"]
product = r["product"]
digest = next(c["digest"] for c in gql('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest } } }',
                                       {"id": product["id"]})["translatableResource"]["translatableContent"] if c["key"] == "title")
t = gql("mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { message } } }",
        {"id": product["id"], "t": [{"key": "title", "locale": "ar", "value": TITLE_AR, "translatableContentDigest": digest}]}, mutation=True)["translationsRegister"]
assert not t["userErrors"], t["userErrors"]
print("created", product, "| now publish it to Online Store and Headless in the admin")
