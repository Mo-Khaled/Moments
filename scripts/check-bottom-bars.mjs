// Phone bottom bars on the product, cart and collection pages at 375 and 390 wide (664 high, an iPhone with Safari's
// toolbars), EN and AR: where the bar is at the top, in the middle and at the footer; whether the footer's last row can be
// tapped; screenshots of the footer. One load per 10 s; a refused cart request skips the cart pages.
// usage: node scripts/check-bottom-bars.mjs [theme id] [screenshot folder]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162401091775';
const OUT = process.argv[3] || 'docs/review-shots/bottom-bars';
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true });
let bad = 0;
for (const lang of ['en', 'ar']) {
  const ctx = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 390, height: 664 }, deviceScaleFactor: 2 });
  await ctx.route(/kaspersky-labs|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  const root = lang === 'ar' ? '/ar' : '';
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message.slice(0, 120)));
  for (const [name, path] of [['product', '/products/eclair'], ['cart', '/cart'], ['collection', '/collections/best-sellers']]) {
    await p.waitForTimeout(10000);
    const r = await p.goto(`https://momentseg.com${root}${path}?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
    if (r.status() !== 200) { console.log('STOP', r.status(), name); process.exit(2); }
    await p.waitForTimeout(2500);
    if (name === 'product') {
      // one bottle for the cart page that follows
      const added = await p.evaluate(async () => (await fetch(window.Shopify.routes.root + 'cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify({ id: Number(document.querySelector('product-form-component input[name="id"]').value), quantity: 1 }) })).status);
      if (added !== 200) console.log('cart add refused', added);
    }
    for (const width of [390, 375]) {
      await p.setViewportSize({ width, height: 664 });
      const state = () => p.evaluate(() => {
        const bar = document.querySelector('.sticky-atc, .cart-page .m-cart-bar, .m-bundle__bar:not([hidden])');
        const tab = document.querySelector('.m-tabbar')?.getBoundingClientRect();
        if (!bar) return { bar: 'none' };
        const s = getComputedStyle(bar); const q = bar.getBoundingClientRect();
        const shown = s.display !== 'none' && s.visibility !== 'hidden' && Number(s.opacity) > 0.9;
        return { bar: shown ? 'shown' : 'away', gapToMenu: shown && tab ? Math.round(tab.top - q.bottom) : undefined };
      });
      const go = async (y) => { await p.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), y); await p.waitForTimeout(700); };
      await go(0);
      const top = await state();
      const total = await p.evaluate(() => document.documentElement.scrollHeight);
      await go(Math.round(total * 0.5));
      const middle = await state();
      for (let i = 0; i < 3; i += 1) await go(await p.evaluate(() => document.documentElement.scrollHeight));
      const end = await state();
      const last = await p.evaluate(() => {
        const rows = [...document.querySelectorAll('.shopify-section-group-footer-group summary, .shopify-section-group-footer-group a, .shopify-section-group-footer-group button')].filter((e) => e.getBoundingClientRect().height > 0 && e.checkVisibility({ visibilityProperty: true }));
        const e = rows.sort((a, c) => c.getBoundingClientRect().bottom - a.getBoundingClientRect().bottom)[0];
        const q = e.getBoundingClientRect(); const hit = document.elementFromPoint(q.x + q.width / 2, q.y + q.height / 2);
        return { row: e.textContent.replace(/\s+/g, ' ').trim().slice(0, 30), tappable: e === hit || e.contains(hit), clearOfMenu: Math.round(document.querySelector('.m-tabbar').getBoundingClientRect().top - q.bottom), over: document.documentElement.scrollWidth - innerWidth };
      });
      await p.screenshot({ path: `${OUT}/${name}-footer-${lang}-${width}.png` });
      await go(Math.round(total * 0.45));
      const back = await state();
      const ok = end.bar !== 'shown' && last.tappable && last.clearOfMenu >= 0 && last.over <= 0;
      if (!ok) bad += 1;
      console.log(lang, name, width, ok ? 'OK' : 'CHECK', JSON.stringify({ top, middle, end, last, back }));
    }
  }
  await p.evaluate(() => fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' }));
  console.log(lang, 'errors', JSON.stringify(errors.filter((e) => e !== 'Failed to fetch')));
  await ctx.close();
}
await b.close();
console.log(bad ? `RESULT: ${bad} to check` : 'RESULT: all passed');
