// The 43 uploaded note pictures on real products, EN + AR (phone), plus screenshots; the two new families and
// Supremacy Collector's Edition on phone and desktop; the Notes page. One load per 7 s; stops at a refusal; saves
// results as it goes and skips what is done. usage: node scripts/check-new-pictures.mjs [theme id | live]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162732081343';
const OUT = `docs/review-shots/pictures-${THEME === 'live' ? 'live' : 'staging'}`;
fs.mkdirSync(OUT, { recursive: true });
const RESULTS = `data/products/picture-check-${THEME}.json`;
const done = fs.existsSync(RESULTS) ? JSON.parse(fs.readFileSync(RESULTS, 'utf8')) : {};
const plan = JSON.parse(fs.readFileSync('data/products/picture-check.json', 'utf8'));
const PHONE = { ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 };
const DESKTOP = { viewport: { width: 1440, height: 900 } };
const SHOTS = ['matcha-latte', 'marsaal-blue', 'juman-exclusive', 'pecan-butter-cookie'];
const runs = [];
for (const handle of Object.keys(plan)) for (const lang of ['en', 'ar']) runs.push({ id: `${handle}-${lang}`, handle, lang, size: 'phone', part: 'notes', want: Object.keys(plan[handle]), shot: SHOTS.includes(handle) });
for (const lang of ['en', 'ar']) {
  for (const size of ['phone', 'desktop']) {
    runs.push({ id: `supremacy-notes-${size}-${lang}`, handle: 'supremacy-collectors-edition', lang, size, part: 'notes', want: [], shot: true });
    runs.push({ id: `leather-${size}-${lang}`, handle: 'ghayath', lang, size, part: 'families', want: [], shot: true });
    runs.push({ id: `aquatic-${size}-${lang}`, handle: 'island-100ml', lang, size, part: 'families', want: [], shot: true });
    runs.push({ id: `notes-page-${size}-${lang}`, path: '/pages/notes', lang, size, part: 'page', want: [], shot: true });
  }
}
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const run of runs) {
  if (done[run.id]) continue;
  const opts = run.size === 'phone' ? PHONE : DESKTOP;
  const ctx = await b.newContext({ ...opts });
  const p = await ctx.newPage();
  await p.waitForTimeout(7000);
  const path = run.path || `/products/${run.handle}`;
  const open = () => p.goto(`https://momentseg.com${run.lang === 'ar' ? '/ar' : ''}${path}?pb=0${THEME === 'live' ? '' : `&preview_theme_id=${THEME}`}`, { waitUntil: 'load', timeout: 60000 });
  const r = await open().catch(async () => { await p.waitForTimeout(30000); return open(); });
  if (r.status() !== 200) { console.log(run.id, 'STOP', r.status()); if (r.status() === 429) break; await ctx.close(); continue; }
  await p.waitForTimeout(2000);
  let facts = {};
  if (run.part !== 'page') {
    const selector = run.part === 'families' ? '.m-families' : '.m-layer';
    await p.evaluate(async (s) => {
      const row = document.querySelector(s)?.closest('[data-m-tab]');
      if (!row) return;
      row.dispatchEvent(new CustomEvent('m-tabs:show'));
      const images = [...row.querySelectorAll('img')];
      images.forEach((i) => { i.loading = 'eager'; });
      await Promise.all(images.map((i) => i.decode().catch(() => {})));
    }, selector);
    await p.waitForTimeout(900);
    facts = await p.evaluate(() => {
      const info = (e, nameSelector) => {
        const i = e.querySelector('img');
        return { name: e.querySelector(nameSelector).textContent.trim(), file: i ? i.getAttribute('src').split('/').pop().split('?')[0] : 'letter', ok: !i || (i.complete && i.naturalWidth > 0), zoom: i ? new DOMMatrix(getComputedStyle(i).transform).a : 1 };
      };
      return { theme: window.Shopify.theme.id, notes: [...document.querySelectorAll('.m-note-tile')].map((e) => info(e, '.m-note-tile__name')),
        families: [...document.querySelectorAll('.m-family')].map((e) => info(e, 'strong')) };
    });
    const missing = run.want.filter((s) => !facts.notes.some((n) => n.file === `note-${s}.webp` && n.ok));
    facts.missing = missing;
    if (run.shot) {
      const height = await p.evaluate((s) => Math.ceil(document.querySelector(s)?.closest('[data-m-tab]')?.getBoundingClientRect().height || 600), selector);
      await p.setViewportSize({ width: opts.viewport.width, height: Math.max(opts.viewport.height, height + 260) });
      await p.evaluate((s) => { const row = document.querySelector(s)?.closest('[data-m-tab]'); if (row) scrollBy({ top: row.getBoundingClientRect().top - 90, behavior: 'instant' }); }, selector);
      await p.waitForTimeout(1500);
      await p.screenshot({ path: `${OUT}/${run.id}.png` });
    }
  } else {
    await p.waitForTimeout(2000);
    facts = await p.evaluate(() => ({ theme: window.Shopify.theme.id, images: document.querySelectorAll('main img').length, broken: [...document.querySelectorAll('main img')].filter((i) => i.complete && !i.naturalWidth).length }));
    await p.screenshot({ path: `${OUT}/${run.id}.png` });
  }
  facts.over = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  facts.problem = await p.evaluate(() => /Liquid error|translation missing/i.test(document.body.innerText));
  done[run.id] = facts;
  fs.writeFileSync(RESULTS, JSON.stringify(done, null, 1));
  console.log(run.id, facts.missing?.length ? `MISSING ${facts.missing}` : 'ok', facts.over, facts.problem);
  await ctx.close();
}
await b.close();
console.log('finished', Object.keys(done).length, 'of', runs.length);
