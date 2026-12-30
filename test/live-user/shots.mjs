// Usage: node shots.mjs <url> <out-prefix>   Full-page screenshots at desktop and phone size; prints what overflows.
import { chromium } from 'playwright-core';
const [url, prefix] = process.argv.slice(2);
const browser = await chromium.launch({ channel: 'chrome' });
const out = {};
for (const [name, width, height] of [['desktop', 1440, 900], ['phone', 390, 844]]) {
  const page = await browser.newPage({ viewport: { width, height } });
  await page.goto(url, { timeout: 15000 });
  await page.screenshot({ path: `${prefix}-${name}.png`, fullPage: true });
  out[name] = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  await page.close();
}
await browser.close();
console.log(JSON.stringify(out));
