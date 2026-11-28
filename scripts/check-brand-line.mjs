// What a product page shows as the brand, in Arabic, on staging and on live (two loads).
import { chromium, devices } from 'playwright-core';
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [name, theme] of [['staging', '162401091775'], ['live', '162553200831']]) {
  const ctx = await b.newContext(devices['iPhone 13']);
  const p = await ctx.newPage();
  await p.waitForTimeout(10000);
  const r = await p.goto(`https://momentseg.com/ar/collections/fresh-moment/products/gaith-100ml?pb=0&preview_theme_id=${theme}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(name, 'STOP', r.status()); break; }
  await p.waitForTimeout(4000);
  console.log(name, JSON.stringify(await p.evaluate(() => ({ theme: window.Shopify.theme.id, title: document.title, crumb: [...document.querySelectorAll('.breadcrumb li')].map((l) => l.textContent.trim()), line: document.querySelector('.m-brandline')?.textContent.replace(/\s+/g, ' ').trim(), arabicBrand: [...new Set((document.querySelector('main').innerText.match(/خدلج|لطافة|أفنان/g) || []))] }))));
  await ctx.close();
}
await b.close();
