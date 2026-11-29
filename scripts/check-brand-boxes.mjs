// Staging checks and screenshots (2026-11-29): the line above the name from different paths, the three fact boxes, the
// jump from "Scent family" to "Understanding this scent", and the family pictures. One load per 10 s; stops at a 429.
// usage: node scripts/check-brand-boxes.mjs [theme id] [screenshot folder]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162401091775';
const OUT = process.argv[3] || 'docs/review-shots/brand-boxes';
fs.mkdirSync(OUT, { recursive: true });
const PHONE = { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 };
const DESKTOP = { viewport: { width: 1440, height: 900 } };
const runs = [
  // name, size, path, screenshot
  ['9pm-bestsellers-ar-phone', PHONE, '/ar/collections/best-sellers/products/9-pm-night-out', true],
  ['9pm-bestsellers-ar-desktop', DESKTOP, '/ar/collections/best-sellers/products/9-pm-night-out', true],
  ['gaith-fresh-ar-phone', PHONE, '/ar/collections/fresh-moment/products/gaith-100ml', true],
  ['gaith-fresh-ar-desktop', DESKTOP, '/ar/collections/fresh-moment/products/gaith-100ml', true],
  ['9pm-direct-en', PHONE, '/products/9-pm-night-out', false],
  ['9pm-brand-en', PHONE, '/collections/afnan/products/9-pm-night-out', false],
  ['9pm-search-en', DESKTOP, '/products/9-pm-night-out?_pos=1&_psq=night&_ss=e', false],
  ['9pm-love-ar', PHONE, '/ar/collections/love-moment/products/9-pm-night-out', false],
  ['chill-families-en', PHONE, '/products/frankel-chill-200ml', false],
];
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [name, opts, path, shot] of runs) {
  const ctx = await b.newContext({ ...opts });
  await ctx.route(/kaspersky-labs|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message.slice(0, 120)));
  await p.waitForTimeout(10000);
  const r = await p.goto(`https://momentseg.com${path}${path.includes('?') ? '&' : '?'}pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(name, 'STOP', r.status()); break; }
  await p.waitForTimeout(3500);
  const facts = await p.evaluate(() => {
    const t = (e) => e?.textContent.replace(/\s+/g, ' ').trim() ?? null;
    const boxes = [...document.querySelectorAll('.m-benefits .m-fact')];
    const solo = document.querySelector('.m-fact--solo');
    let centred = null;
    if (solo) {
      const q = solo.getBoundingClientRect(); const kids = [...solo.children].map((c) => c.getBoundingClientRect());
      const top = Math.min(...kids.map((k) => k.top)) - q.top; const bottom = q.bottom - Math.max(...kids.map((k) => k.bottom));
      centred = [Math.round(top), Math.round(bottom)];
    }
    return { theme: window.Shopify.theme.id, crumb: [...document.querySelectorAll('.breadcrumb li')].map((l) => t(l)).join(' > '),
      brand: t(document.querySelector('.m-brandline__brand')), chip: t(document.querySelector('.m-brandline__chip')),
      underline: document.querySelector('.m-brandline__brand') ? getComputedStyle(document.querySelector('.m-brandline__brand')).textDecorationLine : null,
      boxHeights: boxes.map((e) => Math.round(e.getBoundingClientRect().height)), originalTopBottom: centred,
      families: [...document.querySelectorAll('.m-family')].map((f) => `${t(f.querySelector('strong'))}:${f.querySelector('img')?.getAttribute('src').match(/note-(.+?)-512/)?.[1] || 'NO PICTURE'}`),
      latinBrandOnArabic: document.documentElement.lang === 'ar' ? [...new Set(document.querySelector('main').innerText.match(/\b(AFNAN|KHADLAJ|LATTAFA|ASSAF|RASASI)\b/g) || [])] : [],
      over: document.documentElement.scrollWidth - innerWidth, missing: /translation missing/i.test(document.body.innerText) };
  });
  console.log(name, JSON.stringify(facts));
  if (shot) {
    for (const [index, label] of [[1, 'family'], [0, 'best']]) {
      await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
      await p.waitForTimeout(500);
      const button = p.locator('[data-m-explain]').nth(index);
      if (!(await button.count())) { console.log(name, label, 'no box'); continue; }
      await button.click();
      await p.waitForTimeout(1500);
      console.log(name, `tap ${label}`, JSON.stringify(await p.evaluate(() => {
        const row = document.querySelector('.m-tabs__panel[id$="-explain"]').closest('[data-m-tab]');
        const head = row.querySelector('h2').getBoundingClientRect();
        let header = 0; document.querySelectorAll('header-component').forEach((e) => { const q = e.getBoundingClientRect(); if (q.height && q.top < 8) header = Math.max(header, q.bottom); });
        const images = [...row.querySelectorAll('.m-family img')];
        return { open: row.hasAttribute('data-open'), headingTop: Math.round(head.top), headerBottom: Math.round(header), familyPicturesLoaded: `${images.filter((i) => i.complete && i.naturalWidth > 0).length}/${row.querySelectorAll('.m-family').length}` };
      })));
      if (label === 'family') await p.screenshot({ path: `${OUT}/${name}-after-tap.png` });
    }
    await p.reload({ waitUntil: 'load' });
    await p.waitForTimeout(3000);
    const h = await p.evaluate(() => document.documentElement.scrollHeight);
    for (let y = 0; y < h; y += 700) { await p.mouse.wheel(0, 700); await p.waitForTimeout(120); }
    await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await p.setViewportSize({ width: opts.viewport.width, height: Math.min(h, 12000) });
    await p.addStyleTag({ content: '* { content-visibility: visible !important; }' });
    await p.waitForTimeout(6000);
    await p.screenshot({ path: `${OUT}/${name}.png` });
  }
  console.log(name, 'errors', JSON.stringify(errors.filter((e) => e !== 'Failed to fetch')));
  await ctx.close();
}
await b.close();
console.log('finished');
