"""Read-only scan (owner 2026-12-05): every phone number, WhatsApp/tel link and personal contact name in the MOMENTS
store's text, original and Arabic. Covers all translatable resources (pages, policies, menus and links, blogs,
articles, metaobjects, metafields, products, collections, shop, theme text and settings) and the shop's own fields.
Writes data/scans/contact-phone-<time>.json. Never writes to the store. MOMENTS store only.
"""
import importlib.util
import json
import os
import re
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
spec = importlib.util.spec_from_file_location("apply_descriptions", os.path.join(ROOT, "scripts", "apply-descriptions.py"))
ad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ad)
if ad.STORE != "dezrva-2z.myshopify.com":
    sys.exit(f"stop: apply-descriptions.py points at {ad.STORE}, not the MOMENTS store")
gql = ad.gql

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else ".")
from phonescan import hits  # noqa: E402

NAMES = re.compile(r"mohamed\s*khaled|mohammed\s*khaled|محمد\s*خالد|\bkhaled\b|خالد", re.I)
TYPES = ["SHOP", "SHOP_POLICY", "PAGE", "MENU", "LINK", "BLOG", "ARTICLE", "METAOBJECT", "METAFIELD",
         "COLLECTION", "PRODUCT", "ONLINE_STORE_THEME", "ONLINE_STORE_THEME_JSON_TEMPLATE", "ONLINE_STORE_THEME_SECTION_GROUP",
         "ONLINE_STORE_THEME_SETTINGS_DATA_SECTIONS", "ONLINE_STORE_THEME_SETTINGS_CATEGORY", "ONLINE_STORE_THEME_LOCALE_CONTENT",
         "EMAIL_TEMPLATE", "PACKING_SLIP_TEMPLATE", "DELIVERY_METHOD_DEFINITION", "PAYMENT_GATEWAY", "FILTER", "SELLING_PLAN"]

Q = """query($t: TranslatableResourceType!, $after: String) { translatableResources(resourceType: $t, first: 100, after: $after) {
  pageInfo { hasNextPage endCursor }
  nodes { resourceId translatableContent { key value } translations(locale: "ar") { key value } } } }"""


def found(text):
    out = [v for _, v in hits(text or "")]
    out += [m.group(0) for m in NAMES.finditer(text or "")]
    return out


def main():
    results = []
    for t in TYPES:
        after, n = None, 0
        while True:
            try:
                r = gql(Q, {"t": t, "after": after})["translatableResources"]
            except Exception as e:  # a type this app may not read
                print(f"{t}: not readable ({str(e)[:80]})")
                break
            for node in r["nodes"]:
                n += 1
                for lang, rows in (("en", node["translatableContent"]), ("ar", node["translations"])):
                    for row in rows:
                        f = found(row["value"])
                        if f:
                            results.append({"type": t, "id": node["resourceId"], "key": row["key"], "lang": lang, "found": sorted(set(f))})
            if not r["pageInfo"]["hasNextPage"]:
                break
            after = r["pageInfo"]["endCursor"]
        print(f"{t}: {n} resources")
    shop = gql("{ shop { name email contactEmail billingAddress { phone } } }")["shop"]
    for k, v in (("contactEmail", shop["contactEmail"]), ("email", shop["email"]), ("billingAddress.phone", (shop["billingAddress"] or {}).get("phone"))):
        f = found(v or "")
        results.append({"type": "SHOP_FIELD", "id": "shop", "key": k, "lang": "-", "found": f, "value": v if k != "email" else "<hidden>"})
    os.makedirs(os.path.join(ROOT, "data", "scans"), exist_ok=True)
    path = os.path.join(ROOT, "data", "scans", time.strftime("contact-phone-%Y-%m-%d-%H%M%S.json"))
    json.dump(results, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("written:", path)
    for r in results:
        if r["found"] or r["type"] == "SHOP_FIELD":
            print(r["type"], r["id"].split("/")[-1], r["key"], r["lang"], r["found"], r.get("value", ""))


if __name__ == "__main__":
    main()
