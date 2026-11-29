// How far each family picture can be zoomed in its round frame before the circle cuts the subject: for every uploaded
// family-<handle>.webp, the distance from the centre to the farthest painted pixel (soft background and faint shadow
// ignored). usage: node scripts/measure-family-zoom.mjs <urls.json>
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const urls = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const b = await chromium.launch({ channel: 'chrome', headless: true });
const p = await b.newPage();
await p.goto('about:blank');
for (const [name, url] of Object.entries(urls)) {
  const r = await p.evaluate(async (url) => {
    const image = new Image();
    image.crossOrigin = 'anonymous';
    image.src = url;
    await image.decode();
    const size = 400;
    const c = Object.assign(document.createElement('canvas'), { width: size, height: size });
    const g = c.getContext('2d', { willReadFrequently: true });
    g.drawImage(image, 0, 0, size, size);
    const d = g.getImageData(0, 0, size, size).data;
    const at = (x, y) => [d[(y * size + x) * 4], d[(y * size + x) * 4 + 1], d[(y * size + x) * 4 + 2]];
    const edge = [];
    for (let i = 0; i < size; i += 4) edge.push(at(i, 2), at(i, size - 3), at(2, i), at(size - 3, i));
    const bg = [0, 1, 2].map((k) => edge.map((e) => e[k]).sort((a, b) => a - b)[edge.length >> 1]);
    const out = {};
    for (const [label, limit] of [['paint', 30], ['strong', 70]]) {
      const radii = []; let x0 = size, x1 = 0, y0 = size, y1 = 0;
      for (let y = 0; y < size; y += 1) for (let x = 0; x < size; x += 1) {
        const v = at(x, y);
        if (Math.abs(v[0] - bg[0]) + Math.abs(v[1] - bg[1]) + Math.abs(v[2] - bg[2]) <= limit) continue;
        radii.push(Math.hypot(x + 0.5 - size / 2, y + 0.5 - size / 2) / (size / 2));
        x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      }
      radii.sort((a, b) => a - b);
      const far = radii[Math.floor(radii.length * 0.998)] || 0;
      const cut = (scale) => +(100 * radii.filter((r) => r * scale > 1).length / radii.length).toFixed(2);
      out[label] = { farthest: +far.toFixed(2), maxZoom: +(1 / far).toFixed(2), cutPercentAt125: cut(1.25), width: +((x1 - x0) / size).toFixed(2), height: +((y1 - y0) / size).toFixed(2) };
    }
    return out;
  }, url);
  console.log(name.padEnd(30), JSON.stringify(r));
}
await b.close();
