"""custom.skin_concerns in cosmetic, appearance-only words (owner 2026-12-05, decision 278), English and Arabic (MSA).

The live theme's filter script (snippets/moments-skincare-filters.liquid, read-only for us) matches these words to put
products under the "What does your skin need?" tiles, so the new words are chosen to keep every product under the same
tiles: duplicates merge into a word the script already knows ("Fine lines", "uneven skin tone", "UV protection").
check() simulates the script before and after, in both languages, and stops if any product would change tiles.

Each product must still have exactly the old English and Arabic values, or the run stops.
DRY RUN unless --apply (backup data/backups/self-care-concerns-before-<time>.json); --rollback <backup>. MOMENTS only.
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

# handle -> (old EN, new EN, old AR, new AR)
CHANGES = {
    "some-by-mi-aha-bha-pha-30-days-miracle-toner": (
        "Acne, blackheads, whiteheads, enlarged pores, rough texture, dullness",
        "Blemishes, blackheads, whiteheads, enlarged pores, rough texture, dullness",
        "الحبوب، الرؤوس السوداء والبيضاء، المسام الواسعة، خشونة الملمس، البهتان",
        "الشوائب، الرؤوس السوداء والبيضاء، المسام الواسعة، خشونة الملمس، البهتان"),
    "starville-facial-cleanser-oily-skin-200ml": (
        "Acne, excess sebum, clogged pores, blackheads",
        "Blemishes, excess sebum, clogged pores, blackheads",
        "الحبوب، الدهون الزائدة، انسداد المسام، الرؤوس السوداء",
        "الشوائب، الدهون الزائدة، انسداد المسام، الرؤوس السوداء"),
    "cosrx-advanced-snail-96-mucin-power-essence-100ml": (
        "Damaged skin barrier, dullness, dehydration, post-acne scars, fine lines",
        "Damaged skin barrier, dullness, dehydration, the look of marks, fine lines",
        "ضعف حاجز البشرة، البهتان، الجفاف، آثار الحبوب، الخطوط الرفيعة",
        "ضعف حاجز البشرة، البهتان، الجفاف، مظهر آثار البشرة، الخطوط الرفيعة"),
    "infinity-care-retinol-b3-serum": (
        "Fine lines, wrinkles, post-acne marks, enlarged pores, uneven texture",
        "Fine lines, the look of marks, enlarged pores, uneven texture",
        "الخطوط الرفيعة، التجاعيد، آثار الحبوب، المسام الواسعة، تفاوت الملمس",
        "الخطوط الرفيعة، مظهر آثار البشرة، المسام الواسعة، تفاوت الملمس"),
    "natavis-vitamin-c-serum-30ml": (
        "Dullness, dark spots, uneven skin tone, early fine lines",
        "Dullness, uneven skin tone, early fine lines",
        "البهتان، البقع الداكنة، تفاوت اللون، الخطوط الرفيعة",
        "البهتان، تفاوت اللون، الخطوط الرفيعة"),
    "bobai-sunscreen-gel-spf-50-50gm": (
        "Sun damage, hyperpigmentation, dark spots, uneven skin tone",
        "UV protection, uneven skin tone",
        "أضرار الشمس، التصبغات، البقع الداكنة، تفاوت اللون",
        "الحماية من الأشعة فوق البنفسجية، تفاوت اللون"),
    "shaan-soothing-gel-120gm": (
        "Dehydration, redness, post-sun irritation, razor burn",
        "Dehydration, redness, post-sun irritation, after-shave comfort",
        "الجفاف، الاحمرار، التهيج بعد الشمس أو الحلاقة",
        "الجفاف، الاحمرار، التهيج بعد الشمس، راحة البشرة بعد الحلاقة"),
}

THEME = os.path.join(ROOT, "reference", "live-v2", "snippets", "moments-skincare-filters.liquid")


def theme_rules():
    src = open(THEME, encoding="utf-8").read()
    aliases = dict(re.findall(r"'([^']+)':'([^']+)'", re.search(r"skin_concerns:\{([^}]*)\}", src).group(1)))
    groups = {k: re.findall(r"'([^']+)'", v) for k, v in re.findall(r"(\w+):\[([^\]]*)\]", re.search(r"concernGroups=\{(.*?)\};", src).group(1))}
    return aliases, groups


def tiles(text, aliases, groups):
    tokens = []
    for x in re.split(r"[,،]", text.lower()):
        x = x.strip()
        if x:
            tokens += aliases.get(x, x).split(",")
    return sorted(g for g, words in groups.items() if any(t in words for t in tokens))


def check():
    aliases, groups = theme_rules()
    ok = True
    for handle, (old_en, new_en, old_ar, new_ar) in CHANGES.items():
        for lang, old, new in (("EN", old_en, new_en), ("AR", old_ar, new_ar)):
            before, after = tiles(old, aliases, groups), tiles(new, aliases, groups)
            print(f"  {lang} tiles {before} -> {after}{'' if before == after else '   <-- CHANGES'}")
            ok = ok and before == after
    return ok


def arabic(rid):
    t = gql('query($id: ID!) { translatableResource(resourceId: $id) { translatableContent { key digest } translations(locale: "ar") { key value } } }',
            {"id": rid})["translatableResource"]
    return {x["key"]: x["value"] for x in t["translations"]}, {c["key"]: c["digest"] for c in t["translatableContent"]}


def write(pid, mid, mtype, en, ar):
    r = gql("mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { userErrors { field message } } }",
            {"m": [{"ownerId": pid, "namespace": "custom", "key": "skin_concerns", "type": mtype, "value": en}]}, mutation=True)["metafieldsSet"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])
    _, digests = arabic(mid)
    r = gql("mutation($id: ID!, $t: [TranslationInput!]!) { translationsRegister(resourceId: $id, translations: $t) { userErrors { field message } } }",
            {"id": mid, "t": [{"key": "value", "locale": "ar", "value": ar, "translatableContentDigest": digests["value"]}]}, mutation=True)["translationsRegister"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])


def main():
    if "--rollback" in sys.argv:
        for p in json.load(open(sys.argv[sys.argv.index("--rollback") + 1], encoding="utf-8"))["products"]:
            write(p["id"], p["mid"], p["type"], p["en"], p["ar"])
            print("restored:", p["handle"])
        return
    plan = []
    for handle, (old_en, new_en, old_ar, new_ar) in CHANGES.items():
        p = gql('query($h: String!) { productByIdentifier(identifier: {handle: $h}) { id m: metafield(namespace: "custom", key: "skin_concerns") { id type value } } }',
                {"h": handle})["productByIdentifier"]
        ar_now = arabic(p["m"]["id"])[0].get("value")
        if p["m"]["value"] != old_en or ar_now != old_ar:
            sys.exit(f"stop: {handle} changed since this script was written\n  EN {p['m']['value']}\n  AR {ar_now}")
        print(f"## {handle}\n  EN: {old_en}\n   -> {new_en}\n  AR: {old_ar}\n   -> {new_ar}")
        plan.append({"id": p["id"], "mid": p["m"]["id"], "type": p["m"]["type"], "handle": handle, "en": old_en, "ar": old_ar, "new_en": new_en, "new_ar": new_ar})
    print("website tiles (theme script, simulated):")
    if not check():
        sys.exit("stop: a product would change tiles on the website")
    if "--apply" not in sys.argv:
        print("dry run: add --apply to write")
        return
    path = os.path.join(ROOT, "data", "backups", time.strftime("self-care-concerns-before-%Y-%m-%d-%H%M%S.json"))
    json.dump({"products": [{k: p[k] for k in ("id", "mid", "type", "handle", "en", "ar")} for p in plan]}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("backup:", path)
    for p in plan:
        write(p["id"], p["mid"], p["type"], p["new_en"], p["new_ar"])
        print("written:", p["handle"])


if __name__ == "__main__":
    main()
