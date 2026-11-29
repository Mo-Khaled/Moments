// "Brand only" check (2026-11-29): the line above the product name and every product card show the brand and no moment,
// in Arabic on Arabic pages and Latin on English ones. One load per 8 s; stops at a refusal.
// usage: node scripts/check-brand-only.mjs <theme id | live> [screenshot folder]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162732081343';
const OUT = process.argv[3] || 'docs/review-shots/brand-only';
fs.mkdirSync(OUT, { recursive: true });
const PHONE = { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 };
const DESKTOP = { viewport: { width: 1440, height: 900 } };
const STAR = '/collections/fresh-moment/products/stardust';
const SUP = '/collections/best-sellers/products/supremacy-collectors-edition';
const runs = [];
for (const [lang, root] of [['ar', '/ar'], ['en', '']]) {
  for (const [size, opts] of [['phone', PHONE], ['desktop', DESKTOP]]) {
    runs.push([`stardust-${lang}-${size}`, opts, root + STAR, true], [`supremacy-${lang}-${size}`, opts, root + SUP, true]);
  }
}
runs.push(
  ['collection-ar-phone', PHONE, '/ar/collections/love-moment', false],
  ['search-ar-desktop', DESKTOP, '/ar/search?q=%D9%84%D8%B7%D8%A7%D9%81%D8%A9&type=product', false],
  ['search-en-phone', PHONE, '/search?q=afnan&type=product', false],
  ['bundle-ar-phone', PHONE, '/ar/pages/make-a-bundle', false],
  ['home-ar-desktop', DESKTOP, '/ar', false],
  ['home-en-phone', PHONE, '/', false],
);
const MOMENT = /(Fresh|Winter|Love|Night|Gift|Self.?care) Moments?\b|لحظات (فريش|الشتاء|حب|الحب|المساء|سهرة|هدايا|الهدايا|العناية)/i;
const b = await chromium.launch({ channel: 'chrome', headless: true });
let bad = 0;
for (const [name, opts, path, shot] of runs) {
  const ctx = await b.newContext({ ...opts });
  await ctx.route(/kaspersky-labs|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message.slice(0, 120)));
  await p.waitForTimeout(8000);
  const preview = THEME === 'live' ? '' : `&preview_theme_id=${THEME}`;
  const r = await p.goto(`https://momentseg.com${path}${path.includes('?') ? '&' : '?'}pb=0${preview}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(name, 'STOP', r.status()); bad += 1; break; }
  await p.waitForTimeout(2500);
  const h = await p.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < h; y += 800) { await p.mouse.wheel(0, 800); await p.waitForTimeout(100); }
  await p.waitForTimeout(1500);
  const facts = await p.evaluate((source) => {
    const moment = new RegExp(source, 'i');
    const t = (e) => e.textContent.replace(/\s+/g, ' ').trim();
    const metas = [...document.querySelectorAll('.card-meta, .m-brandline')].map(t);
    const brands = [...new Set(metas)];
    const ar = document.documentElement.lang === 'ar';
    return { theme: window.Shopify.theme.id, line: document.querySelector('.m-brandline') ? t(document.querySelector('.m-brandline')) : null,
      underline: document.querySelector('.m-brandline__brand') ? getComputedStyle(document.querySelector('.m-brandline__brand')).textDecorationLine : null,
      cards: metas.length, brands: brands.slice(0, 14),
      moments: metas.filter((m) => moment.test(m) || m.includes('|')).length + document.querySelectorAll('.card-meta__moment, .m-brandline__chip').length,
      latinOnArabic: ar ? brands.filter((m) => /[A-Za-z]{3}/.test(m)) : [], arabicOnEnglish: ar ? [] : brands.filter((m) => /[؀-ۿ]/.test(m)),
      judgeme: !!document.querySelector('[class*="jdgm"]') || !!window.jdgm, over: document.documentElement.scrollWidth - innerWidth,
      missing: /translation missing|Liquid error/i.test(document.body.innerText) };
  }, MOMENT.source);
  const ok = facts.moments === 0 && !facts.latinOnArabic.length && !facts.arabicOnEnglish.length && facts.over <= 0 && !facts.missing && (!shot || facts.line);
  if (!ok) bad += 1;
  console.log(name, ok ? 'OK' : 'CHECK', JSON.stringify(facts));
  if (shot) {
    await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await p.waitForTimeout(800);
    await p.screenshot({ path: `${OUT}/${name}.png` });
  }
  const own = errors.filter((e) => e !== 'Failed to fetch');
  if (own.length) console.log(name, 'errors', JSON.stringify(own));
  await ctx.close();
}
await b.close();
console.log(bad ? `RESULT: ${bad} to check` : 'RESULT: all passed');
