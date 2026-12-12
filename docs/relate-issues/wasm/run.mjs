// node run.mjs <port>  — drives index.html (unguarded, guarded, then unguarded with byteLength + 1) in headless Chromium and prints all console output.
import { chromium } from 'playwright';
const port = process.argv[2] ?? '8765';
const browser = await chromium.launch({ headless: true });
console.log(`browser: Chromium ${browser.version()}`);
for (const [guard, plus1] of [[0, 0], [1, 0], [0, 1]]) {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  console.log(`\n===== ${guard ? 'GUARDED (guardSyncWrites)' : 'UNGUARDED'}, write() returns ${plus1 ? 'byteLength + 1' : '2^32 - 8'} =====`);
  page.on('console', (m) => console.log(`[console.${m.type()}] ${m.text()}`));
  page.on('pageerror', (e) => console.log(`[pageerror] ${e.message}`));
  await page.goto(`http://localhost:${port}/index.html?guard=${guard}&plus1=${plus1}`);
  await page.waitForFunction(() => document.title === 'DONE', null, { timeout: 30000 }).catch(() => console.log('[timeout]'));
  await ctx.close();
}
await browser.close();
