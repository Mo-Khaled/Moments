// A three-bottle test bundle in the cart: the "See bottles" list shows each brand in the page's language. Empties the cart.
// usage: node scripts/check-bundle-sheet-brand.mjs <theme id | live>
import { chromium, devices } from 'playwright-core';
const THEME = process.argv[2] || '162732081343';
const preview = THEME === 'live' ? '' : `&preview_theme_id=${THEME}`;
const b = await chromium.launch({ channel: 'chrome', headless: true });
const p = await (await b.newContext(devices['iPhone 13'])).newPage();
const open = async (path) => {
  await p.waitForTimeout(8000);
  const r = await p.goto(`https://momentseg.com${path}?pb=0${preview}`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) throw new Error(`STOP ${r.status()}`);
  await p.waitForTimeout(3000);
};
try {
  await open('/ar/products/stardust');
  const added = await p.evaluate(async () => {
    const id = Number(document.querySelector('product-form-component input[name="id"]').value);
    return (await fetch(window.Shopify.routes.root + 'cart/add.js', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ items: [{ id, quantity: 3, properties: { Bundle: 'MOMENTS bundle test1129' } }] }) })).status;
  });
  console.log('added', added);
  await open('/ar/cart');
  console.log(JSON.stringify(await p.evaluate(() => ({ theme: window.Shopify.theme.id,
    sheet: [...document.querySelectorAll('.m-bsheet__meta')].map((e) => e.textContent.replace(/\s+/g, ' ').trim()),
    lines: [...new Set([...document.querySelectorAll('.card-meta')].map((e) => e.textContent.replace(/\s+/g, ' ').trim()))],
    error: /Liquid error|translation missing/i.test(document.body.innerText) }))));
} finally {
  console.log('cart cleared', await p.evaluate(async () => (await fetch(window.Shopify.routes.root + 'cart/clear.js', { method: 'POST' })).status));
  await b.close();
}
