"""Cosmetic wording on the self-care products (owner 2026-12-05, decision 278):

1. SEO titles of Starville and Bobai match their new product titles.
2. Their handles match the new titles, with a 301 URL redirect from each old /products/<handle> to the new one.
3. "Acne care" -> "Blemish care" in custom.skin_needs on every product that has it; the Arabic translation of that list is
   registered with the website's Arabic names and «تنقية البشرة», so the Arabic site and app show it in Arabic.
4. Starville custom.skin_benefits: "Helps clear pores" -> "Helps clean pores", Arabic «يساعد على تنظيف المسام».

custom.skin_concerns is NOT touched here: the live theme's filter script matches those words (decision 278).

DRY RUN unless --apply. --apply backs up everything it changes (data/backups/self-care-claims-before-<time>.json)
first. --rollback <backup> puts titles, SEO, handles, metafields and Arabic translations back and deletes the redirects
it created. MOMENTS store only.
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

RENAMES = {
    "starville-acne-prone-skin-facial-cleanser-200ml": "starville-facial-cleanser-oily-skin-200ml",
    "bobai-sunscreen-extra-lightening-gel-spf-50-50gm": "bobai-sunscreen-gel-spf-50-50gm",
}
OLD_NEED, NEW_NEED = "Acne care", "Blemish care"
# the website's snippet moments-skin-filter-label, plus the new value
NEED_AR = {
    "Hydration": "الترطيب",
    "Brightening": "الإشراقة وتوحيد اللون",
    "Blemish care": "تنقية البشرة",
    "Soothing": "التهدئة",
    "Fine lines": "الخطوط الدقيقة",
    "Sun protection": "الحماية من الشمس",
    "Oil control": "التحكم في الدهون",
    "Skin texture": "ملمس البشرة",
}
BENEFIT = ("Helps clear pores", "Helps clean pores", "يساعد على تنقية المسام", "يساعد على تنظيف المسام")

PRODUCT = """query($h: String!) { productByIdentifier(identifier: {handle: $h}) { id handle title seo { title description }
  needs: metafield(namespace: "custom", key: "skin_needs") { id value }
  benefits: metafield(namespace: "custom", key: "skin_benefits") { id value } } }"""


def arabic(resource_id):
    t = gql('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest } translations(locale: "ar") { key value } } }',
            {"id": resource_id})["translatableResource"]
    return {x["key"]: x["value"] for x in t["translations"]}, {c["key"]: c["digest"] for c in t["translatableContent"]}


def register(resource_id, values):
    _, digests = arabic(resource_id)
    t = [{"key": k, "locale": "ar", "value": v, "translatableContentDigest": digests[k]} for k, v in values.items()]
    r = gql("mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { field message } } }",
            {"id": resource_id, "t": t}, mutation=True)["translationsRegister"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])


def remove_ar(resource_id):
    r = gql('mutation($id: ID!) { translationsRemove(resourceId: $id, translationKeys: ["value"], locales: ["ar"]) { userErrors { field message } } }',
            {"id": resource_id}, mutation=True)["translationsRemove"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])


def update_product(pid, fields):
    r = gql("mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { product { handle title seo { title } } userErrors { field message } } }",
            {"p": {"id": pid, **fields}}, mutation=True)["productUpdate"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])
    return r["product"]


def set_metafield(pid, key, mtype, value):
    r = gql("mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { field message } } }",
            {"m": [{"ownerId": pid, "namespace": "custom", "key": key, "type": mtype, "value": value}]}, mutation=True)["metafieldsSet"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])


def redirect(path, target):
    r = gql("mutation($r: UrlRedirectInput!) { urlRedirectCreate(urlRedirect: $r) { urlRedirect { id path target } userErrors { field message } } }",
            {"r": {"path": path, "target": target}}, mutation=True)["urlRedirectCreate"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])
    return r["urlRedirect"]


def self_care_handles():
    r = gql('query { collectionByIdentifier(identifier: {handle: "self-care-moment"}) { products(first: 50) { nodes { handle } } } }')
    return [n["handle"] for n in r["collectionByIdentifier"]["products"]["nodes"]]


def rollback(path):
    data = json.load(open(path, encoding="utf-8"))
    for p in data["products"]:
        cur = gql("query($id: ID!) { product(id: $id) { handle } }", {"id": p["id"]})["product"]
        update_product(p["id"], {"title": p["title"], "handle": p["handle"], "seo": {"title": p["seo_title"], "description": p["seo_description"]}})
        if p.get("needs"):
            set_metafield(p["id"], "skin_needs", "list.single_line_text_field", p["needs"]["value"])
            if p["needs_ar"]:
                register(p["needs"]["id"], {"value": p["needs_ar"]})
            else:
                remove_ar(p["needs"]["id"])
        if p.get("benefits_changed"):
            set_metafield(p["id"], "skin_benefits", "multi_line_text_field", p["benefits"]["value"])
            if p["benefits_ar"]:
                register(p["benefits"]["id"], {"value": p["benefits_ar"]})
        print("restored:", p["handle"], "(was", cur["handle"] + ")")
    for rid in data.get("redirects_created", []):
        gql("mutation($id: ID!) { urlRedirectDelete(id: $id) { userErrors { message } } }", {"id": rid}, mutation=True)
        print("redirect deleted:", rid)


def main():
    if "--rollback" in sys.argv:
        rollback(sys.argv[sys.argv.index("--rollback") + 1])
        return
    plan = []
    for handle in self_care_handles():
        p = gql(PRODUCT, {"h": handle})["productByIdentifier"]
        needs = json.loads(p["needs"]["value"]) if p["needs"] else []
        renamed = handle in RENAMES
        need_change = OLD_NEED in needs
        benefit_change = bool(p["benefits"]) and BENEFIT[0] in p["benefits"]["value"]
        if not (renamed or need_change or benefit_change):
            continue
        item = {"id": p["id"], "handle": handle, "title": p["title"], "seo_title": p["seo"]["title"], "seo_description": p["seo"]["description"],
                "needs": p["needs"] if need_change else None, "needs_ar": None, "benefits": p["benefits"], "benefits_changed": benefit_change, "benefits_ar": None}
        print(f"## {handle}")
        if renamed:
            print(f"  seo title: {p['seo']['title']}  ->  {p['title']}")
            print(f"  handle:    {handle}  ->  {RENAMES[handle]}  (+ 301 /products/{handle} -> /products/{RENAMES[handle]})")
        if need_change:
            new = [NEW_NEED if v == OLD_NEED else v for v in needs]
            missing = [v for v in new if v not in NEED_AR]
            if missing:
                sys.exit(f"stop: no Arabic name for {missing}")
            item["needs_ar"] = arabic(p["needs"]["id"])[0].get("value")
            item["needs_new"] = new
            print(f"  skin_needs: {needs}  ->  {new}\n  skin_needs AR: {item['needs_ar']}  ->  {[NEED_AR[v] for v in new]}")
        if benefit_change:
            ar_now = arabic(p["benefits"]["id"])[0].get("value") or ""
            if ar_now.count(BENEFIT[2]) != 1:
                sys.exit(f"stop: Arabic benefit '{BENEFIT[2]}' not found once on {handle}")
            item["benefits_ar"] = ar_now
            print(f"  skin_benefits: '{BENEFIT[0]}' -> '{BENEFIT[1]}'; AR '{BENEFIT[2]}' -> '{BENEFIT[3]}'")
        plan.append(item)
    if "--apply" not in sys.argv:
        print("dry run: add --apply to write")
        return
    path = os.path.join(ROOT, "data", "backups", time.strftime("self-care-claims-before-%Y-%m-%d-%H%M%S.json"))
    backup = {"products": plan, "redirects_created": []}
    json.dump(backup, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("backup:", path)
    for item in plan:
        pid, handle = item["id"], item["handle"]
        if handle in RENAMES:
            new = RENAMES[handle]
            done = update_product(pid, {"handle": new, "seo": {"title": item["title"], "description": item["seo_description"]}})
            print("written:", done["handle"], "| seo:", done["seo"]["title"])
            r = redirect(f"/products/{handle}", f"/products/{new}")
            backup["redirects_created"].append(r["id"])
            json.dump(backup, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("redirect:", r["path"], "->", r["target"])
        if item.get("needs_new"):
            set_metafield(pid, "skin_needs", "list.single_line_text_field", json.dumps(item["needs_new"]))
            register(item["needs"]["id"], {"value": json.dumps([NEED_AR[v] for v in item["needs_new"]], ensure_ascii=False)})
            print("written: skin_needs EN + AR on", handle)
        if item["benefits_changed"]:
            set_metafield(pid, "skin_benefits", "multi_line_text_field", item["benefits"]["value"].replace(BENEFIT[0], BENEFIT[1]))
            register(item["benefits"]["id"], {"value": item["benefits_ar"].replace(BENEFIT[2], BENEFIT[3])})
            print("written: skin_benefits EN + AR on", handle)


if __name__ == "__main__":
    main()
