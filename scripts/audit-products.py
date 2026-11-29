"""Product data audit (owner 2026-11-29). Reads data/products/audit-raw.json (scripts/audit-fetch.py); writes nothing to
the store. Gaps are filled only from what the product itself says: notes, families, season and time only from its own
description; size, strength and gender also from its own title, tags and filter fields (the source is named on every row).
-> docs/product-data-audit.md, docs/dry-runs/product-gaps.md, data/products/gap-rows.json
usage: python scripts/audit-products.py"""
import collections
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from audit_ar import LATIN_TERMS, STARDUST, NOTE_AR_EXTRA, OUTDATED_CHECKED, NOTE_FIXES  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
path = lambda *p: os.path.join(ROOT, *p)
raw = json.load(open(path('data', 'products', 'audit-raw.json'), encoding='utf-8'))
T = raw['translations']
ACTIVE = sorted((p for p in raw['products'] if p['status'] == 'ACTIVE'), key=lambda p: p['handle'])
AR = re.compile('[؀-ۿ]')
LATIN = re.compile(r'[A-Za-zÀ-ÖØ-öø-ÿ]{2,}')
MOMENTS = ['love-moment', 'night-moment', 'winter-moment', 'fresh-moment', 'self-care-moment', 'gift-moment']
LAYERS = ['top', 'heart', 'base']
rows, owner = [], []


def mf(p):
    return {f"{m['namespace']}.{m['key']}": m for m in p['metafields']['nodes']}


def value(p, key):
    m = mf(p).get(key)
    return m['value'].strip() if m else ''


def arabic(resource, key):
    return T.get(resource, {}).get('ar', {}).get(key, {}).get('value') or ''


def lines(source):
    source = re.sub(r'(?i)<br\s*/?>|</(p|li|h\d|div|tr)>', '\n', source or '')
    text = html.unescape(html.unescape(re.sub(r'<[^>]+>', ' ', source))).replace('\xa0', ' ')
    return [re.sub(r'\s+', ' ', x).strip() for x in text.split('\n') if x.strip()]


def row(p, group, kind, field, current, proposed, source, **extra):
    rows.append(dict(handle=p['handle'], id=p['id'], group=group, kind=kind, field=field, current=current, proposed=proposed, source=source, **extra))


def needs(p, field, why):
    owner.append((p['handle'], field, why))


# Arabic names of note and field values, as the store already writes them (most frequent translation wins)
seen = collections.defaultdict(collections.Counter)
for p in ACTIVE:
    for key, m in mf(p).items():
        a = arabic(m['id'], 'value')
        if a and key.startswith('custom.'):
            kind = 'note' if '_notes_' in key else key.split('.')[1]
            seen[(kind, m['value'].strip().lower())][a] += 1
theme = lambda f: json.loads(re.sub(r'^\s*/\*.*?\*/', '', open(path('locales', f), encoding='utf-8').read(), flags=re.S))['scent']['note']
EN_NOTES, AR_NOTES = theme('en.default.json'), theme('ar.json')
for slug, entry in EN_NOTES.items():
    if slug in AR_NOTES and not seen.get(('note', entry['name'].lower())):
        seen[('note', entry['name'].lower())][AR_NOTES[slug]['name']] += 1


def ar_of(kind, text):
    hit = seen.get((kind, text.strip().lower()))
    if hit:
        return hit.most_common(1)[0][0]
    return NOTE_AR_EXTRA.get(text.strip().lower(), '') if kind == 'note' else ''


# ---- size, strength, gender -------------------------------------------------------------------------------------------
def sizes_in(text):
    return {f"{n}{'g' if u.lower().startswith(('g', 'ج')) else 'ml'}" for n, u in re.findall(r'(?<![\dx×.])(\d{1,4})\s?(ml|ML|Ml|mL|g\b|gm\b|مل|جم)', text)}


def size_proposal(p):
    found = {}
    for t in p['tags']:
        m = re.fullmatch(r'(?:size:)?\s*(\d{1,4})\s?(ml|g|gm)', t.strip(), re.I)
        if m:
            found.setdefault(m.group(1) + ('ml' if m.group(2).lower() == 'ml' else 'g'), []).append(f'tag "{t}"')
    for s in sizes_in(value(p, 'filter.size')):
        found.setdefault(s, []).append('filter.size')
    for s in sizes_in(p['title']):
        found.setdefault(s, []).append('title')
    if not found:
        for s in sizes_in(' '.join(lines(p['descriptionHtml']))):
            found.setdefault(s, []).append('description')
    if len(found) == 1:
        size, src = next(iter(found.items()))
        return size, ', '.join(dict.fromkeys(src))
    return None, 'no size anywhere' if not found else 'several sizes: ' + ', '.join(sorted(found))


CONC = [('Extrait De Parfum', r'extrait de parfum'), ('Eau De Parfum', r'eau de parfum|\bedp\b'), ('Eau De Toilette', r'eau de toilette|\bedt\b'),
        ('Concentrated Perfume Oil', r'perfume oil'), ('Perfume Mist', r'perfume mist|hair mist'), ('Body Spray', r'body spray'), ('Body Mist', r'body mist'),
        ('Perfumed Spray', r'perfumed spray'), ('Deodorant', r'deodorant'), ('Air Freshener', r'air freshener'), ('Incense', r'incense|bakhoor|bukhoor|bakhour|mamoul|muattar')]


def conc_proposal(p, kind):
    for source, text in (('filter.conc', value(p, 'filter.conc')), ('type: tag', ' '.join(t for t in p['tags'] if t.startswith('type:'))),
                         ('product type', p['productType']), ('title', p['title']), ('description', ' '.join(lines(p['descriptionHtml'])))):
        found = [name for name, rx in CONC if re.search(rx, text, re.I)]
        if kind not in ('Incense', 'Home Fragrance'):
            found = [f for f in found if f != 'Incense']
        if len(found) == 1:
            return found[0], source
        if len(found) > 1 and source != 'description':
            return None, f'{source} names several: {", ".join(found)}'
    return None, 'no strength stated'


def gender_proposal(p):
    found = {}
    words = {'for him': 'Pour Homme', 'for her': 'Pour Femme', 'unisex': 'Unisex', 'men': 'Pour Homme', 'women': 'Pour Femme'}
    for source, text in (('filter.gender', value(p, 'filter.gender')), *[(f'tag "{t}"', t[7:]) for t in p['tags'] if t.startswith('gender:')],
                         *[(f'tag "{t}"', t) for t in p['tags'] if t.lower() in ('unisex', 'pour homme', 'pour femme')]):
        key = text.strip().lower()
        v = {'pour homme': 'Pour Homme', 'pour femme': 'Pour Femme'}.get(key) or words.get(key)
        if v:
            found.setdefault(v, []).append(source)
    text = p['title'] + ' ' + ' '.join(lines(p['descriptionHtml']))
    stated = None
    if re.search(r'\bunisex\b|for both (men and women|women and men)|for men and women|for women and men|للجنسين', text, re.I):
        stated = 'Unisex'
    elif re.search(r'pour homme|for:\s*men\b|للرجال\s*$', text, re.I):
        stated = 'Pour Homme'
    elif re.search(r'pour femme|for:\s*women\b|للنساء\s*$', text, re.I):
        stated = 'Pour Femme'
    if stated:
        found.setdefault(stated, []).append('title or description')
    if len(found) == 1:
        v, src = next(iter(found.items()))
        return v, ', '.join(dict.fromkeys(src))
    return None, 'not stated' if not found else 'sources disagree: ' + '; '.join(f'{v} ({s[0]})' for v, s in found.items())


# ---- notes, families, season, time: the description only --------------------------------------------------------------
LABEL = {'top': r'top|المقدمة|القمة|النوتات العليا|الافتتاحية', 'heart': r'heart|middle|mid|القلب|النوتات الوسطى', 'base': r'base|القاعدة'}


def stated_notes(p):
    """{layer: [notes]} for the layers the description labels exactly once."""
    found = collections.defaultdict(list)
    for line in lines(p['descriptionHtml']):
        for layer, words in LABEL.items():
            m = re.match(rf'^[•\-–*\s]*(?:{words})(?:\s+notes?)?\s*[:：–—\-]\s*(.+)$', line, re.I)
            if m:
                found[layer].append(m.group(1))
    out = {}
    for layer, texts in found.items():
        if len(texts) != 1:
            continue
        parts = [x.strip(' .;') for x in re.split(r'\s*[,،]\s*|\s+&\s+|\s+and\s+', texts[0]) if x.strip(' .;')]
        if parts and len(parts) <= 6 and all(len(x.split()) <= 4 for x in parts):
            out[layer] = [x if any(c.islower() for c in x) and x[0].isupper() else x.title() for x in parts]
    return out


FAMILY = [('Woody', r'\bwoody\b'), ('Floral', r'\bfloral\b'), ('Gourmand', r'\bgourmand\b'), ('Amber & Oriental', r'\boriental\b|\bambery\b'), ('Musky', r'\bmusky\b'),
          ('Citrus', r'\bcitrusy\b|\bcitrus(?=[ -](?:fragrance|scent|perfume|blend))'), ('Spicy', r'\bspicy\b'), ('Fruity', r'\bfruity\b'),
          ('Fresh & Aquatic', r'\baquatic\b|\bmarine (?=fragrance|scent|perfume)|\boceanic\b'), ('Leather & Tobacco', r'\bleathery\b'),
          ('Oud', r'\boud(?:[ -]based)? (?:fragrance|scent|perfume)\b')]


def description_words(p):
    """The description without the product's own name, the "inspired by" names and the note lists."""
    out = []
    for line in lines(p['descriptionHtml']):
        if re.match(r'^[•\-–*\s]*(top|heart|middle|base|fragrance notes|notes|size|type|for)\b[^.]{0,20}[:：–]', line, re.I):
            continue
        out.append(line)
    text = ' '.join(out)
    title = re.sub(r'\s*\d+\s?(ml|g)\b.*$', '', p['title'], flags=re.I).strip(' -')
    if title:
        text = re.sub(re.escape(title), ' ', text, flags=re.I)
    return re.sub(r'(?i)inspired by [^.]+', ' ', text)


def families_stated(text):
    first = re.split(r'(?<=[.!?])\s|\b(?:It )?(?:opens?|opening|starts?|begins?)\b', text)[0]
    hits = sorted((m.start(), name, m.group(0)) for name, rx in FAMILY for m in [re.search(rx, first, re.I)] if m)
    return [h[1] for h in hits][:3], first.strip()[:140]


def season_stated(text):
    quote = []
    def hit(rx):
        m = re.search(rx, text, re.I)
        if m:
            quote.append(text[max(0, m.start() - 35):m.end() + 25].strip())
        return bool(m)
    all_year = hit(r'all[- ]year|year[- ]round|all seasons|every season')
    summer = hit(r'\bsummer(?:time|y)?\b|hot weather|warm weather|hot days|warm days')
    winter = hit(r'\bwinter(?:time|y)?\b|cold weather|cooler (?:months|weather|evenings|nights|seasons)|cold (?:nights|evenings|days|months)')
    value_ = 'All year' if all_year or (summer and winter) else 'Summer' if summer else 'Winter' if winter else None
    return value_, ' … '.join(quote)[:170]


def time_stated(text):
    text = re.sub(r'(?i)all[- ]day(?:[- ]long)?|day[- ]to[- ]day|every ?day', ' ', text)
    quote = []
    def hit(rx):
        m = re.search(rx, text, re.I)
        if m:
            quote.append(text[max(0, m.start() - 35):m.end() + 25].strip())
        return bool(m)
    both = hit(r'day (?:and|or|&) (?:night|evening)|from day to (?:night|evening)')
    day = hit(r'\bday ?time\b|\bday ?wear\b|\bfor the day\b|\bfor day\b|\bduring the day\b')
    night = hit(r'\bevenings?\b|\bnights?\b|\bnight ?time\b')
    value_ = 'Day & night' if both or (day and night) else 'Day' if day else 'Night' if night else None
    return value_, ' … '.join(dict.fromkeys(quote))[:170]


# ---- per product --------------------------------------------------------------------------------------------------------
table = []
for p in ACTIVE:
    m = mf(p)
    kind = value(p, 'filter.kind') or p['productType']
    acc = kind == 'Accessories'
    home = kind in ('Incense', 'Home Fragrance')
    cell = {}
    tag = lambda pre: [t for t in p['tags'] if t.startswith(pre + ':')]
    # size / strength / gender
    for field, key, applies, make in (('Size', 'custom.volume', not acc, lambda: size_proposal(p)),
                                      ('Strength', 'custom.type', not acc, lambda: conc_proposal(p, kind)),
                                      ('Gender', 'custom.orientation', not acc and not home, lambda: gender_proposal(p))):
        current = value(p, key)
        broken = key == 'custom.volume' and current and (current.startswith('{') or not re.search('[a-z]', current, re.I))
        if not applies:
            cell[field] = '–'
        elif current and not broken:
            cell[field] = 'ok'
        else:
            cell[field] = 'broken' if broken else 'missing'
            if broken:
                j = re.search(r'"value":\s*([\d.]+),\s*"unit":\s*"(\w+)"', current)
                proposed, source = (f'{int(float(j.group(1)))}{j.group(2).lower()}', 'the value inside the broken field') if j else size_proposal(p)
            else:
                proposed, source = make()
            if proposed:
                if field == 'Size':
                    new_ar = re.sub(r'ml$', ' مل', re.sub(r'(?<!m)g$', ' جم', proposed))
                else:
                    new_ar = ar_of(key.split('.')[1], proposed) or {'Pour Homme': 'للرجال', 'Pour Femme': 'للنساء', 'Unisex': 'للجنسين'}.get(proposed, '')
                row(p, 'A page lines', 'metafield', key, current, proposed, source, ar=new_ar)
            else:
                needs(p, field, source)
    # notes
    layers = {l: [value(p, f'custom.{l}_notes_{i}') for i in range(1, 7) if value(p, f'custom.{l}_notes_{i}')] for l in LAYERS}
    flat = tag('note')
    if acc:
        cell['Notes'] = '–'
    else:
        missing = [l for l in LAYERS if not layers[l]]
        cell['Notes'] = 'ok' if not missing else 'no notes' if len(missing) == 3 and not flat else 'list only' if len(missing) == 3 else 'no ' + '/'.join(missing)
        if missing:
            said = STARDUST['notes'] if p['handle'] == 'stardust' else stated_notes(p)
            for l in missing:
                if said.get(l):
                    for i, note in enumerate(said[l], 1):
                        row(p, 'B notes', 'metafield', f'custom.{l}_notes_{i}', '', note,
                            STARDUST['notes_source'] if p['handle'] == 'stardust' else f'description, "{l}" line',
                            ar=(p['handle'] == 'stardust' and STARDUST['ar_names'].get(note)) or ar_of('note', note))
                else:
                    needs(p, f'Notes ({l})', 'description has no labelled ' + l + ' line' + (' (note list shown instead)' if flat else ''))
    # families, season, time: tags drive the product page
    text = description_words(p)
    for field, prefix, applies, saved in (('Families', 'family', not acc, 'filter.family'), ('Season', 'season', not acc and not home, 'filter.season'),
                                          ('Day/night', 'time', not acc and not home, 'filter.wear')):
        if not applies:
            cell[field] = '–'
            continue
        if tag(prefix):
            cell[field] = 'ok'
            continue
        cell[field] = 'missing'
        if prefix == 'family':
            got, quote = families_stated(text)
        else:
            one, quote = (season_stated if prefix == 'season' else time_stated)(text)
            got = [one] if one else []
        if got:
            for g in got:
                row(p, 'C boxes from the description', 'tag', prefix, '', f'{prefix}:{g}', f'description: "{quote}"')
        else:
            stored = value(p, saved)
            fixed = []
            if stored:
                vals = json.loads(stored) if stored.startswith('[') else [stored]
                table_ = {'season': {'summer': 'Summer', 'winter': 'Winter', 'all year': 'All year', 'all season': 'All year'},
                          'time': {'day': 'Day', 'night': 'Night', 'evening': 'Night', 'morning': 'Day', 'day & night': 'Day & night'}}
                fixed = vals[:3] if prefix == 'family' else [table_[prefix][v.lower()] for v in vals if v.lower() in table_[prefix]][:1]
            if fixed:
                for g in fixed:
                    row(p, 'D boxes from saved filter fields (optional)', 'tag', prefix, '', f'{prefix}:{g}', f'{saved} = {", ".join(fixed)} (not said in the description)')
            needs(p, field, 'description does not say' + (f' (saved field {saved} has a value: group D)' if fixed else ''))
    cell['Moment'] = '–' if acc or home else ('ok' if {c['handle'] for c in p['collections']['nodes']} & set(MOMENTS) else 'missing')
    if cell['Moment'] == 'missing':
        needs(p, 'Moment', 'in no moment collection')
    # Arabic
    title_ar, body_ar = arabic(p['id'], 'title'), arabic(p['id'], 'body_html')
    body_en = p['descriptionHtml'] or ''
    has_text = bool(lines(body_en))
    arabic_primary = len(AR.findall(body_en)) > len(re.findall('[A-Za-z]', re.sub(r'<[^>]+>', '', body_en)))
    cell['Arabic title'] = 'missing' if not title_ar else 'Latin in it' if LATIN.search(title_ar) else 'ok'
    if not has_text:
        cell['Arabic description'] = 'no description at all'
        needs(p, 'Description (English and Arabic)', 'the product has no description')
    elif arabic_primary:
        cell['Arabic description'] = 'English page shows Arabic'
    elif not body_ar:
        cell['Arabic description'] = 'missing'
    elif T[p['id']]['ar']['body_html']['outdated']:
        cell['Arabic description'] = 'marked outdated'
    else:
        cell['Arabic description'] = 'ok'
    shown_ar = body_ar or (body_en if arabic_primary else '')
    latin_lines = [l for l in lines(shown_ar) if LATIN.search(l)]
    mixed = sum(1 for l in latin_lines if AR.search(l))
    untranslated = [k.split('.')[1] for k, x in m.items() if re.match(r'custom\.(volume|type|orientation|(top|heart|base)_notes_\d)$', k) and not arabic(x['id'], 'value')]
    left = []
    if latin_lines:
        left.append('description')
    if untranslated:
        left.append(f'{len(untranslated)} untranslated field(s)')
    cell['English on Arabic page'] = ', '.join(left) or 'no'
    cell['Mixed lines'] = str(mixed) if mixed else '0'
    for key, x in m.items():
        if not re.match(r'custom\.(volume|type|orientation|(top|heart|base)_notes_\d)$', key) or arabic(x['id'], 'value'):
            continue
        if key == 'custom.volume' and cell['Size'] == 'broken':
            continue
        v = x['value'].strip()
        new_ar = ar_of('note' if '_notes_' in key else key.split('.')[1], v)
        if key == 'custom.volume' and not new_ar:
            new_ar = re.sub(r'\s?ml$', ' مل', re.sub(r'\s?g$', ' جم', v)) if re.search(r'(ml|g)$', v) else ''
        if new_ar:
            row(p, 'E Arabic field translations', 'translation', key, v, new_ar, 'the Arabic the store already uses for this value', resource=x['id'])
        else:
            needs(p, f'Arabic for {key}', f'no Arabic yet for "{v}"')
    for (handle, key), (english, correct) in NOTE_FIXES.items():
        if handle == p['handle'] and value(p, key) == english and arabic(m[key]['id'], 'value') not in ('', correct):
            row(p, 'E Arabic field translations', 'translation', key, english, correct, f'the Arabic said «{arabic(m[key]["id"], "value")}»', resource=m[key]['id'], old_ar=arabic(m[key]['id'], 'value'))
    if p['handle'] == 'stardust' and arabic_primary:
        row(p, 'F Stardust description', 'body', 'descriptionHtml', 'Arabic text on the English page', STARDUST['en'], 'English translation of the current Arabic text')
        row(p, 'F Stardust description', 'translation', 'body_html', body_ar, STARDUST['ar'], 'current text; last line written in Arabic', resource=p['id'])
    elif body_ar:
        fixed = body_ar
        used = []
        for latin, replacement in LATIN_TERMS.get(p['handle'], []):
            pattern = latin[3:] if latin.startswith('re:') else re.escape(latin)
            fixed, n = re.subn(pattern, replacement, fixed)
            if n:
                used.append(f'{html.unescape(latin.replace("re:", ""))} → {replacement}')
        if fixed != body_ar:
            row(p, 'G Arabic description corrections', 'translation', 'body_html', body_ar, fixed, '; '.join(used), resource=p['id'])
        rest = [l for l in lines(fixed) if LATIN.search(l)]
        if rest:
            needs(p, 'Latin left in Arabic description', rest[0][:90])
        if cell['Arabic description'] == 'marked outdated' and fixed == body_ar:
            if p['handle'] in OUTDATED_CHECKED:
                row(p, 'H outdated mark (text unchanged)', 'translation', 'body_html', body_ar, body_ar, 'read against the English: ' + OUTDATED_CHECKED[p['handle']], resource=p['id'], refresh=True)
            else:
                needs(p, 'Arabic description', 'marked outdated; not yet compared')
    table.append((p, kind, cell))

# ---- reports ------------------------------------------------------------------------------------------------------------
COLS = ['Size', 'Strength', 'Gender', 'Notes', 'Families', 'Season', 'Day/night', 'Moment', 'Arabic title', 'Arabic description', 'English on Arabic page', 'Mixed lines']
bad = lambda c, v: v not in ('ok', '–', 'no', '0')
counts = {c: collections.Counter(cell[c] if c not in ('English on Arabic page', 'Mixed lines') else 'yes' for _, _, cell in table if bad(c, cell[c])) for c in COLS}
esc = lambda v: re.sub(r'\s+', ' ', str(v)).replace('|', '/')
complete = sum(1 for _, _, cell in table if not any(bad(c, cell[c]) for c in COLS))
with open(path('docs', 'product-data-audit.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# Product data audit (2026-11-29, read only)\n\n'
            f'{len(table)} active products ({len(raw["products"]) - len(table)} draft or unlisted left out). {complete} have nothing missing. '
            'Made by scripts/audit-products.py from a fresh read of the store.\n\n'
            '"–" means the field does not apply: gift bags have no perfume fields; incense and home fragrance have no gender, season, time or moment. '
            '"list only" means the page shows the notes as one list instead of top, heart and base.\n\n## Counts\n\n| What | Products | Detail |\n|---|---|---|\n')
    for c in COLS:
        total = sum(counts[c].values())
        detail = '' if c in ('English on Arabic page', 'Mixed lines') else ', '.join(f'{k}: {v}' for k, v in counts[c].most_common())
        f.write(f'| {c} | {total} | {detail} |\n')
    f.write('\n## Products with something missing or broken\n\n| Product | Kind | ' + ' | '.join(COLS) + ' |\n|' + '---|' * (len(COLS) + 2) + '\n')
    for p, kind, cell in table:
        if any(bad(c, cell[c]) for c in COLS):
            f.write(f"| {p['handle']} | {kind} | " + ' | '.join(esc(cell[c]) if bad(c, cell[c]) else ('–' if cell[c] == '–' else '✓') for c in COLS) + ' |\n')
    f.write('\n## Complete products\n\n' + ', '.join(p['handle'] for p, _, cell in table if not any(bad(c, cell[c]) for c in COLS)) + '\n')

groups = collections.defaultdict(list)
for r in rows:
    groups[r['group']].append(r)
with open(path('docs', 'dry-runs', 'product-gaps.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# Filling the product gaps: dry run (nothing written)\n\n| Group | Rows | Products |\n|---|---|---|\n')
    for g in sorted(groups):
        f.write(f"| {g} | {len(groups[g])} | {len({r['handle'] for r in groups[g]})} |\n")
    f.write(f'| Needs owner (no source) | {len(owner)} | {len({o[0] for o in owner})} |\n')
    for g in sorted(groups):
        f.write(f'\n## {g}\n\n| Product | Field | Current | Proposed | Arabic | Source |\n|---|---|---|---|---|---|\n')
        for r in groups[g]:
            current, proposed = r['current'], r['proposed']
            if r['field'] in ('body_html', 'descriptionHtml'):
                a, b = lines(current), lines(proposed)
                if r['group'].startswith('F'):
                    current, proposed = ' / '.join(a) if r['field'] == 'body_html' else current, ' / '.join(b)
                elif r.get('refresh'):
                    current, proposed = '(marked outdated)', '(same text, saved again)'
                else:
                    changed = [(x, y) for x, y in zip(a, b) if x != y]
                    current, proposed = ' / '.join(x for x, _ in changed), ' / '.join(y for _, y in changed)
            f.write(f"| {r['handle']} | {r['field']} | {esc(current)[:600]} | {esc(proposed)[:600]} | {esc(r.get('ar', ''))} | {esc(r['source'])[:200]} |\n")
    f.write('\n## Needs owner: no source in the product\n\n| Product | Field | Why |\n|---|---|---|\n')
    for h, field, why in owner:
        f.write(f'| {h} | {field} | {esc(why)} |\n')
json.dump(rows, open(path('data', 'products', 'gap-rows.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(owner, open(path('data', 'products', 'gap-needs.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('active', len(table), 'complete', complete)
for c in COLS:
    print(' ', c, dict(counts[c]))
for g in sorted(groups):
    print(g, len(groups[g]), 'rows', len({r['handle'] for r in groups[g]}), 'products')
print('needs owner', len(owner), collections.Counter(o[1] for o in owner).most_common(14))
no_ar = [r for r in rows if r.get('kind') == 'metafield' and not r.get('ar')]
print('proposed values without Arabic:', sorted({r['proposed'] for r in no_ar}))
