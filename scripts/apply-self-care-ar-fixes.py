"""Arabic fixes on the self-care products (owner 2026-12-05): Latin codes and brand names written in Latin, never with
Arabic digits inside them (SKIN1004, B3, SPF50+, AHA/BHA/PHA). Exact text swaps on the stored Arabic translations;
each swap must find its text once, or the run stops.

DRY RUN unless --apply. --apply backs up the Arabic title and description of every product it touches
(data/backups/self-care-ar-fixes-before-<time>.json) and then registers the new values. --rollback <backup> puts them
back. MOMENTS store only.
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

# handle -> key -> [(old, new)]
FIXES = {
    "skin1004-madagascar-centella-ampoule-100ml": {"title": [("من سكين ١٠٠٤", "من SKIN1004")]},
    "infinity-care-retinol-b3-serum": {"title": [("وفيتامين ب٣", "وفيتامين B3")]},
    "beauty-of-joseon-relief-sun-rice-probiotics-spf50": {"body_html": [("بعامل حماية ٥٠+", "بعامل حماية SPF50+ PA++++")]},
    "bobai-sunscreen-extra-lightening-gel-spf-50-50gm": {"body_html": [("بعامل حماية ٥٠ ", "بعامل حماية SPF 50 ")]},
    "some-by-mi-aha-bha-pha-30-days-miracle-toner": {"body_html": [("تونر لطيف بثلاثة أحماض", "تونر لطيف بأحماض AHA وBHA وPHA")]},
}


def arabic(pid):
    t = gql('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest } translations(locale: "ar") { key value } } }',
            {"id": pid})["translatableResource"]
    return {x["key"]: x["value"] for x in t["translations"]}, {c["key"]: c["digest"] for c in t["translatableContent"]}


def register(pid, digests, values):
    t = [{"key": k, "locale": "ar", "value": v, "translatableContentDigest": digests[k]} for k, v in values.items()]
    r = gql("mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { field message } } }",
            {"id": pid, "t": t}, mutation=True)["translationsRegister"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])


def main():
    if "--rollback" in sys.argv:
        data = json.load(open(sys.argv[sys.argv.index("--rollback") + 1], encoding="utf-8"))
        for p in data["products"]:
            _, digests = arabic(p["id"])
            register(p["id"], digests, p["before"])
            print("restored:", p["handle"])
        return
    plan = []
    for handle, keys in FIXES.items():
        pid = gql("query($h: String!) { productByIdentifier(identifier: {handle: $h}) { id } }", {"h": handle})["productByIdentifier"]["id"]
        now, digests = arabic(pid)
        before, after = {}, {}
        for key, swaps in keys.items():
            text = now.get(key) or ""
            new = text
            for old, rep in swaps:
                if new.count(old) != 1:
                    sys.exit(f"stop: {handle} {key}: '{old}' found {new.count(old)} times")
                new = new.replace(old, rep)
            before[key], after[key] = text, new
            print(f"## {handle} [{key}]\n  now: {text}\n  new: {new}")
        plan.append({"id": pid, "handle": handle, "before": before, "after": after, "digests": digests})
    if "--apply" not in sys.argv:
        print("dry run: add --apply to write")
        return
    path = os.path.join(ROOT, "data", "backups", time.strftime("self-care-ar-fixes-before-%Y-%m-%d-%H%M%S.json"))
    json.dump({"products": [{k: p[k] for k in ("id", "handle", "before")} for p in plan]}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("backup:", path)
    for p in plan:
        register(p["id"], p["digests"], p["after"])
        print("written:", p["handle"])


if __name__ == "__main__":
    main()
