"""Read-only: sizes written with letters for digits ("1OOml", "IOOml", "l00 ml") in product titles, variant and option
names, descriptions and short text metafields, English and Arabic translations. -> data/descriptions/size-typos.json
and docs/dry-runs/size-typos.md. Writes nothing to the store."""
import json
import os
import re
import sys
from importlib import import_module

sys.path.insert(0, os.path.dirname(__file__))
gql = import_module("apply-descriptions").gql
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# a size is 2 to 4 characters before a unit, all digits or look-alike letters, with at least one such letter
SIZE = re.compile(r"(?<![A-Za-z0-9])((?=[0-9]*[OoIl])[0-9OoIl]{2,4})(?=\s?(?:ml|ML|Ml|mL|مل|gm|GM|Gm)(?![A-Za-z]))")
FIX = str.maketrans("OoIl", "0011")
Q = """query($after: String) { products(first: 100, after: $after) { pageInfo { hasNextPage endCursor }
  nodes { id handle status title descriptionHtml options { name values } variants(first: 20) { nodes { title } }
    metafields(first: 60) { nodes { namespace key type value } }
    translations(locale: "ar") { key value } } } }"""


def hits(text):
    found = []
    for m in SIZE.finditer(text or ""):
        fixed = m.group(1).translate(FIX)
        if fixed.isdigit() and fixed != m.group(1) and not fixed.startswith("0"):
            around = re.sub(r"<[^>]+>|\s+", " ", text[max(0, m.start() - 25): m.end() + 12]).strip()
            found.append((m.group(1), fixed, around))
    return found


rows, after, count = [], None, 0
while True:
    d = gql(Q, {"after": after})["products"]
    for p in d["nodes"]:
        count += 1
        fields = [("title", p["title"]), ("description", p["descriptionHtml"])]
        fields += [(f"option {o['name']}", ", ".join(o["values"])) for o in p["options"]]
        fields += [("variant title", v["title"]) for v in p["variants"]["nodes"]]
        fields += [(f"metafield {m['namespace']}.{m['key']}", m["value"]) for m in p["metafields"]["nodes"]
                   if "text" in m["type"] or m["type"].startswith("list.single")]
        fields += [(f"Arabic {t['key']}", t["value"]) for t in p["translations"]]
        for field, value in fields:
            for wrong, right, around in hits(value):
                rows.append({"id": p["id"], "handle": p["handle"], "status": p["status"], "field": field, "wrong": wrong, "fix": right, "context": around})
    if not d["pageInfo"]["hasNextPage"]:
        break
    after = d["pageInfo"]["endCursor"]

os.makedirs(os.path.join(ROOT, "data", "descriptions"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "docs", "dry-runs"), exist_ok=True)
json.dump(rows, open(os.path.join(ROOT, "data", "descriptions", "size-typos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(os.path.join(ROOT, "docs", "dry-runs", "size-typos.md"), "w", encoding="utf-8") as f:
    f.write(f"# Size typos (letters used as digits): dry run\n\n{count} products read. {len(rows)} places found. Nothing has been written.\n\n")
    f.write("| Handle | Status | Field | Current | Fix | Context |\n|---|---|---|---|---|---|\n")
    for r in rows:
        f.write(f"| {r['handle']} | {r['status']} | {r['field']} | `{r['wrong']}` | `{r['fix']}` | {r['context'].replace('|', '/')} |\n")
print(count, "products,", len(rows), "places,", len({r["handle"] for r in rows}), "products affected")
for r in rows:
    print(r["handle"], "|", r["status"], "|", r["field"], "|", r["wrong"], "->", r["fix"], "|", r["context"][:70])
