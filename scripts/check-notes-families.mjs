// Staging check (2026-11-29): note tiles with and without a picture, and the family circles in "Understanding this
// scent", EN + AR phone and one desktop. Also reads (live) how a product with the broken size value shows it.
// usage: node scripts/check-notes-families.mjs [theme id]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162732081343';
const OUT = 'docs/review-shots/notes-families';
fs.mkdirSync(OUT, { recursive: true });
const PHONE = { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 };
const runs = [
  ['cedar-en-phone', PHONE, '/products/shiyaaka-for-men'], ['cedar-ar-phone', PHONE, '/ar/products/shiyaaka-for-men'],
  ['rose-ar-desktop', { viewport: { width: 1440, height: 900 } }, '/ar/products/rose-couture-100ml'],
];
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [name, opts, path] of runs) {
  const ctx = await b.newContext({ ...opts });
  const p = await ctx.newPage();
  await p.waitForTimeout(8000);
  const r = await p.goto(`https://momentseg.com${path}?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(name, 'STOP', r.status()); break; }
  await p.waitForTimeout(3000);
  await p.evaluate(() => document.querySelectorAll('[data-m-tab]').forEach((row) => row.dispatchEvent(new CustomEvent('m-tabs:show'))));
  for (const id of ['-explain', '']) {
    await p.evaluate(() => document.querySelector('.m-family, .m-note-tile')?.scrollIntoView({ block: 'center' }));
    await p.waitForTimeout(1200);
  }
  console.log(name, JSON.stringify(await p.evaluate(async () => {
    const t = (e) => e?.textContent.replace(/\s+/g, ' ').trim() ?? '';
    const images = [...document.querySelectorAll('.m-note-tile img')];
    images.forEach((i) => { i.loading = 'eager'; });
    await new Promise((done) => setTimeout(done, 2500));
    return { theme: window.Shopify.theme.id,
      notes: [...document.querySelectorAll('.m-note-tile')].map((n) => `${t(n.querySelector('.m-note-tile__name'))}=${n.querySelector('img')?.getAttribute('src').match(/note-(.+?)-512/)?.[1] || 'letter'}`),
      broken: images.filter((i) => !(i.complete && i.naturalWidth)).length,
      families: [...document.querySelectorAll('.m-family')].map((f) => `${t(f.querySelector('strong'))}=${f.querySelector('img') ? 'picture' : 'letter ' + t(f.querySelector('.m-note-tile__picture'))}`),
      over: document.documentElement.scrollWidth - innerWidth, error: /Liquid error|translation missing/i.test(document.body.innerText) };
  })));
  for (const [part, selector] of [['families', '.m-families'], ['notes', '.m-layer']]) {
    // the accordion keeps one row open: open the row that holds this part, then photograph the screen
    await p.evaluate((s) => document.querySelector(s)?.closest('[data-m-tab]')?.dispatchEvent(new CustomEvent('m-tabs:show')), selector);
    await p.waitForTimeout(1800);
    await p.screenshot({ path: `${OUT}/${name}-${part}.png` });
  }
  await ctx.close();
}
const ctx = await b.newContext(PHONE);
const p = await ctx.newPage();
await p.waitForTimeout(8000);
const r = await p.goto('https://momentseg.com/products/odyssey-mega?pb=0', { waitUntil: 'load', timeout: 60000 });
console.log('live broken size', r.status(), JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('.product-information h6, .product-information .product-name__size')].map((e) => e.textContent.replace(/\s+/g, ' ').trim()))));
await b.close();
console.log('finished');
