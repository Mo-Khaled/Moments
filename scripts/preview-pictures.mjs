// A contact sheet of the uploaded pictures as the page frames them (round), with their names: notes next to two older
// theme note pictures for comparison, then the families and moments. Reads data/products/picture-files.json.
// usage: node scripts/preview-pictures.mjs
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = 'docs/review-shots/pictures';
fs.mkdirSync(OUT, { recursive: true });
const found = JSON.parse(fs.readFileSync('data/products/picture-files.json', 'utf8')).found;
const local = (n) => `data:image/webp;base64,${fs.readFileSync(`assets/${n}`).toString('base64')}`;
const cell = (name, url, scale = 1) => `<figure><div><img src="${url}" style="transform:scale(${scale})"></div><figcaption>${name}</figcaption></figure>`;
const page = (cells, columns) => `<body style="margin:12px;background:#FCFCFA;font:13px sans-serif;display:grid;grid-template-columns:repeat(${columns},150px);gap:10px 14px">
<style>figure{margin:0;text-align:center}div{width:140px;height:140px;margin:auto;border-radius:50%;overflow:hidden;border:1px solid #D9C9D3;background:#fff}img{width:100%;height:100%;object-fit:cover}</style>${cells.join('')}</body>`;
const names = Object.keys(found);
const b = await chromium.launch({ channel: 'chrome', headless: true });
const p = await b.newPage({ viewport: { width: 1340, height: 900 } });
const sheets = {
  notes: [cell('OLD note-rose', local('note-rose-512.webp')), cell('OLD note-lemon', local('note-lemon-512.webp')),
    ...names.filter((n) => n.startsWith('note-')).sort().map((n) => cell(n.slice(5), found[n].url))],
  'families-moments': [...names.filter((n) => !n.startsWith('note-')).sort().map((n) => cell(n, found[n].url))],
};
for (const [sheet, cells] of Object.entries(sheets)) {
  await p.setContent(page(cells, 8), { waitUntil: 'networkidle', timeout: 120000 });
  await p.screenshot({ path: `${OUT}/${sheet}.png`, fullPage: true });
}
await b.close();
console.log('ok');
