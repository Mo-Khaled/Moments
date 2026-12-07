// Product page on a theme preview, paced (one page load per 9 s): the accordion (heading stays put top-down and
// bottom-up, mid-animation height, links and the pill, keyboard, reduced motion), bundle card prices with the cart
// drawer closed and open, the tax line, the delivery timeline wrap, the sold-out sticky bar and layout shift.
// Nothing is added to a cart. A 429 or a human check ends the run.
// usage: node scripts/check-accordion.mjs [theme id]
import { chromium, devices } from 'playwright-core';
const THEME = process.argv[2] || '162986098879';
const OUT = process.env.OUT || 'Claude outputs/step1';
const b = await chromium.launch({ channel: 'chrome', headless: true });

async function visit(opts, lang, handle) {
  const ctx = await b.newContext(opts);
  await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message));
  await p.addInitScript(() => {
    window.__shifts = [];
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) if (!e.hadRecentInput) window.__shifts.push({ v: e.value, at: Math.round(e.startTime), src: (e.sources || []).map((s) => s.node?.className || s.node?.nodeName).join(',').slice(0, 90) });
    }).observe({ type: 'layout-shift', buffered: true });
  });
  await new Promise((r) => setTimeout(r, 9000));
  const r = await p.goto(`https://momentseg.com${lang === 'ar' ? '/ar' : ''}/products/${handle}?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200 || /verify|captcha|human/i.test(await p.title())) { console.log('STOP', r.status(), await p.title()); process.exit(2); }
  await p.waitForTimeout(5000);
  return { ctx, p, errors };
}

// presses a tab heading placed at `at` px from the top and records where it is on every frame
const press = (p, index, at, how = 'click') => p.evaluate(async ([index, at, how]) => {
  const row = document.querySelectorAll('.m-tabs > [data-m-tab]')[index];
  const button = row.querySelector('button');
  window.scrollBy({ top: button.getBoundingClientRect().top - at, behavior: 'instant' });
  await new Promise((r) => setTimeout(r, 700));
  const before = button.getBoundingClientRect().top;
  const panel = row.querySelector('.m-tabs__panel');
  const heights = [];
  let worst = 0;
  const started = performance.now();
  button.click();
  await new Promise((done) => {
    const frame = () => {
      worst = Math.max(worst, Math.abs(button.getBoundingClientRect().top - before));
      heights.push(Math.round(panel.getBoundingClientRect().height));
      if (performance.now() - started < 600) requestAnimationFrame(frame);
      else done();
    };
    requestAnimationFrame(frame);
  });
  const open = [...document.querySelectorAll('.m-tabs > [data-m-tab]')].map((r) => (r.hasAttribute('data-open') ? 1 : 0)).join('');
  return { tab: index, at: Math.round(before), moved: +worst.toFixed(1), open, expanded: button.getAttribute('aria-expanded'), end: heights.at(-1), between: heights.filter((h) => h > 0 && h < heights.at(-1)).length };
}, [index, at, how]);

// ONLY=phone-en runs one size and language (and skips the reduced-motion and sold-out passes)
const ONLY = process.env.ONLY;
for (const [size, opts] of [['phone', devices['iPhone SE']], ['desktop', { viewport: { width: 1440, height: 900 } }], ['android', devices['Pixel 7']]]) {
  for (const lang of ['en', 'ar']) {
    if (ONLY && ONLY !== `${size}-${lang}`) continue;
    const { ctx, p, errors } = await visit(opts, lang, '9-pm-night-out');
    const facts = await p.evaluate(() => ({
      theme: window.Shopify.theme.id,
      tax: /Taxes included|شامل الضريبة/.test(document.querySelector('.product-details').innerText),
      over: document.documentElement.scrollWidth - innerWidth,
      steps: [...document.querySelectorAll('.m-steps li span')].map((s) => [...s.children].map((n) => `${n.textContent} [${n.getClientRects().length} line]`)),
      judge: document.querySelectorAll('.jdgm-widget, .jm-review-widget').length,
      cls: +window.__shifts.reduce((s, e) => s + e.v, 0).toFixed(4), shifts: window.__shifts.filter((e) => e.v > 0.001),
    }));
    console.log(size, lang, JSON.stringify(facts));
    const cards = () => p.evaluate(() => [...document.querySelectorAll('.m-choice__item')].map((c) => {
      const price = c.querySelector('.m-choice__price strong');
      const box = price.getBoundingClientRect();
      return `${c.querySelector('.m-choice__text').innerText.split('\n')[0]} = ${price.innerText} (${box.width > 20 && box.right <= innerWidth && box.left >= 0 ? 'visible' : 'HIDDEN'})`;
    }));
    await p.evaluate(() => document.querySelector('.m-choice').scrollIntoView({ block: 'center', behavior: 'instant' }));
    console.log(size, lang, 'cards, drawer closed', await cards());
    await p.screenshot({ path: `${OUT}/${size}-${lang}-cards-closed.png` });
    await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await p.waitForTimeout(600);
    const opener = p.locator('header-component button[data-testid="cart-drawer-trigger"], header-component .cart-drawer__trigger, header-component [aria-label*="art"], header-component [aria-label*="سلة"]').first();
    await opener.click({ timeout: 5000 }).catch((e) => console.log('cart button not clicked', e.message.split('\n')[0]));
    await p.waitForTimeout(1500);
    console.log(size, lang, 'drawer open', await p.evaluate(() => !!document.querySelector('dialog[open]')), await cards());
    await p.screenshot({ path: `${OUT}/${size}-${lang}-cards-drawer.png` });
    await p.keyboard.press('Escape');
    await p.waitForTimeout(800);
    // every tab top to bottom, then bottom to top, with the heading at different heights
    const count = await p.locator('.m-tabs > [data-m-tab]').count();
    const spots = [Math.round(p.viewportSize().height * 0.55), 220, Math.round(p.viewportSize().height * 0.75)];
    const order = [...Array(count).keys()].slice(1).concat([...Array(count).keys()].reverse().slice(1));
    let worst = 0;
    for (const [n, i] of order.entries()) {
      const r = await press(p, i, spots[n % spots.length]);
      worst = Math.max(worst, r.moved);
      console.log(size, lang, JSON.stringify(r));
    }
    console.log(size, lang, 'WORST heading movement px', worst);
    // keyboard on the third heading
    const third = p.locator('.m-tabs > [data-m-tab] h2 button').nth(2);
    await third.focus();
    const states = [];
    for (const key of ['Enter', 'Space']) {
      await p.keyboard.press(key);
      await p.waitForTimeout(600);
      states.push(await third.evaluate((el) => `${el.getAttribute('aria-expanded')} focus:${document.activeElement === el}`));
    }
    console.log(size, lang, 'keyboard Enter, Space', states);
    // the floating pill opens the notes row and brings its heading under the header
    await p.evaluate(() => { document.querySelectorAll('.m-tabs > [data-m-tab][data-open] button').forEach((x) => x.click()); scrollTo({ top: 0, behavior: 'instant' }); });
    await p.waitForTimeout(900);
    const pill = p.locator('[data-m-hint-pill]');
    if (await pill.isVisible()) {
      await pill.click();
      await p.waitForTimeout(1600);
      console.log(size, lang, 'pill', await p.evaluate(() => {
        const row = document.querySelector('.m-tabs > [data-m-tab]');
        const header = document.querySelector('header-component');
        return { open: row.hasAttribute('data-open'), headingTop: Math.round(row.querySelector('button').getBoundingClientRect().top), headerBottom: Math.round(header.getBoundingClientRect().bottom) };
      }));
    } else console.log(size, lang, 'pill not visible');
    console.log(size, lang, 'script errors', errors.filter((e) => e !== 'Failed to fetch'));
    await ctx.close();
  }
}

if (!ONLY) {
  const { ctx, p } = await visit({ ...devices['iPhone SE'], reducedMotion: 'reduce' }, 'en', '9-pm-night-out');
  for (const i of [2, 0]) console.log('reduced motion', JSON.stringify(await press(p, i, 300)));
  await ctx.close();
}
for (const lang of ONLY ? [] : ['en', 'ar']) {
  const { ctx, p } = await visit(devices['iPhone SE'], lang, 'afeef');
  await p.evaluate(() => scrollTo({ top: 2200, behavior: 'instant' }));
  await p.waitForTimeout(1500);
  console.log('sold out', lang, await p.evaluate(() => { const s = document.querySelector('[data-sticky-atc-add]'); return { text: s?.textContent.trim(), disabled: s?.disabled, bar: !document.querySelector('[data-sticky-atc]')?.hidden }; }));
  await p.screenshot({ path: `${OUT}/phone-${lang}-soldout-sticky.png` });
  await ctx.close();
}
await b.close();
