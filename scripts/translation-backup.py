"""Read-only: save every translatable resource of the store with its current Arabic translations (the backup and the
input of the audit). usage: python scripts/translation-backup.py [TYPE ...]
-> data/backups/translations-<date>/<TYPE>.json
"""
import datetime
import json
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module("apply-descriptions").gql
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "backups", f"translations-{datetime.date.today()}")
TYPES = sys.argv[1:] or """SHOP SHOP_POLICY ONLINE_STORE_THEME_LOCALE_CONTENT ONLINE_STORE_THEME_JSON_TEMPLATE
ONLINE_STORE_THEME_SECTION_GROUP ONLINE_STORE_THEME_SETTINGS_DATA_SECTIONS ONLINE_STORE_THEME_SETTINGS_CATEGORY
ONLINE_STORE_THEME_APP_EMBED ONLINE_STORE_THEME MENU LINK PAGE BLOG ARTICLE FILTER DELIVERY_METHOD_DEFINITION
PAYMENT_GATEWAY PRODUCT_OPTION PRODUCT_OPTION_VALUE COLLECTION PRODUCT METAOBJECT METAFIELD MEDIA_IMAGE
EMAIL_TEMPLATE PACKING_SLIP_TEMPLATE""".split()
Q = """query($after: String, $t: TranslatableResourceType!) { translatableResources(first: %d, after: $after, resourceType: $t) {
  pageInfo { hasNextPage endCursor }
  nodes { resourceId translatableContent { key value digest locale } translations(locale: "ar") { key value outdated } } } }"""

os.makedirs(OUT, exist_ok=True)
for t in TYPES:
    path = os.path.join(OUT, t + ".json")
    if os.path.exists(path):
        continue
    rows, after = [], None
    size = 5 if t.startswith("ONLINE_STORE_THEME") or t.endswith("TEMPLATE") else 100
    try:
        while True:
            d = gql(Q % size, {"after": after, "t": t})["translatableResources"]
            rows += d["nodes"]
            if not d["pageInfo"]["hasNextPage"]:
                break
            after = d["pageInfo"]["endCursor"]
    except RuntimeError as e:
        print(t, "FAILED", str(e)[-300:], flush=True)
        continue
    json.dump(rows, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(t, len(rows), flush=True)
