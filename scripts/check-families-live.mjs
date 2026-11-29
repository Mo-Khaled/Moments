// Live check after the family push (2026-11-29): which picture each family and note
// shows, screenshots of both panels. Supremacy Collector's Edition EN + AR, phone + desktop; three products that cover the
// other families. One load per 8 s; stops at a refusal. usage: node scripts/check-family-pictures.mjs [theme id]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || 'live';
const OUT = 'docs/review-shots/families-live';
fs.mkdirSync(OUT, { recursive: true });
const PHONE = { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 };
const DESKTOP = { viewport: { width: 1440, height: 900 } };
const S = '/products/supremacy-collectors-edition';
const runs = [
  ['supremacy-en-phone', PHONE, S], ['supremacy-ar-phone', PHONE, `/ar${S}`], ['supremacy-en-desktop', DESKTOP, S], ['supremacy-ar-desktop', DESKTOP, `/ar${S}`],
  ['woody-en-phone', PHONE, '/products/amjad-coral-200ml'],
  ['floral-en-phone', PHONE, '/products/crown-of-emirates-dry-air-freshener'],
  ['gourmand-en-phone', PHONE, '/products/amjad-honour-200ml'],
  ['amber-oriental-en-phone', PHONE, '/products/supremacy-collectors-edition'],
  ['musky-en-phone', PHONE, '/products/arrogate-pink'],
  ['citrus-en-phone', PHONE, '/products/ocean-dry-air-freshener'],
  ['spicy-en-phone', PHONE, '/products/qasida-al-badr'],
  ['fruity-en-phone', PHONE, '/products/qasida-senses-200ml'],
  ['patchouli-en-phone', PHONE, '/products/pm-9-black'],
  ['oud-en-phone', PHONE, '/products/la-yuqawam-320ml'],
  ['leather-tobacco-en-phone', PHONE, '/products/amjad-kingdom-200ml'],
  ['fresh-aquatic-en-phone', PHONE, '/products/island-100ml'],
];
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [name, opts, path] of runs) {
  const ctx = await b.newContext({ ...opts });
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message.slice(0, 100)));
  await p.waitForTimeout(8000);
  const r = await p.goto(`https://momentseg.com${path}?pb=0${THEME === 'live' ? '' : `&preview_theme_id=${THEME}`}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(name, 'STOP', r.status()); break; }
  await p.waitForTimeout(3000);
  const open = async (selector) => {
    await p.evaluate((s) => document.querySelector(s)?.closest('[data-m-tab]')?.dispatchEvent(new CustomEvent('m-tabs:show')), selector);
    await p.waitForTimeout(900);
    await p.evaluate(async (s) => {
      const images = [...document.querySelector(s).closest('[data-m-tab]').querySelectorAll('img')];
      images.forEach((i) => { i.loading = 'eager'; });
      await Promise.all(images.map((i) => i.decode().catch(() => {})));
    }, selector);
    await p.waitForTimeout(900);
  };
  await open('.m-families');
  const families = await p.evaluate(() => [...document.querySelectorAll('.m-family')].map((f) => {
    const i = f.querySelector('img');
    return `${f.querySelector('strong').textContent.trim()} = ${i ? (i.complete && i.naturalWidth ? i.src.split('/').pop().split('?')[0] + ' x' + new DOMMatrix(getComputedStyle(i).transform).a : 'BROKEN') : 'letter ' + f.querySelector('.m-note-tile__picture').textContent.trim()}`;
  }));
  const panel = async (selector, file) => {
    // the opened row with its heading just under the header; a tall window so the whole panel is in the picture
    const height = await p.evaluate((s) => Math.ceil(document.querySelector(s).closest('[data-m-tab]').getBoundingClientRect().height), selector);
    await p.setViewportSize({ width: opts.viewport.width, height: Math.max(opts.viewport.height, height + 260) });
    await p.evaluate((s) => { const row = document.querySelector(s).closest('[data-m-tab]'); scrollBy({ top: row.getBoundingClientRect().top - 90, behavior: 'instant' }); }, selector);
    await p.waitForTimeout(1200);
    await p.screenshot({ path: `${OUT}/${file}.png` });
    await p.setViewportSize(opts.viewport);
  };
  await panel('.m-families', `${name}-families`);
  let notes;
  if (name.startsWith('supremacy')) {
    await open('.m-layer');
    notes = await p.evaluate(() => [...document.querySelectorAll('.m-note-tile')].map((n) => `${n.querySelector('.m-note-tile__name').textContent.trim()} = ${n.querySelector('img')?.getAttribute('src').match(/note-(.+?)-512/)?.[1] || 'letter'}`));
    await panel('.m-layer', `${name}-notes`);
  }
  console.log(name, JSON.stringify({ theme: await p.evaluate(() => window.Shopify.theme.id), families, notes, over: await p.evaluate(() => document.documentElement.scrollWidth - innerWidth),
    problem: await p.evaluate(() => /Liquid error|translation missing/i.test(document.body.innerText)), errors: errors.filter((e) => e !== 'Failed to fetch') }));
  await ctx.close();
}
await b.close();
console.log('finished');
