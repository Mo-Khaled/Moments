"""The two image lists the owner generates from (2026-11-29): docs/family-images.md (every scent family in the store) and
docs/note-images-needed.md (notes still without a picture). Prompts use the style of the existing note pictures
(scripts/notes-missing-prompts.py). Reads data/products/audit-raw.json. Run scripts/notes-usage.py first.
usage: python scripts/build-image-lists.py"""
import collections
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding='utf-8'))
locale = lambda f: json.loads(re.sub(r'^\s*/\*.*?\*/', '', open(os.path.join(ROOT, 'locales', f), encoding='utf-8').read(), flags=re.S))
source = open(os.path.join(ROOT, 'scripts', 'notes-missing-prompts.py'), encoding='utf-8').read()
STYLE = eval(source[source.index('STYLE = (') + 8:source.index('# slug, display name')])

FAMILY_STYLE = ('[SUBJECT], as one single still-life scene. Centered on a plain flat off-white background (#FCFCFA) with generous empty margin, '
                'the subject filling about 60 percent of the frame. Soft hand-painted watercolor: visible brush texture, fine pigment grain, '
                'gentle paper feel, muted natural colors. No text, no labels, no frame, no border, no hard shadow. Square 1:1 composition.')
FAMILIES = {
    'woody': 'A neat stack of smooth polished wooden blocks in warm honey and dark walnut tones',
    'floral': 'A loosely tied mixed bouquet of soft pink, cream and lilac garden flowers with green stems',
    'gourmand': 'A small round dessert plate with a glossy caramel drizzle swirled across it and a light dusting of sugar',
    'amber-oriental': 'An ornate brass incense burner holding glowing golden resin with a thin ribbon of smoke',
    'musky': 'A soft folded drape of cream silk with a few pale feathers resting on it',
    'citrus': 'A shallow ceramic bowl of mixed citrus slices in yellow, orange and green with a bright splash of juice',
    'spicy': 'A small wooden spoon heaped with red-orange ground spice, a little spilled in a warm swirl',
    'fruity': 'A small footed bowl filled with mixed ripe fruit in red, orange and purple',
    'patchouli': 'A small glass apothecary jar of dark dried herb leaves with its cork lid beside it',
    'oud': 'A dark, resin-veined block of carved wood on a small brass tray with a few shavings',
    'leather-tobacco': 'A rolled strap of tan leather with a brass buckle beside a small wooden smoking pipe',
    'fresh-aquatic': 'A clear glass of water with a small curling wave rising from it and a few droplets',
}

raw = load('data', 'products', 'audit-raw.json')
uses = collections.defaultdict(set)
for p in raw['products']:
    if p['status'] == 'ACTIVE':
        for t in p['tags']:
            if t.startswith('family:'):
                uses[t[7:].strip()].add(p['handle'])
en, ar = locale('en.default.json')['scent']['family'], locale('ar.json')['scent']['family']
handleize = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
rows = sorted(uses.items(), key=lambda x: -len(x[1]))
unknown = [n for n, _ in rows if handleize(n) not in FAMILIES]
assert not unknown, unknown
with open(os.path.join(ROOT, 'docs', 'family-images.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# Scent family pictures (2026-11-29)\n\n'
            f'{len(rows)} scent families are used on active products. Generate one picture each: **800 × 800, WebP, exactly the file name shown**. '
            'Each subject is different from every note picture. When the files are in Shopify Files, "Understanding this scent" shows them; '
            'until then the circle shows the first letter.\n\n| English | Arabic | Products | File name |\n|---|---|---|---|\n')
    for name, h in rows:
        s = handleize(name)
        f.write(f"| {en[s]['name']} | {ar[s]['name']} | {len(h)} | family-{s}.webp |\n")
    f.write('\n## Prompts\n')
    for name, h in rows:
        s = handleize(name)
        f.write(f"\n### family-{s}.webp ({en[s]['name']})\n\n{FAMILY_STYLE.replace('[SUBJECT]', FAMILIES[s])}\n")

# picture name -> (subject, other spellings that share the picture)
SUBJECTS = """
rum|small glass of dark golden rum beside a short stick of sugar cane|rum musk
hazelnut|few hazelnuts in their shells with one cracked open and a leaf|
citron|large knobbly yellow citron, one whole and one slice|cedrat
berries|small mix of dark and red forest berries on a leafy sprig|berry, wild berries, pink berries
chocolate|few broken squares of milk chocolate with a few shavings|
coriander|small heap of coriander seeds with a fresh coriander sprig|
guava|guava, one whole and one halved showing pink flesh|
petitgrain|bitter orange leaves and small unripe green fruit on a twig|
sichuan pepper|small cluster of reddish Sichuan peppercorn husks|timot pepper
aromatic|small bundle of fresh aromatic herbs and a lavender sprig|aromatic notes
bourbon|short glass of amber bourbon beside a small piece of oak stave|whiskey
butter|small pat of pale butter on a wooden board with a curl|
carnation|single ruffled red-pink carnation with its stem|
dark chocolate|few broken pieces of very dark chocolate with cocoa dust|
fir balsam|sprig of balsam fir needles with a drop of resin|fir resin, balsam
frangipani|two white frangipani flowers with yellow centres and a leaf|
green tea|small heap of rolled green tea leaves with a fresh tea leaf|
honeysuckle|sprig of honeysuckle with cream and yellow trumpet flowers|
lotus|single open pink lotus flower with a round leaf|
oak|small branch of oak with two leaves and acorns|oakwood
palo santo|few pale sticks of palo santo wood with a thin wisp of smoke|
passion fruit|passion fruit, one whole and one halved showing seeds|passionfruit
powdery notes|soft puff of pale face powder beside a round powder puff|
watermelon|wedge of watermelon with seeds and a small cube|
ambrette|few small kidney-shaped ambrette seeds with their hibiscus pod|ambrette absolute, ambrettolide
birch wood|short log of birch with white peeling bark|dry birch
blackberry|cluster of ripe blackberries with a leaf|blackberries
chestnut|few glossy chestnuts with one spiny husk|
cookie dough|small ball of pale cookie dough with chocolate chips|
cotton candy|soft cloud of pink cotton candy on a paper stick|
cream|small white ceramic jug pouring thick cream|creamy notes, cream accord
cyclamen|cyclamen flowers with swept-back pink petals and heart-shaped leaf|
driftwood|weathered pale grey piece of driftwood|
fig nectar|ripe halved fig with a drop of golden nectar|
gourmand|small plate with a caramel sweet and a vanilla biscuit|
ice cream|single scoop of vanilla ice cream in a small glass cup|sorbet, pistachio gelato
lactones|small splash of pale creamy milk with a slice of white coconut|
lemon verbena|sprig of long narrow lemon verbena leaves with tiny white flowers|verbena
lemongrass|few cut stalks of lemongrass tied together|
melon|wedge of pale orange melon with seeds|
mimosa|sprig of fluffy yellow mimosa blossoms|
opoponax|few dark red-brown lumps of sweet myrrh resin|
oregano|sprig of oregano with small leaves|
ozonic|pale blue sky-like wash with a few clear water droplets|ozonic accord, ozonic notes, ozonic florals
panna cotta|small panna cotta on a plate with a thin sauce|
peach blossom|branch of pink peach blossoms|
peru balsam|small drop of dark glossy balsam resin on a piece of bark|gurjan balsam, gurjum balsam, balsamic
pimento|few allspice berries with a glossy leaf|
pomegranate|pomegranate, one whole and one opened showing red seeds|pomegranate musk
sweet notes|few sugared sweets and a drop of syrup|sweet, sweet accord
tea|small heap of dried black tea leaves with a small cup|mate
water lily|single white water lily on a round green pad|
whipped cream|soft swirl of whipped cream|buttercream
white pepper|small heap of white peppercorns|
yuzu|yuzu fruit, one whole and one halved, with a leaf|
accord|few clear glass vials with softly tinted liquid|
algae|few strands of green sea algae|
almond cream|small bowl of almond cream with two almonds|almond milk
aloe|cut aloe vera leaf showing clear gel|
amaretto|small glass of amber amaretto with almonds|
angelica seeds|angelica flower head with a few seeds|
anise|few green anise seeds with a flat white flower head|
apple shisha|red apple beside a small glass pipe with a soft curl of smoke|
arabian moringa|sprig of moringa leaves with small cream flowers|
armoise|sprig of silver-green mugwort leaves|mugwort, wormwood
bay leaf|few dried bay leaves on a twig|
beeswax|small block of golden beeswax with a piece of honeycomb|
birch flower|birch twig with hanging catkins|
biscuit|two golden butter biscuits|cookie, cookie accord
black grape|small bunch of dark grapes with a leaf|
blossom|branch with small pale blossoms|
blue coumarin|few tonka beans on a pale blue wash|
bougainvillea|sprig of bright magenta bougainvillea|
cade|dark juniper wood chips with a drop of tar-brown oil|
calone|clear sea-green water droplet with a slice of melon|
candied fruits|few glazed candied fruit pieces|dried fruits, dry fruits
candied lemon|few sugared lemon peel strips|caramelized lemon
candy|few round hard candies in soft colours|
cannabis|single serrated green hemp leaf|
caramel cream|small spoon of pale caramel cream|salted caramel
caramel oud|dark wood chip with a caramel drizzle|
caraway|small heap of curved caraway seeds|
celery seed|celery flower head with tiny seeds|
champagne rosé|slim glass of pink sparkling wine with fine bubbles|wine
cherry jam|small jar of dark cherry jam with two cherries|
cherry liqueur|small glass of deep red liqueur with one cherry|liquor
chili|two small red chilies|
citrus peel|spiral of mixed citrus peel|
cotton accord|small branch of fluffy white cotton bolls|cotton musk
cranberry|small cluster of red cranberries with leaves|red cranberry
crystal moss|tuft of pale green moss with tiny clear crystals|
cumin|small heap of cumin seeds|
dewdrop|single large dewdrop on a green leaf|
dry fruits|few glazed candied fruit pieces|
ea water|clear ripple of water in a shallow glass dish|
earthy notes|small mound of dark soil with a root and a pebble|
egyptian neroli|sprig of white bitter orange blossoms|
eucalyptus|branch of round silver-green eucalyptus leaves|
everlasting flower|sprig of dry yellow immortelle flowers|immortelle
flower prism|clear glass prism with a small flower and a faint rainbow|
fresh|a few green leaves with clear water droplets|
frozen apple|frosted green apple|
frozen rose petals|few rose petals touched with frost|
galbanum|green galbanum stem with a drop of pale resin|
georgian wood|short block of pale smooth wood|georgywood, velvet wood
golden marshmallow|two toasted golden marshmallows|
gooseberry|few striped green gooseberries on a twig|
hedione|small sprig of white jasmine-like flowers with a clear droplet|
incense wood|few dark wood sticks with a thin wisp of smoke|
kumquat|few small oval kumquats with leaves|
lemon blossom|sprig of white lemon blossoms|
lemon meringue pie|small slice of lemon meringue tart|meringue
lemon zest|curl of fresh lemon zest beside a lemon|
licorice|few coils of black licorice and a licorice root|liquorice
limoncello|small glass of pale yellow liqueur with a lemon slice|
mahonia|sprig of yellow mahonia flowers with spiny leaves|
maple syrup|small jug of amber maple syrup with a maple leaf|
maple wood|short piece of pale maple wood with a leaf|
mascarpone|small bowl of white mascarpone cream|
matcha|small heap of bright green matcha powder with a bamboo scoop|
metallic notes|few smooth silver metal droplets|
mineral notes|small cluster of pale grey stones|
mirabelle plum|few small yellow plums with a leaf|
narcissus|single white narcissus with a yellow cup|
nectarine|nectarine, one whole and one halved|
nepeta notes|sprig of catmint with small lilac flowers|
nuts|small mix of whole nuts|pecan
orange dew|orange slice with clear droplets|
orange essence|small amber glass bottle with an orange peel curl|
orange rose|single orange rose with a leaf|
passionflower|single open passionflower|
pastry cream|small bowl of pale yellow custard with a vanilla pod|vanilla cream
pear blossom|branch of white pear blossoms|
peony rose|one pink peony beside one pink rose|
petalia|few soft translucent pink petals|
pine|sprig of pine needles with a cone|pine tree
pistachio cream|small bowl of pale green pistachio cream with pistachios|toasted pistachio
plum blossom|branch of pale plum blossoms|
plum liquor|small glass of deep plum liqueur with one plum|
pomarose|single dusky pink rose with a slice of red fruit|
red currant|hanging string of red currants|
resins|few amber and brown resin tears|
rooibos tea|small heap of red-brown rooibos tea needles|
rose milk|small glass of pale pink milk with a rose petal|
smoked spices|few whole spices with a thin wisp of smoke|
star anise|few star anise pods|
stardust|soft scatter of tiny golden sparkles|
strawberry fizz|glass of pink sparkling drink with a strawberry|
sweet fruits|small mix of ripe sweet fruit slices|
tomato leaves|sprig of tomato leaves with one small green tomato|
tropical flowers|bright mix of hibiscus and frangipani flowers|
tropical fruits|mix of mango, pineapple and passion fruit pieces|tropical notes
turmeric|turmeric root, one piece cut, with a little orange powder|
tutti frutti|colourful mix of small chopped fruit|
vanilla syrup|small jug of golden syrup with a vanilla pod|
white chocolate|few broken squares of white chocolate|
white tea|small heap of silvery white tea buds|
"""
subjects, of = {}, {}
for line in SUBJECTS.strip().split('\n'):
    name, subject, others = line.split('|')
    if name in of:
        continue
    names = [name] + [o.strip() for o in others.split(',') if o.strip()]
    subjects[name] = subject
    for n in names:
        of.setdefault(n, name)
without = load('data', 'products', 'notes-without-picture.json')
missing = [r['key'] for r in without if r['key'] not in of]
usage = __import__('importlib').import_module('notes-usage') if False else None
import sys
sys.path.insert(0, os.path.dirname(__file__))
used, names, arabic = __import__('importlib').import_module('notes-usage').usage()
groups = collections.defaultdict(lambda: {'products': set(), 'names': [], 'ar': ''})
for r in without:
    g = groups[of.get(r['key'], r['key'])]
    g['products'] |= used[(r['key'], False)]
    g['names'].append(r['name'])
    g['ar'] = g['ar'] or r['ar']
order = sorted(groups.items(), key=lambda x: (-len(x[1]['products']), x[0]))
with open(os.path.join(ROOT, 'docs', 'note-images-needed.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# Note pictures still needed (2026-11-29)\n\n'
            f'{len(without)} note names have no picture; spellings that share one subject are grouped, so {len(order)} pictures cover them all. '
            'Sorted by how many products use them. Same style as the existing note pictures (GPT Image 2.6 Sunburst, 1:1, 2048 × 2048); '
            'file name note-<handle>-512.webp.\n\n| # | Note | Arabic | Products | Also covers | File |\n|---|---|---|---|---|---|\n')
    for i, (key, g) in enumerate(order, 1):
        slug = re.sub(r'[^a-z0-9]+', '-', key.encode('ascii', 'ignore').decode()).strip('-')
        other = ', '.join(n for n in g['names'] if n.lower() != key)
        f.write(f"| {i} | {key.capitalize()} | {g['ar']} | {len(g['products'])} | {other} | note-{slug}-512.webp |\n")
    f.write('\n## Prompts\n')
    for i, (key, g) in enumerate(order, 1):
        slug = re.sub(r'[^a-z0-9]+', '-', key.encode('ascii', 'ignore').decode()).strip('-')
        f.write(f"\n### {i}. {key.capitalize()} ({len(g['products'])}): note-{slug}-512.webp\n\n{STYLE.replace('[SUBJECT]', subjects.get(key, key))}\n")
alternates = load('scripts', 'note-alternates.json')
by_slug = collections.defaultdict(list)
for name, e in alternates.items():
    n = len(set().union(*[used.get((name, ok), set()) for ok in (True, False)]))
    if n:
        by_slug[e['slug']].append((name, n))
with open(os.path.join(ROOT, 'docs', 'note-aliases.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('# Alternate note spellings linked to existing pictures (2026-11-29)\n\n| Picture | Names that now use it (products) |\n|---|---|\n')
    for slug, items in sorted(by_slug.items(), key=lambda x: -sum(n for _, n in x[1])):
        f.write(f"| {slug} | {', '.join(f'{a} ({n})' for a, n in sorted(items, key=lambda x: -x[1]))} |\n")
print('families', len(rows), [(n, len(h)) for n, h in rows])
print('note pictures needed', len(order), 'from', len(without), 'names; without a written subject:', missing)
print('linked names in use', sum(len(v) for v in by_slug.values()), 'products touched', len(set().union(*[used.get((n, ok), set()) for n in alternates for ok in (True, False)])))
