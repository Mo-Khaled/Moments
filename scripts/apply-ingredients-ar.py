"""Registers the Arabic translation of each skincare product's full ingredient list (metafield custom.ingredients) from
data/ingredients-ar.json. Owner request 2026-12-07: on /ar the "المكونات الكاملة" panel showed the English list.

DRY RUN unless --apply. Before writing it checks, for every product, that the Arabic list has exactly as many items as
the English one (split on ", " and "، "), and saves the current Arabic translations to data/backups/ first.
After writing it reads every translation back and compares it with the file.

usage:
  python scripts/apply-ingredients-ar.py            # checks and shows what would change
  python scripts/apply-ingredients-ar.py --apply
  python scripts/apply-ingredients-ar.py --rollback # removes the Arabic translations this script registered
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
APPLY = "--apply" in sys.argv
ROLLBACK = "--rollback" in sys.argv

data = json.load(open(os.path.join(ROOT, "data", "ingredients-ar.json"), encoding="utf-8"))
data.pop("_about", None)


def items(text):
    text = text.strip().rstrip(".")
    return [x.strip() for x in re.split(r", |، ?", text) if x.strip()]


rows = []
for handle, ar in data.items():
    p = gql('query($h:String!){ productByHandle(handle:$h){ id metafield(namespace:"custom", key:"ingredients"){ id value } } }',
            {"h": handle})["productByHandle"]
    if not p or not p["metafield"]:
        sys.exit(f"stop: {handle} has no custom.ingredients metafield")
    mf = p["metafield"]
    res = gql('query($id:ID!){ translatableResource(resourceId:$id){ translatableContent{ key digest } translations(locale:"ar"){ key value } } }',
              {"id": mf["id"]})["translatableResource"]
    digest = next(c["digest"] for c in res["translatableContent"] if c["key"] == "value")
    current = next((t["value"] for t in res["translations"] if t["key"] == "value"), None)
    en_n, ar_n = len(items(mf["value"])), len(items(ar))
    if en_n != ar_n:
        sys.exit(f"stop: {handle}: English has {en_n} items, Arabic has {ar_n}")
    rows.append({"handle": handle, "id": mf["id"], "digest": digest, "current": current, "ar": ar, "n": en_n})
    print(f"{handle}: {en_n} items, Arabic now: {'none' if current is None else 'set'}")

if ROLLBACK:
    for r in rows:
        gql('mutation($id:ID!){ translationsRemove(resourceId:$id, translationKeys:["value"], locales:["ar"]){ userErrors{ message } } }',
            {"id": r["id"]}, mutation=True)
    print("removed", len(rows))
    sys.exit(0)

if not APPLY:
    print("dry run: nothing written (add --apply)")
    sys.exit(0)

os.makedirs(os.path.join(ROOT, "data", "backups"), exist_ok=True)
backup = os.path.join(ROOT, "data", "backups", f"ingredients-ar-before-{time.strftime('%Y-%m-%d-%H%M%S')}.json")
json.dump([{k: r[k] for k in ("handle", "id", "current")} for r in rows], open(backup, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("backup", backup)

for r in rows:
    out = gql('mutation($id:ID!, $t:[TranslationInput!]!){ translationsRegister(resourceId:$id, translations:$t){ userErrors{ field message } } }',
              {"id": r["id"], "t": [{"key": "value", "locale": "ar", "value": r["ar"], "translatableContentDigest": r["digest"]}]},
              mutation=True)["translationsRegister"]
    if out["userErrors"]:
        sys.exit(f"stop at {r['handle']}: {out['userErrors']}")

bad = 0
for r in rows:
    got = gql('query($id:ID!){ translatableResource(resourceId:$id){ translations(locale:"ar"){ key value } } }', {"id": r["id"]})
    val = next((t["value"] for t in got["translatableResource"]["translations"] if t["key"] == "value"), None)
    ok = val == r["ar"]
    bad += not ok
    print(("ok   " if ok else "DIFF ") + r["handle"])
print("verified" if not bad else f"{bad} differ")
