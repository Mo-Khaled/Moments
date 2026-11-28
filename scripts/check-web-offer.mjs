// Staging checks for the 2026-11-28 website work, one page load per 9 s: videos on the gift bag page (--videos), or the
// breadcrumb line, the story and understanding panels, the gift card and its window, the cart with the bag, and a set.
// usage: node scripts/check-web-offer.mjs [videos|page] [theme id]   (a 429 stops the run)
import { chromium, devices } from 'playwright-core';
const MODE = process.argv[2] || 'page';
const THEME = process.argv[3] || '162401091775';
const OUT = 'Claude outputs/web-offer';
const b = await chromium.launch({ channel: 'chrome', headless: true });

async function session(opts) {
  const ctx = await b.newContext(opts);
  await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message));
  const open = async (path) => {
    await p.waitForTimeout(9000);
    const r = await p.goto(`https://momentseg.com${path}${path.includes('?') ? '&' : '?'}pb=0&preview_theme_id=${THEME}`, { waitUntil: 'load', timeout: 60000 });
    if (r.status() !== 200) { console.log('STOP', r.status(), path); process.exit(2); }
    await p.waitForTimeout(3500);
  };
  const cart = (path, body) => p.evaluate(async ([path, body]) => {
    const r = await fetch(window.Shopify.routes.root + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(body) } : undefined);
    const t = await r.text();
    if (!t.startsWith('{')) throw new Error(`${path} -> ${r.status}`);
    return JSON.parse(t);
  }, [path, body]);
  return { ctx, p, errors, open, cart };
}

if (MODE === 'videos') {
  const s = await session(devices['iPhone SE']);
  await s.open('/products/moments-gift-bag');
  const found = await s.p.evaluate(() => { const v = document.querySelector('.m-ugc video'); return { theme: window.Shopify.theme.id, section: !!document.querySelector('.m-ugc'), title: document.querySelector('.m-ugc h2')?.textContent.trim(), videos: document.querySelectorAll('.m-ugc video').length, muted: v?.muted, inline: v?.playsInline, poster: !!v?.poster, preload: v?.preload }; });
  console.log('videos', JSON.stringify(found));
  await s.p.locator('.m-ugc').scrollIntoViewIfNeeded().catch(() => {});
  await s.p.waitForTimeout(1500);
  await s.p.screenshot({ path: `${OUT}/phone-en-videos.png` });
  await s.ctx.close();
} else {
  const line = (p) => p.evaluate(() => {
    const col = document.querySelector('.product-details');
    return { crumb: [...document.querySelectorAll('.breadcrumb li')].map((l) => l.textContent.trim()).join(' > '),
      brand: col.querySelector('.m-brandline__brand')?.textContent.trim() ?? null, chip: col.querySelector('.m-brandline__chip')?.textContent.trim() ?? null,
      tax: /Taxes included/.test(col.innerText), over: document.documentElement.scrollWidth - innerWidth, missing: /translation missing/i.test(document.body.innerText),
      judge: !!document.querySelector('#moments-reviews'), order: [...col.querySelectorAll('[data-m-delivery], [data-m-gift]')].map((e) => e.hasAttribute('data-m-delivery') ? 'delivery' : 'gift') };
  });
  const panels = async (p) => {
    const story = await p.evaluate(() => { const r = document.querySelector('.m-tabs > [data-m-tab]'); return { line: r.querySelector('.m-scent__line')?.textContent.trim(), layers: [...r.querySelectorAll('.m-layer')].map((l) => `${l.querySelector('h3').textContent.replace(/\s+/g, ' ').trim()}: ${[...l.querySelectorAll('.m-note-tile__name')].map((n) => n.textContent.trim()).join(', ')} (${l.querySelectorAll('img').length} pictures, ${l.querySelectorAll('button').length} open)`) }; });
    console.log('story', JSON.stringify(story));
    await p.locator('.m-tabs h2 button').nth(1).click();
    await p.waitForTimeout(700);
    console.log('explain', JSON.stringify(await p.evaluate(() => { const r = document.querySelectorAll('.m-tabs > [data-m-tab]')[1]; return { short: r.querySelector('.m-scent__short')?.textContent.replace(/\s+/g, ' ').trim(), families: [...r.querySelectorAll('.m-family__text')].map((f) => f.textContent.replace(/\s+/g, ' ').trim()), on: [...r.querySelectorAll('.m-tile--on span:not(.visually-hidden)')].map((t) => t.textContent.trim()), tiles: r.querySelectorAll('.m-tile').length }; })));
  };
  for (const [size, opts, lang] of [['phone', devices['iPhone SE'], 'en'], ['phone', devices['iPhone SE'], 'ar']]) {
    const root = lang === 'ar' ? '/ar' : '';
    const s = await session(opts);
    await s.open(`${root}/products/9-pm-night-out`);
    console.log(size, lang, 'direct', JSON.stringify(await line(s.p)));
    await panels(s.p);
    await s.p.screenshot({ path: `${OUT}/${size}-${lang}-explain.png`, fullPage: true });
    await s.p.locator('.m-tabs h2 button').nth(0).click();
    await s.p.waitForTimeout(700);
    await s.p.locator('.m-tabs').screenshot({ path: `${OUT}/${size}-${lang}-story.png` });
    const note = s.p.locator('.m-note-tile button').first();
    if (await note.count()) {
      await note.click();
      await s.p.waitForTimeout(1500);
      console.log(size, lang, 'note card open', await s.p.evaluate(() => !!document.querySelector('dialog[open]')));
      await s.p.keyboard.press('Escape');
      await s.p.waitForTimeout(500);
    }
    // gift card and its window
    const button = () => s.p.evaluate(() => document.querySelector('product-form-component .add-to-cart-button .add-to-cart-text__content')?.textContent.trim());
    console.log(size, lang, 'button before', await button());
    await s.p.locator('.m-addgift__see').scrollIntoViewIfNeeded();
    await s.p.locator('.m-addgift').screenshot({ path: `${OUT}/${size}-${lang}-gift-card.png` });
    await s.p.locator('.m-addgift__see').click();
    await s.p.waitForTimeout(900);
    await s.p.screenshot({ path: `${OUT}/${size}-${lang}-gift-window.png` });
    console.log(size, lang, 'window', JSON.stringify(await s.p.evaluate(() => { const d = document.querySelector('[data-m-gift-sheet]'); return { open: d.open, text: d.innerText.replace(/\s+/g, ' ').trim(), picture: d.querySelector('img')?.naturalWidth > 0 }; })));
    await s.p.locator('[data-m-gift-toggle]').click();
    await s.p.waitForTimeout(900);
    console.log(size, lang, 'after Add in window: ticked', await s.p.locator('[data-m-addon]').isChecked(), '| button', await button());
    await s.p.locator('.m-addgift').screenshot({ path: `${OUT}/${size}-${lang}-gift-card-checked.png` });
    await s.p.locator('.m-addgift__see').click();
    await s.p.waitForTimeout(500);
    console.log(size, lang, 'window button now', await s.p.locator('[data-m-gift-toggle]').textContent());
    await s.p.locator('[data-m-gift-toggle]').click();
    await s.p.waitForTimeout(500);
    console.log(size, lang, 'after Remove: ticked', await s.p.locator('[data-m-addon]').isChecked(), '| button', await button());
    if (process.env.NOCART) { console.log(size, lang, 'cart steps skipped | errors', s.errors.filter((e) => e !== 'Failed to fetch')); await s.ctx.close(); continue; }
    // into the cart
    await s.cart('cart/clear.js', {});
    await s.p.locator('[data-m-addon]').check();
    await s.p.waitForTimeout(500);
    await s.p.locator('product-form-component .add-to-cart-button').first().click();
    await s.p.waitForTimeout(7000);
    const c = await s.cart('cart.js');
    console.log(size, lang, 'cart', c.items.map((i) => `${i.handle} x${i.quantity} ${i.final_line_price / 100} ${i.image ? 'with picture' : 'no picture'}`), 'count', c.item_count);
    await s.p.screenshot({ path: `${OUT}/${size}-${lang}-cart-drawer.png` });
    const bag = c.items.find((i) => i.handle === 'moments-gift-bag');
    if (bag) await s.cart('cart/change.js', { id: bag.key, quantity: 0 });
    console.log(size, lang, 'after removing the bag', (await s.cart('cart.js')).items.map((i) => i.handle));
    await s.cart('cart/clear.js', {});
    console.log(size, lang, 'cart emptied', (await s.cart('cart.js')).item_count, '| errors', s.errors.filter((e) => e !== 'Failed to fetch'));
    await s.ctx.close();
  }
  for (const [lang, path] of [['en', '/collections/winter-moment/products/intoxicate-100-ml'], ['ar', '/ar/collections/winter-moment/products/intoxicate-100-ml'], ['en', '/collections/lattafa/products/afeef'], ['en', '/products/khamrah-gift-set']]) {
    const s = await session({ viewport: { width: 1440, height: 900 } });
    await s.open(path);
    console.log('desktop', lang, path, JSON.stringify(await line(s.p)));
    if (path.includes('khamrah')) await panels(s.p);
    await s.p.screenshot({ path: `${OUT}/desktop-${lang}-${path.split('/').pop()}.png` });
    console.log('errors', s.errors.filter((e) => e !== 'Failed to fetch'));
    await s.ctx.close();
  }
}
await b.close();
