"""Skincare product names stay in their original language on Arabic pages (owner 2026-12-07: "I do not want to translate
the name of the product, just the contents"; scope chosen by the owner: skincare only, perfumes keep their Arabic names).

Removes the Arabic "title" and "meta_title" translations of every product with product type Skincare or in the
self-care-moment collection. Descriptions, ingredients and every other Arabic field stay. DRY RUN unless --apply.
--apply backs the Arabic values up first (data/backups/self-care-ar-titles-before-<time>.json).
--rollback <backup> registers them again.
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
KEYS = ("title", "meta_title")


def products():
    seen = {}
    for p in gql('{ products(first: 100, query: "product_type:Skincare") { nodes { id handle title } } }')["products"]["nodes"]:
        seen[p["id"]] = p
    c = gql('{ collectionByHandle(handle: "self-care-moment") { products(first: 100) { nodes { id handle title } } } }')
    for p in (c["collectionByHandle"] or {}).get("products", {}).get("nodes", []):
        seen[p["id"]] = p
    return list(seen.values())


def ar_values(pid):
    r = gql('query($id:ID!){ translatableResource(resourceId:$id){ translatableContent{ key digest } translations(locale:"ar"){ key value } } }',
            {"id": pid})["translatableResource"]
    digests = {c["key"]: c["digest"] for c in r["translatableContent"]}
    return {t["key"]: t["value"] for t in r["translations"] if t["key"] in KEYS}, digests


if "--rollback" in sys.argv:
    rows = json.load(open(sys.argv[sys.argv.index("--rollback") + 1], encoding="utf-8"))
    for row in rows:
        _, digests = ar_values(row["id"])
        t = [{"key": k, "locale": "ar", "value": v, "translatableContentDigest": digests[k]} for k, v in row["ar"].items()]
        if t:
            out = gql('mutation($id:ID!,$t:[TranslationInput!]!){ translationsRegister(resourceId:$id, translations:$t){ userErrors{ message } } }',
                      {"id": row["id"], "t": t}, mutation=True)["translationsRegister"]
            print(row["handle"], out["userErrors"] or "restored")
    sys.exit(0)

rows = []
for p in products():
    ar, _ = ar_values(p["id"])
    rows.append({"id": p["id"], "handle": p["handle"], "title": p["title"], "ar": ar})
    print(f"{p['handle']}: {p['title']!r} | ar: {ar}")
print(len(rows), "products,", sum(1 for r in rows if r["ar"]), "with Arabic title or SEO title")

if "--apply" not in sys.argv:
    print("dry run: nothing written (add --apply)")
    sys.exit(0)

os.makedirs(os.path.join(ROOT, "data", "backups"), exist_ok=True)
backup = os.path.join(ROOT, "data", "backups", f"self-care-ar-titles-before-{time.strftime('%Y-%m-%d-%H%M%S')}.json")
json.dump(rows, open(backup, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("backup", backup)
for r in rows:
    if not r["ar"]:
        continue
    out = gql('mutation($id:ID!,$k:[String!]!){ translationsRemove(resourceId:$id, translationKeys:$k, locales:["ar"]){ userErrors{ message } } }',
              {"id": r["id"], "k": list(r["ar"].keys())}, mutation=True)["translationsRemove"]
    if out["userErrors"]:
        sys.exit(f"stop at {r['handle']}: {out['userErrors']}")
left = sum(1 for r in rows if ar_values(r["id"])[0])
print("verified: no Arabic titles left" if not left else f"{left} still have Arabic titles")
