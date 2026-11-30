# MOMENTS: conversion and profit build plan

Source: the owner's plan "MOMENTS: Conversion & Profit Plan" (30 Nov 2026).
This file lists only the work that can be built in the website theme (Part A) and the iOS app (Part B).
Owner-only tasks (ads, suppliers, Search Console, courier) are listed at the end for context; do not do them.

## Ground rules (both sessions)

1. **Theme work:** build on staging first. Push live only after the owner says yes, using the usual push script and a backup.
2. **Store data writes** (prices, compare-at prices, costs, tags, collections): first produce a report or CSV of exactly what will change, show it to the owner, and write only after his yes.
3. **No fake urgency:** low-stock notes and "X bought" counts show only true numbers. No countdown timers. Paid add-ons (gift bag) are suggested, never pre-ticked.
4. **Arabic and English:** every new label and string comes in both languages. Arabic line height is at least 1.6, and "·" never goes next to Arabic digits.
5. **Speed:** nothing you add may make mobile pages slower. Check before and after with PageSpeed Insights (mobile).
6. **Finish each item** with a short report: what changed, screenshots (EN and AR, mobile), and anything that needs the owner.

---

## Part A: Website (D:\momentsShopify)

Do the items in this order. A1 and A2 produce reports only.

### A1. Price data audit (report first, write after yes)

- List every variant where the compare-at price is **less than or equal to** the price, or is **0**. Known examples: Opulent Musk (was 650, now 850), Raghba (was 750, now 750), an Armaf (was 2,587, now 3,500), a Lattafa (was 999, now 1,500), and an Assaf with compare-at 0.
- Proposed fix: clear the compare-at price on those variants.
- Also list every variant with **no unit cost** (`inventoryItem.unitCost` empty). Save it as `data/reports/missing-costs.csv` with the columns `product, variant, vendor, price, cost (blank)` so the owner can fill it in. Import the filled costs only after he returns the file.

### A2. Margin report and bundle protection

- Build `data/reports/margins.csv` with the columns `product, variant, vendor, price, cost, gross margin %, margin after 10% bundle discount %`.
- Flag variants under 30% after the bundle discount. Known low ones: FAAN 200 ml (~23%), Assaf at LE 2,800 (~9%), French Avenue at LE 2,250 (~11%), Arabiyat Prestige (~15%).
- Find how the 10% bundle discount is applied today (discount, function or theme logic) and explain it in the report.
- Propose a way to keep flagged products out of the discount, for example a `no-bundle-discount` product tag that the bundle builder and discount both respect.
- Implement it after the owner approves the list.

### A0. Fixes found in the 30 Nov phone walkthrough (do first, small)

- **Product page:** the floating "Scent story" button covers the product name on first view (375 px wide). Show it only after the user scrolls past the title, or place it so it never overlaps the title, price or add-to-cart.
- **Cart drawer:** the PayPal express button takes prime space under Check out. Hide the dynamic checkout buttons in the cart drawer and cart page (theme setting or block), so "Check out" is the one main action.
- **Delivery time:** the product page timeline ("Delivered Thu 3 – Mon 7 Dec") must use the store's real delivery time of 1–3 days, the same as Google Merchant Center and the shipping policy. Find where the timeline's day range is set and change it to 1–3 days (keep the 15:00 cut-off logic). Check EN and AR.
- **Cart drawer:** the space between the item list and the free-shipping bar is empty. Use it for A4 add-ons and the A5 gift bag.

### A3. Cart: no surprise costs

- Show the shipping cost (LE 118 under the free-shipping threshold) in the cart drawer and on the cart page, before checkout. Today the drawer says "Shipping is calculated at checkout" and the total jumps from LE 2,000 to LE 2,118.
- A **free-shipping progress bar already exists** in the drawer ("Add LE 1,000 more for free shipping"). Check that it also appears on the cart page and in Arabic, and that it reads the threshold from one setting (today LE 3,000).

### A4. Cart: "Add to your order" suggestions

- Under the progress bar, show 2–3 products under LE 600 from a collection the owner picks in theme settings (default: mists and incense, which have healthy margins).
- Show one-tap add, the price, and a small image. Hide items already in the cart and items out of stock.

### A5. Gift bag suggestion

- On products in the Gift and Love moments, and in the cart, show the LE 80 gift bag as a clear suggestion with one tap to add.
- Do not pre-tick it.

### A6. Product page upgrades

- **Gallery:** support 3–5 photos and one short video (Shopify product media) on every product, with swipe on mobile. Lazy-load everything except the first image.
- **Reviews:** show Judge.me star rating and count under the title (only when there is at least one review), with a review list lower on the page. Use the installed Judge.me app blocks or widgets; do not add a second reviews app.
- **Longevity and projection** in plain words, from product metafields:
  - `custom.longevity`: Short / Moderate / Long lasting.
  - `custom.projection`: Close to skin / Moderate / Strong.
  - Hide the row when empty. Create the metafield definitions; filling values is a separate data task, so report how many products have them.
- **Wear with (layering):** a "Wear with" / «يُستخدم مع» block from a product-reference metafield `custom.wear_with` (1–2 products, usually a mist or musk), with one-tap add.
- **Low stock:** when a variant's real inventory is 1 or 2, show "Only 2 left" / «باقي ٢ فقط». Nothing above 2.

### A7. Trust

- **WhatsApp button:** a floating button on every page, with the number taken from a theme setting and a prefilled message that includes the product name on product pages. It must not cover the add-to-cart bar on mobile.
- **"How we guarantee originals" page** («إزاي بنضمن الأصلي») in EN and AR: suppliers, batch codes, sealed boxes, stock photos. Draft the text and placeholders for photos, link it from the footer and the product trust row, and send the draft to the owner before publishing.
- **Returns policy:** do not rewrite it; it is waiting for a lawyer review. Only make sure it is linked from the cart and product pages.

### A8. SEO

- **Titles and meta descriptions:** include the Arabic search name of each perfume (from the existing aliases data, for example خمرة، أسد) in the product SEO title and description. Produce the list first; write after the owner's yes.
- **Structured data:** make sure every product page outputs valid Product JSON-LD (name, brand, image, price in EGP, availability, and aggregateRating only when reviews exist). Validate a few pages with Google's Rich Results Test.
- **Languages:** confirm hreflang links between the English and /ar pages, and that the sitemap at momentseg.com/sitemap.xml includes both.
- **Moment and collection pages:** add a short unique description of 2–3 sentences in EN and AR at the top of each moment collection page. Draft them for the owner.

### A9. Speed (mobile)

- Run PageSpeed Insights (mobile) on the home, one collection and one product page. Record the scores in the report.
- Remove leftover scripts from uninstalled apps, defer non-critical JavaScript, give images correct sizes, and preload the hero image.
- Target: mobile LCP under 2.5 s on the product page.

### A10. Collect contacts

- **Footer and post-purchase signup:** add an email and WhatsApp signup with clear consent text in EN and AR, using Shopify customer marketing consent. Offer no discount unless the owner sets one.
- **Report checkout settings for the owner:** phone number required, marketing opt-in visible. He changes these in admin.

### A11. Self-care product support

- Create a product template for non-perfume items (candles, body lotion, hair mist, accessories). It shows **Scent**, **How to use** and **Size** blocks (metafields `custom.scent_description`, `custom.how_to_use`, `custom.size`) instead of fragrance notes, families and "smells like".
- Notes sections must hide automatically when a product has no notes, so a self-care item on the default template never shows empty blocks.
- **Self-Care Moments curation (report only):** list the 92 products in `self-care-moment`. Mark which to keep (soft musks, body sprays, mists) and which to move to a better moment. Change nothing until the owner approves.

### A12. Measurement helpers

- Make sure UTM parameters are preserved through the site (no redirects that drop query strings).
- Add a short `docs/utm-guide.md` for the owner with ready link formats, for example `?utm_source=instagram&utm_medium=paid&utm_campaign=love`.

---

## Part B: iOS app (D:\MomentsApp)

Match the website behaviour so both feel the same. Reuse the website's settings and metafields; don't create app-only data unless needed.

### B1. Cart

- Show the shipping cost line and the **free-shipping progress bar**. Read the threshold from the same source as the website. If that is not exposed, ask the website session to expose it as a shop metafield, for example `custom.free_shipping_threshold`.
- Add the **"Add to your order"** row (2–3 items under LE 600 from the same collection) with one-tap add.
- Add the **gift bag** suggestion, never pre-selected.
- Follow the round 37–41 rules: docked footer with the shared bottom inset, a 16 pt reading-side start, one chip style, and thin gold dividers.

### B2. Product screen

- **Gallery** with all product images and video (if any), smooth swipe that does not trigger back navigation (keep the round 39/40 fix).
- **Rating stars and count** under the title from Judge.me when reviews exist. Use its public API with a public token from config, never a private key in the app.
- **Longevity and projection** rows from the same metafields as A6. Hide them when empty.
- **"Wear with"** row from `custom.wear_with` with one-tap add.
- **Low-stock note** only for real inventory of 1–2.

### B3. WhatsApp

- Add a WhatsApp contact button on the product screen and in the account/help area, opening WhatsApp with a prefilled message (product name included).

### B4. Self-care items

- When a product has no fragrance notes, show **Scent**, **How to use** and **Size** (the same metafields as A11) instead of the notes sections. Show no empty blocks.

### B5. Analytics events

- Log view_item, add_to_cart, begin_checkout and purchase in one small analytics module, so Meta/TikTok app events can be connected later without touching screens.
- Don't add any ad SDK yet; that waits for the owner's decision.

### B6. Notifications groundwork (no sending yet)

- Ask for push-notification permission after the first order, not at launch. Store the token.
- The future uses are an order shipped message and a 30-day refill reminder. Only build the permission prompt and storage now.

---

## Owner-only tasks (context, not for Claude Code)

- **Checkout settings (found in the walkthrough):** make phone required and email optional ("Phone number or email"); put Cash on Delivery first, since PayPal is selected by default and the button says "Pay now"; rename the shipping rate «قياسي» to "Standard delivery" with an Arabic translation and make every place show the same delivery time: 1–3 days, as given to Google Merchant Center. Today checkout says 3–5 business days and the product page timeline shows up to 5–7 days; add the logo and brand colours in the checkout editor; hide the company field and make apartment and postal code optional.

- Start Meta/TikTok ads with UTM links; install the Meta and TikTok pixels through their Shopify apps.
- Set up Google Search Console and submit the sitemap; set up Google Merchant Center (free listings) through the Google & YouTube channel.
- Fill in the missing product costs (from A1) and courier, COD fee, packaging and gift bag costs.
- Turn on Judge.me review requests after delivery.
- Confirm every COD order on WhatsApp before shipping.
- Ask suppliers about volume prices and which body care, hair mists and gift sets they carry; buy cosmetics only with an EDA notification number.
- Turn off the Online Store channel for Morning and Work Moments.

## Report format (after each item)

```
Item: A3
Status: done on staging / waiting for owner / blocked
Changed: files or data
Screens: EN + AR mobile screenshots
Owner needs to: ...
```
