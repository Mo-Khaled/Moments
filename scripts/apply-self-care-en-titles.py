"""English titles without medical or whitening claims (owner 2026-12-05): Starville and Bobai. Only the product title
changes (not the handle, SEO title or Arabic). Each product must still have the old title, or the run stops.

DRY RUN unless --apply. --apply backs up the titles (data/backups/self-care-en-titles-before-<time>.json) and then
writes them. --rollback <backup> puts them back. MOMENTS store only.
"""
import importlib.util
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
spec = importlib.util.spec_from_file_location("apply_descriptions", os.path.join(ROOT, "scripts", "apply-descriptions.py"))
ad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ad)
if ad.STORE != "dezrva-2z.myshopify.com":
    sys.exit(f"stop: apply-descriptions.py points at {ad.STORE}, not the MOMENTS store")
gql = ad.gql

TITLES = {
    "starville-acne-prone-skin-facial-cleanser-200ml": ("Starville Acne-Prone Skin Facial Cleanser - 200ml", "Starville Facial Cleanser for Oily Skin - 200ml"),
    "bobai-sunscreen-extra-lightening-gel-spf-50-50gm": ("Bobai Sunscreen Extra Lightening Gel SPF 50 - 50gm", "Bobai Sunscreen Gel SPF 50 - 50gm"),
}


def set_title(pid, title):
    r = gql("mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { product { title } userErrors { field message } } }",
            {"p": {"id": pid, "title": title}}, mutation=True)["productUpdate"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])
    return r["product"]["title"]


def main():
    if "--rollback" in sys.argv:
        for p in json.load(open(sys.argv[sys.argv.index("--rollback") + 1], encoding="utf-8"))["products"]:
            print("restored:", set_title(p["id"], p["title"]))
        return
    plan = []
    for handle, (old, new) in TITLES.items():
        p = gql("query($h: String!) { productByIdentifier(identifier: {handle: $h}) { id title } }", {"h": handle})["productByIdentifier"]
        if p["title"] != old:
            sys.exit(f"stop: {handle} is now '{p['title']}', expected '{old}'")
        print(f"{handle}\n  now: {old}\n  new: {new}")
        plan.append({"id": p["id"], "handle": handle, "title": old, "new": new})
    if "--apply" not in sys.argv:
        print("dry run: add --apply to write")
        return
    path = os.path.join(ROOT, "data", "backups", time.strftime("self-care-en-titles-before-%Y-%m-%d-%H%M%S.json"))
    json.dump({"products": [{k: p[k] for k in ("id", "handle", "title")} for p in plan]}, open(path, "w", encoding="utf-8"), indent=1)
    print("backup:", path)
    for p in plan:
        print("written:", set_title(p["id"], p["new"]))


if __name__ == "__main__":
    main()
