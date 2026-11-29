// Live: the six moment names on the home page and each moment page, Arabic and English. One load per 9 s.
import { chromium } from 'playwright-core';
const b = await chromium.launch({ channel: 'chrome', headless: true });
const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
await ctx.route(/kaspersky-labs|monorail/, (r) => r.abort());
const p = await ctx.newPage();
const AR = ['لحظات فريش', 'لحظات الشتاء', 'لحظات حب', 'لحظات سهر', 'لحظات تهادي', 'لحظات لنفسك'];
const EN = ['Fresh Moments', 'Winter Moments', 'Love Moments', 'Night Moments', 'Gift Moments', 'Self-Care Moments'];
const paths = ['/ar', '/', ...['fresh', 'winter', 'love', 'night', 'gift', 'self-care'].map((h) => `/ar/collections/${h}-moment`), '/collections/fresh-moment'];
for (const path of paths) {
  await p.waitForTimeout(9000);
  const r = await p.goto(`https://momentseg.com${path}?pb=0&preview_theme_id=162553200831`, { waitUntil: 'load', timeout: 60000 });
  if (r.status() !== 200) { console.log('STOP', r.status(), path); break; }
  await p.waitForTimeout(2000);
  const names = path.startsWith('/ar') ? AR : EN;
  console.log(path, JSON.stringify(await p.evaluate((names) => ({ h1: document.querySelector('h1')?.textContent.trim(), crumb: [...document.querySelectorAll('.breadcrumb li')].map((l) => l.textContent.trim()).join(' > '), title: document.title.slice(0, 50), present: names.filter((n) => document.body.innerText.includes(n) || document.body.textContent.includes(n)).length,
    old: [...new Set(document.body.textContent.match(/لحظات (منعشة|الحب|المساء|الهدايا|العناية)[^<\n]{0,20}/g) || [])] }), names)));
}
await b.close();
