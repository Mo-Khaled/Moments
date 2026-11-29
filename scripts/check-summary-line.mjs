// The "In short" sentence on seven products, EN + AR, phone: its text, and a screenshot of its box. One load per 7 s;
// stops at a refusal. usage: node scripts/check-summary-line.mjs [theme id | live]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162732081343';
const OUT = `docs/review-shots/summary-${THEME === 'live' ? 'live' : 'staging'}`;
fs.mkdirSync(OUT, { recursive: true });
const ONLY = process.argv.slice(3);
const PRODUCTS = ONLY.length ? ONLY : ['supremacy-collectors-edition', 'bakhoor-amir-al-oud-special-edition', 'maahir-honor-100ml', 'turathi-blue', 'breeze-100ml', 'miss-sakura-100-ml-copy', 'hook-blue-200ml'];
const b = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
const p = await ctx.newPage();
loop: for (const handle of PRODUCTS) {
  for (const [lang, root] of [['en', ''], ['ar', '/ar']]) {
    await p.waitForTimeout(7000);
    const r = await p.goto(`https://momentseg.com${root}/products/${handle}?pb=0${THEME === 'live' ? '' : `&preview_theme_id=${THEME}`}`, { waitUntil: 'load', timeout: 60000 });
    if (r.status() !== 200) { console.log(handle, lang, 'STOP', r.status()); break loop; }
    await p.waitForTimeout(2000);
    await p.evaluate(() => document.querySelector('.m-scent__short')?.closest('[data-m-tab]')?.dispatchEvent(new CustomEvent('m-tabs:show')));
    await p.waitForTimeout(1300);
    const text = await p.evaluate(() => ({ theme: window.Shopify.theme.id, line: document.querySelector('.m-scent__short')?.textContent.replace(/\s+/g, ' ').trim(), error: /Liquid error|translation missing/i.test(document.body.innerText) }));
    console.log(handle, lang, JSON.stringify(text));
    const box = p.locator('.m-scent__short').first();
    if (await box.count()) await box.screenshot({ path: `${OUT}/${handle}-${lang}.png` });
  }
}
await b.close();
console.log('finished');
