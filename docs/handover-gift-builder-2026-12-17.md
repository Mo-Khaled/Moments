# Handover: Make a gift without packaging (2026-12-17)

From: the search session. To: the main session (it owns the app and the theme today). The owner approved both proposals below. Build them on your own theme duplicate and app branch, with the usual checks and the owner's OK before publishing or merging. Nothing was changed by the search session; this note only reports what it found.

## What changed in the store
The owner set the product **"MOMENTS gift bag"** (`moments-gift-bag`, type "Gift bag", EGP 80, sold out) to **Draft**: no bags yet. Later the owner will set it back to Active. Both builders must then offer it again **by themselves**, with no code change.

## 1. Website: step 2 shows a single choice (works, looks unfinished)
**Where:** the live theme, `sections/moments-make-gift.liquid` (as in `reference/_pull-dup-1217`) and `assets/moments-make-gift.js`.

**What happens now:**
- Line 20 reads the bag live: `assign bag = section.settings.bag | default: all_products['moments-gift-bag']`. `has_bag` is true only when its variant is available. A Draft product is not on the storefront, so `has_bag` is false. This part is right, and the bag returns by itself when Active and in stock.
- Step 2 ("التغليف" / "Packaging", panel `data-mg-panel="1"`) still shows, with one pre-selected radio: "No gift bag: The products arrive in their own boxes. Free". Nothing breaks: `pack` starts as `'none'`, and the card in step 3 and Add to cart work.
- The problem: a step with a single option looks unfinished. The step list and the button ("Next: packaging" / «التالي: التغليف», js line 193) still announce a choice that doesn't exist.

**Approved proposal:** when `has_bag` is false:
- Step 2 shows only a short note, no radio:
  - EN: "Gift bags are coming soon. Your products arrive in their own boxes."
  - AR: «أكياس الهدايا قادمة قريبًا. تصل منتجاتك في علبها الأصلية.»
- Keep `pack = 'none'`.
- The Review step keeps its "No gift bag" / «من دون كيس هدايا» row.
- Alternatively, skip step 2 entirely: steps become Products → Card & message → Review, and the step-1 button reads "Next: card" / «التالي: البطاقة». The note is the smaller change; choose one and show the owner.
- When `has_bag` is true, the current choice comes back unchanged.
- Check EN/AR at 390 and 1440, with screenshots.

## 2. App: step 2 fails, so no gift can be finished (bug, now and likely since the bag sold out)
**Where:** `apps/mobile/src/app/(tabs)/(home,moments,bundle,cart,account)/gift-builder.tsx` and `apps/mobile/src/features/gift/giftBuilder.ts`.

**What happens now:**
- The packaging list (gift-builder.tsx lines 102–117) has two sources:
  - the collection `BOX_COLLECTION = 'gift-boxes'` (giftBuilder.ts line 15). **This collection does not exist in the store.**
  - `getProduct('moments-gift-bag')`, kept only when a variant is `availableForSale`. The bag is now Draft, and it was sold out before that.
- So the list is empty. Step 2 (lines 287–300) then shows `<ErrorState onRetry=…>`: "something went wrong, try again", which is wrong, since nothing failed.
- `packaging` stays `null`, so `fits()` is false and `reach` stays at 1. The blocker "Choose a packaging that holds your products." (`gb_need_box`) keeps Next disabled. **The customer can't get past step 2.**

**Approved proposal (same behaviour as the website):**
- An empty packaging list is a normal state, not an error:
  - show the same note (EN/AR as above);
  - let the customer go on with **no packaging**;
  - the Review step shows "No gift bag" / «من دون كيس هدايا».
- `fits()` / `giftReady()` / `reach` accept "no packaging". Capacity applies only when a packaging is chosen.
- When the bag (or a real gift box) is available again, the app offers it again by itself. The query already re-reads the store (5-minute `staleTime`), so nothing needs to change there.
- An empty list caused by a real failure (both requests rejected) can still show the retry. Tell the two cases apart; don't treat every empty list as an error.

## 3. App: the card message rides on the packaging line (lost without packaging)
**Where:** `giftLines()` in `features/gift/giftBuilder.ts` (lines 97–110).

**What happens now:**
- The card's To / Message / From go as attributes (`Gift to`, `Gift message`, `Gift from`) on the packaging line (`Gift role: Box`).
- With no packaging there is no such line, so the message has nowhere to go and would be lost.

**How the website does it:**
- The card is not a line. It is saved as **cart attributes**: `Gift card to`, `Gift card message`, `Gift card from`, `Gift card design` (moments-make-gift.js lines 3 and 255–261, via `/cart/update.js`).
- One card per order. An earlier card is shown in step 3 and replaced on Add to cart.

**Approved proposal:** the app builder uses the same cart-attribute card. The app already has it:
- `GIFT_CARD_KEYS`, `withGiftCard()` and `giftCardFromAttributes()` in `lib/data/giftCard.ts`;
- the data source's `setGiftCard(cartId, card, lang)` in `lib/data/storefront.ts` (it reads the cart first and keeps the website's own attributes).

What to change:
- `giftLines()` stops putting the card on the Box line.
- The gift's lines keep `Gift ID` and `Gift role` (Product / Box) so the cart still groups them (`features/cart/bundles.ts`).
- A gift with no packaging is just its Product lines plus the cart-attribute card.
- Check that the cart, the order and the MOMENTS Orders app still show the card for an app gift exactly as for a website gift.

## Tests to add (app, `features/gift/__tests__/giftBuilder.test.ts` and a screen test)
1. **No packaging at all** (no `gift-boxes` collection, bag Draft): step 2 shows the note, not the error; Next works; Review shows "No gift bag"; the lines added are only the products, with `Gift ID` / `Gift role: Product`.
2. **Bag sold out** (Active, no available variant): same as test 1.
3. **Bag back** (Active and in stock): the bag is offered; choosing it adds one Box line; the capacity rule applies.
4. **Card without packaging**: To / Message / From are saved as `Gift card to/message/from/design` cart attributes; nothing is lost; the website's other cart attributes are kept.
5. **An earlier card in the cart** is shown and replaced, one card per order, as on the website.
6. **Real failure** (both packaging requests fail): the retry shows; it doesn't silently continue as "no packaging".
7. **Website** (manual, EN/AR, 390/1440): with the bag in Draft, step 2 shows the note (or is skipped); Add to cart works with and without a card. After the bag is Active again (on the duplicate, or by previewing with a stocked product in the section's "Gift bag" setting), the bag choice is back.

## Related rule from the owner (search session)
The "MOMENTS gift bag" must never appear in any search box, and neither may drafts, hidden products or test products. The four brand bags (Afnan, Afnan Orange, Assaf, IBRAQ Premium Large) stay searchable but always after the perfumes. The search session builds this on its own branch; this handover doesn't touch search.
