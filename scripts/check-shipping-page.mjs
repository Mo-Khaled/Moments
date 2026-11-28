// Live check of /pages/delivery-policy, EN and AR, phone: shows the shipping text and not the returns text.
import { chromium, devices } from 'playwright-core';
const b = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
const p = await ctx.newPage();
for (const lang of ['en', 'ar']) {
  await p.waitForTimeout(9000);
  const r = await p.goto(`https://momentseg.com${lang === 'ar' ? '/ar' : ''}/pages/delivery-policy`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(lang, 'STOP', r.status()); break; }
  await p.waitForTimeout(2500);
  console.log(lang, JSON.stringify(await p.evaluate(() => ({ theme: window.Shopify.theme.id, h1: [...document.querySelectorAll('main h1')].map((h) => h.textContent.trim()), over: document.documentElement.scrollWidth - innerWidth, text: document.querySelector('main').innerText.replace(/\s+/g, ' ').trim().slice(0, 1500) }))));
  await p.screenshot({ path: `docs/review-shots/live-shipping-${lang}-phone.png`, fullPage: true });
}
await b.close();
