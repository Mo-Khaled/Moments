"""The 12 self-care products' copy (owner's yes with changes, 2026-12-05): the English description, and the Arabic title
and description as the store's Arabic translations. Source: data/reports/self-care-copy-draft.csv.

Owner's rules (EDA cosmetic advertising): feel and appearance only, never treat, cure or remove anything; no acne and
no whitening or lightening claims; no size where the owner has not confirmed it. The checker below refuses the run if
any text breaks them.

DRY RUN unless --apply. --apply backs up each product's English description and Arabic title and description first
(data/backups/self-care-copy-before-<time>.json). --rollback <backup> puts them back. MOMENTS store only.
"""
import csv
import importlib.util
import json
import os
import re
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

# words a cosmetic must not claim (EN and AR); checked on every text before anything is written
BANNED = [r"\bacne\b", r"lighten", r"whiten", r"bleach", r"\btreat", r"\bcure", r"\bheal", r"\bremov", r"\bclears?\b", r"unclog",
          r"\bspots?\b", r"\bscar", r"wrinkle", r"anti-",
          "حب الشباب", "تفتيح", "تبييض", "يعالج", "علاج", "يشفي", "يزيل", "إزالة", "ينقّي", "ينقي", "التجاعيد", "البقع", "الندب"]
# products whose size the owner has not confirmed: no size in any text
NO_SIZE = {"infinity-care-retinol-b3-serum", "cosrx-low-ph-good-morning-gel-cleanser",
           "beauty-of-joseon-relief-sun-rice-probiotics-spf50", "some-by-mi-aha-bha-pha-30-days-miracle-toner"}
SIZE = re.compile(r"\d+\s*(ml|g)\b|[٠-٩]+\s*(مل|غ)\b", re.I)


def rows():
    out = list(csv.DictReader(open(os.path.join(ROOT, "data", "reports", "self-care-copy-draft.csv"), encoding="utf-8")))
    if len(out) != 12:
        sys.exit(f"stop: expected 12 rows, found {len(out)}")
    problems = []
    for r in out:
        for field in ("ar_title", "ar_description", "en_description"):
            text = r[field]
            for b in BANNED:
                if re.search(b, text, re.I):
                    problems.append(f"{r['handle']} {field}: '{b}'")
            if r["handle"] in NO_SIZE and SIZE.search(text):
                problems.append(f"{r['handle']} {field}: a size the owner has not confirmed")
    if problems:
        sys.exit("stop: the copy breaks the owner's rules:\n  " + "\n  ".join(problems))
    return out


def para(text):
    return f"<p>{text}</p>"


def current(handle):
    p = gql("query($h: String!) { productByIdentifier(identifier: {handle: $h}) { id handle title descriptionHtml } }", {"h": handle})["productByIdentifier"]
    if not p:
        sys.exit(f"stop: no product {handle}")
    t = gql("query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest } translations(locale: \"ar\") { key value } } }",
            {"id": p["id"]})["translatableResource"]
    p["ar"] = {c["key"]: c["value"] for c in t["translations"] if c["key"] in ("title", "body_html")}
    return p


def register(pid, values):
    digests = gql("query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest } } }",
                  {"id": pid})["translatableResource"]["translatableContent"]
    digests = {c["key"]: c["digest"] for c in digests}
    t = [{"key": k, "locale": "ar", "value": v, "translatableContentDigest": digests[k]} for k, v in values.items() if v]
    if t:
        r = gql("mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { field message } } }",
                {"id": pid, "t": t}, mutation=True)["translationsRegister"]
        if r["userErrors"]:
            raise RuntimeError(r["userErrors"])
    gone = [k for k, v in values.items() if not v]
    if gone:
        gql("mutation($id: ID!, $k: [String!]!) { translationsRemove(resourceId: $id, translationKeys: $k, locales: [\"ar\"]) { userErrors { message } } }",
            {"id": pid, "k": gone}, mutation=True)


def set_description(pid, html):
    r = gql("mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { userErrors { field message } } }",
            {"p": {"id": pid, "descriptionHtml": html}}, mutation=True)["productUpdate"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])


def main():
    if "--rollback" in sys.argv:
        data = json.load(open(sys.argv[sys.argv.index("--rollback") + 1], encoding="utf-8"))
        for p in data["products"]:
            set_description(p["id"], p["descriptionHtml"])
            register(p["id"], {"title": p["ar"].get("title"), "body_html": p["ar"].get("body_html")})
            print("restored:", p["handle"])
        return
    plan = rows()
    found = [current(r["handle"]) for r in plan]
    for r, p in zip(plan, found):
        print(f"## {p['handle']}\n  EN now: {p['descriptionHtml'][:70]!r}\n  EN new: {r['en_description'][:70]!r}\n  AR title: {p['ar'].get('title')!r} -> {r['ar_title']!r}")
    if not APPLY:
        print("dry run: add --apply to write")
        return
    os.makedirs(BACKUPS, exist_ok=True)
    path = os.path.join(BACKUPS, time.strftime("self-care-copy-before-%Y-%m-%d-%H%M%S.json"))
    json.dump({"products": found}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("backup:", path)
    for r, p in zip(plan, found):
        set_description(p["id"], para(r["en_description"]))
        register(p["id"], {"title": r["ar_title"], "body_html": para(r["ar_description"])})
        print("written:", p["handle"])


if __name__ == "__main__":
    main()
