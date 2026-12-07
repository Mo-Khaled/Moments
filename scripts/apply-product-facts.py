"""Longevity and projection for the 16 best sellers the owner approved on 2026-12-05 (data/reports/product-facts-proposal.csv,
Parfumo community scores; Nightly Donna, Qasida Al Badr, Almas Tuwaiq and Black Cavalier VI skipped; Fakhar checked
against Parfumo's notes and bottle first). The app reads custom.longevity and custom.projection through the Storefront
API and shows them in plain words in English and Arabic (lib/productExtras.ts), so the values stay in English.

DRY RUN unless --apply. With --apply it:
  1. creates the two definitions if missing (single line text, the allowed values only, storefront PUBLIC_READ),
  2. backs up the current values of the 16 products to data/backups/product-facts-before-<time>.json,
  3. writes the values with metafieldsSet.
--rollback <backup> restores the backed-up values (deletes the ones that were empty before).
MOMENTS store only.
"""
import csv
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

DEFINITIONS = {
    "longevity": ("Longevity", "How long the scent lasts on skin (community scores)", ["Short", "Moderate", "Long lasting"]),
    "projection": ("Projection", "How far the scent reaches (community scores)", ["Close to skin", "Moderate", "Strong"]),
}
SKIP = {"nightly-donna", "qasida-al-badr", "tuwaiq", "black-cavalier-vi-perfume"}


def approved():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "reports", "product-facts-proposal.csv"), encoding="utf-8")))
    picked = [r for r in rows if r["longevity"] and r["projection"] and r["handle"] not in SKIP]
    if len(picked) != 16:
        sys.exit(f"stop: expected the 16 approved rows, found {len(picked)}")
    return picked


def definitions():
    q = """{ metafieldDefinitions(first: 50, ownerType: PRODUCT, namespace: "custom") { nodes { id key access { storefront } } } }"""
    return {n["key"]: n for n in gql(q)["metafieldDefinitions"]["nodes"]}


def create_definition(key):
    name, description, choices = DEFINITIONS[key]
    m = """mutation($d: MetafieldDefinitionInput!) { metafieldDefinitionCreate(definition: $d) {
      createdDefinition { id key } userErrors { field message code } } }"""
    d = {
        "name": name, "namespace": "custom", "key": key, "description": description, "ownerType": "PRODUCT",
        "type": "single_line_text_field",
        "validations": [{"name": "choices", "value": json.dumps(choices)}],
        "access": {"storefront": "PUBLIC_READ"},
    }
    r = gql(m, {"d": d}, mutation=True)["metafieldDefinitionCreate"]
    if r["userErrors"]:
        raise RuntimeError(f"{key}: {r['userErrors']}")
    print("definition created:", r["createdDefinition"])


def products(handles):
    out = {}
    for h in handles:
        q = """query($h: String!) { productByHandle(handle: $h) { id handle title
          longevity: metafield(namespace: "custom", key: "longevity") { value }
          projection: metafield(namespace: "custom", key: "projection") { value } } }"""
        p = gql(q, {"h": h})["productByHandle"]
        if not p:
            sys.exit(f"stop: no product {h}")
        out[h] = p
    return out


def set_values(entries):
    m = """mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { metafields { key value } userErrors { field message } } }"""
    for i in range(0, len(entries), 25):
        r = gql(m, {"m": entries[i:i + 25]}, mutation=True)["metafieldsSet"]
        if r["userErrors"]:
            raise RuntimeError(r["userErrors"])


def delete_values(pairs):
    m = """mutation($m: [MetafieldIdentifierInput!]!) { metafieldsDelete(metafields: $m) { userErrors { field message } } }"""
    if pairs:
        r = gql(m, {"m": pairs}, mutation=True)["metafieldsDelete"]
        if r["userErrors"]:
            raise RuntimeError(r["userErrors"])


def main():
    if "--rollback" in sys.argv:
        data = json.load(open(sys.argv[sys.argv.index("--rollback") + 1], encoding="utf-8"))
        restore, remove = [], []
        for p in data["products"]:
            for key in DEFINITIONS:
                before = p[key]
                if before is None:
                    remove.append({"ownerId": p["id"], "namespace": "custom", "key": key})
                else:
                    restore.append({"ownerId": p["id"], "namespace": "custom", "key": key, "type": "single_line_text_field", "value": before})
        set_values(restore)
        delete_values(remove)
        print(f"rolled back: {len(restore)} restored, {len(remove)} removed (definitions kept)")
        return
    rows = approved()
    defs = definitions()
    for key in DEFINITIONS:
        print(f"definition custom.{key}:", f"exists, storefront {defs[key]['access']['storefront']}" if key in defs else "missing, will be created")
    found = products([r["handle"] for r in rows])
    for r in rows:
        p = found[r["handle"]]
        now = (p["longevity"] or {}).get("value"), (p["projection"] or {}).get("value")
        print(f"{r['handle']:40} {now} -> ({r['longevity']!r}, {r['projection']!r})")
    if not APPLY:
        print("dry run: add --apply to write")
        return
    for key in DEFINITIONS:
        if key not in defs:
            create_definition(key)
        elif defs[key]["access"]["storefront"] != "PUBLIC_READ":
            sys.exit(f"stop: custom.{key} exists without storefront access; not changed")
    os.makedirs(BACKUPS, exist_ok=True)
    path = os.path.join(BACKUPS, time.strftime("product-facts-before-%Y-%m-%d-%H%M%S.json"))
    json.dump({"products": [{"id": p["id"], "handle": h, "longevity": (p["longevity"] or {}).get("value"),
                             "projection": (p["projection"] or {}).get("value")} for h, p in found.items()]},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("backup:", path)
    entries = []
    for r in rows:
        pid = found[r["handle"]]["id"]
        for key in DEFINITIONS:
            entries.append({"ownerId": pid, "namespace": "custom", "key": key, "type": "single_line_text_field", "value": r[key]})
    set_values(entries)
    print(f"written: {len(entries)} values on {len(rows)} products")


if __name__ == "__main__":
    main()
