// Live brand search (2026-11-29): every brand in both spellings, on the English and the Arabic site. For each search:
// the number of results and which of the first page's products (up to 24) really are that brand's. One page every 6 s;
// stops at a refusal. Read-only. Resumes: searches already in the output file are skipped.
// usage: node scripts/test-brand-search.mjs   -> data/products/brand-search.json
import { chromium } from 'playwright-core';
import fs from 'node:fs';
// optional: an output file and the brands to test, e.g. data/products/brand-search-faan.json FAAN
const OUT = process.argv[2] || 'data/products/brand-search.json';
const ONLY = process.argv.slice(3);
export const BRANDS = [
  ['LATTAFA', 'لطافة'], ['LATTAFA PRIDE', 'لطافة برايد'], ['KHADLAJ', 'خدلج'], ['RASASI PERFUMES', 'الرصاصي', 'Rasasi'], ['NABEEL PERFUMES', 'نبيل', 'Nabeel'],
  ['ASSAF', 'عساف'], ['AFNAN', 'أفنان'], ['ARMAF', 'أرماف'], ['ZIMAYA', 'زيمايا'], ['IBRAQ', 'إبراق'], ['LE FALCONE', 'لو فالكون'],
  ['ALMAS PERFUMES', 'ألماس', 'Almas'], ['FAAN', 'فان'], ['LE BONHEUR', 'لو بونور'], ['ARABIYAT SUGAR', 'عربيات شوجر'], ['Dkhoon Emirates', 'دخون الإمارات'],
  ['ASDAF', 'أصداف'], ['JEAN ANTOINE', 'جان أنطوان'], ['MAISON ALHAMBRA', 'ميزون الحمراء'], ['AJMAL', 'أجمل'], ['Al Ezz for Oud', 'العز للعود'],
  ['BANAFA FOR OUD', 'بنافع للعود'], ['LAVERNE', 'لافيرن'], ['French Avenue', 'فرنش أفينيو'], ['Maison Asrar', 'ميزون أسرار'],
  ['Arabiyat Prestige', 'عربيات بريستيج'], ['GULF ORCHID', 'جلف أوركيد'], ['SAINTE VALERE', 'سانت فاليري'], ['AMARAH PERFUMES', 'أمارة', 'Amarah'], ['NASEEM', 'نسيم'],
];
const done = fs.existsSync(OUT) ? JSON.parse(fs.readFileSync(OUT, 'utf8')) : [];
const latin = (b) => b[2] || b[0].replace(/\w\S*/g, (w) => w[0].toUpperCase() + w.slice(1).toLowerCase());
const searches = [];
for (const brand of BRANDS.filter((b) => !ONLY.length || ONLY.includes(b[0]))) for (const site of ['en', 'ar']) for (const [spelling, term] of [['latin', latin(brand)], ['arabic', brand[1]]]) searches.push({ brand: brand[0], site, spelling, term });
const todo = searches.filter((s) => !done.some((d) => d.brand === s.brand && d.site === s.site && d.spelling === s.spelling));
console.log('to run', todo.length, 'of', searches.length);
const b = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
await ctx.route(/kaspersky-labs|monorail|\.(png|jpe?g|webp|gif|mp4|woff2?)(\?|$)/, (r) => r.abort());
const p = await ctx.newPage();
for (const s of todo) {
  await p.waitForTimeout(6000);
  const url = `https://momentseg.com${s.site === 'ar' ? '/ar' : ''}/search?q=${encodeURIComponent(s.term)}&type=product&options%5Bprefix%5D=last&pb=0`;
  // one more try after a pause when a page does not answer in time (a refusal stops the run)
  const open = () => p.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  const r = await open().catch(async () => { await p.waitForTimeout(30000); return open(); });
  if (r.status() !== 200) { console.log('STOP', r.status(), s.term); break; }
  await p.waitForTimeout(1500);
  const found = await p.evaluate(() => {
    const main = document.querySelector('main');
    const western = main.innerText.replace(/[٠-٩]/g, (d) => '٠١٢٣٤٥٦٧٨٩'.indexOf(d));
    const count = western.match(/(\d+)\s*(items?|results?|منتج|منتجات|نتيجة|نتائج|عنصر|عناصر)/i);
    // a search with nothing found still lists products below the message: they are not results
    if (/No results found|لا توجد نتائج/i.test(main.innerText)) return { total: 0, handles: [] };
    const handles = [...main.querySelectorAll('product-card')].map((c) => c.querySelector('a[href*="/products/"]')?.getAttribute('href').split('/products/')[1].split(/[?#]/)[0]).filter(Boolean);
    return { total: handles.length ? (count ? Number(count[1]) : null) : 0, handles: handles.map(decodeURIComponent) };
  });
  done.push({ ...s, ...found });
  fs.writeFileSync(OUT, JSON.stringify(done, null, 1));
  console.log(s.site, s.term, found.total, found.handles.length);
}
await b.close();
console.log('finished', done.length, 'of', searches.length);
