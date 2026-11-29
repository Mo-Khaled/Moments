// Read-only look at every place a moment is shown with a picture: home, /pages/moments, a moment collection, the menus.
// Lists round images/marks and takes screenshots. One load per 8 s. usage: node scripts/look-moment-spots.mjs [theme id | live] [folder]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || 'live';
const OUT = process.argv[3] || 'docs/review-shots/moments-before';
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [size, opts] of [['phone', { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 }], ['desktop', { viewport: { width: 1440, height: 900 } }]]) {
  for (const [name, path] of [['home', '/'], ['moments', '/pages/moments'], ['fresh', '/collections/fresh-moment']]) {
    const ctx = await b.newContext({ ...opts });
    const p = await ctx.newPage();
    await p.waitForTimeout(8000);
    const r = await p.goto(`https://momentseg.com${path}?pb=0${THEME === 'live' ? '' : `&preview_theme_id=${THEME}`}`, { waitUntil: 'load', timeout: 60000 });
    if (r.status() !== 200) { console.log(name, 'STOP', r.status()); await b.close(); process.exit(1); }
    await p.waitForTimeout(2500);
    const h = await p.evaluate(() => document.documentElement.scrollHeight);
    for (let y = 0; y < Math.min(h, 9000); y += 700) { await p.mouse.wheel(0, 700); await p.waitForTimeout(150); }
    const found = await p.evaluate(() => {
      const out = [];
      for (const el of document.querySelectorAll('body *')) {
        const s = getComputedStyle(el); const q = el.getBoundingClientRect();
        if (q.width < 40 || q.height < 40 || Math.abs(q.width - q.height) > 4 || !(s.borderRadius === '50%' || parseFloat(s.borderRadius) >= q.width / 2 - 1)) continue;
        const img = el.matches('img') ? el : el.querySelector('img');
        if (!img && !el.querySelector('svg use, moment-mark')) continue;
        const host = el.closest('a');
        if (!/moment/i.test((host?.getAttribute('href') || '') + el.className + (el.closest('[class]')?.parentElement?.className || ''))) continue;
        out.push({ cls: String(el.className).slice(0, 50), w: Math.round(q.width), img: img ? img.getAttribute('src').split('/').pop().split('?')[0] : 'drawing', href: host?.getAttribute('href'), top: Math.round(q.top + scrollY), visible: s.visibility !== 'hidden' && s.display !== 'none' });
      }
      return out.slice(0, 30);
    });
    console.log(size, name, JSON.stringify(found));
    const first = found.find((f) => f.visible);
    await p.evaluate((y) => scrollTo({ top: Math.max(0, y - 220), behavior: 'instant' }), first?.top ?? 0);
    await p.waitForTimeout(1500);
    await p.screenshot({ path: `${OUT}/${size}-${name}.png` });
    await ctx.close();
  }
}
await b.close();
console.log('finished');
