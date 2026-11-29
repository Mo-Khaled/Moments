// Staging check of the approved aliases on two products, EN + AR: which picture each note tile shows.
// usage: node scripts/check-note-aliases-staging.mjs [theme id]
import { chromium, devices } from 'playwright-core';
const THEME = process.argv[2] || '162732081343';
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const path of ['/products/mira-amour', '/ar/products/mira-amour', '/ar/products/hawas-elixir']) {
  const ctx = await b.newContext(devices['iPhone 13']);
  const p = await ctx.newPage();
  await p.waitForTimeout(8000);
  const r = await p.goto(`https://momentseg.com${path}?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(path, 'STOP', r.status()); break; }
  await p.waitForTimeout(3000);
  console.log(path, JSON.stringify(await p.evaluate(() => ({ theme: window.Shopify.theme.id,
    notes: [...document.querySelectorAll('.m-note-tile')].map((n) => `${n.querySelector('.m-note-tile__name').textContent.trim()}=${n.querySelector('img')?.getAttribute('src').match(/note-(.+?)-512/)?.[1] || 'letter'}`),
    error: /Liquid error|translation missing/i.test(document.body.innerText) }))));
  await ctx.close();
}
await b.close();
