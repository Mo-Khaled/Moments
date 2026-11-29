// Live Arabic note panels after the corrections: Neutron and two more from group A, phone. One load per 8 s.
// usage: node scripts/shot-arabic-notes.mjs
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const OUT = 'docs/review-shots/arabic-notes';
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
const p = await ctx.newPage();
for (const handle of ['neutron', 'dunescape', 'infinity-silver']) {
  await p.setViewportSize({ width: 390, height: 844 });
  await p.waitForTimeout(8000);
  const r = await p.goto(`https://momentseg.com/ar/products/${handle}?pb=0`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(handle, 'STOP', r.status()); break; }
  await p.waitForTimeout(2500);
  await p.evaluate(async () => {
    const row = document.querySelector('.m-layer').closest('[data-m-tab]');
    row.dispatchEvent(new CustomEvent('m-tabs:show'));
    const images = [...row.querySelectorAll('img')];
    images.forEach((i) => { i.loading = 'eager'; });
    await Promise.all(images.map((i) => i.decode().catch(() => {})));
  });
  await p.waitForTimeout(900);
  console.log(handle, JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('.m-layer')].map((l) => [...l.querySelectorAll('.m-note-tile')].map((n) => `${n.querySelector('.m-note-tile__name').textContent.trim()}=${n.querySelector('img')?.getAttribute('src').match(/note-(.+?)(-512)?\.webp/)?.[1] || 'letter'}`).join(' · ')))));
  const height = await p.evaluate(() => Math.ceil(document.querySelector('.m-layer').closest('[data-m-tab]').getBoundingClientRect().height));
  await p.setViewportSize({ width: 390, height: Math.max(844, height + 260) });
  await p.evaluate(() => scrollBy({ top: document.querySelector('.m-layer').closest('[data-m-tab]').getBoundingClientRect().top - 90, behavior: 'instant' }));
  await p.waitForTimeout(1500);
  await p.screenshot({ path: `${OUT}/${handle}-ar.png` });
}
await b.close();
console.log('finished');
