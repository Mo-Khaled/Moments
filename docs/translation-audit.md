# Arabic translation audit (2026-11-28)

Rules: `arabic-glossary.md`. Returns wording is frozen until the lawyer's review (`returns-draft-for-lawyer.md`).

## How it was checked

- **Store content:** every translatable field read from the store (backup `data/backups/translations-2026-11-28/`,
  20 MB) and checked by `scripts/audit-arabic.py`: missing, outdated, still English, dialect, Western digits, glossary.
- **Pages:** 62 Arabic pages walked on the live site by `scripts/walk-arabic.mjs`: home, every page and policy, cart,
  search with and without results, 404, account, 6 brand collections, 19 products (normal, sale, sold out, sets, bakhoor,
  air freshener, mist), notes. The site then refused more loads (two HTTP 429s), so the remaining 206 URLs (other
  collections and note pages, same templates as pages already walked) were not loaded.
- **Theme:** `locales/ar.json` against `en.default.json` (no key missing), dialect search, hard-coded text in Liquid.

## Counts

| | Found | Fixed on staging | In the dry run (your yes) | Frozen or your decision | Not shown on the site |
|---|---|---|---|---|---|
| Visible English on Arabic pages | 14 groups | 3 (locations x2, sticky bar) | 2 (shipping policy, contact information) | 1 (returns cards) | 8 (brand and product names, Shopify sign-in) |
| Store content fields (audit) | 7,756 | 0 | 42 | 6 | 7,708 (see below) |
| Theme strings (ar.json, Liquid) | 9 | 9 | 0 | 0 | 0 |
| Footer policies (phone pop-up) | 1 | 1 (accordion, glossary names) | 0 | 0 | 0 |

**Not shown, left alone:** 809 product option values ("Default Title", "Title"), 5,228 product metafield values (the
site shows its own Arabic filter and spec labels), 928 note metaobject fields (the note card reads the theme's notes
file, which has Arabic), 307 image alt texts and 342 Western digits in Arabic product text (the site turns digits
Arabic when it shows them; see decision 4). The 73 "dialect" hits in products are false: «دي» is the French "de" in
names such as «كلوب دي نوي».

## Fixed on staging (theme, local commit)

| Where | Was | Now |
|---|---|---|
| Locations buttons | WhatsApp / Open in Maps (English on /ar) | واتساب / افتح في الخرائط |
| Sticky bar, low stock | «باقي ٢ بس» (dialect, hard-coded) | «باقٍ ٢ فقط» from the locale files |
| Sticky bar button | «أضف للسلة» hard-coded | the theme's «أضف إلى السلة» |
| Sort | «أبجديًا، AZ / ZA» | «أبجديًا، أ-ي / ي-أ» |
| Bundle offer | «اختار ٣ زجاجات أو أكتر وخد خصم...» | «اختر ٣ زجاجات أو أكثر واحصل على خصم ١٠٪...» |
| Cart | «شوف زجاجاتك» | «اعرض زجاجاتك» |
| Product page | «باقي ... وتاخد شحن مجاني» / «الشحن بقى مجاني» / «افهم العطر ده» | «باقٍ ... للحصول على شحن مجاني» / «أصبح الشحن مجانيًا» / «فهم هذا العطر» |
| Footer «الشروط والسياسات» | white pop-up on phones, Shopify's names («سياسة استرداد الأموال», «شروط الخدمة») | accordion like the other groups; سياسة الخصوصية، الشروط والأحكام، سياسة الاسترجاع، اتصل بنا، سياسة الشحن |

## Dry run (store content, waiting for your yes)

Full list with current and proposed Arabic: `docs/dry-runs/arabic-store.md` (42 fields, plus step 0: the English
shipping page). Apply: `python scripts/apply-arabic.py --apply` (backs up first; rollback printed).

## Where English and Arabic say different things

1. Shipping policy (Arabic): Shopify's generic template, not your English (no 2-5 days, LE 118 or free over 3,000). In the
   dry run.
2. Shipping page (both): LE 80, free over 2,500 and same-day delivery, against the policy's LE 118, 3,000 and no same day.
   In the dry run (step 0 changes the English too).
3. Refund policy (Arabic): Shopify's generic text, not your English terms. **Frozen** (returns).
4. Returns page (Arabic): Egyptian dialect, and "14 days" for defects which the English page also says but the English
   policy does not. **Frozen** (returns).
5. Winter collection text (Arabic): the Office text. In the dry run.
6. Three product types said «عطر» for Incense. In the dry run.

## Needs your decision

1. **Two returns links** in the footer menu: "Returns & Exchange Policy" (your page) and "Refund policy" (Shopify's
   policy). With the glossary both would read «سياسة الاسترجاع». Keep both (and rename one), or remove one?
2. **Returns wording** (frozen): the current terms (24-hour window, no exchanges, sale exclusion) may be stricter than
   Consumer Protection Law 181/2018 (14 days; 30 days for defects). For your lawyer.
3. **Brand names in Arabic:** the website shows a brand on its own in Arabic («أفنان»), as you asked on 31 October; the
   glossary and the app references say brand names stay in Latin letters. Which for the website?
4. **Digits stored in Arabic text** (342 product fields, alts, some titles): the site shows them as Arabic-Indic already,
   but search results and shared links show the stored Western digits. Convert the stored Arabic text (a large write),
   or leave it? Recommendation: leave it.
5. **Image alt text** (307 images without Arabic): write Arabic alt text from each product's Arabic name (a large
   write, helps screen readers and image search)? Recommendation: yes, as a separate batch.
