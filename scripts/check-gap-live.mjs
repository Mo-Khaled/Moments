// Live check after the product gap writes: Stardust and Odyssey Mega, EN + AR, phone. One load per 8 s.
// usage: node scripts/check-gap-live.mjs
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const OUT = 'docs/review-shots/gaps-live';
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const handle of ['stardust', 'odyssey-mega']) {
  for (const [lang, root] of [['en', ''], ['ar', '/ar']]) {
    const ctx = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
    const p = await ctx.newPage();
    await p.waitForTimeout(8000);
    const r = await p.goto(`https://momentseg.com${root}/products/${handle}?pb=0`, { waitUntil: 'load', timeout: 60000 });
    if (r.status() !== 200) { console.log(handle, lang, 'STOP', r.status()); break; }
    await p.waitForTimeout(3500);
    console.log(handle, lang, JSON.stringify(await p.evaluate(() => {
      const t = (e) => e?.textContent.replace(/\s+/g, ' ').trim() ?? '';
      const info = document.querySelector('.product-information');
      const part = (id) => t(document.querySelector(`.m-tabs__panel[id$="-${id}"]`));
      return { lines: [...info.querySelectorAll('h1, h5, h6')].map(t), boxes: [...document.querySelectorAll('.m-fact')].map(t),
        notes: [...document.querySelectorAll('.m-note-tile__name')].map(t).join(', '),
        families: [...document.querySelectorAll('.m-family strong')].map(t).join(', '),
        description: part('description').slice(0, 130), last: part('description').slice(-70),
        raw: /\{"value"|"unit":/.test(document.body.innerText), error: /Liquid error|translation missing/i.test(document.body.innerText),
        latin: document.documentElement.lang === 'ar' ? [...new Set((document.querySelector('main').innerText.match(/[A-Za-z]{3,}/g) || []))].slice(0, 12) : undefined };
    })));
    await p.screenshot({ path: `${OUT}/${handle}-${lang}-top.png` });
    await p.evaluate(() => document.querySelector('.m-tabs [data-m-tab]')?.scrollIntoView({ block: 'start' }));
    await p.waitForTimeout(1800);
    await p.screenshot({ path: `${OUT}/${handle}-${lang}-notes.png` });
    await ctx.close();
  }
}
await b.close();
console.log('finished');
