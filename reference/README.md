# reference/ (read only)

`live-v2/` is a pull of the published theme "MOMENTS — V2" #162968961215, taken 2026-12-05. That theme is the owner's
partner's work and the source of truth (owner rule 2026-12-05): nothing is ever pushed, edited or published on it.

- Never edit these files. Pull again before building from them:
  `shopify theme pull --store dezrva-2z.myshopify.com --theme 162968961215 --path reference/live-v2`
- Website work goes to the unpublished copy "MOMENTS — V2 work copy (Claude)" #162986098879 (shopify.theme.toml,
  environment "work"), through scripts/push.sh. scripts/theme-guard.sh refuses the published theme.
- The repo's own theme folders (assets, sections, ...) are behind live V2 (2026-12-05: 83 files differ, 63 live files
  are missing). Merge from here before changing a file.
- If something can only be fixed on the live theme: stop and tell the owner (owner and partner decide).
