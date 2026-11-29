# Arabic glossary and translation rules (owner, 2026-11-28)

## Rules

1. **The English policies in Shopify admin (Settings, Policies) are the source of truth.** The Arabic policies, the
   returns, shipping and FAQ pages, and every card or badge say the same thing. Translate; do not add or soften terms.
2. Already decided: delivery is **2 to 5 business days** everywhere. The returns link label is **Returns policy** /
   «سياسة الاسترجاع».
3. Where the **English policy itself** is unclear or contradicts itself, do not pick: list it under "Needs owner
   decision" in `translation-audit.md` with the exact sentences side by side.
4. **No Egyptian slang.** Modern Standard Arabic, clear and warm, not machine-literal, including strings added earlier.
5. Policy text changes go in the dry-run list like every other store content write. **Nothing is written before the
   owner's yes.**

Brand names are shown in Arabic on Arabic pages (أفنان، خدلج، لطافة) and in Latin letters on English pages (owner,
2026-11-29; this replaces the earlier "Latin everywhere"). Logos stay as images. One digit style on Arabic pages: Arabic-Indic. No Latin digits inside Arabic text
and no Arabic digits inside English text; wrap mixed runs with `<bdi>` or `dir="auto"`.

## Returns wording is frozen (owner, 2026-11-28)

Leave every returns **term** exactly as it is now and keep it out of the dry run: the Arabic returns policy, the
returns page, the shipping page's returns lines, the three returns cards and the FAQ returns answers. Do **not** change
"14 days" to "24 hours" anywhere (this replaces rules 1 to 3 for returns). A lawyer reviews it first
(`returns-draft-for-lawyer.md`). Under "Needs owner decision": the current terms (24-hour window, no exchanges, sale
exclusion) may be stricter than Consumer Protection Law 181/2018 (14 days; 30 days for defects).

The shipping page otherwise follows the English shipping policy (LE 118, free over LE 3,000, no same-day). The owner is
changing that policy to 2 to 5 business days: **re-read it before building the dry run.**

## Locked terms

| English | Arabic |
|---|---|
| Returns policy (page title, menu, product page, footer, every link) | سياسة الاسترجاع (never «الإرجاع» or «الاسترداد») |
| Shipping policy | سياسة الشحن |
| Privacy policy | سياسة الخصوصية |
| Terms of service | الشروط والأحكام |
| Terms and policies (footer) | الشروط والسياسات |
| Contact us | اتصل بنا |
| FAQ | الأسئلة الشائعة |
| Bundle | باقتك |
| Free shipping | شحن مجاني |
| Cash on delivery | الدفع عند الاستلام |
| Business days | أيام عمل |

Note names: the Arabic values in `locales/ar.json`, `scent.note.*.name` (for example vanilla «فانيليا», oud «عود»,
tonka bean «فول التونكا»). Moment names: confirmed after the audit compares the card names with the collection titles.
