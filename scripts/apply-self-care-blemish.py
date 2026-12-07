"""Owner 2026-12-05 (decision 279): "Acne-prone" -> "Blemish-prone" / «معرضة للشوائب» on the self-care products, and the
COSRX gel cleanser's Arabic concern «الحبوب الخفيفة» -> «الشوائب الخفيفة».

- custom.skin_types (list, a store filter): "Acne-prone" -> "Blemish-prone", English only. No Arabic translation is
  registered on this list: the app's skin filters read it in the page's language and match the English words.
- custom.skin_type (text the website's cards and filter script read): "Acne-prone" -> "Blemish-prone"; Arabic
  «معرضة للحبوب» -> «معرضة للشوائب» (also inside «والمعرضة للحبوب»).
- COSRX Low pH cleanser custom.skin_concerns Arabic only.

DRY RUN unless --apply (backup data/backups/self-care-blemish-before-<time>.json); --rollback <backup>. MOMENTS only.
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

EN = ("Acne-prone", "Blemish-prone")
AR = ("معرضة للحبوب", "معرضة للشوائب")
COSRX = ("cosrx-low-ph-good-morning-gel-cleanser", "الحبوب الخفيفة", "الشوائب الخفيفة")


def arabic(rid):
    t = gql('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest } translations(locale: "ar") { key value } } }',
            {"id": rid})["translatableResource"]
    return {x["key"]: x["value"] for x in t["translations"]}.get("value"), {c["key"]: c["digest"] for c in t["translatableContent"]}


def register(rid, value):
    _, d = arabic(rid)
    r = gql("mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { field message } } }",
            {"id": rid, "t": [{"key": "value", "locale": "ar", "value": value, "translatableContentDigest": d["value"]}]}, mutation=True)["translationsRegister"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])


def set_mf(pid, key, mtype, value):
    r = gql("mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { field message } } }",
            {"m": [{"ownerId": pid, "namespace": "custom", "key": key, "type": mtype, "value": value}]}, mutation=True)["metafieldsSet"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])


def main():
    if "--rollback" in sys.argv:
        for c in json.load(open(sys.argv[sys.argv.index("--rollback") + 1], encoding="utf-8"))["changes"]:
            if c["en"] is not None:
                set_mf(c["pid"], c["key"], c["type"], c["en"])
            if c["ar"] is not None:
                register(c["mid"], c["ar"])
            print("restored:", c["handle"], c["key"])
        return
    r = gql('query { collectionByIdentifier(identifier: {handle: "self-care-moment"}) { products(first: 50) { nodes { id handle'
            ' types: metafield(namespace: "custom", key: "skin_types") { id type value }'
            ' type: metafield(namespace: "custom", key: "skin_type") { id type value }'
            ' concerns: metafield(namespace: "custom", key: "skin_concerns") { id type value } } } } }')
    plan = []
    for p in r["collectionByIdentifier"]["products"]["nodes"]:
        for key in ("types", "type"):
            m = p[key]
            if not m or EN[0] not in m["value"]:
                continue
            ar_now = arabic(m["id"])[0] if key == "type" else None
            if key == "type" and (not ar_now or AR[0] not in ar_now):
                sys.exit(f"stop: {p['handle']} skin_type Arabic has no '{AR[0]}': {ar_now}")
            c = {"pid": p["id"], "mid": m["id"], "handle": p["handle"], "key": "skin_types" if key == "types" else "skin_type", "type": m["type"],
                 "en": m["value"], "ar": ar_now, "new_en": m["value"].replace(EN[0], EN[1]), "new_ar": ar_now.replace(AR[0], AR[1]) if ar_now else None}
            print(f"## {p['handle']} [{c['key']}]\n  EN: {c['en']}\n   -> {c['new_en']}" + (f"\n  AR: {c['ar']}\n   -> {c['new_ar']}" if ar_now else ""))
            plan.append(c)
        if p["handle"] == COSRX[0]:
            m = p["concerns"]
            ar_now = arabic(m["id"])[0]
            if not ar_now or ar_now.count(COSRX[1]) != 1:
                sys.exit(f"stop: COSRX concerns Arabic: {ar_now}")
            c = {"pid": p["id"], "mid": m["id"], "handle": p["handle"], "key": "skin_concerns", "type": m["type"], "en": None, "ar": ar_now,
                 "new_en": None, "new_ar": ar_now.replace(COSRX[1], COSRX[2])}
            print(f"## {p['handle']} [skin_concerns, Arabic]\n  AR: {ar_now}\n   -> {c['new_ar']}")
            plan.append(c)
    if "--apply" not in sys.argv:
        print("dry run: add --apply to write")
        return
    path = os.path.join(ROOT, "data", "backups", time.strftime("self-care-blemish-before-%Y-%m-%d-%H%M%S.json"))
    json.dump({"changes": [{k: c[k] for k in ("pid", "mid", "handle", "key", "type", "en", "ar")} for c in plan]},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("backup:", path)
    for c in plan:
        if c["new_en"] is not None:
            set_mf(c["pid"], c["key"], c["type"], c["new_en"])
        if c["new_ar"] is not None:
            register(c["mid"], c["new_ar"])
        print("written:", c["handle"], c["key"])


if __name__ == "__main__":
    main()
