// Product page layout checks on a preview theme: order, tabs, empty blocks, delivery dates, free-shipping progress below
// and above the threshold (test carts are cleared), the bundle choice, sold out. Never opens checkout.
// usage: node scripts/check-pdp.mjs [theme id]
import { chromium, devices } from 'playwright-core';
const THEME = process.argv[2] || '162986098879';
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const lang of ['en', 'ar']) {
  const ctx = await b.newContext({ ...devices['iPhone SE'] });
  await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message));
  const root = `https://momentseg.com${lang === 'ar' ? '/ar' : ''}`;
  const open = async (path) => {
    const r = await p.goto(`${root}${path}${path.includes('?') ? '&' : '?'}pb=0&preview_theme_id=${THEME}`, { waitUntil: 'domcontentloaded' });
    if (r.status() !== 200) { console.log('STOP', r.status(), path); process.exit(2); }
    await p.waitForTimeout(3500);
  };
  const look = () => p.evaluate(() => {
    const col = document.querySelector('.product-details');
    const all = ['.m-brandline', 'h1', '.price, product-price', '.m-rating', '.m-benefits', '[data-m-choice] fieldset', '.buy-buttons-block', '[data-m-delivery]', '[data-m-hint-card]', '.m-tabs'];
    const order = all.map((s) => [s, col.querySelector(s)]).filter(([, e]) => e && e.getClientRects().length).sort(([, a], [, c]) => a.getBoundingClientRect().top - c.getBoundingClientRect().top).map(([s]) => s.split(',')[0]);
    const text = (s) => document.querySelector(s)?.textContent.replace(/\s+/g, ' ').trim() ?? null;
    return {
      theme: window.Shopify.theme.id, over: document.documentElement.scrollWidth - innerWidth, order,
      brand: text('.m-brandline'), benefits: [...document.querySelectorAll('.m-benefits li')].map((l) => l.textContent.trim()),
      ship: text('[data-m-ship]'), eta: text('[data-m-eta]'), choice: text('[data-m-choice]'),
      tabs: [...document.querySelectorAll('.m-tabs > [data-m-tab]')].map((d) => `${d.querySelector('h2').textContent.trim()}${d.hasAttribute('data-open') ? ' (open)' : ''}`),
      rating: !!document.querySelector('.m-rating'), reviews: !!document.querySelector('#moments-reviews'), ugc: !!document.querySelector('.m-ugc'),
      missing: document.body.innerText.includes('ranslation missing'),
    };
  });
  await open('/products/9-pm-night-out');
  console.log(lang, 'normal', JSON.stringify(await look()));
  await p.locator('.m-tabs h2 button').nth(2).click(); await p.waitForTimeout(600);
  console.log(lang, 'open after 3rd tab', await p.evaluate(() => [...document.querySelectorAll('.m-tabs > [data-m-tab]')].map((d) => d.hasAttribute('data-open'))));
  await p.evaluate(() => scrollTo(0, 2200)); await p.waitForTimeout(1200);
  console.log(lang, 'sticky bar shown', await p.evaluate(() => { const s = document.querySelector('[data-sticky-atc]'); return !!s && !s.hidden && getComputedStyle(s).display !== 'none'; }));
  // cart below, then above the threshold, using the page's own Add to cart for the first bottle
  await p.evaluate(() => fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' }));
  await open('/products/9-pm-night-out');
  await p.locator('.buy-buttons-block button[name="add"]').first().click(); await p.waitForTimeout(3500);
  const below = await look();
  console.log(lang, 'cart 1 bottle (no reload):', below.ship);
  await p.evaluate(async () => { const c = await (await fetch(window.Shopify.routes.root + 'cart.js')).json(); await fetch(window.Shopify.routes.root + 'cart/change.js', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: c.items[0].key, quantity: 3 }) }); });
  await open('/products/9-pm-night-out');
  console.log(lang, 'cart 3 bottles:', (await look()).ship, await p.evaluate(async () => (await (await fetch(window.Shopify.routes.root + 'cart.js')).json()).total_price));
  await p.screenshot({ path: `Claude outputs/pdp-layout/after-small-${lang}-free-shipping.png`, fullPage: true });
  await p.evaluate(() => fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' }));
  // the bundle choice puts this bottle in slot 1
  await open('/products/9-pm-night-out');
  await p.evaluate(() => localStorage.removeItem('moments-bundle-v1'));
  const href = await p.locator('[data-m-choice] input[value="bundle"]').getAttribute('data-href');
  await open(href);
  console.log(lang, 'bundle page', await p.evaluate(() => ({ filled: [...document.querySelectorAll('.m-slot--filled img')].map((i) => i.alt), hint: document.querySelector('[data-m-hint]')?.textContent, url: location.search })));
  await p.screenshot({ path: `Claude outputs/pdp-layout/after-small-${lang}-bundle-slot.png` });
  await p.evaluate(() => localStorage.removeItem('moments-bundle-v1'));
  await open('/products/afeef');
  console.log(lang, 'sold out', JSON.stringify(await look()));
  console.log(lang, 'script errors', errors);
  await ctx.close();
}
await b.close();
