# MOMENTS — existing visual direction
## Brand overview
Egyptian fragrance and personal-care retailer. Calm, modern, accessible premium retail; Arabic and English.
## Design thesis
Make shopping feel like browsing carefully curated moments, not a crowded catalog.
## Colors
Warm paper and sand (#F8F4ED), plum text (#3B1E3A), muted berry action (#B54878), soft neutral category card surfaces. Reuse existing theme tokens where possible.
## Typography
Preserve existing typography: Arabic IBM Plex Sans Arabic (heading 700, body 500), English Manrope heading 600 and Readex Pro body, fallback sans families. Short category headings with high contrast.
## Spacing and composition
Consistent page gutters; product cards remain unchanged. Editorial Moment tiles use 3:4 photography/card ratio with top-left label and visual anchored bottom-right; 3 columns mobile, 4 desktop. Soft radius 13–14px; maintain strong legibility.
## Components
Shared header/footer/product cards/CTA styles are retained from the published theme; new editorial category tiles are a separate optional style in Shop by Moment section. Image artwork editable per tile via existing image pickers.
## Do and don't
Do preserve product branding, text readability, responsive composition and links. Do not distort a perfume photo, hardcode marketing copy into artwork, or touch the published theme.
## Motion
Minimal hover translate on capable pointer devices; no autoplay, no animated artwork.

## Homepage concept typography and campaign action (Dec 01 trial)
English homepage editorial headlines: Cormorant Garamond 600 with Georgia serif fallback, optically tight tracking; preserve Manrope/Readex elsewhere and Arabic IBM Plex Sans Arabic. Hero CTA only: warm ivory #F8F4ED fill, plum #3B1E3A text, 6px corner, 48px minimum height. No sitewide CTA palette change until approved.

## Homepage layout polish (Dec 01)
Spacing between editorial/collection modules: 26px vertical padding on mobile, responsive 32–64px on desktop; compact 12–22px section-heading clearance. H2 25–30px on phones and 28–40px on desktop. Hero H1 remains independent. Secondary campaign actions use 6px corners and deep plum contrast; hero continues its photo-specific ivory CTA. English source headlines are Title Case. All campaign imagery remains untouched.

## Homepage polish, December 1
Homepage sections use 24–44px outer vertical rhythm, consistent responsive H2 scale (26–38px), 6px CTA corners. Photography remains untouched. On Arabic mobile only: tighter card detail spacing with prices aligned to bottom, native snap for product carousels, compact header padding, and centered 44px minimum-hit-target bottom navigation. No changes to product data, collection pages, checkout, or published theme.

## Arabic mobile usability
The Arabic homepage uses two visible carousel cards, compact text metadata and price rows, a restrained 54px minimum header row, a 56px tabbar plus iOS safe area, and two snap-scroll tiles in Recently Viewed. Controls keep at least 40–44px touch targets. These are Arabic-locale refinements; images and product data remain unchanged.

## Homepage polish rules (Dec 01)
Homepage sections share 26px vertical padding on phones and 26–44px responsive on desktop. H2/H3 hierarchy shared at 25–30px mobile and 27–39px desktop; English headings retain the editorial serif, Arabic IBM Plex Sans Arabic 700. Campaign CTA is ivory/plum in the hero, other category CTAs plum/ivory, with 6px radius and a minimum 46–48px touch target. All long headings wrap without overflow. Arabic-only mobile UX compact product metadata, readable bottom navigation labels and 40px carousel arrow targets. Product photography and Moment tiles images remain unchanged.

## Homepage polish completion
The published hero and its images remain untouched. On the unpublished concept homepage, non-hero promotional buttons use plum/ivory and 6px corners, distinct from the ivory hero CTA. Three-column Moment titles clamp to three lines without drawing on top of adjacent tiles. Section headings wrap rather than overflow. Arabic mobile category headings, card metadata and bottom-nav targets gain wrap and minimum-width safeguards. These rules do not replace any source image or product data.

## Product Card System V2 — shared, adaptive (Dec 02 test)
The approved product listing card is the single visual source of truth: unified MOMENTS surface (#FFFDFB), soft rose-grey media backdrop (#F7F3F5), edge (#DDD5D7), plum ink (#3B1E3A), muted metadata (#75665F), Soft Nude quick-add (#E9CFC8), and consistent price/touch hierarchy. Standard cards are rendered by snippets/product-card.liquid across home, collection, search and recommendations; assets/moments-product-card-system.css provides shared styling, with the existing homepage layout overrides preserved. Card data is selected using the product's Shopify product type, never the landing collection: perfume notes, skincare type and concerns, incense / home scent family; empty fields are simply omitted. Compact search/recents and specialized gift cards retain their distinct jobs but share visual tokens. Do not derive skincare claims or fragrance notes from incomplete source data; defer catalog correction to Product Data Quality R&D. Bundle behavior and unpublished theme status remain unchanged. Verify Arabic, English, mobile and desktop before publishing.
