// Read-only: what sits under the footer on a phone (live shipping page, one load).
import { chromium, devices } from 'playwright-core';
const b = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
await ctx.route(/kaspersky-labs/, (r) => r.abort());
const p = await ctx.newPage();
const r = await p.goto('https://momentseg.com/pages/delivery-policy', { waitUntil: 'load', timeout: 60000 });
if (r.status() !== 200) { console.log('STOP', r.status()); process.exit(2); }
await p.waitForTimeout(6000);
const probe = () => p.evaluate(() => {
  const name = (e) => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}.${String(e.className?.baseVal ?? e.className).slice(0, 80)}`;
  const box = (e) => { const q = e.getBoundingClientRect(); const s = getComputedStyle(e); return `${name(e)} [${s.position} x${Math.round(q.x)} y${Math.round(q.y + scrollY)} ${Math.round(q.width)}x${Math.round(q.height)} bg ${s.backgroundColor} shadow ${s.boxShadow === 'none' ? 'no' : 'yes'} transform ${s.transform === 'none' ? 'no' : 'yes'}]`; };
  const footers = [...document.querySelectorAll('[class*="footer-group"]')];
  const end = Math.max(...footers.map((f) => f.getBoundingClientRect().bottom + scrollY));
  const under = [...document.querySelectorAll('body *')].filter((e) => { const q = e.getBoundingClientRect(); return q.width > 150 && q.height > 15 && q.y + scrollY >= end - 4 && q.x < 100 && e.checkVisibility({ visibilityProperty: true, opacityProperty: true }); });
  const closers = [...document.querySelectorAll('.closebtn, [aria-label*="lose"]')].filter((e) => e.getBoundingClientRect().width).map((e) => { const q = e.getBoundingClientRect(); const chain = []; for (let c = e; c && c !== document.body; c = c.parentElement) chain.push(box(c)); return { x: Math.round(q.x), y: Math.round(q.y + scrollY), visible: e.checkVisibility({ visibilityProperty: true, opacityProperty: true }), chain: chain.slice(0, 4) }; }).filter((c) => c.y > end - 80);
  return { pageHeight: document.documentElement.scrollHeight, footerEnd: Math.round(end), bodyPaddingBottom: getComputedStyle(document.body).paddingBottom, under: under.slice(0, 10).map(box), closers };
});
console.log('before scrolling', JSON.stringify(await probe(), null, 1));
for (let i = 0; i < 12; i += 1) { await p.mouse.wheel(0, 700); await p.waitForTimeout(200); }
await p.waitForTimeout(2000);
console.log('at the bottom', JSON.stringify(await probe(), null, 1));
await p.screenshot({ path: 'docs/arrow-shots/bar-viewport.png' });
await p.screenshot({ path: 'docs/arrow-shots/bar-fullpage.png', fullPage: true });
await b.close();
