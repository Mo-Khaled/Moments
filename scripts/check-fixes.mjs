// Staging checks and screenshots for the 2026-11-28 fixes: product, bundle and about page, phone and desktop, EN and AR,
// then the cart's returns link. The window is grown to the page height before each capture, so lazy content and the
// payment button's frame are drawn. One load per 10 s; stops at a 429. usage: node scripts/check-fixes.mjs [theme id]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162401091775';
const OUT = 'docs/review-shots/fixes';
fs.mkdirSync(OUT, { recursive: true });
const PAGES = [['product', '/products/eclair'], ['bundle', '/pages/make-a-bundle'], ['about', '/pages/about-us']];
const SIZES = [['phone', { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 }, 844], ['desktop', { viewport: { width: 1440, height: 900 } }, 900]];
const b = await chromium.launch({ channel: 'chrome', headless: true });
const url = (path) => `https://momentseg.com${path}?pb=0&preview_theme_id=${THEME}`;
async function open(p, path) {
  await p.waitForTimeout(10000);
  const r = await p.goto(url(path), { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log('STOP', r.status(), path); process.exit(2); }
  await p.waitForTimeout(2500);
  for (let y = 0; y < 9000; y += 700) { await p.mouse.wheel(0, 700); await p.waitForTimeout(150); }
  await p.waitForTimeout(1000);
}
for (const [size, opts, height] of SIZES) {
  for (const lang of ['en', 'ar']) {
    const ctx = await b.newContext({ ...opts, reducedMotion: 'reduce' });
    await ctx.route(/kaspersky-labs|monorail/, (r) => r.abort());
    const p = await ctx.newPage();
    const errors = [];
    p.on('pageerror', (e) => errors.push(e.message.slice(0, 120)));
    for (const [name, path] of PAGES) {
      await p.setViewportSize({ width: opts.viewport.width, height });
      await open(p, (lang === 'ar' ? '/ar' : '') + path);
      if (name === 'bundle') await p.waitForTimeout(5000);
      const facts = await p.evaluate((name) => {
        const text = (s) => document.querySelector(s)?.textContent.replace(/\s+/g, ' ').trim() ?? null;
        const base = { over: document.documentElement.scrollWidth - innerWidth, missing: /translation missing/i.test(document.body.innerText) };
        if (name === 'product') {
          const cards = [...document.querySelectorAll('product-recommendations product-card')].filter((c) => c.getBoundingClientRect().width);
          return { ...base, ship: text('[data-m-ship]'), returns: document.querySelector('.m-delivery a')?.getAttribute('href'), stock: text('.product-inventory__text'), sticky: text('[data-sticky-atc-stock]'),
            payment: Math.round(document.querySelector('shopify-paypal-button, .accelerated-checkout-block')?.getBoundingClientRect().height || 0), trust: !!document.querySelector('.trust-badges'),
            related: cards.length, perRow: cards.filter((c) => Math.abs(c.getBoundingClientRect().y - cards[0].getBoundingClientRect().y) < 5).length,
            firstCard: cards[0]?.innerText.replace(/\s+/g, ' ').trim(), capitals: cards[0] ? [...cards[0].querySelectorAll('*')].filter((e) => getComputedStyle(e).textTransform === 'uppercase' && e.innerText?.trim()).map((e) => e.innerText.trim().slice(0, 30)).slice(0, 3) : [] };
        }
        if (name === 'bundle') {
          const cards = [...document.querySelectorAll('[data-m-grid] product-card')];
          return { ...base, cards: cards.length, soldOut: cards.filter((c) => c.dataset.available !== 'true').length, buttons: [...new Set([...document.querySelectorAll('[data-m-grid] .m-add')].map((x) => x.textContent.trim()))], dolby: !!document.querySelector('[data-m-grid] a[href*="/products/dolby"]') };
        }
        return { ...base, brands: text('.m-brow__title'), old: /Office,|Date night|Summer heat|العمل والسهرة|حر الصيف|١٤ دار|14 fragrance/.test(document.body.innerText),
          moments: document.querySelector('main').innerText.split('\n').filter((l) => /Self-Care|لنفسك/.test(l) && l.length > 30) };
      }, name);
      console.log(size, lang, name, JSON.stringify({ ...facts, errors: errors.splice(0).filter((e) => e !== 'Failed to fetch') }));
      const full = await p.evaluate(() => document.documentElement.scrollHeight);
      await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
      await p.setViewportSize({ width: opts.viewport.width, height: Math.min(full, 12000) });
      await p.addStyleTag({ content: '* { content-visibility: visible !important; }' });
      await p.waitForTimeout(6000);
      await p.screenshot({ path: `${OUT}/${name}-${lang}-${size}.png` });
    }
    await ctx.close();
  }
}
// the cart's returns link, once (the cart refuses automated visitors easily)
const ctx = await b.newContext(SIZES[0][1]);
const p = await ctx.newPage();
await open(p, '/products/eclair');
const added = await p.evaluate(async () => (await fetch(window.Shopify.routes.root + 'cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify({ id: Number(document.querySelector('product-form-component input[name="id"]').value), quantity: 1 }) })).status);
if (added === 200) {
  await open(p, '/cart');
  console.log('cart', JSON.stringify(await p.evaluate(() => ({ links: [...document.querySelectorAll('.m-cart-claims a')].map((a) => `${a.textContent.trim()} -> ${a.getAttribute('href')}`) }))));
  await p.evaluate(() => fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' }));
} else console.log('cart add refused', added);
await b.close();
console.log('finished');
