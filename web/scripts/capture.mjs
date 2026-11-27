import { chromium } from '@playwright/test';
import { mkdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const url = process.argv[2];
if (!url) throw new Error('Pass the full URL of a running PowerSense demo.');
const output = new URL('../../docs/screenshots/', import.meta.url);
await mkdir(output, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.BROWSER_EXECUTABLE || undefined,
});
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  await page.goto(new URL('./#overview', url).href);
  await page.getByRole('heading', { name: 'Power supply diagnostics' }).waitFor();
  await page.locator('.recharts-line-curve').first().waitFor();
  await page.screenshot({ path: fileURLToPath(new URL('overview.png', output)), fullPage: true });
  await page.getByRole('link', { name: 'Oscilloscope', exact: true }).click();
  await page.getByLabel('Simulation scenario').selectOption('load-step');
  await page.getByLabel('Timebase').selectOption('step');
  await page.locator('.recharts-line-curve').first().waitFor();
  await page.screenshot({ path: fileURLToPath(new URL('oscilloscope.png', output)), fullPage: true });
} finally {
  await browser.close();
}
