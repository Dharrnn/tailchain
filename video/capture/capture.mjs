// Captures the real TailChain page for the demo video (cut 2): element stills at 2x/3x and one screencast.
// Usage (from video/):  node capture/capture.mjs [baseUrl]
//   baseUrl defaults to http://127.0.0.1:8940/web/ ; serve the repo root first:
//   python3 -m http.server 8940 --bind 127.0.0.1 --directory ..
//   ONLY=oh,twin,hood,pair re-captures just those parts (default: all).
// Needs playwright-core (npm i in video/) and a Chromium: CHROME=<path> or Playwright's cached chromium.
// Each context is a fresh profile, so OPFS starts clean. Writes fixed filenames into assets/capture/.
import { chromium } from 'playwright-core';
import { mkdirSync, writeFileSync, readFileSync, rmSync, readdirSync, existsSync, symlinkSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { join } from 'node:path';
import { homedir } from 'node:os';

const BASE = process.argv[2] || 'http://127.0.0.1:8940/web/';
const OUT = 'assets/capture';
const BUST = `v=${Date.now()}`;
const ONLY = (process.env.ONLY || 'oh,twin,hood,pair').split(',');
const want = (k) => ONLY.includes(k);
const CACHED = join(homedir(), 'Library/Caches/ms-playwright');
function findChrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const dir = existsSync(CACHED) ? readdirSync(CACHED).filter((d) => /^chromium-\d+$/.test(d)).sort().pop() : null;
  if (!dir) throw new Error('no Chromium: set CHROME=<path to a Chrome binary>');
  return join(CACHED, dir, 'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
}
mkdirSync(OUT, { recursive: true });
const log = (...a) => console.log('[capture]', ...a);

async function context(browser, dsf = 2, viewport = { width: 1920, height: 1080 }) {
  const ctx = await browser.newContext({ viewport, deviceScaleFactor: dsf });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => log('pageerror', e.message));
  return { ctx, page };
}
async function open(page, query, hash = '') {
  await page.goto(`${BASE}?${query}&${BUST}${hash}`);
  await waitFull(page);
}
// The whole graph is loaded when the load line is done and names the leg count.
async function waitFull(page) {
  await page.waitForFunction(() => {
    const l = document.querySelector('#loadline');
    return l && l.classList.contains('done') && /legs/.test(l.textContent);
  }, null, { timeout: 240000 });
  await page.waitForFunction(() => !document.querySelector('#answer')?.classList.contains('pending'), null, { timeout: 60000 });
  await page.waitForFunction(() => document.querySelector('#cx-svg svg'), null, { timeout: 60000 }).catch(() => log('no graph card svg'));
  await page.waitForTimeout(2000);
  log('full graph:', (await page.textContent('#loadline')).replace(/\s+/g, ' ').trim());
}
// element stills: the sticky page header would otherwise sit on top of the element
async function unstick(page) { await page.addStyleTag({ content: 'header.bar{position:static !important}' }); }
async function shot(page, sel, name) {
  await unstick(page);
  const el = page.locator(sel).first();
  await el.scrollIntoViewIfNeeded();
  await page.waitForTimeout(500);
  await el.screenshot({ path: join(OUT, name), animations: 'disabled' });
  log('wrote', name);
}
// a still of the answer card from the top of one element to the bottom of another
async function span(page, topSel, bottomSel, name, pad = 24) {
  const top = page.locator(topSel).first();
  await top.scrollIntoViewIfNeeded();
  const y0 = (await top.boundingBox()).y + (await page.evaluate(() => window.scrollY));
  await page.evaluate((y) => window.scrollTo(0, y - 80), y0);
  await page.waitForTimeout(600);
  const a = await top.boundingBox();
  const b = await page.locator(bottomSel).first().boundingBox();
  const box = await page.locator('#answer').boundingBox();
  const clip = { x: box.x, y: a.y - pad, width: box.width, height: b.y + b.height - a.y + 2 * pad };
  await page.screenshot({ path: join(OUT, name), clip });
  log('wrote', name, Math.round(clip.width), 'x', Math.round(clip.height), 'css');
}
async function text(page, sel) { return (await page.locator(sel).first().textContent())?.replace(/\s+/g, ' ').trim(); }

// A CDP screencast, re-timed to constant 30 fps with every frame a keyframe (safe to seek).
async function screencast(page, name, act) {
  const cdp = await page.context().newCDPSession(page);
  const dir = join(OUT, `${name}-frames`);
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  const frames = [];
  const marks = [];
  cdp.on('Page.screencastFrame', async (f) => {
    const file = join(dir, `${String(frames.length).padStart(5, '0')}.jpg`);
    writeFileSync(file, Buffer.from(f.data, 'base64'));
    frames.push({ file, t: Date.now() / 1000 });   // receipt time, the same clock as t0/t1 and the marks
    await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 95, maxWidth: 2880, maxHeight: 1620, everyNthFrame: 1 });
  const t0 = Date.now() / 1000;
  const mark = (label) => marks.push({ label, t: +(Date.now() / 1000 - t0).toFixed(2) });
  await act(mark);
  const t1 = Date.now() / 1000;
  await cdp.send('Page.stopScreencast');
  await page.waitForTimeout(300);
  // constant 30 fps: output frame k shows the newest screencast frame received at or before k/30 s
  const seq = join(dir, 'seq');
  mkdirSync(seq, { recursive: true });
  const n = Math.ceil((t1 - t0) * 30);
  let j = 0;
  for (let k = 0; k < n; k++) {
    const t = t0 + k / 30;
    while (j + 1 < frames.length && frames[j + 1].t <= t) j++;
    symlinkSync(frames[j].file.split('/').pop().replace(/^/, '../'), join(seq, `${String(k).padStart(5, '0')}.jpg`));
  }
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '30', '-i', join(seq, '%05d.jpg'),
    '-vf', 'scale=2880:1620:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
    '-g', '1', '-movflags', '+faststart', join(OUT, `${name}.mp4`)]);
  rmSync(dir, { recursive: true, force: true });
  writeFileSync(join(OUT, `${name}.marks.json`), JSON.stringify(marks, null, 1));
  log('wrote', `${name}.mp4`, `${frames.length} frames over ${(t1 - t0).toFixed(1)} s`, JSON.stringify(marks));
}

const browser = await chromium.launch({ executablePath: findChrome(), headless: true });
const factsPath = join(OUT, 'facts.json');
const facts = existsSync(factsPath) ? JSON.parse(readFileSync(factsPath, 'utf8')) : {};
try {
  // 1. OH5376: the answer with its graph card, the top of the page, what happens next
  if (want('oh')) {
    const { ctx, page } = await context(browser, 2);
    await open(page, 'flight=OH5376&date=2026-09-21');
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(600);
    await page.screenshot({ path: join(OUT, 'oh-top.png') });
    log('wrote oh-top.png');
    facts.badge = await text(page, '#livebadge');
    facts.loadline = await text(page, '#loadline');
    facts.ohAnswer = await text(page, '#answer');
    await span(page, '#answer .cbadge', '#cx', 'oh-answer.png');
    await shot(page, '#cx', 'oh-cx.png');
    // what happens next: the forward panel, then the hub-bank card
    await page.locator('#next').scrollIntoViewIfNeeded();
    await page.waitForFunction(() => /\d/.test(document.querySelector('#next .ncard[data-v=bank] .nn')?.textContent || ''), null, { timeout: 60000 });
    const fwd = page.locator('#next .ncard[data-v=fwd]');
    if ((await fwd.getAttribute('aria-pressed')) !== 'true') await fwd.click();
    await page.waitForTimeout(1500);
    await shot(page, '#next', 'next-fwd.png');
    facts.nextCards = await text(page, '#next .nx-cards');
    await page.click('#next .ncard[data-v=bank]');
    await page.waitForTimeout(1800);
    await shot(page, '#next', 'next-bank.png');
    facts.nextBank = (await text(page, '#nx-panel'))?.slice(0, 900);
    await ctx.close();
  }
  // 2. the twin and the ticket number, as one screencast at 1.5x: DL1018, then AA5376
  if (want('twin')) {
    const { ctx, page } = await context(browser, 1.5);
    await open(page, 'flight=OH5376&date=2026-09-21');
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(800);
    const lookup = async (mark, flight, date) => {
      await page.click('#flight', { clickCount: 3 });
      await page.keyboard.press('Backspace');
      await page.waitForTimeout(200);
      mark(`type ${flight}`);
      await page.keyboard.type(flight, { delay: 120 });
      await page.waitForTimeout(250);
      await page.selectOption('#date', date);
      await page.waitForTimeout(350);
      mark(`click ${flight}`);
      await page.click('#lookup button[type=submit]');
      await page.waitForFunction((f) => (document.querySelector('#answer')?.textContent || '').includes(f) && !document.querySelector('#answer').classList.contains('pending'), flight, { timeout: 30000 });
      mark(`answer ${flight}`);
    };
    await screencast(page, 'twin', async (mark) => {
      await page.waitForTimeout(600);
      await lookup(mark, 'DL1018', '2026-09-20');
      await page.waitForTimeout(4200);
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
      await page.waitForTimeout(300);
      await lookup(mark, 'AA5376', '2026-09-21');
      await page.waitForTimeout(4500);
    });
    facts.aaAnswer = (await text(page, '#answer'))?.slice(0, 400);
    await ctx.close();
  }
  // 3. Under the hood: the blast-radius map
  if (want('hood')) {
    const { ctx, page } = await context(browser, 2);
    await open(page, 'flight=OH5376&date=2026-09-21', '#hood');
    await page.click('a[data-sec=hood]').catch(() => {});
    await page.waitForFunction(() => /85/.test(document.querySelector('#hood-blast')?.textContent || '') && document.querySelector('#hood-blast svg'), null, { timeout: 90000 });
    await page.waitForTimeout(2500);
    await shot(page, '#hood-blast', 'blast.png');
    facts.blast = (await text(page, '#hood-blast'))?.slice(0, 900);
    await ctx.close();
  }
  // 4. the page's two cards and the graph card at 3x, for the poster
  if (want('pair')) {
    const { ctx, page } = await context(browser, 3);
    await open(page, 'flight=OH5376&date=2026-09-21');
    await shot(page, '#pair', 'pair.png');
    await shot(page, '#cx', 'oh-cx-3x.png');
    await ctx.close();
  }
} finally {
  await browser.close();
}
writeFileSync(factsPath, JSON.stringify(facts, null, 1));
log('facts.json written');
