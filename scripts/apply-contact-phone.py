"""The business number in the store's Arabic policy text (owner 2026-12-05, decision 287): +20 10 42517296 becomes
+20 102 696 9922 in the Arabic translations of the policies that show it (Contact information, Shipping).

The English policy bodies need the admin UI (this app has no write_legal_policies scope); the owner edits them, see
docs/contact-phone-owner-steps.md in the app repo. The payment instructions' InstaPay number is a payment account, not
the contact number, and is not touched.

DRY RUN unless --apply. --apply backs up first (data/backups/phone-before-<time>.json). --rollback <backup> puts the
Arabic texts back. MOMENTS store only.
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

OLD, NEW = "+20 10 42517296", "+20 102 696 9922"
POLICIES = ["gid://shopify/ShopPolicy/45645234367", "gid://shopify/ShopPolicy/45646020799"]
READ = 'query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key value digest } translations(locale: "ar") { key value } } }'
REGISTER = "mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { field message } } }"


def read(rid):
    t = gql(READ, {"id": rid})["translatableResource"]
    return {c["key"]: c for c in t["translatableContent"]}, {x["key"]: x["value"] for x in t["translations"]}


def register(rid, key, value, digest):
    r = gql(REGISTER, {"id": rid, "t": [{"key": key, "locale": "ar", "value": value, "translatableContentDigest": digest}]}, mutation=True)["translationsRegister"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])


def main():
    if "--rollback" in sys.argv:
        data = json.load(open(sys.argv[sys.argv.index("--rollback") + 1], encoding="utf-8"))
        for item in data:
            content, _ = read(item["id"])
            register(item["id"], item["key"], item["ar_before"], content[item["key"]]["digest"])
            print("restored:", item["id"], item["key"])
        return
    plan = []
    for rid in POLICIES:
        content, ar = read(rid)
        for key, value in ar.items():
            if value and OLD in value:
                plan.append({"id": rid, "key": key, "ar_before": value, "ar_after": value.replace(OLD, NEW), "count": value.count(OLD), "digest": content[key]["digest"]})
                print(f"{rid.split('/')[-1]} {key}: {value.count(OLD)} x '{OLD}' -> '{NEW}' (Arabic)")
    if not plan:
        print("nothing to change")
        return
    if "--apply" not in sys.argv:
        print("dry run: add --apply to write")
        return
    path = os.path.join(ROOT, "data", "backups", time.strftime("phone-before-%Y-%m-%d-%H%M%S.json"))
    json.dump([{k: v for k, v in p.items() if k != "ar_after"} for p in plan], open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("backup:", path)
    for p in plan:
        register(p["id"], p["key"], p["ar_after"], p["digest"])
        print("written:", p["id"].split("/")[-1], p["key"])


if __name__ == "__main__":
    main()
