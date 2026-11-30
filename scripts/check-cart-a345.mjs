// A3-A5 (2026-11-30) at 375 wide, EN + AR: shipping line and total in the drawer and on the cart page against the real
// cart, the free-shipping bar, the suggestions and the gift bag (one tap each, nothing pre-added), crossing the free
// amount. Test cart only; emptied at the end. One load per 8 s. usage: node scripts/check-cart-a345.mjs [theme id | live]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162732081343';
const OUT = `docs/review-shots/cart-${THEME === 'live' ? 'live' : 'staging'}`;
fs.mkdirSync(OUT, { recursive: true });
const q = THEME === 'live' ? 'pb=0' : `pb=0&preview_theme_id=${THEME}`;
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [lang, root] of [['en', ''], ['ar', '/ar']]) {
  const ctx = await b.newContext({ ...devices['iPhone 13 Mini'], viewport: { width: 375, height: 740 }, deviceScaleFactor: 2 });
  const p = await ctx.newPage();
  const errors = [];
  p.on('pageerror', (e) => errors.push(e.message.slice(0, 100)));
  const open = async (path) => {
    await p.waitForTimeout(8000);
    const r = await p.goto(`https://momentseg.com${root}${path}?${q}`, { waitUntil: 'load', timeout: 60000 });
    if (r.status() !== 200) throw new Error(`STOP ${r.status()}`);
    await p.waitForTimeout(3000);
  };
  const facts = (scope) => p.evaluate(async (scope) => {
    const root = document.querySelector(scope);
    const t = (e) => e?.textContent.replace(/\s+/g, ' ').trim() ?? null;
    const cart = await (await fetch(window.Shopify.routes.root + 'cart.js')).json();
    const visible = (e) => e && e.getBoundingClientRect().height > 0;
    return { cart: { items: cart.items.map((i) => `${i.handle}x${i.quantity}`), total: cart.total_price / 100 },
      bar: t(root.querySelector('.m-ship__text')), shipping: [...root.querySelectorAll('.m-shipline, .m-sumlines__ship')].filter(visible).map(t),
      total: t([...root.querySelectorAll('.cart__total')].find(visible)), note: t([...root.querySelectorAll('.tax-note')].find(visible)),
      bag: t([...root.querySelectorAll('.m-suggest__item--bag')].find(visible)), suggestions: [...root.querySelectorAll('.m-suggest__item:not(.m-suggest__item--bag)')].filter(visible).map(t),
      over: document.documentElement.scrollWidth - innerWidth, problem: /Liquid error|translation missing/i.test(root.innerText) };
  }, scope);
  try {
    await open('/products/supremacy-collectors-edition');
    await p.evaluate(async () => fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' }));
    await p.locator('.product-information .add-to-cart-button').first().click();
    await p.waitForTimeout(3500);
    console.log(lang, 'drawer 1', JSON.stringify(await facts('cart-drawer-component dialog')));
    await p.screenshot({ path: `${OUT}/drawer-${lang}.png` });
    await p.evaluate(() => document.querySelector('cart-drawer-component .m-suggest')?.scrollIntoView({ block: 'center' }));
    await p.waitForTimeout(800);
    await p.screenshot({ path: `${OUT}/drawer-suggest-${lang}.png` });
    // one tap on the first suggestion, then on the gift bag
    await p.locator('cart-drawer-component .m-suggest__item:not(.m-suggest__item--bag) .m-suggest__add').first().click();
    await p.waitForTimeout(4000);
    console.log(lang, 'after suggestion', JSON.stringify(await facts('cart-drawer-component dialog')));
    const bag = p.locator('cart-drawer-component .m-suggest__item--bag .m-suggest__add').first();
    if (await bag.count()) {
      await bag.click();
      await p.waitForTimeout(4000);
      console.log(lang, 'after gift bag', JSON.stringify(await facts('cart-drawer-component dialog')));
      await p.screenshot({ path: `${OUT}/drawer-after-${lang}.png` });
    }
    await open('/cart');
    console.log(lang, 'cart page', JSON.stringify(await facts('main')));
    await p.evaluate(() => document.querySelector('main .m-ship')?.scrollIntoView({ block: 'start' }));
    await p.waitForTimeout(1500);
    await p.screenshot({ path: `${OUT}/cart-page-${lang}.png` });
  } finally {
    console.log(lang, 'cart cleared', await p.evaluate(async () => (await fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' })).status).catch(() => 'no'), '| errors', JSON.stringify(errors.filter((e) => e !== 'Failed to fetch')));
    await ctx.close();
  }
}
await b.close();
console.log('finished');
