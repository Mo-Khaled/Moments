"""Hand-written Arabic used by scripts/audit-products.py (owner reviews it in the dry run before anything is written)."""

# Latin words left inside Arabic descriptions: (exact text as stored, Arabic). "re:" marks a pattern.
_SPELLINGS = {'خدلاج': 'خدلج'}
LATIN_TERMS = {
    'black-cavalier-surge-100ml': [('الneroli', 'النيرولي')],
    'connoisseur-woman': [('الneroli', 'النيرولي')],
    'teriaq-gift-set': [('EDP', 'أو دو بارفان')],
    'mayar-natural-intense-perfume-mist': [('MAYAR', 'ميار')],
    'badee-al-oud-noble-blush-perfume-mist': [('BADEE AL OUD NOBLE BLUSH', 'بديع العود نوبل بلش')],
    'sehr-lattafa-perfume-mist': [('SEHR', 'سحر')],
    'juman-exclusive': [('212 VIP', '٢١٢ في آي بي')],
    'shaheen': [('212 VIP', '٢١٢ في آي بي')],
    'layaan': [('Forever In Love', 'فور إيفر إن لوف')],
    'the-story': [('Bois Impérial', 'بوا إمبريال'), ('Essential Parfums', 'إيسنشال بارفان')],
    'angham-second-song': [('My Devotion', 'ماي ديفوشن'), ('Dolce&amp;Gabbana', 'دولتشي آند غابانا')],
    'nightly-moon': [('Dolce &amp; Gabbana Devotion', 'ديفوشن من دولتشي آند غابانا')],
    'prime-25-n': [('YSL Babycat', 'بيبي كات من إيف سان لوران')],
    'tobacco-box': [('IBRAQ', 'إبراق')],
    'hawas-pink': [('Love Don\'t Be Shy', 'لوف دونت بي شاي'), ('Love Don&#39;t Be Shy', 'لوف دونت بي شاي'), ('Love Don’t Be Shy', 'لوف دونت بي شاي'), ('By Kilian', 'باي كيليان')],
    'club-de-nuit-intense-man-2pc-gift-set': [('Club de Nuit Intense Man', 'كلوب دي نوي إنتنس مان')],
    'the-lions-club-feroce': [('re:F[^\\s<]{0,3}roce', 'فيروسيه')],
    'ameer-al-oudh-intense-oud': [('By the Fireplace', 'باي ذا فاير بليس')],
    'ramz-lattafa-gold': [('الإسكندرية II', 'الإسكندرية الثاني')],
    'fakhar-black-fakhar-lattafa-black': [('Y Elixir', 'واي إليكسير')],
    'fakhar-lattafa-platinum': [('Y Elixir', 'واي إليكسير')],
    'asad': [('Sauvage Elixir', 'سوفاج إليكسير')],
    'qaaed': [('Nuit d\'Issey Polaris', 'نوي ديسيه بولاريس'), ('Nuit d&#39;Issey Polaris', 'نوي ديسيه بولاريس'), ('Nuit d’Issey Polaris', 'نوي ديسيه بولاريس')],
    'fakhar-lattafa-white': [('L\'Interdit', 'لانترديه'), ('L&#39;Interdit', 'لانترديه'), ('L’Interdit', 'لانترديه')],
    'ana-abiyedh-scarlet': [('re:F[^\\s<]{0,3}tiche La Rose', 'فيتيش لا روز')],
    'habak': [('Le Male Essence', 'لو مال إيسانس')],
    'mashrabya-100ml': [('Smoking Hot', 'سموكينغ هوت')],
    'liam-silver': [('Gris Charnel', 'غري شارنيل')],
    'badee-al-oud-white': [('TriBeCa', 'ترايبيكا')],
    'bayan': [('Noir de Noir', 'نوار دي نوار')],
    'asad-blue': [('The Omniscient Mr Thompson', 'ذا أومنيشنت مستر تومسون')],
    'fakhar-lattafa-gold': [('1 Million Parfum', 'ون مليون بارفان')],
    'la-collection-bike-1910-pride': [('La Collection', 'لا كوليكشن')],
    'historic-doria': [('So Scandal! Jean Paul Gaultier', 'سو سكاندال من جان بول غوتييه')],
    'turathi-brown': [('توكسيدو YSL', 'توكسيدو من إيف سان لوران')],
    'supremacy-in-oud': [('Oud for Greatness Initio', 'عود فور غريتنس من إينيشيو')],
    'la-fleur-bouquet': [('Fleur Narcotique', 'فلور ناركوتيك')],
    'pm-9-black': [('Ultra Male', 'ألترا مال')],
    'cherry-bouquet': [('Lost Cherry', 'لوست تشيري')],
    'supremacy-pink': [('Chloé EDP', 'كلوي أو دو بارفان'), ('re:Chlo[^\\s<]{0,3} EDP', 'كلوي أو دو بارفان')],
    'shouq-100-ml': [('Dolce &amp; Gabbana', 'دولتشي آند غابانا'), ('Devotion', 'ديفوشن')],
    'risala-forever-100-ml': [('Nota Sugar', 'نوتا شوغر'), ('Ulyka Parfums', 'أوليكا بارفان')],
    'rasayel-shagaf-100ml': [('YSL Y Le Parfum', 'واي لو بارفان من إيف سان لوران')],
    'nuha-cherry-blush-85ml': [('Cherry Blush', 'تشيري بلش')],
    # spellings of a brand or a note found while reading the outdated texts
    'breeze-100ml': [('القلبلي', 'بخور مريم')],
    'qasida-senses-100ml': [('من فأن', 'من فان')],
}
for _h in ('ghadeer-silver', 'oud-al-sabah', 'oud-muattar-oud-al-rawda', 'hareem-sultan-75-ml', 'onyx-galaxy-100ml', 'muse-100ml', 'intoxicate-mystique-100ml'):
    LATIN_TERMS.setdefault(_h, []).extend(_SPELLINGS.items())

# the same mistake as Stardust, found in other texts: another wood (or no wood at all) written as «عود» (checked against the English)
for _h, _pair in (('checkmate-white-knight', ('والعود الأطلسي', 'وخشب الأرز')), ('checkmate-black-knight', ('يفتتح العود اللبان', 'يفتتح العطر باللبان')),
                  ('odyssey-mega', ('نفحات العود العطرية', 'النفحات الخشبية العطرية')), ('mini-incense-nabeel', ('بغنى العود الشرقي', 'بغنى شرقي خشبي')),
                  ('crown-of-emirates-deodorant-spray', ('بخور العود والجلد', 'البخور والجلد'))):
    LATIN_TERMS.setdefault(_h, []).append(_pair)
# note fields whose Arabic says «عود» for something else: (product, field) -> correct Arabic
NOTE_FIXES = {('wisal-dhahab', 'custom.base_notes_1'): ('Sandalwood', 'خشب الصندل'), ('ajwad', 'custom.top_notes_1'): ('Fruity Notes', 'نفحات فاكهية')}

OUTDATED_CHECKED = {
    'qasida-queen-100ml': 'same content', 'qasida-purity-100ml': 'same content', 'qasida-bakhour-100ml': 'same content',
    'qasida-al-badr-100ml': 'same content', 'sueno-100ml': 'same content',
}

NOTE_AR_EXTRA = {
    'sweet lemon': 'ليمون حلو', 'lactones': 'لاكتونات', 'mascarpone': 'ماسكربوني', 'ozonic accord': 'نفحة أوزونية',
    'aquatic accord': 'نفحة مائية', 'bourbon': 'بوربون', 'verbena': 'لويزة', 'honeysuckle': 'زهر العسل', 'egyptian jasmine': 'ياسمين مصري',
    'anise': 'يانسون', 'white lily': 'زنبق أبيض', 'damascus rose': 'ورد دمشقي', 'water lily': 'زنبق الماء', 'wild berries': 'توت بري',
    'metallic notes': 'نفحات معدنية', 'fir balsam': 'بلسم التنوب', 'carnation': 'قرنفل بستاني', 'lotus': 'لوتس', 'davana': 'دافانا',
    'tagetes': 'القطيفة', 'blood orange': 'برتقال أحمر', 'woody notes': 'نفحات خشبية', 'fresh notes': 'نفحات منعشة',
    'floral bouquet': 'باقة زهور', 'copaiba': 'كوبايبا', 'floral opening': 'افتتاحية زهرية', 'fresh rose': 'ورد منعش', 'light floral bouquet': 'باقة زهور خفيفة', 'light woods': 'أخشاب خفيفة', 'soft florals': 'زهور ناعمة', 'solar note': 'نفحة شمسية', 'woody musk': 'مسك خشبي', 'citrus': 'حمضيات',
}

_STARDUST_EN = ('<p>Stardust by Afnan is a soft, sweet glow that opens with the light citrus of bergamot and mandarin, then settles into '
                'a warm heart of caramel, cinnamon and cognac. The base is rich and layered: oak, sandalwood, amber, myrrh and tonka, '
                'a blend like a trail of stardust on the skin.</p><p><strong>Fragrance Notes:</strong><br>Top: Bergamot, Mandarin, '
                'Grapefruit, Orange, Aldehydes<br>Heart: Caramel, Cinnamon, Cognac<br>Base: Woody Notes, Amber, Sandalwood, Myrrh, '
                'Tonka Bean, Oak, Musk</p><p><strong>Size:</strong> 100 ML  |  <strong>Type:</strong> Extrait de Parfum  |  '
                '<strong>For:</strong> Unisex</p>')
_STARDUST_AR = ('<p>ستاردست من أفنان، توهّج حلو وناعم يبدأ بحمضيات خفيفة من البرغموت واليوسفي، ثم يستقر على قلب دافئ من الكراميل '
                'والقرفة والكونياك. القاعدة غنية ومتعددة الطبقات: خشب البلوط وخشب الصندل وعنبر ومرّ وتونكا، مزيج يشبه أثر النجوم على '
                'البشرة.</p><p><strong>المكونات العطرية:</strong><br>المقدمة: البرغموت، اليوسفي، الجريب فروت، البرتقال، الألدهيدات'
                '<br>القلب: الكراميل، القرفة، الكونياك<br>القاعدة: النفحات الخشبية، العنبر، خشب الصندل، المر، التونكا، البلوط، '
                'المسك</p><p><strong>١٠٠ مل · إكستريه دو بارفان · للجنسين</strong></p>')
STARDUST = {
    'notes': {'top': ['Bergamot', 'Mandarin', 'Grapefruit', 'Orange', 'Aldehydes'], 'heart': ['Caramel', 'Cinnamon', 'Cognac'],
              'base': ['Amber', 'Sandalwood', 'Myrrh', 'Tonka Bean', 'Oak', 'Musk']},
    'ar_names': {'Oak': 'بلوط'},
    'notes_source': 'description "النوتات" list (three parts, in order); «الأوك» is oak (owner 2026-11-29), and the sentence above the list that said «عود» now says oak too; the page holds six notes per level, so «الخشب» (generic wood) is left out of the base boxes',
    'en': _STARDUST_EN, 'ar': _STARDUST_AR,
}
