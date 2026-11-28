// The line above the product name: from another collection it shows the brand (no underline, no moment chip), from the
// brand's own path it is absent. Also the bundle cards' padding and the Arabic moment names on a moment page.
// usage: node scripts/check-brandline-live.mjs <theme id> [screenshot folder]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2];
const OUT = process.argv[3];
if (OUT) fs.mkdirSync(OUT, { recursive: true });
const PHONE = { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 };
const DESKTOP = { viewport: { width: 1440, height: 900 } };
const runs = [
  ['product-ar-desktop', DESKTOP, '/ar/collections/fresh-moment/products/gaith-100ml'],
  ['product-en-phone', PHONE, '/collections/best-sellers/products/9-pm-night-out'],
  ['product-en-phone-direct', PHONE, '/products/9-pm-night-out'],
];
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [name, opts, path] of OUT ? runs : runs.slice(1, 3)) {
  const ctx = await b.newContext({ ...opts, reducedMotion: 'reduce' });
  await ctx.route(/kaspersky-labs|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  await p.waitForTimeout(10000);
  const r = await p.goto(`https://momentseg.com${path}?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(name, 'STOP', r.status()); process.exit(2); }
  await p.waitForTimeout(3500);
  console.log(name, JSON.stringify(await p.evaluate(() => {
    const line = document.querySelector('.m-brandline');
    const brand = line?.querySelector('.m-brandline__brand');
    return { theme: window.Shopify.theme.id, crumb: [...document.querySelectorAll('.breadcrumb li')].map((l) => l.textContent.trim()).join(' > '), line: line?.textContent.replace(/\s+/g, ' ').trim() ?? null,
      underline: brand ? getComputedStyle(brand).textDecorationLine : null, chip: !!document.querySelector('.m-brandline__chip'),
      cards: [...document.querySelectorAll('.m-choice__item')].map((e) => getComputedStyle(e).padding), arabicBrand: [...new Set(document.querySelector('main').innerText.match(/خدلج|أفنان|لطافة/g) || [])],
      oldNames: [...new Set(document.body.innerText.match(/لحظات (منعشة|الحب|المساء|الهدايا|العناية)/g) || [])], title: document.title, over: document.documentElement.scrollWidth - innerWidth };
  })));
  if (OUT && !name.endsWith('direct')) {
    const h = await p.evaluate(() => document.documentElement.scrollHeight);
    for (let y = 0; y < h; y += 700) { await p.mouse.wheel(0, 700); await p.waitForTimeout(120); }
    await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await p.setViewportSize({ width: opts.viewport.width, height: Math.min(h, 12000) });
    await p.addStyleTag({ content: '* { content-visibility: visible !important; }' });
    await p.waitForTimeout(6000);
    await p.screenshot({ path: `${OUT}/${name}.png` });
  }
  await ctx.close();
}
await b.close();
