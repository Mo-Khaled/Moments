// The floating "Scent story" pill on a fresh product page: close the open row, press the pill, and the notes row opens
// with its heading just under the header; layout shift on the way. usage: node scripts/check-scent-pill.mjs [theme id]
import { chromium, devices } from 'playwright-core';
const THEME = process.argv[2] || '162986098879';
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const lang of ['en', 'ar']) {
  const ctx = await b.newContext(devices['iPhone SE']);
  await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  await p.addInitScript(() => { window.__cls = 0; window.__src = []; new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) { window.__cls += e.value; window.__src.push((e.sources || []).map((s) => String(s.node?.className)).join()); } }).observe({ type: 'layout-shift', buffered: true }); });
  await new Promise((r) => setTimeout(r, 9000));
  const r = await p.goto(`https://momentseg.com${lang === 'ar' ? '/ar' : ''}/products/9-pm-night-out?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load' });
  if (r.status() !== 200) { console.log('STOP', r.status()); process.exit(2); }
  await p.waitForTimeout(7000);
  console.log(lang, 'theme', await p.evaluate(() => window.Shopify.theme.id), 'layout shift', +(await p.evaluate(() => window.__cls)).toFixed(4), await p.evaluate(() => window.__src));
  await p.locator('.m-tabs > [data-m-tab][data-open] h2 button').evaluate((x) => x.click());
  await p.waitForTimeout(800);
  await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  await p.waitForTimeout(800);
  const pill = p.locator('[data-m-hint-pill]');
  console.log(lang, 'pill visible', await pill.isVisible());
  if (await pill.isVisible()) {
    await pill.click();
    await p.waitForTimeout(1800);
    console.log(lang, 'after pill', await p.evaluate(() => { const row = document.querySelector('.m-tabs > [data-m-tab]'); return { open: row.hasAttribute('data-open'), headingTop: Math.round(row.querySelector('button').getBoundingClientRect().top), headerBottom: Math.round(document.querySelector('header-component').getBoundingClientRect().bottom) }; }));
    await p.screenshot({ path: `Claude outputs/step1/phone-${lang}-after-pill.png` });
  }
  await ctx.close();
}
await b.close();
