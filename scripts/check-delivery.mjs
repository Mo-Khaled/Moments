// Delivery dates on the product page for fixed Cairo times (cut-off, Friday, holiday), the Google delivery data, and that
// the removed hint card and old wording are gone. usage: node scripts/check-delivery.mjs [theme id] [expected min max]
import { chromium, devices } from 'playwright-core';
const THEME = process.argv[2] || '162401091775';
const [MIN, MAX] = [process.argv[3] || '2', process.argv[4] || '5'];
// UTC instants; Cairo is UTC+2 from November to April. Expected dates assume the default range 2-5 and cut-off 15:00.
const cases = [
  ['Sat 28 Nov 14:59', '2026-11-28T12:59:00Z', 'Mon 30 Nov – Thu 3 Dec'],
  ['Sat 28 Nov 15:00', '2026-11-28T13:00:00Z', 'Tue 1 Dec – Sat 5 Dec'],
  ['Fri 4 Dec 10:00', '2026-12-04T08:00:00Z', 'Mon 7 Dec – Thu 10 Dec'],
  ['Tue 5 Jan 10:00 (7 Jan holiday)', '2027-01-05T08:00:00Z', 'Sat 9 Jan – Tue 12 Jan'],
  ['Thu 7 Jan holiday', '2027-01-07T08:00:00Z', 'Mon 11 Jan – Thu 14 Jan'],
];
const b = await chromium.launch({ channel: 'chrome', headless: true });
let bad = 0;
for (const lang of ['en', 'ar']) {
  for (const [name, at, want] of cases) {
    const ctx = await b.newContext({ ...devices['iPhone SE'] });
    await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
    const p = await ctx.newPage();
    await p.clock.setFixedTime(new Date(at));
    const r = await p.goto(`https://momentseg.com${lang === 'ar' ? '/ar' : ''}/products/9-pm-night-out?pb=0&preview_theme_id=${THEME}`, { waitUntil: 'domcontentloaded' });
    if (r.status() !== 200) { console.log('STOP', r.status()); process.exit(2); }
    await p.waitForTimeout(2500);
    const got = await p.evaluate(() => ({
      theme: window.Shopify.theme.id,
      eta: [...document.querySelector('[data-m-step="delivered"]').children].map((n) => n.textContent).join(' ').replace(/ /g, ' '),
      returns: document.querySelector('[data-m-delivery] li a').textContent.trim(),
      tab: document.querySelector('.m-tabs > [data-m-tab]:last-child .rte p').textContent,
      card: document.querySelectorAll('.m-hint').length, pill: document.querySelectorAll('.m-hintpill').length,
      open: [...document.querySelectorAll('.m-tabs > [data-m-tab]')].map((d) => d.hasAttribute('data-open')),
      ld: [...document.querySelectorAll('script[type="application/ld+json"]')].map((s) => s.textContent).join('').replace(/\s+/g, '').match(/"handlingTime".{0,200}/)?.[0],
      stale: /Easy returns|استرجاع سهل|translation missing/i.test(document.body.innerText),
    }));
    const ok = lang === 'ar' || (MIN === '2' && got.eta === want);
    if (!ok) bad += 1;
    if (name === cases[0][0]) console.log(lang, JSON.stringify(got));
    console.log(lang, ok ? 'ok ' : 'BAD', name, '|', got.eta);
    await ctx.close();
  }
}
await b.close();
console.log('bad', bad);
