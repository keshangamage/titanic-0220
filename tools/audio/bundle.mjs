import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';
import { build } from 'vite';

/** Opens a blank page in Chromium with the harness loaded. */
export async function openHarness() {
  const [result] = [
    await build({
      configFile: false,
      logLevel: 'error',
      build: {
        write: false,
        minify: false,
        target: 'es2022',
        lib: { entry: fileURLToPath(new URL('./harness.ts', import.meta.url)), formats: ['iife'], name: 'Harness' },
      },
    }),
  ].flat();
  const browser = await chromium.launch({ channel: 'chromium', args: ['--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage();
  const problems = [];
  page.on('pageerror', (e) => problems.push(String(e)));
  page.on('console', (m) => {
    if (m.type() === 'error' || m.type() === 'warning') problems.push(`${m.type()}: ${m.text()}`);
  });
  // An origin the browser counts as secure, which audio worklets need. Nothing goes over the network.
  await page.route('http://localhost:9/', (r) =>
    r.fulfill({ contentType: 'text/html', body: '<!doctype html><link rel="icon" href="data:,"><button>sound</button>' }),
  );
  await page.goto('http://localhost:9/');
  await page.addScriptTag({ content: result.output[0].code });
  return { browser, page, problems };
}
