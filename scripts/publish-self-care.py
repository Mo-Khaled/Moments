"""Publishes the self-care products (product type Skincare, and every product in the self-care-moment collection) on the
Online Store and on the app's sales channel. DRY RUN unless --apply. Backs up which channels each product was on first;
--rollback unpublishes from exactly the channels this script added. Owner's yes: 2026-12-05 ("Publish all the
self-care products on the Online Store and the app channel").

Needs the read_publications and write_publications scopes, which the CLI login did not have on 2026-12-05. The owner
grants them once (it opens the browser for the owner to approve; never done by Claude):
  shopify store auth --store dezrva-2z.myshopify.com --scopes read_products,write_products,read_translations,write_translations,read_publications,write_publications

usage:
  python scripts/publish-self-care.py                      # lists the store's channels and what would change
  python scripts/publish-self-care.py --app "<channel name>" --apply
  python scripts/publish-self-care.py --rollback data/backups/publish-self-care-before-<time>.json
The app channel is the one the app's Storefront token belongs to; its name is printed by the dry run.
"""
import importlib.util
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKUPS = os.path.join(ROOT, "data", "backups")
spec = importlib.util.spec_from_file_location("apply_descriptions", os.path.join(ROOT, "scripts", "apply-descriptions.py"))
ad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ad)
if ad.STORE != "dezrva-2z.myshopify.com":
    sys.exit(f"stop: apply-descriptions.py points at {ad.STORE}, not the MOMENTS store")
gql = ad.gql
APPLY = "--apply" in sys.argv


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def publications():
    return gql("{ publications(first: 30) { nodes { id name } } }")["publications"]["nodes"]


def products(pubs):
    on = " ".join(f'p{i}: publishedOnPublication(publicationId: "{p["id"]}")' for i, p in enumerate(pubs))
    q = "query($q: String!) { products(first: 100, query: $q) { nodes { id handle title status " + on + " } } }"
    found = {}
    for query in ("product_type:Skincare", "collection_id:491067244735"):
        for n in gql(q, {"q": query})["products"]["nodes"]:
            found[n["id"]] = n
    return list(found.values())


def main():
    if "--rollback" in sys.argv:
        data = json.load(open(arg("--rollback"), encoding="utf-8"))
        for c in data["changes"]:
            gql("mutation($id: ID!, $in: [PublicationInput!]!) { publishableUnpublish(id: $id, input: $in) { userErrors { message } } }",
                {"id": c["id"], "in": [{"publicationId": p} for p in c["added"]]}, mutation=True)
            print("undone:", c["handle"])
        return
    pubs = publications()
    print("channels:", [p["name"] for p in pubs])
    online = next((p for p in pubs if p["name"] == "Online Store"), None)
    app = next((p for p in pubs if p["name"] == arg("--app")), None) if arg("--app") else None
    if not online:
        sys.exit("stop: no Online Store channel found")
    if not app:
        print('pass --app "<channel name>" with the app\'s channel from the list above')
    targets = [p for p in (online, app) if p]
    items = products(pubs)
    changes = []
    for n in items:
        flags = {p["id"]: n[f"p{i}"] for i, p in enumerate(pubs)}
        added = [p["id"] for p in targets if not flags[p["id"]]]
        print(n["handle"], n["status"], "| add to:", [p["name"] for p in targets if p["id"] in added] or "nothing")
        if n["status"] != "ACTIVE":
            print("   not Active: left alone (owner to decide)")
            continue
        if added:
            changes.append({"id": n["id"], "handle": n["handle"], "before": flags, "added": added})
    if not APPLY or not app:
        print(f"dry run: {len(changes)} products would be published; add --app and --apply to write")
        return
    os.makedirs(BACKUPS, exist_ok=True)
    path = os.path.join(BACKUPS, time.strftime("publish-self-care-before-%Y-%m-%d-%H%M%S.json"))
    json.dump({"changes": changes}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("backup:", path)
    for c in changes:
        e = gql("mutation($id: ID!, $in: [PublicationInput!]!) { publishablePublish(id: $id, input: $in) { userErrors { message } } }",
                {"id": c["id"], "in": [{"publicationId": p} for p in c["added"]]}, mutation=True)["publishablePublish"]["userErrors"]
        if e:
            raise RuntimeError(f"{c['handle']}: {e}")
        print("published:", c["handle"])


if __name__ == "__main__":
    main()
