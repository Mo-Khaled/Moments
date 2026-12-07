// Gift bag cart test (EN and AR, phone): tick the bag, add the perfume, check both are in the cart with the bag's price,
// remove the bag with its bin button and check the perfume stays, then empty the cart. One page load per 10 s; a refused
// cart request (429) stops the run and is reported. usage: node scripts/test-gift-cart.mjs [theme id] [screenshot folder]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162986098879';
const OUT = process.argv[3] || 'docs/review-shots/gift-test';
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true });
let failed = false;
for (const lang of ['en', 'ar']) {
  const ctx = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  await ctx.route(/kaspersky-labs|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  await p.waitForTimeout(10000);
  const r = await p.goto(`https://momentseg.com${lang === 'ar' ? '/ar' : ''}/products/eclair?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(lang, 'STOP page', r.status()); failed = true; break; }
  await p.waitForTimeout(3000);
  const cart = () => p.evaluate(async () => {
    const res = await fetch(window.Shopify.routes.root + 'cart.js', { headers: { Accept: 'application/json' } });
    if (!res.ok) return { status: res.status };
    const c = await res.json();
    return { items: c.items.map((i) => `${i.handle} x${i.quantity} ${i.final_line_price / 100}`), total: c.total_price / 100 };
  });
  const drawer = () => p.evaluate(() => [...document.querySelectorAll('dialog[open] .cart-items__table-row')].map((x) => x.querySelector('.cart-items__title')?.textContent.trim()).filter(Boolean));
  const step = (label, ok, detail) => { console.log(lang, ok ? 'PASS' : 'FAIL', label, JSON.stringify(detail)); if (!ok) failed = true; };
  console.log(lang, 'theme', await p.evaluate(() => window.Shopify.theme.id), '| bag ticked on load', await p.locator('[data-m-addon]').isChecked());
  await p.locator('[data-m-addon]').check();
  await p.waitForTimeout(800);
  await p.locator('product-form-component .add-to-cart-button').first().click();
  await p.waitForTimeout(9000);
  const added = await cart();
  step('add: both in the cart', added.items?.length === 2 && added.items.some((i) => i.startsWith('eclair x1')) && added.items.some((i) => i.startsWith('moments-gift-bag x1 80')) && added.total === 1430, added);
  const rows = await drawer();
  step('drawer shows both, perfume first', rows.length === 2 && !/gift bag|كيس/i.test(rows[0]) && /gift bag|كيس/i.test(rows[1]), rows);
  await p.screenshot({ path: `${OUT}/cart-with-bag-${lang}.png` });
  const bagRow = p.locator('dialog[open] .cart-items__table-row', { hasText: /gift bag|كيس/i });
  await bagRow.locator('.cart-items__remove').first().click();
  await p.waitForTimeout(7000);
  const after = await cart();
  step('remove the bag: the perfume stays', after.items?.length === 1 && after.items[0].startsWith('eclair x1') && after.total === 1350, after);
  step('drawer shows the perfume only', (await drawer()).length === 1, await drawer());
  await p.waitForTimeout(5000);
  await p.evaluate(() => fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' }));
  await p.waitForTimeout(4000);
  const empty = await cart();
  step('cart emptied', empty.items?.length === 0, empty);
  await ctx.close();
  if (failed) break;
}
await b.close();
console.log(failed ? 'RESULT: not all passed' : 'RESULT: all passed');
process.exit(failed ? 1 : 0);
