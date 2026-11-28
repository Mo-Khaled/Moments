// Staging: the three product page screenshots to review (desktop EN and AR, phone EN, the bag ticked on none), the ticked
// checkbox, and the cart drawer's thumbnail corner (one add, then the cart is emptied). One load per 10 s; stops at a 429.
import { chromium, devices } from 'playwright-core';
const THEME = '162401091775';
const OUT = 'docs/review-shots/round2';
const PHONE = { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 };
const DESKTOP = { viewport: { width: 1440, height: 900 } };
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [size, opts, lang] of [['desktop', DESKTOP, 'en'], ['desktop', DESKTOP, 'ar'], ['phone', PHONE, 'en']]) {
  const ctx = await b.newContext({ ...opts, reducedMotion: 'reduce' });
  await ctx.route(/kaspersky-labs|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  await p.waitForTimeout(10000);
  const r = await p.goto(`https://momentseg.com${lang === 'ar' ? '/ar' : ''}/products/eclair?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log('STOP', r.status()); process.exit(2); }
  await p.waitForTimeout(2500);
  for (let y = 0; y < 8000; y += 700) { await p.mouse.wheel(0, 700); await p.waitForTimeout(140); }
  await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  const h = await p.evaluate(() => document.documentElement.scrollHeight);
  await p.setViewportSize({ width: opts.viewport.width, height: Math.min(h, 12000) });
  await p.addStyleTag({ content: '* { content-visibility: visible !important; }' });
  await p.waitForTimeout(6000);
  await p.screenshot({ path: `${OUT}/product-${lang}-${size}.png` });
  console.log(size, lang, JSON.stringify(await p.evaluate(() => ({ crumb: [...document.querySelectorAll('.breadcrumb li')].map((l) => l.textContent.trim()).join(' > '), ticked: document.querySelector('[data-m-addon]').checked }))));
  if (size === 'phone') {
    await p.setViewportSize(opts.viewport);
    await p.locator('[data-m-addon]').check();
    await p.locator('.m-addgift__card').screenshot({ path: `${OUT}/gift-ticked.png` });
    await p.locator('product-form-component .add-to-cart-button').first().click();
    await p.waitForTimeout(8000);
    console.log('cart drawer', JSON.stringify(await p.evaluate(() => { const rows = [...document.querySelectorAll('dialog[open] .cart-items__table-row')]; return rows.map((x) => ({ item: x.querySelector('.cart-items__title')?.textContent.trim(), corner: getComputedStyle(x.querySelector('.cart-items__media-container') || x).borderTopLeftRadius })); })), '| bag box now ticked', await p.locator('[data-m-addon]').isChecked());
    await p.screenshot({ path: `${OUT}/cart-drawer-en-phone.png` });
    await p.waitForTimeout(6000);
    console.log('cart emptied', await p.evaluate(async () => (await fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' })).status));
  }
  await ctx.close();
}
await b.close();
console.log('finished');
