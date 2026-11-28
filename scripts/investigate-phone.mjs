// Read-only: why the express payment button is missing on phones, and what the white bar with a close cross under the footer
// is. One page load per 10 s; stops at a 429. usage: node scripts/investigate-phone.mjs
import { chromium, devices } from 'playwright-core';
const b = await chromium.launch({ channel: 'chrome', headless: true });
const LIVE = 'https://momentseg.com';
const only = process.argv[2];
const runs = [
  ['pixel', devices['Pixel 7'], '/products/eclair'],
  ['iphone', devices['iPhone 13'], '/products/eclair'],
  ['desktop', { viewport: { width: 1440, height: 900 } }, '/products/eclair'],
];
for (const [name, opts, path] of runs.filter(([n]) => !only || only.split(',').includes(n))) {
  const ctx = await b.newContext(opts);
  await ctx.route(/kaspersky-labs/, (r) => r.abort());
  const p = await ctx.newPage();
  const net = [];
  const errors = [];
  p.on('response', (r) => { if (/paypal|wallets|accelerated|shop\.app|portable-wallets|apple-pay|google.*pay/i.test(r.url())) net.push(`${r.status()} ${r.url().split('?')[0].slice(0, 110)}`); });
  p.on('console', (m) => { if (/paypal|wallet|checkout|apple|pay/i.test(m.text())) errors.push(m.text().slice(0, 160)); });
  await p.waitForTimeout(10000);
  const r = await p.goto(LIVE + path, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log(name, 'STOP', r.status()); break; }
  await p.waitForTimeout(3000);
  await p.locator('.accelerated-checkout-block').first().scrollIntoViewIfNeeded().catch(() => {});
  await p.waitForTimeout(8000);
  const pay = await p.evaluate(() => {
    const box = document.querySelector('.accelerated-checkout-block');
    const deep = (n, d) => {
      const out = [];
      for (const c of [...(n.shadowRoot?.children || []), ...n.children]) {
        if (['STYLE', 'SCRIPT', 'TEMPLATE', 'path', 'svg'].includes(c.tagName)) continue;
        const q = c.getBoundingClientRect();
        out.push(`${'  '.repeat(d)}${c.tagName.toLowerCase()}${c.id ? '#' + c.id.slice(0, 30) : ''}.${String(c.className).slice(0, 60)} ${Math.round(q.width)}x${Math.round(q.height)} ${getComputedStyle(c).display}/${getComputedStyle(c).visibility}${c.tagName === 'BUTTON' || c.tagName === 'A' ? ' "' + c.textContent.trim().slice(0, 30) + '"' : ''}`);
        if (d < 7) out.push(...deep(c, d + 1));
      }
      return out;
    };
    return box ? deep(box, 0) : ['no .accelerated-checkout-block'];
  });
  if (name !== 'desktop') await p.screenshot({ path: `docs/arrow-shots/pay-${name}.png` });
  console.log(`== ${name} express checkout\n${pay.join('\n')}`);
  console.log('requests', JSON.stringify([...new Set(net)].slice(0, 14), null, 1), '\nconsole', JSON.stringify(errors.slice(0, 6)));
  if (name !== 'desktop') {
    await p.evaluate(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' }));
    await p.waitForTimeout(2500);
    const bar = await p.evaluate(() => {
      const hits = [];
      const walk = (root) => {
        for (const e of root.querySelectorAll('*')) {
          if (e.shadowRoot) walk(e.shadowRoot);
          const text = (e.textContent || '').trim();
          const label = e.getAttribute('aria-label') || '';
          if (!(e.matches('button, [role="button"], a, span, div') && (/^[×✕✖xX]$/.test(text) || /close|dismiss|إغلاق/i.test(label)))) continue;
          const q = e.getBoundingClientRect();
          if (!q.width || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) || q.top < -50 || q.top > innerHeight + 200) continue;
          const chain = [];
          for (let c = e; c && c !== document.documentElement; c = c.parentElement || c.getRootNode().host) {
            const s = getComputedStyle(c);
            chain.push(`${c.tagName.toLowerCase()}${c.id ? '#' + c.id : ''}.${String(c.className?.baseVal ?? c.className).slice(0, 70)} [${s.position} ${Math.round(c.getBoundingClientRect().width)}x${Math.round(c.getBoundingClientRect().height)} y${Math.round(c.getBoundingClientRect().y)}]`);
          }
          hits.push({ label, text: text.slice(0, 10), chain });
        }
      };
      walk(document);
      return { viewport: innerHeight, footerBottom: Math.round(document.querySelector('footer, .shopify-section-group-footer-group:last-of-type')?.getBoundingClientRect().bottom), hits };
    });
    console.log(`== ${name} bottom of page`, JSON.stringify(bar, null, 1));
    await p.screenshot({ path: `docs/arrow-shots/bottom-${name}.png` });
  }
  await ctx.close();
}
await b.close();
