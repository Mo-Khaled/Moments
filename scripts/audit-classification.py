"""Finds perfumes whose scent classification is missing and proposes it. READ ONLY: writes nothing to the store.
Run it after adding new perfumes (owner 2026-12-05).

usage:
  python scripts/audit-classification.py                    # every ACTIVE perfume (filter.kind = Perfume), plus drafts and
                                                            # unlisted products that look like perfumes
  python scripts/audit-classification.py --from all.json    # reuse a saved pull instead of reading the store
  python scripts/audit-classification.py --save all.json    # also save the pull for later runs

Writes data/reports/missing-classification.csv: one row per product missing any of the family:, note:, season:, time:
tags or the filter.family, filter.notes, filter.feel, filter.wear, filter.season fields, with a proposed value for each
missing one. Values it already has are never proposed again.

The rules are the catalogue's own:
- note: tags: each layered note (custom.top_notes_1..6, heart_notes_1..6, base_notes_1..6) matched to our note list, the
  notes the website's lookup knows (snippets/moments-note-lookup.liquid: each has a picture), named as in the glossary
  (locales scent.note.*) or by its handle. Vague names ("Woody Notes", "Oriental Spices", "Fresh notes": the *-notes
  entries) and names with no match stay layer text only.
- family: tags: scripts/fragrance-db.py families() (up to three, base notes count double).
- season: / time: tags and filter.season / filter.wear: fragrance-db.py season() from those families.
- filter.family: the same families on the store's filter choices (Patchouli files under Woody, as apply-filter-data.py).
- filter.notes: the 30 key notes of apply-filter-data.py (KEY_NOTES / KEY_VARIANTS).
- filter.feel (owner approved 2026-12-05): from the first two families, the way the catalogue's 600 tagged perfumes read:
  Gourmand and Fruity: Sweet; Woody, Amber & Oriental, Oud, Leather & Tobacco, Spicy: Warm; Floral: Floral; Citrus,
  Fresh & Aquatic, Aromatic: Fresh; Musky: Clean.
- The families those rules read are the product's own family: tags when it has them, else the proposed ones.
- filter.notes counts as missing only when one of the 30 key notes is among its notes (owner 2026-12-05: matcha-latte and
  pecan-butter-cookie keep it empty).
A perfume with no layered notes gets no proposal: the row says so and waits for the owner.
"""
import csv
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
OUT = os.path.join(ROOT, "data", "reports", "missing-classification.csv")


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ad = load("apply_descriptions", "apply-descriptions.py")
fdb = load("fragrance_db", "fragrance-db.py")
afd = load("apply_filter_data", "apply-filter-data.py")

LAYERS = ("top", "heart", "base")
FILTERS = ("kind", "family", "notes", "feel", "wear", "season")
FEEL = {"Gourmand": "Sweet", "Fruity": "Sweet", "Woody": "Warm", "Amber & Oriental": "Warm", "Oud": "Warm",
        "Leather & Tobacco": "Warm", "Spicy": "Warm", "Patchouli": "Warm", "Floral": "Floral", "Citrus": "Fresh",
        "Fresh & Aquatic": "Fresh", "Aromatic": "Fresh", "Musky": "Clean"}
SEASON_FILTER = {"Summer": "Summer", "Winter": "Winter", "All year": "All Year"}
WEAR_FILTER = {"Day": "Day", "Night": "Night", "Day & night": "Day & Night"}


def locale(name):
    raw = open(os.path.join(ROOT, "locales", name), encoding="utf-8-sig").read()
    return json.loads(re.sub(r"^\s*/\*.*?\*/", "", raw, flags=re.S))


GLOSSARY = locale("en.default.json")["scent"]["note"]  # slug -> {name, about}
_table = open(os.path.join(ROOT, "snippets", "moments-note-lookup.liquid"), encoding="utf-8").read()
LOOKUP = dict(pair.split("=", 1) for pair in re.search(r"assign table = '~(.*?)~'", _table, re.S).group(1).split("~"))
FAMILY_CHOICES = ["Citrus", "Fresh & Aquatic", "Aromatic", "Fruity", "Floral", "Musky", "Gourmand", "Amber & Oriental", "Spicy",
                  "Woody", "Oud", "Leather & Tobacco"]


def pull():
    f = " ".join(f'f_{k}: metafield(namespace:"filter", key:"{k}") {{ value }}' for k in FILTERS)
    layers = " ".join(f'{l}_{i}: metafield(namespace:"custom", key:"{l}_notes_{i}") {{ value }}' for l in LAYERS for i in range(1, 7))
    q = ("query($c:String){ products(first:100, after:$c){ pageInfo{hasNextPage endCursor} nodes{ id handle title vendor "
         "status productType onlineStoreUrl tags " + f + " " + layers + " } } }")
    out, cursor = [], None
    while True:
        d = ad.gql(q, {"c": cursor})["products"]
        out += d["nodes"]
        if not d["pageInfo"]["hasNextPage"]:
            return out
        cursor = d["pageInfo"]["endCursor"]


def value(p, key):
    return ((p.get(key) or {}).get("value") or "").strip()


def layered(p):
    return {l: [v for v in (value(p, f"{l}_{i}") for i in range(1, 7)) if v] for l in LAYERS}


def note_slug(name):
    """The website's lookup: the name (lower case, ' as ’) in the table, else nothing."""
    return LOOKUP.get(name.strip().lower().replace("'", "’"))


def note_name(slug):
    """The glossary's English name, or the handle in words (peru-balsam: Peru Balsam)."""
    return GLOSSARY[slug]["name"] if slug in GLOSSARY else " ".join(w.capitalize() for w in slug.split("-"))


def propose(p):
    notes = layered(p)
    own = [t.split(":", 1)[1].strip() for t in p["tags"] if t.lower().startswith("family:")]
    named, text_only = {l: [] for l in LAYERS}, []
    for l in LAYERS:
        for n in notes[l]:
            slug = note_slug(n)
            if slug and not slug.endswith("-notes"):
                named[l].append(note_name(slug))
            else:
                text_only.append(n)
    # families read the glossary name first, then the store's own spelling (fragrance-db.py's table)
    fam_input = {l: [note_name(note_slug(n)) if note_slug(n) else fdb.norm(n) or n for n in notes[l]] for l in LAYERS}
    fams = fdb.families(fam_input)
    rule_fams = own or fams
    season, time = fdb.season(rule_fams)
    note_tags = list(dict.fromkeys(n for l in LAYERS for n in named[l]))
    found = {afd.KEY_VARIANTS.get(n, n) for l in LAYERS for n in notes[l] + named[l]}
    key_notes = [k for k in afd.KEY_NOTES if k in found]
    filt_fams = [f for f in dict.fromkeys(afd.FAMILY_FOR_FILTER.get(f, f) for f in fams) if f in FAMILY_CHOICES]
    feel = list(dict.fromkeys(FEEL[f] for f in rule_fams[:2] if f in FEEL))
    return {"family_tags": fams, "note_tags": note_tags, "season_tag": season, "time_tag": time,
            "filter.family": filt_fams, "filter.notes": key_notes, "filter.feel": feel,
            "filter.wear": WEAR_FILTER.get(time, ""), "filter.season": SEASON_FILTER.get(season, ""),
            "text_only": text_only, "layered": notes}


def looks_like_perfume(p):
    kind = value(p, "f_kind")
    return kind == "Perfume" or (not kind and p["productType"] in fdb.PERFUME_TYPES)


def audit(products):
    rows = []
    for p in products:
        if p["status"] == "ARCHIVED" or not looks_like_perfume(p):
            continue
        if p["status"] == "ACTIVE" and value(p, "f_kind") != "Perfume" and value(p, "f_kind"):
            continue
        tags = p["tags"]
        has = lambda prefix: any(t.lower().startswith(prefix) for t in tags)
        missing = [name for name, ok in (
            ("family: tags", has("family:")), ("note: tags", has("note:")), ("season: tag", has("season:")), ("time: tag", has("time:")),
            ("filter.family", value(p, "f_family") not in ("", "[]")), ("filter.notes", value(p, "f_notes") not in ("", "[]")),
            ("filter.feel", value(p, "f_feel") not in ("", "[]")), ("filter.wear", bool(value(p, "f_wear"))),
            ("filter.season", bool(value(p, "f_season")))) if not ok]
        pr = propose(p)
        has_layers = any(pr["layered"][l] for l in LAYERS)
        if has_layers and "filter.notes" in missing and not pr["filter.notes"]:
            missing.remove("filter.notes")  # none of its notes is a key note: empty is right
        if not missing:
            continue
        want = lambda name, v: (v if name in missing else "")
        flags = []
        if not has_layers:
            flags.append("no layered notes: nothing proposed, owner to decide")
        if p["status"] != "ACTIVE":
            flags.append(p["status"].lower())
        elif not p.get("onlineStoreUrl"):
            flags.append("not on the online store")
        if not value(p, "f_kind"):
            flags.append("filter.kind empty")
        if has_layers and "family: tags" in missing and not pr["family_tags"]:
            flags.append("no family from its notes: owner to choose")
        join = lambda xs: ", ".join(xs)
        rows.append({
            "handle": p["handle"], "title": p["title"], "vendor": p["vendor"], "status": p["status"],
            "missing": "; ".join(missing),
            "family_tags": want("family: tags", join(f"family:{f}" for f in pr["family_tags"])) if has_layers else "",
            "note_tags": want("note: tags", join(f"note:{n}" for n in pr["note_tags"])) if has_layers else "",
            "season_tag": want("season: tag", f"season:{pr['season_tag']}" if pr["season_tag"] else "") if has_layers else "",
            "time_tag": want("time: tag", f"time:{pr['time_tag']}" if pr["time_tag"] else "") if has_layers else "",
            "filter.family": want("filter.family", join(pr["filter.family"])) if has_layers else "",
            "filter.notes": want("filter.notes", join(pr["filter.notes"])) if has_layers else "",
            "filter.feel": want("filter.feel", join(pr["filter.feel"])) if has_layers else "",
            "filter.wear": want("filter.wear", pr["filter.wear"]) if has_layers else "",
            "filter.season": want("filter.season", pr["filter.season"]) if has_layers else "",
            "layered notes": " | ".join(f"{l}: {join(pr['layered'][l])}" for l in LAYERS if pr["layered"][l]),
            "left as layer text": join(pr["text_only"]),
            "flags": "; ".join(flags),
        })
    order = {"ACTIVE": 0, "UNLISTED": 1, "DRAFT": 2}
    return sorted(rows, key=lambda r: (order.get(r["status"], 3), r["vendor"].lower(), r["handle"]))


def main():
    args = sys.argv[1:]
    if "--from" in args:
        products = json.load(open(args[args.index("--from") + 1], encoding="utf-8"))
    else:
        products = pull()
    if "--save" in args:
        json.dump(products, open(args[args.index("--save") + 1], "w", encoding="utf-8"), ensure_ascii=False)
    rows = audit(products)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["handle"])
        w.writeheader()
        w.writerows(rows)
    active = sum(r["status"] == "ACTIVE" for r in rows)
    print(f"{len(products)} products read; {len(rows)} perfumes missing classification ({active} active, {len(rows) - active} draft/unlisted)")
    print(f"written: {OUT}")


if __name__ == "__main__":
    main()
