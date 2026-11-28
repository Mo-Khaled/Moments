// Is the desktop home "Most loved" row really empty? Scrolls it into view (as a visitor would) on staging, then on live.
import { chromium } from 'playwright-core';
const b = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
const p = await ctx.newPage();
for (const [name, query] of [['staging', '?pb=0&preview_theme_id=162401091775'], ['live', '?pb=0&preview_theme_id=162553200831']]) {
  await p.waitForTimeout(10000);
  const r = await p.goto(`https://momentseg.com/${query}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(name, 'STOP', r.status()); break; }
  await p.waitForTimeout(2500);
  for (let i = 0; i < 4; i += 1) { await p.mouse.wheel(0, 500); await p.waitForTimeout(500); }
  const section = p.locator('.shopify-section', { has: p.locator('h1,h2,h3', { hasText: 'Most loved' }) }).last();
  await section.evaluate((s) => s.scrollIntoView({ block: 'start', behavior: 'instant' }));
  await p.waitForTimeout(3500);
  await p.screenshot({ path: `docs/arrow-shots/row-${name}.png` });
  console.log(name, JSON.stringify(await section.evaluate((s) => {
    const card = s.querySelector('product-card, .product-card, .m-card');
    const chain = [];
    for (let e = card; e && e !== s; e = e.parentElement) { const c = getComputedStyle(e); const q = e.getBoundingClientRect(); chain.push(`${e.tagName.toLowerCase()}.${String(e.className).split(' ')[0]} x${Math.round(q.x)} y${Math.round(q.y)} ${Math.round(q.width)}x${Math.round(q.height)} op${c.opacity} ${c.visibility} cv:${c.contentVisibility}`); }
    return { theme: window.Shopify.theme.id, chain };
  })));
}
await b.close();
