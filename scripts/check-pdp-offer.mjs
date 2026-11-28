// Product page offer on a preview theme: bundle cards, button labels, stock line, delivery timeline, tagline, add-on,
// and the card's bundle price against what the cart really charges for three bottles. Test carts are cleared; checkout
// is never opened. usage: node scripts/check-pdp-offer.mjs <layout|cart|addon> [theme id]
import { chromium, devices } from 'playwright-core';
const MODE = process.argv[2] || 'layout';
const THEME = process.argv[3] || '162401091775';
const OUT = 'Claude outputs/pdp-gap';
const PRODUCTS = { sale: '9-pm-night-out', nosale: 'eclair', soldout: 'afeef', set: 'khamrah-gift-set' };
const SIZES = { small: { ...devices['iPhone SE'] }, desktop: { viewport: { width: 1440, height: 900 } } };
let paused = false;
const b = await chromium.launch({ channel: 'chrome', headless: true });

async function session(size) {
  const ctx = await b.newContext({ ...SIZES[size], reducedMotion: 'reduce' });
  await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message));
  const open = async (lang, path) => {
    await p.waitForTimeout(9000);
    const url = `https://momentseg.com${lang === 'ar' ? '/ar' : ''}${path}${path.includes('?') ? '&' : '?'}pb=0&preview_theme_id=${THEME}`;
    let r = await p.goto(url, { waitUntil: 'load', timeout: 60000 });
    if (r.status() === 429 && !paused) {
      paused = true;
      console.log('429, one 4 minute pause at', path);
      await p.waitForTimeout(240000);
      r = await p.goto(url, { waitUntil: 'load', timeout: 60000 });
    }
    if (r.status() !== 200) { console.log('STOP', r.status(), path); process.exit(2); }
    await p.waitForTimeout(2500);
  };
  const cart = (path, body) => p.evaluate(async ([path, body]) => {
    const r = await fetch(window.Shopify.routes.root + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(body) } : undefined);
    const text = await r.text();
    if (!text.startsWith('{')) throw new Error(`${path} -> ${r.status} ${text.slice(0, 60)}`);
    return JSON.parse(text);
  }, [path, body]);
  return { ctx, p, errors, open, cart };
}

const look = (p) => p.evaluate(() => {
  const col = document.querySelector('.product-details');
  const text = (s) => col.querySelector(s)?.innerText.replace(/\s+/g, ' ').trim() ?? null;
  const parts = ['h1', '.m-tagline', 'product-price', '.m-benefits', '[data-m-choice] fieldset', 'product-inventory', 'product-form-component .add-to-cart-button', '.m-addon', '.m-steps', '.m-delivery__ship', '.m-delivery ul', '.m-tabs'];
  const order = parts.map((s) => [s, col.querySelector(s)]).filter(([, e]) => e && e.getClientRects().length)
    .sort(([, a], [, c]) => a.getBoundingClientRect().top - c.getBoundingClientRect().top).map(([s]) => s);
  const shown = (s) => !!col.querySelector(s)?.getClientRects().length;
  return {
    theme: window.Shopify.theme.id, over: document.documentElement.scrollWidth - innerWidth, order,
    cards: [...col.querySelectorAll('.m-choice__item')].map((c) => c.innerText.replace(/\s+/g, ' ').trim()),
    button: text('product-form-component .add-to-cart-button'), sticky: document.querySelector('[data-sticky-atc-add]')?.textContent.trim(),
    stock: text('product-inventory'), steps: [...col.querySelectorAll('.m-steps li')].map((l) => l.innerText.replace(/\s+/g, ' ').trim()),
    quantity: shown('product-form-component quantity-selector-component'), express: shown('product-form-component .shopify-payment-button, product-form-component .accelerated-checkout-block'),
    addon: text('.m-addon'), missing: /translation missing/i.test(document.body.innerText),
  };
});

if (MODE === 'layout') {
  for (const size of Object.keys(SIZES)) for (const lang of ['en', 'ar']) {
    const s = await session(size);
    for (const [name, handle] of Object.entries(PRODUCTS)) {
      await s.open(lang, `/products/${handle}`);
      console.log(size, lang, name, JSON.stringify(await look(s.p)));
      for (let y = 0; y < 4000; y += 600) { await s.p.mouse.wheel(0, 600); await s.p.waitForTimeout(120); }
      await s.p.evaluate(() => scrollTo(0, 0));
      await s.p.waitForTimeout(500);
      await s.p.screenshot({ path: `${OUT}/${size}-${lang}-${name}.png`, fullPage: true });
      if (name !== 'sale') continue;
      await s.p.locator('.m-choice input[value="bundle"]').check();
      await s.p.waitForTimeout(500);
      console.log(size, lang, 'bundle chosen', JSON.stringify(await look(s.p)));
      await s.p.locator('.m-choice').screenshot({ path: `${OUT}/${size}-${lang}-cards-bundle.png` });
      await s.p.evaluate(() => localStorage.removeItem('moments-bundle-v1'));
      await s.p.locator('product-form-component .add-to-cart-button').first().click();
      await s.p.waitForURL(/add=/, { timeout: 15000 }).catch(() => {});
      await s.p.waitForTimeout(4000);
      console.log(size, lang, 'build ->', await s.p.evaluate(() => ({ path: location.pathname, filled: [...document.querySelectorAll('.m-slot--filled img')].map((i) => i.alt) })), (await s.cart('cart.js')).item_count, 'in cart');
      await s.p.evaluate(() => localStorage.removeItem('moments-bundle-v1'));
      // the sticky button follows the same choice
      await s.open(lang, `/products/${handle}`);
      await s.p.locator('.m-choice input[value="bundle"]').check();
      await s.p.evaluate(() => scrollTo(0, 2400));
      await s.p.waitForTimeout(900);
      await s.p.locator('[data-sticky-atc-add]').click();
      await s.p.waitForURL(/add=/, { timeout: 15000 }).catch(() => {});
      console.log(size, lang, 'sticky build ->', new URL(s.p.url()).pathname);
      await s.p.evaluate(() => localStorage.removeItem('moments-bundle-v1'));
      await s.open(lang, `/products/${handle}`);
      await s.p.locator('.m-choice input[value="bundle"]').check();
      await s.p.locator('.m-choice input[value="single"]').check();
      await s.p.locator('product-form-component input[name="quantity"]').first().fill('2');
      await s.p.locator('product-form-component input[name="quantity"]').first().dispatchEvent('change');
      await s.p.waitForTimeout(600);
      console.log(size, lang, 'single x2 button:', (await look(s.p)).button);
    }
    console.log(size, lang, 'script errors', s.errors);
    await s.ctx.close();
  }
}

if (MODE === 'cart') {
  const s = await session('desktop');
  const trio = ['9-pm-night-out', 'eclair', 'cream-velvet-100ml'];
  const shown = {};
  for (const handle of trio) {
    await s.open('en', `/products/${handle}`);
    shown[handle] = await s.p.evaluate(() => { const d = document.querySelector('[data-m-choice]').dataset; return { id: Number(document.querySelector('product-form-component input[name="id"]').value), price: Number(d.price), bundle: Number(d.discounted) }; });
  }
  await s.cart('cart/clear.js', {});
  for (const [i, handle] of trio.entries()) {
    await s.cart('cart/add.js', { items: [{ id: shown[handle].id, quantity: 1 }] });
    const c = await s.cart('cart.js');
    console.log(`${i + 1} bottle(s): total ${c.total_price}, discount ${c.total_discount}`);
  }
  const c = await s.cart('cart.js');
  let bad = 0;
  for (const handle of trio) {
    const line = c.items.find((l) => l.variant_id === shown[handle].id);
    const ok = line.final_line_price === shown[handle].bundle;
    bad += ok ? 0 : 1;
    console.log(ok ? 'ok ' : 'BAD', handle, 'price', shown[handle].price, 'card', shown[handle].bundle, 'cart', line.final_line_price);
  }
  // three of one bottle: the button must say the discounted total
  await s.cart('cart/clear.js', {});
  await s.open('en', '/products/eclair');
  await s.p.locator('product-form-component input[name="quantity"]').first().fill('3');
  await s.p.locator('product-form-component input[name="quantity"]').first().dispatchEvent('change');
  await s.p.waitForTimeout(600);
  const label = (await look(s.p)).button;
  await s.cart('cart/add.js', { items: [{ id: shown['eclair'].id, quantity: 3 }] });
  console.log('3 of one bottle: button', label, '| cart total', (await s.cart('cart.js')).total_price);
  await s.cart('cart/clear.js', {});
  console.log('cart emptied', (await s.cart('cart.js')).item_count, 'bad', bad);
  await s.ctx.close();
}

if (MODE === 'addon') {
  for (const [size, lang] of [['small', 'en'], ['small', 'ar'], ['desktop', 'en']]) {
    const s = await session(size);
    await s.open(lang, `/products/${PRODUCTS.sale}`);
    await s.cart('cart/clear.js', {});
    await s.open(lang, `/products/${PRODUCTS.sale}`);
    console.log(size, lang, 'add-on', (await look(s.p)).addon);
    await s.p.screenshot({ path: `${OUT}/${size}-${lang}-addon.png`, fullPage: true });
    await s.p.locator('.m-addon input').check();
    await s.p.locator('product-form-component .add-to-cart-button').first().click();
    await s.p.waitForTimeout(6000);
    const after = await s.cart('cart.js');
    console.log(size, lang, 'main button ->', after.items.map((i) => `${i.handle} x${i.quantity}`), 'ticked after', await s.p.locator('.m-addon input').isChecked(),
      'badge', await s.p.evaluate(() => document.querySelector('cart-icon')?.innerText.replace(/\s+/g, ' ').trim()), 'drawer lines', await s.p.evaluate(() => document.querySelectorAll('cart-drawer-component .cart-items__table-row').length));
    await s.cart('cart/clear.js', {});
    await s.open(lang, `/products/${PRODUCTS.sale}`);
    await s.p.locator('.m-addon input').check();
    await s.p.evaluate(() => scrollTo(0, 2400));
    await s.p.waitForTimeout(900);
    await s.p.locator('[data-sticky-atc-add]').click();
    await s.p.waitForTimeout(6000);
    console.log(size, lang, 'sticky button ->', (await s.cart('cart.js')).items.map((i) => `${i.handle} x${i.quantity}`));
    await s.cart('cart/clear.js', {});
    console.log(size, lang, 'cart emptied', (await s.cart('cart.js')).item_count, 'script errors', s.errors);
    await s.ctx.close();
  }
}
await b.close();
