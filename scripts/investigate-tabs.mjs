// What happens when "Understanding this scent" is pressed (owner report 2026-11-29): the heading is put at different
// heights on screen, pressed, and its position, the scroll position and the amount of panel visible are recorded over time.
// usage: node scripts/investigate-tabs.mjs [theme id | live] [folder]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || 'live';
const OUT = process.argv[3] || 'docs/review-shots/tabs-before';
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [name, opts] of [['phone', { ...devices['iPhone 13'], viewport: { width: 390, height: 664 }, deviceScaleFactor: 1 }], ['desktop', { viewport: { width: 1440, height: 760 } }]]) {
  const ctx = await b.newContext({ ...opts });
  const p = await ctx.newPage();
  await p.waitForTimeout(8000);
  const preview = THEME === 'live' ? '' : `&preview_theme_id=${THEME}`;
  const r = await p.goto(`https://momentseg.com/products/9-pm-night-out?pb=0${preview}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log('STOP', r.status()); break; }
  await p.waitForTimeout(3500);
  const button = p.locator('.m-tabs button[id$="-explain-tab"]');
  for (const [label, share] of [['low', 0.82], ['middle', 0.5], ['high', 0.2]]) {
    // the first row (story) open again, as on arrival
    await p.evaluate(() => { const rows = document.querySelectorAll('.m-tabs [data-m-tab]'); if (!rows[0].hasAttribute('data-open')) rows[0].querySelector('button').click(); });
    await p.waitForTimeout(900);
    await p.evaluate((share) => { const q = document.querySelector('.m-tabs button[id$="-explain-tab"]').getBoundingClientRect(); scrollBy({ top: q.top - innerHeight * share, behavior: 'instant' }); }, share);
    await p.waitForTimeout(900);
    const sample = () => p.evaluate(() => {
      const btn = document.querySelector('.m-tabs button[id$="-explain-tab"]');
      const panel = btn.closest('[data-m-tab]').querySelector('.m-tabs__panel').getBoundingClientRect();
      let header = 0; document.querySelectorAll('header-component').forEach((e) => { const q = e.getBoundingClientRect(); if (q.height && q.top < 8) header = Math.max(header, q.bottom); });
      const bar = document.querySelector('.sticky-atc:not([hidden]):not(.is-away)')?.getBoundingClientRect().top;
      const floor = Math.min(innerHeight, bar && bar > 0 ? bar : innerHeight, document.querySelector('.m-tabbar')?.getBoundingClientRect().top || innerHeight);
      return { y: Math.round(scrollY), heading: Math.round(btn.getBoundingClientRect().top), header: Math.round(header), panelHeight: Math.round(panel.height),
        panelSeen: Math.max(0, Math.round(Math.min(panel.bottom, floor) - Math.max(panel.top, header))) };
    });
    const before = await sample();
    await p.screenshot({ path: `${OUT}/${name}-${label}-before.png` });
    await button.click();
    const trail = [];
    for (const wait of [60, 120, 200, 400, 900]) { await p.waitForTimeout(wait); trail.push(await sample()); }
    await p.screenshot({ path: `${OUT}/${name}-${label}-after.png` });
    console.log(name, label, 'before', JSON.stringify(before), '\n   after', JSON.stringify(trail.map((t) => [t.y, t.heading, t.panelSeen])), 'end', JSON.stringify(trail.at(-1)));
  }
  await ctx.close();
}
await b.close();
console.log('finished');
