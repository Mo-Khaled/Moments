// Full-page review screenshots of the website on a theme preview -> docs/review-shots/web-<page>-<lang>-<phone|desktop>.png
// Paced (about one load per 10 s); one 5 minute pause on a 429, a second one ends the run. Saved files are skipped, so a
// stopped run resumes. The cart drawer (two bottles added, then the cart emptied) comes last.
// usage: node scripts/review-shots.mjs [theme id]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162986098879';
const OUT = 'docs/review-shots';
fs.mkdirSync(OUT, { recursive: true });
const PAGES = [
  ['home', '/'], ['moment-collection', '/collections/winter-moment'], ['brands', '/pages/brands'], ['brand', '/collections/lattafa'],
  ['product', '/products/eclair'], ['product-sale', '/products/9-pm-night-out'], ['product-soldout', '/products/afeef'],
  ['product-from-moment', '/collections/winter-moment/products/intoxicate-100-ml'], ['notes', '/pages/notes'], ['note', '/pages/notes/amber'],
  ['bundle', '/pages/make-a-bundle'], ['search', '/search?q=night'], ['about', '/pages/about-us'], ['contact', '/pages/contact'],
  ['faq', '/pages/about-us?view=faq'], ['returns', '/pages/returns-exchange-policy'], ['shipping', '/pages/delivery-policy'], ['shipping-policy', '/policies/shipping-policy'],
];
const SIZES = [['phone', { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 }], ['desktop', { viewport: { width: 1440, height: 900 } }]];
const b = await chromium.launch({ channel: 'chrome', headless: true });
let paused = false;
async function open(p, path) {
  await p.waitForTimeout(10000);
  const url = `https://momentseg.com${path}${path.includes('?') ? '&' : '?'}pb=0&preview_theme_id=${THEME}`;
  let r = await p.goto(url, { waitUntil: 'load', timeout: 60000 });
  if (r.status() === 429) {
    if (paused) { console.log('STOP second 429 at', path); process.exit(2); }
    paused = true;
    console.log('429, pausing 5 minutes at', path);
    await p.waitForTimeout(300000);
    r = await p.goto(url, { waitUntil: 'load', timeout: 60000 });
    if (r.status() === 429) { console.log('STOP second 429 at', path); process.exit(2); }
  }
  await p.waitForTimeout(2500);
  for (let y = 0; y < 12000; y += 700) { await p.mouse.wheel(0, 700); await p.waitForTimeout(140); }
  await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  await p.waitForTimeout(900);
  return r.status();
}
for (const [size, opts] of SIZES) {
  for (const lang of ['en', 'ar']) {
    const todo = PAGES.filter(([name]) => !fs.existsSync(`${OUT}/web-${name}-${lang}-${size}.png`));
    if (!todo.length) continue;
    const ctx = await b.newContext({ ...opts, reducedMotion: 'reduce' });
    await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
    const p = await ctx.newPage();
    for (const [name, path] of todo) {
      const status = await open(p, (lang === 'ar' ? '/ar' : '') + (path === '/' && lang === 'ar' ? '' : path));
      const facts = await p.evaluate(() => ({ theme: window.Shopify?.theme?.id, over: document.documentElement.scrollWidth - innerWidth, missing: /translation missing/i.test(document.body.innerText), line: [document.querySelector('.m-brandline__brand')?.textContent.trim(), document.querySelector('.m-brandline__chip')?.textContent.trim()].filter(Boolean).join(' | '), story: document.querySelector('.m-scent__line')?.textContent.trim().slice(0, 120),
        rows: [...document.querySelectorAll('.shopify-section')].filter((s) => /Most loved|Related products|الأكثر تفضيل|منتجات ذات صلة/.test(s.querySelector('h1,h2,h3')?.textContent || '')).map((s) => { const c = [...s.querySelectorAll('product-card, .product-card, .m-card')]; return { cards: c.length, shown: c.filter((e) => e.getBoundingClientRect().height > 0 && e.checkVisibility({ opacityProperty: true, visibilityProperty: true })).length, height: Math.round(s.getBoundingClientRect().height) }; }),
        below: (() => { const f = document.querySelector('.shopify-section-group-footer-group:last-of-type, footer')?.getBoundingClientRect().bottom; return [...document.querySelectorAll('body *')].filter((e) => { const r = e.getBoundingClientRect(); return f && r.height > 20 && r.width > 200 && r.top >= f - 2 && e.checkVisibility(); }).slice(0, 3).map((e) => e.tagName + '#' + e.id + '.' + String(e.className).slice(0, 40)); })() }));
      // Off-screen carousel slides use content-visibility: auto, which leaves them blank in a full-page capture.
      await p.addStyleTag({ content: '* { content-visibility: visible !important; }' });
      await p.waitForTimeout(1500);
      await p.screenshot({ path: `${OUT}/web-${name}-${lang}-${size}.png`, fullPage: true });
      console.log(size, lang, name, status, JSON.stringify(facts));
    }
    await ctx.close();
  }
}
for (const [size, opts] of SIZES) {
  for (const lang of ['en', 'ar']) {
    const file = `${OUT}/web-cart-drawer-${lang}-${size}.png`;
    if (fs.existsSync(file)) continue;
    const ctx = await b.newContext({ ...opts, reducedMotion: 'reduce' });
    await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
    const p = await ctx.newPage();
    const root = lang === 'ar' ? '/ar' : '';
    await open(p, `${root}/products/eclair`);
    const added = await p.evaluate(async () => {
      const first = Number(document.querySelector('product-form-component input[name="id"]').value);
      const second = await (await fetch(window.Shopify.routes.root + 'products/9-pm-night-out.js')).json();
      const r = await fetch(window.Shopify.routes.root + 'cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify({ items: [{ id: first, quantity: 1 }, { id: second.variants[0].id, quantity: 1 }] }) });
      return r.status;
    });
    if (added !== 200) { console.log('cart add refused', added, '- drawer screenshots skipped'); await ctx.close(); break; }
    await p.waitForTimeout(8000);
    await open(p, `${root}/products/eclair`);
    await p.locator('header-component button[data-testid="cart-drawer-trigger"], header-component .cart-drawer__trigger, header-component [aria-label*="art"], header-component [aria-label*="سلة"]').first().click();
    await p.waitForTimeout(2500);
    await p.screenshot({ path: file });
    console.log(size, lang, 'cart drawer', await p.evaluate(() => document.querySelectorAll('dialog[open] .cart-items__table-row').length));
    await p.waitForTimeout(6000);
    await p.evaluate(() => fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' }));
    await ctx.close();
  }
}
await b.close();
console.log('finished');
