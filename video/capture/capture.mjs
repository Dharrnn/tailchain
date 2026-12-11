// Captures the real TailChain page for the demo video: element stills at 2x and one screencast of a lookup.
// Usage (from video/):  node capture/capture.mjs [baseUrl]
//   baseUrl defaults to http://127.0.0.1:8940/web/ ; serve the repo root first:
//   python3 -m http.server 8940 --bind 127.0.0.1 --directory ..
// Needs playwright-core (npm i in video/) and a Chromium: CHROME=<path> or Playwright's cached chromium.
// Writes fixed filenames into assets/capture/ so a re-capture is this one command plus a render.
import { chromium } from 'playwright-core';
import { mkdirSync, writeFileSync, readFileSync, rmSync, readdirSync, existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { join } from 'node:path';
import { homedir } from 'node:os';

const BASE = process.argv[2] || 'http://127.0.0.1:8940/web/';
const OUT = 'assets/capture';
const BUST = `v=${Date.now()}`;
const CACHED = join(homedir(), 'Library/Caches/ms-playwright');
function findChrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const dir = existsSync(CACHED) ? readdirSync(CACHED).filter((d) => /^chromium-\d+$/.test(d)).sort().pop() : null;
  if (!dir) throw new Error('no Chromium: set CHROME=<path to a Chrome binary>');
  return join(CACHED, dir, 'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
}
mkdirSync(OUT, { recursive: true });
const log = (...a) => console.log('[capture]', ...a);

async function openPage(browser, query, dsf = 2) {
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: dsf, reducedMotion: 'no-preference' });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => log('pageerror', e.message));
  await page.goto(`${BASE}?${query}&${BUST}`);
  await waitFull(page);
  return { ctx, page };
}
// The whole graph is loaded when the load line is done and names the leg count.
async function waitFull(page) {
  await page.waitForFunction(() => {
    const l = document.querySelector('#loadline');
    return l && l.classList.contains('done') && /legs/.test(l.textContent);
  }, null, { timeout: 240000 });
  await page.waitForFunction(() => !document.querySelector('#answer')?.classList.contains('pending'), null, { timeout: 60000 });
  await page.waitForTimeout(1500);
  log('full graph:', (await page.textContent('#loadline')).trim());
}
async function shot(page, sel, name) {
  const el = page.locator(sel).first();
  await el.scrollIntoViewIfNeeded();
  await page.waitForTimeout(400);
  await el.screenshot({ path: join(OUT, name), animations: 'disabled' });
  log('wrote', name);
}
async function text(page, sel) { return (await page.locator(sel).first().textContent())?.replace(/\s+/g, ' ').trim(); }

// A CDP screencast, re-timed to constant 30 fps with every frame a keyframe (safe to seek).
async function screencast(page, name, act) {
  const cdp = await page.context().newCDPSession(page);
  const dir = join(OUT, `${name}-frames`);
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  const frames = [];
  cdp.on('Page.screencastFrame', async (f) => {
    const file = join(dir, `${String(frames.length).padStart(5, '0')}.jpg`);
    writeFileSync(file, Buffer.from(f.data, 'base64'));
    frames.push({ file, t: f.metadata.timestamp });
    await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 95, maxWidth: 2880, maxHeight: 1620, everyNthFrame: 1 });
  const t0 = Date.now() / 1000;
  await act();
  const t1 = Date.now() / 1000;
  await cdp.send('Page.stopScreencast');
  await page.waitForTimeout(300);
  // concat list: each frame holds until the next; the first starts at t0, the last holds to t1
  const lines = [];
  frames.forEach((fr, i) => {
    const start = i === 0 ? t0 : fr.t;
    const end = i + 1 < frames.length ? frames[i + 1].t : t1;
    lines.push(`file '${fr.file.split('/').pop()}'`, `duration ${Math.max(0.001, end - start).toFixed(4)}`);
  });
  lines.push(`file '${frames[frames.length - 1].file.split('/').pop()}'`);
  writeFileSync(join(dir, 'list.txt'), lines.join('\n'));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', join(dir, 'list.txt'),
    '-vf', 'fps=30,scale=2880:1620:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
    '-g', '1', '-movflags', '+faststart', join(OUT, `${name}.mp4`)]);
  rmSync(dir, { recursive: true, force: true });
  log('wrote', `${name}.mp4`, `${frames.length} frames over ${(t1 - t0).toFixed(1)} s`);
}

// ONLY=oh,lookup,dl,narrow re-captures just those parts (default: all)
const ONLY = (process.env.ONLY || 'oh,lookup,dl,narrow').split(',');
const want = (k) => ONLY.includes(k);
const browser = await chromium.launch({ executablePath: findChrome(), headless: true });
const factsPath = join(OUT, 'facts.json');
const facts = existsSync(factsPath) ? JSON.parse(readFileSync(factsPath, 'utf8')) : {};
try {
  // 1. OH5376, the story's flight
  if (want('oh')) {
    const { ctx, page } = await openPage(browser, 'flight=OH5376&date=2026-09-21');
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(400);
    await page.screenshot({ path: join(OUT, 'oh-top.png') });
    log('wrote oh-top.png');
    facts.badge = await text(page, '#livebadge');
    facts.loadline = await text(page, '#loadline');
    facts.ohAnswer = await text(page, '#answer');
    await shot(page, '#answer', 'oh-answer.png');
    await shot(page, '#chainwrap', 'oh-chain.png');
    if (await page.locator('#dir').isVisible()) await shot(page, '#dir', 'oh-dir.png');
    await shot(page, '#dir .summary', 'oh-summary.png');
    facts.ohSummary = await text(page, '#dir .summary');
    // the graph view
    await page.click('#graphbtn');
    await page.waitForTimeout(1500);
    await shot(page, '#graph', 'oh-graph.png');
    await page.click('#graphbtn');
    await page.waitForTimeout(500);
    // the Cypher sheet, after its PROFILE has run
    await page.waitForFunction(() => /ms/.test(document.querySelector('#cypher')?.textContent || ''), null, { timeout: 30000 }).catch(() => {});
    await page.click('#cypher');
    await page.waitForTimeout(2500);
    await page.screenshot({ path: join(OUT, 'sheet.png') });
    log('wrote sheet.png');
    facts.sheet = (await text(page, '#sheet'))?.slice(0, 1200);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(500);

    await ctx.close();
  }
  // the DL1018 lookup, as a screencast at 1.5x
  if (want('lookup')) {
    const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1.5 });
    const page = await ctx.newPage();
    await page.goto(`${BASE}?flight=OH5376&date=2026-09-21&${BUST}`);
    await waitFull(page);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(600);
    await screencast(page, 'lookup-dl1018', async () => {
      await page.waitForTimeout(700);
      await page.click('#flight', { clickCount: 3 });
      await page.waitForTimeout(250);
      await page.keyboard.press('Backspace');
      await page.waitForTimeout(250);
      await page.keyboard.type('DL1018', { delay: 140 });
      await page.waitForTimeout(300);
      await page.selectOption('#date', '2026-09-20');
      await page.waitForTimeout(500);
      await page.click('#lookup button[type=submit]');
      await page.waitForFunction(() => /DL1018/.test(document.querySelector('#answer')?.textContent || '') && !document.querySelector('#answer').classList.contains('pending'), null, { timeout: 30000 });
      await page.waitForTimeout(2600);
      await page.evaluate(() => document.querySelector('#chainwrap')?.scrollIntoView({ behavior: 'smooth', block: 'center' }));
      await page.waitForTimeout(2600);
    });
    await ctx.close();
  }
  // 2. DL1018, the airline's own (3x, for the closer pushes)
  if (want('dl')) {
    const { ctx, page } = await openPage(browser, 'flight=DL1018&date=2026-09-20', 3);
    await shot(page, '#pair', 'pair.png');
    facts.dlAnswer = await text(page, '#answer');
    await shot(page, '#answer', 'dl-answer.png');
    await shot(page, '#chainwrap', 'dl-chain.png');
    if (await page.locator('#dir').isVisible()) await shot(page, '#dir', 'dl-dir.png');
    // 3. Under the hood: the graph counted live
    await page.goto(`${BASE}?flight=OH5376&date=2026-09-21&${BUST}#hood`);
    await waitFull(page);
    await page.click('a[data-sec=hood]').catch(() => {});
    await page.waitForFunction(() => /\d/.test(document.querySelector('#counts-labels')?.textContent || ''), null, { timeout: 60000 });
    await page.waitForTimeout(1500);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: join(OUT, 'hood-top.png') });
    log('wrote hood-top.png');
    await shot(page, '#hood-graph', 'hood-graph.png');
    facts.hood = await text(page, '#hood-graph');
    await ctx.close();
  }
  // 4. the page's summary in a 900 px tab, so its words wrap large enough to read at 1080p
  if (want('narrow')) {
    const ctx = await browser.newContext({ viewport: { width: 900, height: 1400 }, deviceScaleFactor: 3 });
    const page = await ctx.newPage();
    await page.goto(`${BASE}?flight=OH5376&date=2026-09-21&${BUST}`);
    await waitFull(page);
    await shot(page, '#dir .summary', 'oh-summary-narrow.png');
    await ctx.close();
  }
} finally {
  await browser.close();
}
writeFileSync(join(OUT, 'facts.json'), JSON.stringify(facts, null, 1));
log('facts.json written');
