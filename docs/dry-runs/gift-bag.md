# Gift bag product: dry run (2026-11-28)

Nothing has been written. Script: `python scripts/create-gift-bag.py` (dry run), `--status unlisted --apply` after the
owner's yes. Checked: no product with handle `moments-gift-bag` exists.

| Field | Value |
|---|---|
| Title / Arabic | MOMENTS gift bag / كيس هدايا لحظات |
| Handle | moments-gift-bag |
| Vendor / type | MOMENTS / Gift Bag |
| Price | LE 80.00, taxable (as the existing bags), needs shipping |
| Inventory | not tracked |
| Image | `data/products/moments-gift-bag-placeholder.png` (plum card, MOMENTS logo, "Gift bag" / «كيس هدايا») |
| Description, tags, collections | none |
| Status | **Unlisted (recommended)** or Active |
| Channels | Online Store and Headless: **owner publishes in the admin** (no publications permission) |

## Status choice

- **Unlisted (recommended).** Shopify keeps it out of collection pages, search, product recommendations, the sitemap and
  search engines by itself, and it can still be added to the cart by the add-on box. Source:
  [Unlisted products](https://shopify.dev/docs/apps/build/product-merchandising/unlisted-products). To verify after
  creation: the theme setting resolves an unlisted product, and no collection shows it.
- **Active** (as first asked). It would also need: `seo.hidden = 1` (search and sitemap only; recommendations still show
  it), a new rule "type is not Gift Bag" on the **Under 300 EGP** smart collection (which would otherwise take it in),
  and a theme filter for recommendations. It would still appear in `/collections/all`.

## After creation (staging only)

Theme setting **Product page: small extras to offer** = this product; test the box, the cart line (LE 80), removal, in
English and Arabic.

## Rollback

`python scripts/create-gift-bag.py --rollback` (archives the product; restores the collection rule if changed).
