// A0 (2026-11-30) at 375 wide, EN + AR: the "Scent story" pill against the name, price and Add to cart while scrolling;
// the delivery timeline; the cart drawer and cart page without express payment buttons. Adds one bottle and empties the
// cart. One load per 8 s. usage: node scripts/check-a0.mjs [theme id | live]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162732081343';
const OUT = `docs/review-shots/a0-${THEME === 'live' ? 'live' : 'staging'}`;
fs.mkdirSync(OUT, { recursive: true });
const q = THEME === 'live' ? 'pb=0' : `pb=0&preview_theme_id=${THEME}`;
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [lang, root] of [['en', ''], ['ar', '/ar']]) {
  const ctx = await b.newContext({ ...devices['iPhone 13 Mini'], viewport: { width: 375, height: 700 }, deviceScaleFactor: 2 });
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message.slice(0, 100)));
  const open = async (path) => {
    await p.waitForTimeout(8000);
    const r = await p.goto(`https://momentseg.com${root}${path}?${q}`, { waitUntil: 'load', timeout: 60000 });
    if (r.status() !== 200) throw new Error(`STOP ${r.status()}`);
    await p.waitForTimeout(3000);
  };
  try {
    await open('/products/supremacy-collectors-edition');
    const state = () => p.evaluate(() => {
      const pill = document.querySelector('[data-m-hint-pill]');
      const shown = pill && !pill.hidden && getComputedStyle(pill).visibility !== 'hidden';
      if (!shown) return { shown: false };
      const r = pill.getBoundingClientRect();
      const over = [...document.querySelectorAll('.product-information h1, .product-information product-price, .product-information .add-to-cart-button, .sticky-atc:not([hidden]):not(.is-away) .sticky-atc__button')].filter((e) => {
        const s = e.getBoundingClientRect(); return s.height && s.left < r.right && s.right > r.left && s.top < r.bottom && s.bottom > r.top;
      }).map((e) => e.className || e.tagName);
      return { shown: true, over };
    });
    const first = await state();
    await p.screenshot({ path: `${OUT}/product-first-${lang}.png` });
    const trail = [];
    let shot = false;
    for (let y = 150; y <= 2600; y += 150) {
      await p.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), y);
      await p.waitForTimeout(450);
      const s = await state();
      trail.push(s.shown ? (s.over.length ? `COVERS@${y}:${s.over}` : 'on') : '-');
      if (s.shown && !shot) { shot = true; await p.screenshot({ path: `${OUT}/product-pill-${lang}.png` }); }
    }
    console.log(lang, 'pill first view', first.shown, '| while scrolling', trail.join(' '));
    await p.evaluate(() => document.querySelector('.m-steps')?.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await p.waitForTimeout(700);
    console.log(lang, 'delivery', JSON.stringify(await p.evaluate(() => ({ range: [document.querySelector('[data-m-eta]')?.dataset.min, document.querySelector('[data-m-eta]')?.dataset.max], steps: [...document.querySelectorAll('[data-m-step]')].map((e) => e.textContent.replace(/\s+/g, ' ').trim()) }))));
    await p.locator('.m-steps').first().screenshot({ path: `${OUT}/delivery-${lang}.png` });
    // the cart drawer
    await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await p.waitForTimeout(600);
    await p.locator('.product-information .add-to-cart-button').first().click();
    await p.waitForTimeout(3500);
    const express = () => p.evaluate(() => ({ express: [...document.querySelectorAll('shopify-accelerated-checkout-cart, .additional-checkout-buttons, [data-testid*="PayPal"], iframe[title*="PayPal"]')].filter((e) => e.getBoundingClientRect().height > 0).length, checkout: [...document.querySelectorAll('[name="checkout"]')].filter((e) => e.getBoundingClientRect().height > 0).length }));
    console.log(lang, 'drawer', JSON.stringify(await express()));
    await p.screenshot({ path: `${OUT}/drawer-${lang}.png` });
    await open('/cart');
    await p.evaluate(() => document.querySelector('[name="checkout"]')?.scrollIntoView({ block: 'center', behavior: 'instant' }));
    await p.waitForTimeout(2500);
    console.log(lang, 'cart page', JSON.stringify(await express()));
    await p.screenshot({ path: `${OUT}/cart-${lang}.png` });
  } finally {
    console.log(lang, 'cart cleared', await p.evaluate(async () => (await fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' })).status).catch(() => 'no'), '| errors', JSON.stringify(errors.filter((e) => e !== 'Failed to fetch')));
    await ctx.close();
  }
}
await b.close();
console.log('finished');
