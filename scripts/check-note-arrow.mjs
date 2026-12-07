// Screenshots of the note card's "View all" link (EN and AR, desktop) on the staging preview, plus the link's resting and
// hover chevron position. usage: node scripts/check-note-arrow.mjs <before|after> [theme id]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const STAGE = process.argv[2] || 'before';
const THEME = process.argv[3] || '162986098879';
const OUT = 'docs/arrow-shots';
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
const p = await ctx.newPage();
for (const lang of ['en', 'ar']) {
  await p.waitForTimeout(9000);
  const r = await p.goto(`https://momentseg.com${lang === 'ar' ? '/ar' : ''}/pages/notes?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(lang, 'STOP', r.status()); process.exit(2); }
  await p.waitForTimeout(2500);
  await p.evaluate(() => window.MNoteCard.open('milk', {}));
  await p.waitForTimeout(3500);
  const link = p.locator('dialog[open] .m-note__all-link');
  await link.scrollIntoViewIfNeeded();
  await p.mouse.move(5, 5);
  await p.waitForTimeout(500);
  await p.locator('dialog[open]').screenshot({ path: `${OUT}/${STAGE}-note-card-${lang}.png` });
  await p.locator('dialog[open] .m-note__row-head').screenshot({ path: `${OUT}/${STAGE}-view-all-${lang}.png` });
  const facts = () => link.evaluate((a) => { const c = a.querySelector('svg, span'); const s = getComputedStyle(c); return { theme: window.Shopify.theme.id, text: a.textContent.trim(), icon: c.tagName, transform: s.transform, gap: getComputedStyle(a).columnGap, sameColour: s.color === getComputedStyle(a).color, size: [c.getBoundingClientRect().width, c.getBoundingClientRect().height].map(Math.round) }; });
  console.log(lang, 'rest', JSON.stringify(await facts()));
  await link.hover();
  await p.waitForTimeout(500);
  console.log(lang, 'hover', JSON.stringify(await facts()));
}
await b.close();
