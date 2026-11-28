// Walk Arabic URLs and record, per page, every shown or hidden text and text attribute that holds Latin letters, Western
// digits inside Arabic text, or Arabic digits inside English text; plus title and social meta. Read-only, paced; one
// long pause on HTTP 429, a second 429 stops the run. Already saved pages are skipped, so a stopped run resumes.
// usage: node scripts/walk-arabic.mjs <urls.txt> <outdir> [preview theme id]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const [list, out, theme] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const urls = fs.readFileSync(list, 'utf8').split(/\r?\n/).filter(Boolean);
const b = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await b.newContext({ ...devices['iPhone SE'] });
await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
const p = await ctx.newPage();
const grab = () => p.evaluate(() => {
  const items = [];
  const AR = /[؀-ۿ]/, LAT = /[A-Za-z]{2,}/;
  const kind = (t) => [LAT.test(t) && 'latin', AR.test(t) && /[0-9]/.test(t) && 'western-digits', !AR.test(t) && LAT.test(t) && /[٠-٩]/.test(t) && 'arabic-digits-in-english'].filter(Boolean);
  const where = (el) => {
    const s = el.closest('.shopify-section, dialog, [id^="shopify-section"]');
    const c = el.closest('[class]');
    return `${s?.id || ''}|${c ? c.tagName.toLowerCase() + '.' + String(c.getAttribute('class')).split(/\s+/)[0] : ''}`;
  };
  const shown = (el) => !!el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden';
  const add = (text, el, attr) => {
    const t = text.replace(/\s+/g, ' ').trim();
    const k = kind(t);
    if (t && k.length) items.push({ t, k, w: where(el), v: shown(el), a: attr || '' });
  };
  const roots = [document.body, ...[...document.querySelectorAll('template')].map((x) => x.content)];
  for (const root of roots) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const n = walker.currentNode, el = n.parentElement;
      if (!el || el.closest('script,style,noscript,svg,code,#shopify-block-judgeme, #preview-bar-iframe')) continue;
      add(n.nodeValue, el);
    }
    for (const el of root.querySelectorAll('[aria-label],[alt],[title],[placeholder],input[type=submit][value],input[type=button][value],[data-text],[data-label]')) {
      if (el.closest('svg')) continue;
      for (const a of ['aria-label', 'alt', 'title', 'placeholder', 'value', 'data-text', 'data-label']) if (el.hasAttribute(a) && (a !== 'value' || /submit|button/.test(el.type))) add(el.getAttribute(a), el, a);
    }
  }
  const meta = { title: document.title };
  for (const m of document.querySelectorAll('meta[name="description"],meta[property^="og:"],meta[name^="twitter:"]')) meta[m.getAttribute('name') || m.getAttribute('property')] = m.content;
  return { theme: window.Shopify?.theme?.id, lang: document.documentElement.lang, dir: document.documentElement.dir, h1: document.querySelector('h1')?.textContent.trim(), overflow: document.documentElement.scrollWidth - innerWidth, items, meta };
});
let limited = 0, done = 0;
for (const url of urls) {
  const name = url.replace(/^https?:\/\/[^/]+/, '').replace(/[^a-z0-9]+/gi, '_') || 'root';
  const file = `${out}/${name}.json`;
  if (fs.existsSync(file)) continue;
  const full = theme ? `${url}${url.includes('?') ? '&' : '?'}preview_theme_id=${theme}&pb=0` : url;
  let r;
  try { r = await p.goto(full, { waitUntil: 'domcontentloaded', timeout: 45000 }); } catch (e) { console.log('ERR', url, e.message.split('\n')[0]); continue; }
  if (r.status() === 429) {
    if (++limited > 1) { console.log('STOP second 429 at', url); break; }
    console.log('429, pausing 3 minutes at', url);
    await p.waitForTimeout(180000);
    r = await p.goto(full, { waitUntil: 'domcontentloaded', timeout: 45000 });
    if (r.status() === 429) { console.log('STOP second 429 at', url); break; }
  }
  await p.waitForTimeout(2500);
  for (let y = 0; y < 5000; y += 900) { await p.mouse.wheel(0, 900); await p.waitForTimeout(200); }
  await p.waitForTimeout(600);
  const data = await grab();
  fs.writeFileSync(file, JSON.stringify({ url, status: r.status(), final: p.url(), ...data }));
  console.log(++done, r.status(), url, data.items.length);
  await p.waitForTimeout(3500);
}
await b.close();
console.log('finished', done);
