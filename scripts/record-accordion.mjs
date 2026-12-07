// Records opening "Description" while "Scent story" is open, on a phone: live (the old accordion) and a preview theme,
// side by side in one GIF (frames written here, assembled by scripts/make-gif.py). On the live load it also totals what
// Judge.me downloads and which layout shifts happen. Two page loads. usage: node scripts/record-accordion.mjs [theme id]
import { chromium, devices } from 'playwright-core';
import fs from 'node:fs';
const THEME = process.argv[2] || '162986098879';
const OUT = 'Claude outputs/step1/gif';
const b = await chromium.launch({ channel: 'chrome', headless: true });
for (const [name, query] of [['before', ''], ['after', `&preview_theme_id=${THEME}`]]) {
  fs.rmSync(`${OUT}/${name}`, { recursive: true, force: true });
  fs.mkdirSync(`${OUT}/${name}`, { recursive: true });
  const ctx = await b.newContext({ ...devices['iPhone SE'], deviceScaleFactor: 1 });
  await ctx.route(/kaspersky-labs|shopifysvc|monorail/, (r) => r.abort());
  const p = await ctx.newPage();
  const cdp = await ctx.newCDPSession(p);
  const urls = new Map();
  const sizes = new Map();
  await cdp.send('Network.enable');
  cdp.on('Network.requestWillBeSent', (e) => urls.set(e.requestId, e.request.url));
  cdp.on('Network.loadingFinished', (e) => sizes.set(e.requestId, e.encodedDataLength));
  await p.addInitScript(() => { window.__shifts = []; new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__shifts.push({ v: +e.value.toFixed(4), at: Math.round(e.startTime), src: (e.sources || []).map((s) => String(s.node?.className || s.node?.nodeName)).join().slice(0, 90) }); }).observe({ type: 'layout-shift', buffered: true }); });
  await new Promise((r) => setTimeout(r, 9000));
  const r = await p.goto(`https://momentseg.com/products/9-pm-night-out?pb=0${query}`, { waitUntil: 'load' });
  if (r.status() !== 200) { console.log('STOP', r.status()); process.exit(2); }
  await p.waitForTimeout(8000);
  if (name === 'before') {
    for (let y = 0; y < 6000; y += 500) { await p.mouse.wheel(0, 500); await p.waitForTimeout(300); }
    await p.waitForTimeout(4000);
    const judge = [...urls].filter(([, u]) => /judge\.?me|jdgm/i.test(u)).map(([id, u]) => ({ u: u.split('?')[0].split('/').pop(), bytes: sizes.get(id) || 0 }));
    console.log('live theme', await p.evaluate(() => window.Shopify.theme.id), '| Judge.me requests', judge.length, 'transferred KB', Math.round(judge.reduce((s, x) => s + x.bytes, 0) / 1024));
    console.log(judge.sort((a, c) => c.bytes - a.bytes).slice(0, 6));
    console.log('layout shifts on live', await p.evaluate(() => window.__shifts));
    await p.evaluate(() => scrollTo({ top: 0, behavior: 'instant' }));
    await p.waitForTimeout(1500);
  }
  // the same start on both: the Description heading 300 px down the screen, clear of the header and the sticky bar
  const heading = name === 'before' ? p.locator('summary', { hasText: 'Description' }).first() : p.locator('.m-tabs h2 button', { hasText: 'Description' });
  await heading.evaluate((el) => window.scrollBy({ top: el.getBoundingClientRect().top - 300, behavior: 'instant' }));
  await p.waitForTimeout(1200);
  const frames = [];
  cdp.on('Page.screencastFrame', async (f) => { frames.push(f); await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); });
  await cdp.send('Page.startScreencast', { format: 'png', everyNthFrame: 1 });
  // a mark that follows the finger's spot, so a jump is visible
  await heading.evaluate((el) => { const m = document.createElement('div'); const box = el.getBoundingClientRect(); m.style.cssText = `position:fixed;left:50%;top:${box.top + box.height / 2}px;width:28px;height:28px;margin:-14px;border-radius:50%;background:rgba(184,62,107,.45);border:2px solid #b83e6b;z-index:2147483647;pointer-events:none`; document.body.append(m); });
  await p.waitForTimeout(700);
  const before = await heading.evaluate((el) => el.getBoundingClientRect().top);
  // pressed from the page itself: a test click would first scroll the page to suit itself
  await heading.evaluate((el) => el.click());
  await p.waitForTimeout(1500);
  const after = await heading.evaluate((el) => el.getBoundingClientRect().top);
  await cdp.send('Page.stopScreencast');
  frames.forEach((f, i) => fs.writeFileSync(`${OUT}/${name}/${String(i).padStart(4, '0')}_${Math.round(f.metadata.timestamp * 1000)}.png`, Buffer.from(f.data, 'base64')));
  console.log(name, 'frames', frames.length, '| heading moved', Math.round(after - before), 'px');
  await ctx.close();
}
await b.close();
