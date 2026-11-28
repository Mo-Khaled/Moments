# Product page conversion layout (2026-11-28)

**Live** since 2026-11-28 (see live-pushes.md). Staging preview:
https://momentseg.com/products/9-pm-night-out?preview_theme_id=162401091775 (Arabic: add `/ar` before `/products`).

## What is on the page, in order

Gallery; brand and moment line; name, size, gender; price and saving; stock; rating line (3 or more reviews only);
benefits; options; this bottle / 3-bottle bundle; quantity and Add to cart (wishlist and payment buttons as before);
free shipping, delivery dates, cash on delivery, returns; accordion (Scent story & notes,
Understanding this scent, Description, Shipping & returns); then reviews and customer videos (both hidden until there is
something to show), related products, and the trust strip.

Files: `blocks/moments-{brand-line,rating,benefits,bundle-choice,delivery,product-tabs}.liquid`,
`sections/moments-{product-reviews,ugc-videos}.liquid`, `snippets/moments-scent-{panels,hint}.liquid`, the three product
templates, `?add=handle~variantId` in `sections/moments-bundle.liquid`, setting **Product page: say cash on delivery is
available**, locale keys `moments_pdp`.

Checks: `node scripts/check-pdp.mjs`, `node scripts/shot-pdp.mjs <before|after>`, Lighthouse in
`docs/performance/perf-pdp-{before,after}.md`. Screenshots in `Claude outputs/pdp-layout/`.

## Delivery settings (theme editor, theme settings)

- **Delivery time in business days** (`moments_delivery_days`, default 2-5): product page dates and Shipping & returns
  tab, FAQ answer, the delivery text blocks (`snippets/moments-delivery-days.liquid` reads it) and Google's shipping data.
- **Order cut-off time** (`moments_cutoff_time`, default 15:00 Cairo): from that time, or on a day off, an order counts
  from the next business day.
- **Holidays without delivery** (`moments_holidays`): one `YYYY-MM-DD` per line, skipped like Fridays. Pre-filled with
  the fixed-date occasions and Sham El Nessim for 2027 (timeanddate.com/holidays/egypt/2027; no government list for 2027
  was found). **Add when announced** (calendar estimates): Eid al-Fitr 10 to 12 March, Arafat Day and Eid al-Adha 16 to
  19 May, Islamic New Year 7 June, Prophet's Birthday 15 August, and any day the Cabinet moves (calendars show
  28 January, 1 July and 7 October).

The checkout rate name and the shipping policy are store settings; the theme cannot change them.

The "See the scent story" card was removed (2026-11-28); the floating "Scent story" pill and the open first tab remain.

## Reviews: Judge.me (owner does these)

Why Judge.me: its free plan has automatic review requests and the review widget, and it fills Shopify's standard review
metafields, which the rating line reads.

1. Shopify admin, **Apps**, App Store, **Judge.me**, **Install**, accept the permissions, choose the **Free** plan.
2. **Online Store**, **Themes**, staging theme, **Customize**, **App embeds**: switch **Judge.me** on, **Save**. Do the
   same on the live theme after the layout is pushed.
3. Do not add Judge.me's star badge or a second review widget to the product page: the theme already places both. (To use
   their app block instead of the built-in widget, add it inside the section **Moments product reviews**.)
4. Review request email: Judge.me, **Settings**, **Request scheduling**, **Domestic orders**: tick **Send requests for
   domestic orders**, trigger **Fulfilled**, **Send review request after** 7 days, **Save**. (The "Delivered" trigger is
   on the paid Awesome plan.) Repeat for international orders if you take them.
5. Language: **Settings**, **Language**, "Widget and notification emails language". The free plan sends **one** language.
   Sending each customer their own language ("Enable multi-language emails") needs the paid Awesome plan (price not
   confirmed here: the pricing page could not be read). Free alternative: set the language to Arabic and edit the request
   email so it carries both texts, for example:
   - Subject: `رأيك يهمنا | How was your MOMENTS order?`
   - Body: `وصلك طلبك من لحظات؟ قيّم عطرك في دقيقة.` / `Did your MOMENTS order arrive? Rate your fragrance in a minute.`
6. Send yourself Judge.me's test email and read it on your phone before switching requests on.

Sources: judge.me help articles "Automatic review request emails", "Sending review request emails in multiple
languages", "Supported languages", "Adding the Review Widget in a tab on the product page", "Displaying product ratings
and review counts with Judge.me metafields".

## Customer videos (owner)

**Settings**, **Custom data**, **Products**, **Add definition**: name `Customer videos`, namespace and key
`custom.ugc_videos`, type **File**, **List of files**, videos only, **Save**. Then add videos on a product. Use only
videos you have the customer's permission to publish.

## Longevity line (optional)

No product has longevity data today, so the line is hidden. To show it: add a product definition `custom.longevity`
(single line text, for example "6 to 8 hours") and translate the values in Translate & Adapt.

## Not tested

The rating line, the reviews section and the video section only render with real data, which does not exist yet; their
hidden state was checked. No product has more than one variant, so price changes on variant switch were not exercised.

## Offer update (2026-11-28, staging only until the owner says yes)

Order: title, tagline, price, rating, benefits, two bundle cards, stock line, quantity and button, add-on, delivery
timeline (ordered, shipped, delivered), free shipping, cash on delivery, returns, accordion.

- **Bundle cards** (`moments-bundle-choice`): bundle price = price less 10%, the store's automatic discount. The button
  reads "Add to cart · price" or "Build my bundle". If that discount's percentage or collection changes, change the block.
- **Tagline** (`moments-tagline`): product metafield `custom.tagline` (single line text) with an Arabic translation;
  hidden when empty. Nothing is imported yet; drafts: `Claude outputs/pdp-gap/taglines-draft.csv`.
- **Add-on** (`moments-addon`): theme setting **Product page: small extras to offer**, empty so hidden. Offers the first
  available chosen product of the same brand, or with vendor MOMENTS.

Checks: `bash scripts/run-pdp-offer.sh` (staging; fills the add-on setting for its test and restores it).


### Step 1 (2026-11-28, staging only)
- Accordion, extra Judge.me widget removed, tax line off, size and gender lines in the text face, sold-out sticky bar, scent pill without layout shift. Checks: scripts/check-accordion.mjs, check-scent-pill.mjs, record-accordion.mjs.
- Waiting for the owner: live push, gift bag dry run (docs/dry-runs/gift-bag.md). Size typo scan found none (docs/dry-runs/size-typos.md).
