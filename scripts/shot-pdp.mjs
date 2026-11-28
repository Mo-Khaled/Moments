// Product page screenshots on a preview theme. usage: node scripts/shot-pdp.mjs <before|after> [theme id]
import { chromium, devices } from 'playwright-core';
const tag = process.argv[2]; const THEME = process.argv[3] || '162401091775';
const out = `Claude outputs/pdp-layout`;
const sizes = { small: { ...devices['iPhone SE'] }, desktop: { viewport: { width: 1440, height: 900 } } };
const pages = { normal: '/products/9-pm-night-out', sale: '/products/intoxicate-100-ml', soldout: '/products/afeef' };
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [size, opts] of Object.entries(sizes)) for (const lang of ['en', 'ar']) {
  const ctx = await b.newContext({ ...opts, reducedMotion: 'reduce' });
  await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  for (const [name, path] of Object.entries(pages)) {
    const r = await p.goto(`https://momentseg.com${lang === 'ar' ? '/ar' : ''}${path}?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'domcontentloaded' });
    if (r.status() !== 200) { console.log('STOP', r.status(), path); process.exit(2); }
    await p.waitForTimeout(3500);
    for (let y = 0; y < 5000; y += 600) { await p.mouse.wheel(0, 600); await p.waitForTimeout(150); }
    await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(700);
    await p.screenshot({ path: `${out}/${tag}-${size}-${lang}-${name}.png`, fullPage: true });
    const info = await p.evaluate(() => ({ theme: window.Shopify?.theme?.id, over: document.documentElement.scrollWidth - innerWidth, h: document.body.scrollHeight }));
    console.log(size, lang, name, JSON.stringify(info));
  }
  await ctx.close();
}
await b.close();
