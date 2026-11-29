// Read-only: the home page's moment sections and the two menus, as they look today. One load per 8 s.
// usage: node scripts/look-moment-home.mjs
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const OUT = 'docs/review-shots/moments-before';
fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [size, opts] of [['phone', { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 }], ['desktop', { viewport: { width: 1440, height: 900 } }]]) {
  const ctx = await b.newContext({ ...opts });
  const p = await ctx.newPage();
  await p.waitForTimeout(8000);
  const r = await p.goto('https://momentseg.com/?pb=0', { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log('STOP', r.status()); break; }
  await p.waitForTimeout(2500);
  const h = await p.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < h; y += 700) { await p.mouse.wheel(0, 700); await p.waitForTimeout(150); }
  console.log(size, JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('main .shopify-section')].map((s) => {
    const first = s.querySelector('[class]');
    return `${first?.classList[0]}:${Math.round(s.getBoundingClientRect().height)} round-images=${[...s.querySelectorAll('img')].filter((i) => parseFloat(getComputedStyle(i).borderRadius) > 20 || getComputedStyle(i.parentElement).borderRadius === '50%').length}`;
  }))));
  for (const selector of ['.m-moments', '.m-story']) {
    const el = p.locator(selector).first();
    if (await el.count()) {
      await el.evaluate((e) => e.scrollIntoView({ block: 'start', behavior: 'instant' }));
      await p.waitForTimeout(1500);
      await p.screenshot({ path: `${OUT}/${size}-home${selector}.png` });
    }
  }
  await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
  await p.waitForTimeout(800);
  if (size === 'desktop') await p.getByRole('link', { name: 'Shop by Moment' }).first().hover().catch(() => {});
  else await p.locator('header-drawer summary, [aria-label*="Menu" i]').first().click().catch((e) => console.log('menu', e.message.slice(0, 80)));
  await p.waitForTimeout(1800);
  await p.screenshot({ path: `${OUT}/${size}-menu.png` });
  await ctx.close();
}
await b.close();
console.log('finished');
