// Staging check of the family picture zoom (2026-11-29): every uploaded family row, EN + AR, phone + desktop, cropped
// into one sheet per language and size; then Dubai Nights Umbra for Sea Water. One load per 8 s; stops at a refusal.
// usage: node scripts/check-family-zoom.mjs [theme id]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162732081343';
const OUT = 'docs/review-shots/zoom';
fs.mkdirSync(OUT, { recursive: true });
const SIZES = { phone: { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 }, desktop: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 } };
const PRODUCTS = ['zukhruf-mens', 'wisal-dhahab', 'turathi-blue', 'winners-cup-gold-pride'];
const ORDER = ['woody', 'floral', 'gourmand', 'amber-oriental', 'musky', 'citrus', 'spicy', 'fruity', 'patchouli', 'oud'];
const b = await chromium.launch({ channel: 'chrome', headless: true });
let stopped = false;
const visit = async (opts, path) => {
  const ctx = await b.newContext({ ...opts });
  const p = await ctx.newPage();
  await p.waitForTimeout(8000);
  const r = await p.goto(`https://momentseg.com${path}?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(path, 'STOP', r.status()); stopped = true; }
  await p.waitForTimeout(3000);
  return { ctx, p };
};
const open = async (p, selector) => {
  await p.evaluate((s) => document.querySelector(s)?.closest('[data-m-tab]')?.dispatchEvent(new CustomEvent('m-tabs:show')), selector);
  await p.waitForTimeout(900);
  await p.evaluate(async (s) => {
    const images = [...document.querySelector(s).closest('[data-m-tab]').querySelectorAll('img')];
    images.forEach((i) => { i.loading = 'eager'; });
    await Promise.all(images.map((i) => i.decode().catch(() => {})));
  }, selector);
  await p.waitForTimeout(900);
};
for (const [size, opts] of Object.entries(SIZES)) {
  for (const [lang, root] of [['en', ''], ['ar', '/ar']]) {
    const found = {};
    for (const handle of PRODUCTS) {
      if (stopped) break;
      const { ctx, p } = await visit(opts, `${root}/products/${handle}`);
      if (!stopped) {
        await open(p, '.m-families');
        const rows = p.locator('.m-family');
        for (let i = 0; i < await rows.count(); i += 1) {
          const row = rows.nth(i);
          const info = await row.evaluate((f) => { const img = f.querySelector('img'); return { family: f.dataset.family, zoom: img ? new DOMMatrix(getComputedStyle(img).transform).a : null, loaded: !!img && img.naturalWidth > 0 }; });
          if (!ORDER.includes(info.family) || found[info.family]) continue;
          found[info.family] = info;
          await row.evaluate((f) => f.scrollIntoView({ block: 'center', behavior: 'instant' }));
          await p.waitForTimeout(500);
          // phones: the whole row; desktop: the circle and its words, not the full width
          const box = await row.boundingBox();
          const width = Math.min(box.width, 440);
          await p.screenshot({ path: `${OUT}/${size}-${lang}-${info.family}.png`, clip: { x: lang === 'ar' ? box.x + box.width - width : box.x, y: box.y, width, height: box.height } });
        }
      }
      await ctx.close();
    }
    console.log(size, lang, ORDER.map((f) => `${f}:${found[f] ? `${found[f].zoom}${found[f].loaded ? '' : ' NOT LOADED'}` : 'missing'}`).join(' '));
  }
}
for (const [lang, root] of [['en', ''], ['ar', '/ar']]) {
  if (stopped) break;
  const { ctx, p } = await visit(SIZES.phone, `${root}/products/dubai-nights-umbra`);
  if (!stopped) {
    await open(p, '.m-layer');
    console.log('umbra', lang, JSON.stringify(await p.evaluate(() => ({ notes: [...document.querySelectorAll('.m-note-tile')].map((n) => `${n.querySelector('.m-note-tile__name').textContent.trim()}=${n.querySelector('img')?.getAttribute('src').match(/note-(.+?)(-512)?\.webp/)?.[1] || 'letter'}`),
      error: /Liquid error|translation missing/i.test(document.body.innerText) }))));
  }
  await ctx.close();
}
await b.close();
console.log('finished');
