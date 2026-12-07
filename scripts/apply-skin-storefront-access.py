"""Let the app read the skincare data the website shows (decisions 275, 276): storefront access PUBLIC_READ on the
product metafield definitions in KEYS, which the website's skincare filters and product page already use. Today their
storefront access is NONE, so the Storefront API (the app) gets null.

Only the definitions' storefront access changes: no values, no other definition, nothing on the theme.

DRY RUN unless --apply. --apply backs up every definition's access (data/backups/skin-storefront-access-before-<time>.json)
and then updates them (read access only). --rollback <backup> puts the old access back. MOMENTS store only.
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

# the website's skincare cards, filters and product page (blocks moments-skincare-summary, moments-category-details,
# moments-category-facts, snippets moments-skincare-step, sections moments-skincare-routine): owner's yes 2026-12-05
KEYS = ["skin_types", "skin_product_type", "skin_needs", "skin_benefits", "texture", "spf", "skin_usage_time",
        "skin_key_ingredients", "how_to_use", "skin_routine", "skin_routine_step", "precautions", "ingredients",
        "routine_products"]
TARGET = "PUBLIC_READ"


def definition(key):
    nodes = gql(
        'query($k: String!) { metafieldDefinitions(first: 5, ownerType: PRODUCT, namespace: "custom", key: $k) {'
        " nodes { id name namespace key type { name } access { admin storefront } metafieldsCount } } }",
        {"k": key},
    )["metafieldDefinitions"]["nodes"]
    if len(nodes) != 1:
        sys.exit(f"stop: custom.{key}: {len(nodes)} definitions found")
    return nodes[0]


def set_access(key, storefront):
    r = gql(
        "mutation($d: MetafieldDefinitionUpdateInput!) { metafieldDefinitionUpdate(definition: $d) {"
        " updatedDefinition { key access { storefront } } userErrors { field message } } }",
        {"d": {"namespace": "custom", "key": key, "ownerType": "PRODUCT", "access": {"storefront": storefront}}},
        mutation=True,
    )["metafieldDefinitionUpdate"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])
    return r["updatedDefinition"]["access"]["storefront"]


def main():
    if "--rollback" in sys.argv:
        data = json.load(open(sys.argv[sys.argv.index("--rollback") + 1], encoding="utf-8"))
        for d in data["definitions"]:
            print("restored:", d["key"], set_access(d["key"], d["storefront"]))
        return
    now = [definition(k) for k in KEYS]
    for d in now:
        print(f"custom.{d['key']} ({d['type']['name']}, {d['metafieldsCount']} products): storefront {d['access']['storefront']} -> {TARGET}")
    if "--apply" not in sys.argv:
        print("dry run: add --apply to write")
        return
    path = os.path.join(ROOT, "data", "backups", time.strftime("skin-storefront-access-before-%Y-%m-%d-%H%M%S.json"))
    json.dump({"definitions": [{"key": d["key"], "storefront": d["access"]["storefront"]} for d in now]}, open(path, "w", encoding="utf-8"), indent=1)
    print("backup:", path)
    for d in now:
        print("written:", d["key"], set_access(d["key"], TARGET))


if __name__ == "__main__":
    main()
