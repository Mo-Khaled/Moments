// Measures the two bundle choice cards on a product page (staging by default): padding and where each price ends.
// usage: node scripts/check-choice.mjs [theme id]
import { chromium, devices } from 'playwright-core';
const THEME = process.argv[2] || '162986098879';
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [name, opts, root] of [['phone en', devices['iPhone 13'], ''], ['desktop ar', { viewport: { width: 1440, height: 900 } }, '/ar']]) {
  const ctx = await b.newContext(opts);
  const p = await ctx.newPage();
  await p.waitForTimeout(8000);
  const r = await p.goto(`https://momentseg.com${root}/products/eclair?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log('STOP', r.status()); process.exit(2); }
  await p.waitForTimeout(2500);
  console.log(name, JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('.m-choice__item')].map((e) => {
    const s = getComputedStyle(e); const q = e.getBoundingClientRect(); const price = e.querySelector('.m-choice__price strong').getBoundingClientRect(); const input = e.querySelector('input').getBoundingClientRect();
    const rtl = document.documentElement.dir === 'rtl';
    return { padding: s.padding, priceFromEnd: Math.round(rtl ? price.left - q.left : q.right - price.right), radioFromStart: Math.round(rtl ? q.right - input.right : input.left - q.left), height: Math.round(q.height) };
  }))));
  await ctx.close();
}
await b.close();
