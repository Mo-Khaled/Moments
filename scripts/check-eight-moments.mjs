// The eight moments (2026-11-30): order and pictures in the home tiles, story list, slide buttons, Moments page, menus
// and the two new collection pages; screenshots EN + AR, phone + desktop. One load per 8 s; stops at a refusal.
// usage: node scripts/check-eight-moments.mjs [theme id | live]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162732081343';
const OUT = `docs/review-shots/moments8-${THEME === 'live' ? 'live' : 'staging'}`;
fs.mkdirSync(OUT, { recursive: true });
const SIZES = { phone: { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 }, desktop: { viewport: { width: 1440, height: 900 } } };
const PAGES = [['home', '/'], ['moments', '/pages/moments'], ['luxury', '/collections/luxury-moment'], ['allday', THEME === 'live' ? '/collections/all-day-moment' : '/collections/all-day-moment?view=moment']];
const b = await chromium.launch({ channel: 'chrome', headless: true });
let stopped = false;
for (const [size, opts] of Object.entries(SIZES)) {
  for (const [lang, root] of [['en', ''], ['ar', '/ar']]) {
    for (const [name, path] of PAGES) {
      if (stopped || (name !== 'home' && name !== 'moments' && size === 'desktop' && lang === 'ar')) continue;
      const ctx = await b.newContext({ ...opts });
      const p = await ctx.newPage();
      const errors = [];
      p.on('pageerror', (e) => errors.push(e.message.slice(0, 100)));
      await p.waitForTimeout(8000);
      const url = `https://momentseg.com${root}${path === '/' && root ? '' : path}${path.includes('?') ? '&' : '?'}pb=0${THEME === 'live' ? '' : `&preview_theme_id=${THEME}`}`;
      const r = await p.goto(url, { waitUntil: 'load', timeout: 60000 });
      if (r.status() !== 200) { console.log(size, lang, name, 'STOP', r.status()); stopped = r.status() === 429; await ctx.close(); continue; }
      await p.waitForTimeout(2500);
      const h = await p.evaluate(() => document.documentElement.scrollHeight);
      for (let y = 0; y < Math.min(h, 9000); y += 700) { await p.mouse.wheel(0, 700); await p.waitForTimeout(100); }
      await p.evaluate(async () => { const all = [...document.querySelectorAll('moment-mark img')]; all.forEach((i) => { i.loading = 'eager'; }); await Promise.race([Promise.all(all.map((i) => i.decode().catch(() => {}))), new Promise((d) => setTimeout(d, 8000))]); });
      const facts = await p.evaluate(() => {
        const t = (e) => e?.textContent.replace(/\s+/g, ' ').trim() ?? '';
        const names = (s) => [...document.querySelectorAll(s)].map(t);
        const mark = (e) => { const m = e?.querySelector('moment-mark'); const i = m?.querySelector('img'); return i ? (i.complete && i.naturalWidth ? i.src.split('/').pop().split('?')[0].replace('.webp', '') : 'NOT LOADED') : m?.querySelector('svg') ? 'drawing' : 'nothing'; };
        document.querySelectorAll('moment-mark img').forEach((i) => { i.loading = 'eager'; });
        return { theme: window.Shopify.theme.id,
          tiles: names('.m-moments .m-tile__name'), tileArt: [...document.querySelectorAll('.m-moments .m-tile')].map(mark).join(','),
          story: names('.m-story__name'), slides: names('.m-switch__label, .m-switch button, .m-hero [role="tab"]'),
          header: t(document.querySelector('.m-mc__title')) || t(document.querySelector('main h1')), headerArt: document.querySelector('.m-mc__art') ? mark(document.querySelector('.m-mc__art')) : undefined,
          total: t(document.querySelector('.m-moments__total')), intro: t(document.querySelector('.m-moments__text')).slice(0, 60),
          photos: document.querySelectorAll('.m-tile__packshot').length,
          chips: [...document.querySelectorAll('.m-hero moment-mark img, .m-story__chip img')].length,
          over: document.documentElement.scrollWidth - innerWidth, problem: /Liquid error|translation missing/i.test(document.body.innerText) };
      });
      console.log(size, lang, name, JSON.stringify(facts), errors.filter((e) => e !== 'Failed to fetch').join(' | '));
      const grid = p.locator('.m-moments').first();
      if (await grid.count()) {
        const height = await grid.evaluate((e) => Math.ceil(e.getBoundingClientRect().height));
        await p.setViewportSize({ width: opts.viewport.width, height: Math.max(opts.viewport.height, height + 200) });
        await grid.evaluate((e) => scrollBy({ top: e.getBoundingClientRect().top - 80, behavior: 'instant' }));
        await p.waitForTimeout(1500);
        await p.screenshot({ path: `${OUT}/${size}-${lang}-${name}-tiles.png` });
        await p.setViewportSize(opts.viewport);
      }
      await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
      await p.waitForTimeout(1200);
      if (name === 'home' || name === 'luxury' || name === 'allday') await p.screenshot({ path: `${OUT}/${size}-${lang}-${name}-top.png` });
      if (name === 'home') {
        if (size === 'desktop') await p.locator('header .menu-list__link').first().hover().catch((e) => console.log('menu', e.message.slice(0, 80)));
        else await p.locator('header-drawer summary').first().click().catch((e) => console.log('menu', e.message.slice(0, 80)));
        await p.waitForTimeout(2000);
        const menu = await p.evaluate((phone) => [...document.querySelectorAll(phone ? '.mm-tile__name' : '.m-mega__moment-name')].map((e) => e.textContent.trim()), size === 'phone');
        console.log(size, lang, 'menu', JSON.stringify(menu));
        await p.screenshot({ path: `${OUT}/${size}-${lang}-menu.png` });
      }
      await ctx.close();
    }
  }
}
await b.close();
console.log('finished');
