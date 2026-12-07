// Staging: the four review screenshots, checks of the 2026-11-28 second round (stock line, gift bag unticked, Arabic
// shipping line, About brands, quick add hidden) and a scan for boxes drawn with sharp corners. One load per 10 s; stops
// at a 429. usage: node scripts/check-round.mjs [theme id]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162986098879';
const OUT = 'docs/review-shots/round2';
fs.mkdirSync(OUT, { recursive: true });
const PHONE = { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 };
const DESKTOP = { viewport: { width: 1440, height: 900 } };
const b = await chromium.launch({ channel: 'chrome', headless: true });
async function session(opts) {
  const ctx = await b.newContext({ ...opts, reducedMotion: 'reduce' });
  await ctx.route(/kaspersky-labs|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  const open = async (path) => {
    await p.setViewportSize(opts.viewport);
    await p.waitForTimeout(10000);
    const r = await p.goto(`https://momentseg.com${path}${path.includes('?') ? '&' : '?'}pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
    if (r.status() !== 200) { console.log('STOP', r.status(), path); process.exit(2); }
    await p.waitForTimeout(2500);
    for (let y = 0; y < 8000; y += 700) { await p.mouse.wheel(0, 700); await p.waitForTimeout(140); }
    await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await p.waitForTimeout(800);
  };
  const full = async (name) => {
    const h = await p.evaluate(() => document.documentElement.scrollHeight);
    await p.setViewportSize({ width: opts.viewport.width, height: Math.min(h, 12000) });
    await p.addStyleTag({ content: '* { content-visibility: visible !important; }' });
    await p.waitForTimeout(6000);
    await p.screenshot({ path: `${OUT}/${name}.png` });
  };
  return { ctx, p, open, full };
}
// A box is "sharp" when it draws an edge (a full border, or a fill unlike what is behind it), is narrower than the window,
// has a corner of 4px or less and no rounded, clipping parent of the same size does the rounding for it.
const sharp = (p) => p.evaluate(() => {
  const seen = new Map();
  const clear = (c) => c === 'transparent' || /rgba\([^)]*, 0\)$/.test(c);
  const behind = (e) => { for (let x = e.parentElement; x; x = x.parentElement) { const c = getComputedStyle(x).backgroundColor; if (!clear(c)) return c; } return 'rgb(255, 255, 255)'; };
  const near = (a, c) => { const n = (v) => v.match(/[\d.]+/g).slice(0, 3).map(Number); return n(a).every((v, i) => Math.abs(v - n(c)[i]) < 3); };
  for (const e of document.querySelectorAll('body *')) {
    const q = e.getBoundingClientRect();
    if (q.width < 24 || q.height < 20 || q.width > innerWidth * 0.97 || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const s = getComputedStyle(e);
    if (parseFloat(s.borderTopLeftRadius) > 4 || s.borderTopLeftRadius.includes('%')) continue;
    const border = ['Top', 'Right', 'Bottom', 'Left'].every((d) => parseFloat(s[`border${d}Width`]) > 0 && s[`border${d}Style`] !== 'none' && !clear(s[`border${d}Color`]));
    const fill = !clear(s.backgroundColor) && !near(s.backgroundColor, behind(e));
    if (!border && !fill) continue;
    let clipped = false;
    for (let x = e.parentElement, i = 0; x && i < 5; x = x.parentElement, i += 1) {
      const t = getComputedStyle(x); const r = x.getBoundingClientRect();
      if (parseFloat(t.borderTopLeftRadius) >= 8 && t.overflow !== 'visible' && r.width <= q.width + 6) { clipped = true; break; }
    }
    if (clipped || e.closest('.visually-hidden, [hidden]')) continue;
    const key = `${e.tagName.toLowerCase()}.${String(e.className?.baseVal ?? e.className).trim().split(/\s+/).slice(0, 2).join('.')}`;
    if (!seen.has(key)) seen.set(key, `${key} ${Math.round(q.width)}x${Math.round(q.height)} r${s.borderTopLeftRadius} ${border ? 'border' : 'fill ' + s.backgroundColor}`);
  }
  return [...seen.values()];
});
for (const [size, opts, lang] of [['phone', PHONE, 'en'], ['desktop', DESKTOP, 'en'], ['desktop', DESKTOP, 'ar'], ['phone', PHONE, 'ar']]) {
  const s = await session(opts);
  const root = lang === 'ar' ? '/ar' : '';
  await s.open(`${root}/products/eclair`);
  const facts = () => s.p.evaluate(() => {
    const t = (q) => document.querySelector(q)?.textContent.replace(/\s+/g, ' ').trim() ?? null;
    const r = (q) => { const e = document.querySelector(q); return e ? getComputedStyle(e).borderTopLeftRadius : null; };
    return { stock: t('.product-inventory__text'), low: /Low stock|المخزون قليل/.test(document.body.innerText), ship: t('[data-m-ship]'), ticked: document.querySelector('[data-m-addon]')?.checked,
      quickAdd: getComputedStyle(document.querySelector('.quick-add-modal')).display, over: document.documentElement.scrollWidth - innerWidth,
      radius: { choice: r('.m-choice__item'), delivery: r('.m-delivery'), gift: r('.m-addgift__card'), picture: r('.m-addgift__picture'), tag: r('.m-choice__tag'), related: r('product-recommendations product-card'), gallery: r('.product-information__media img') } };
  });
  console.log(size, lang, 'product', JSON.stringify(await facts()));
  console.log(size, lang, 'sharp on product', JSON.stringify(await sharp(s.p), null, 1));
  if (size === 'phone' && lang === 'en') {
    // tick, leave, come back with Back: the box must be empty again
    await s.p.locator('[data-m-addon]').check();
    await s.p.waitForTimeout(500);
    await s.p.waitForTimeout(10000);
    await s.p.goto(`https://momentseg.com/pages/about-us?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load' });
    await s.p.waitForTimeout(10000);
    await s.p.goBack({ waitUntil: 'load' });
    await s.p.waitForTimeout(3000);
    console.log('after Back: ticked', await s.p.locator('[data-m-addon]').isChecked());
    await s.open('/products/eclair');
    console.log('fresh load: ticked', await s.p.locator('[data-m-addon]').isChecked());
    await s.full(`product-${lang}-${size}`);
    await s.p.setViewportSize(opts.viewport);
    await s.p.locator('.m-addgift__see').scrollIntoViewIfNeeded();
    await s.p.locator('.m-addgift__see').click();
    await s.p.waitForTimeout(1500);
    console.log('popup', JSON.stringify(await s.p.evaluate(() => { const r = (q) => getComputedStyle(document.querySelector(q)).borderTopLeftRadius; return { sheet: r('.m-addgift__sheet'), action: r('.m-addgift__action'), close: r('.m-addgift__close') }; })));
    await s.p.screenshot({ path: `${OUT}/gift-popup-en-phone.png` });
    await s.p.keyboard.press('Escape');
    const second = s.p.locator('.m-tabs h2 button').nth(1);
    await second.click();
    await s.p.waitForTimeout(800);
    console.log('explain panel sharp', JSON.stringify(await sharp(s.p)));
  }
  if (size === 'desktop') await s.full(`product-${lang}-${size}`);
  if (size === 'desktop' || lang === 'ar') {
    await s.open(`${root}/pages/about-us`);
    console.log(size, lang, 'about', JSON.stringify(await s.p.evaluate(() => ({ title: document.querySelector('.m-brow__title')?.textContent.trim(), brands: document.querySelectorAll('.m-brow__list li').length, names: [...document.querySelectorAll('.m-brow__list span')].map((x) => x.textContent.trim()), meta: document.querySelector('meta[name="description"]')?.content.slice(0, 40) }))));
    await s.full(`about-${lang}-${size}`);
  }
  if (size === 'desktop' && lang === 'en') {
    for (const path of ['/', '/pages/brands', '/pages/make-a-bundle', '/collections/winter-moment', '/pages/contact', '/pages/notes']) {
      await s.open(path);
      if (path === '/') console.log('home meta', await s.p.evaluate(() => document.querySelector('meta[name="description"]').content));
      if (path === '/pages/brands') console.log('brands page cards', await s.p.evaluate(() => document.querySelectorAll('.m-bidx__item').length));
      console.log('sharp on', path, JSON.stringify(await sharp(s.p), null, 1));
    }
  }
  await s.ctx.close();
}
await b.close();
console.log('finished');
