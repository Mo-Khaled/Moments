"""Writes the approved rows of data/reports/missing-classification.csv (scripts/audit-classification.py) to the MOMENTS
store, and the one-off store changes of 2026-12-05. DRY RUN unless --apply. Backs up before the first write, reads every
value first and writes only what is still missing, reads back after, and can be undone.

usage:
  python scripts/apply-classification.py [--apply] [--only h1,h2]    # rows: tags added, filter.* set (+ Arabic family/notes)
  python scripts/apply-classification.py --note-definitions [--apply] # definitions with storefront read access for
                                                                      # custom.top/heart/base_notes_1..6 (values and
                                                                      # translations are kept: a definition only describes them)
  python scripts/apply-classification.py --draft <handle> [--apply]   # sets one product to Draft (never deletes)
  python scripts/apply-classification.py --rollback data/backups/classification-before-<time>.json

Rows flagged "no layered notes" are never written. Values are taken from the CSV as it is: edit a cell to change it.
"""
import csv
import importlib.util
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
CSV = os.path.join(ROOT, "data", "reports", "missing-classification.csv")
BACKUPS = os.path.join(ROOT, "data", "backups")


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ad = load("apply_descriptions", "apply-descriptions.py")
gql = ad.gql
if ad.STORE != "dezrva-2z.myshopify.com":
    sys.exit(f"stop: apply-descriptions.py points at {ad.STORE}, not the MOMENTS store")

LISTS = {"family", "notes", "feel"}  # list.single_line_text_field; wear and season are single values
KEYS = ("family", "notes", "feel", "wear", "season")
TRANSLATED = ("family", "notes")  # the only filter fields the catalogue translates (as scripts/apply-filter-data.py)
APPLY = "--apply" in sys.argv


def backup(name, data):
    os.makedirs(BACKUPS, exist_ok=True)
    path = os.path.join(BACKUPS, time.strftime(f"{name}-%Y-%m-%d-%H%M%S.json"))
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("backup:", path)
    return path


def read(handle):
    f = " ".join(f'{k}: metafield(namespace:"filter", key:"{k}") {{ id value }}' for k in KEYS)
    q = f'query($h:String!){{ productByIdentifier(identifier:{{handle:$h}}) {{ id handle status tags {f} }} }}'
    return gql(q, {"h": handle})["productByIdentifier"]


def split(cell):
    return [x.strip() for x in cell.split(",") if x.strip()]


def arabic():
    afd = load("apply_filter_data", "apply-filter-data.py")
    fam_ar = afd.bd.fdb.FAMILY_AR
    note_ar = afd.bd.load()[4]
    return {"family": lambda v: [fam_ar.get(x, x) for x in v], "notes": lambda v: [note_ar.get(x, x) for x in v]}


def plan(rows):
    changes = []
    for r in rows:
        p = read(r["handle"])
        if not p:
            sys.exit(f"stop: {r['handle']} not found")
        have = {t.lower() for t in p["tags"]}
        tags = [t for col in ("family_tags", "note_tags", "season_tag", "time_tag") for t in split(r[col]) if t.lower() not in have]
        fields = {}
        for k in KEYS:
            cell = r[f"filter.{k}"].strip()
            if not cell or (p.get(k) and p[k]["value"] not in ("", "[]")):
                continue  # nothing proposed, or it has a value now: never overwritten
            fields[k] = split(cell) if k in LISTS else cell
        if tags or fields:
            changes.append({"handle": p["handle"], "id": p["id"], "before": p, "tags": tags, "fields": fields})
    return changes


def write(changes):
    ar = arabic()
    for c in changes:
        if c["tags"]:
            e = gql("mutation($id: ID!, $t: [String!]!) { tagsAdd(id: $id, tags: $t) { userErrors { message } } }",
                    {"id": c["id"], "t": c["tags"]}, mutation=True)["tagsAdd"]["userErrors"]
            if e:
                raise RuntimeError(f"{c['handle']} tags: {e}")
        if c["fields"]:
            m = [{"ownerId": c["id"], "namespace": "filter", "key": k,
                  "type": "list.single_line_text_field" if k in LISTS else "single_line_text_field",
                  "value": json.dumps(v, ensure_ascii=False) if k in LISTS else v} for k, v in c["fields"].items()]
            r = gql("mutation($m: [MetafieldsSetInput!]!) { metafieldsSet(metafields: $m) { metafields { id key } userErrors { field message } } }",
                    {"m": m}, mutation=True)["metafieldsSet"]
            if r["userErrors"]:
                raise RuntimeError(f"{c['handle']} fields: {r['userErrors']}")
            for mf in r["metafields"]:
                if mf["key"] in TRANSLATED:
                    translate(mf["id"], ar[mf["key"]](c["fields"][mf["key"]]))
        print("written:", c["handle"], c["tags"], c["fields"])


def translate(metafield_id, value):
    d = gql("query($ids: [ID!]!) { translatableResourcesByIds(first: 1, resourceIds: $ids) { nodes { translatableContent { key digest } } } }",
            {"ids": [metafield_id]})["translatableResourcesByIds"]["nodes"][0]
    digest = next(t["digest"] for t in d["translatableContent"] if t["key"] == "value")
    e = gql("mutation($r: ID!, $v: [TranslationInput!]!) { translationsRegister(resourceId: $r, translations: $v) { userErrors { message } } }",
            {"r": metafield_id, "v": [{"key": "value", "locale": "ar", "value": json.dumps(value, ensure_ascii=False),
                                       "translatableContentDigest": digest}]}, mutation=True)["translationsRegister"]["userErrors"]
    if e:
        raise RuntimeError(e)


def verify(changes):
    bad = []
    for c in changes:
        p = read(c["handle"])
        have = {t.lower() for t in p["tags"]}
        bad += [f"{c['handle']} tag {t}" for t in c["tags"] if t.lower() not in have]
        for k, v in c["fields"].items():
            got = p.get(k) and (json.loads(p[k]["value"]) if k in LISTS else p[k]["value"])
            if got != v:
                bad.append(f"{c['handle']} filter.{k}: {got!r} != {v!r}")
    return bad


def rows_to_write():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8-sig")))
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    return [r for r in rows if r["status"] == "ACTIVE" and "no layered notes" not in r["flags"] and (not only or r["handle"] in only)]


def note_definitions():
    have = gql('{ metafieldDefinitions(ownerType: PRODUCT, namespace: "custom", first: 100) { nodes { key access { storefront } } } }')
    have = {n["key"]: n for n in have["metafieldDefinitions"]["nodes"]}
    keys = [f"{l}_notes_{i}" for l in ("top", "heart", "base") for i in range(1, 7)]
    todo = [k for k in keys if k not in have]
    print(f"{len(keys) - len(todo)} already defined; to create: {todo}")
    if not APPLY or not todo:
        return
    backup("note-definitions-before", {"existing": have})
    for k in todo:
        layer, i = k.split("_notes_")
        r = gql("mutation($d: MetafieldDefinitionInput!) { metafieldDefinitionCreate(definition: $d) { createdDefinition { id key access { storefront } } userErrors { field message code } } }",
                {"d": {"name": f"{layer.capitalize()} Notes {i}", "namespace": "custom", "key": k, "type": "single_line_text_field",
                       "ownerType": "PRODUCT", "access": {"storefront": "PUBLIC_READ"},
                       "description": f"One {layer} note of the scent pyramid (product page and app)"}}, mutation=True)["metafieldDefinitionCreate"]
        if r["userErrors"]:
            raise RuntimeError(f"{k}: {r['userErrors']}")
        print("created:", r["createdDefinition"])


def draft(handle):
    p = gql('query($h:String!){ productByIdentifier(identifier:{handle:$h}) { id handle title status '
            'collections(first: 50) { nodes { handle title ruleSet { appliedDisjunctively } } } } }', {"h": handle})["productByIdentifier"]
    if not p:
        sys.exit(f"stop: {handle} not found")
    print(p["handle"], p["status"], "collections:", [(c["handle"], "smart" if c["ruleSet"] else "manual") for c in p["collections"]["nodes"]])
    if not APPLY or p["status"] == "DRAFT":
        return
    backup(f"draft-{handle}-before", p)
    r = gql("mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { product { status } userErrors { message } } }",
            {"p": {"id": p["id"], "status": "DRAFT"}}, mutation=True)["productUpdate"]
    if r["userErrors"]:
        raise RuntimeError(r["userErrors"])
    print("status now:", r["product"]["status"])


def rollback(path):
    data = json.load(open(path, encoding="utf-8"))
    for c in data["changes"]:
        if c["tags"]:
            gql("mutation($id: ID!, $t: [String!]!) { tagsRemove(id: $id, tags: $t) { userErrors { message } } }",
                {"id": c["id"], "t": c["tags"]}, mutation=True)
        gone = [{"ownerId": c["id"], "namespace": "filter", "key": k} for k in c["fields"]]
        if gone:
            gql("mutation($m: [MetafieldIdentifierInput!]!) { metafieldsDelete(metafields: $m) { userErrors { message } } }",
                {"m": gone}, mutation=True)
        print("undone:", c["handle"])


def main():
    if "--rollback" in sys.argv:
        return rollback(sys.argv[sys.argv.index("--rollback") + 1])
    if "--note-definitions" in sys.argv:
        return note_definitions()
    if "--draft" in sys.argv:
        return draft(sys.argv[sys.argv.index("--draft") + 1])
    changes = plan(rows_to_write())
    for c in changes:
        print(c["handle"], "| tags +", c["tags"], "| fields", c["fields"])
    if not APPLY:
        print(f"dry run: {len(changes)} products would change; add --apply to write")
        return
    backup("classification-before", {"changes": changes})
    write(changes)
    bad = verify(changes)
    print("verified: all written values read back" if not bad else f"MISMATCH: {bad}")


if __name__ == "__main__":
    main()
