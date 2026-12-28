// Makes public/preview.jpg, the picture shown where a link to the site is posted.
// It is the app itself at a moment given as a link, with the title over it.
// Usage: node tools/share-image.mjs [--url http://localhost:5220] [--link "?at=2:10&view=orbit&look=…"] [--out public/preview.jpg]
import { chromium } from '@playwright/test';
import sharp from 'sharp';

const args = process.argv.slice(2);
const flag = (n, d) => (args.includes(`--${n}`) ? args[args.indexOf(`--${n}`) + 1] : d);
const url = flag('url', 'http://localhost:5220');
const link = flag('link', '?at=2:10&view=orbit&look=46,2.4,245,10,31');
const out = flag('out', 'public/preview.jpg');
const [W, H] = [1200, 630];

const browser = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--hide-scrollbars'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
await page.addInitScript(() => localStorage.setItem('titanic-0220:prefs', JSON.stringify({ quality: 'high' })));
await page.goto(url + link);
await page.waitForFunction(() => window.titanic?.ready === true, null, { timeout: 30000 });
// Some sites cut the picture to a square, so the title keeps to the middle.
await page.addStyleTag({
  content: `
    .ui, .marks { display: none !important }
    .title { position: fixed; inset: 0; z-index: 9; display: grid; justify-items: center; align-content: start; padding-top: 50px; color: #F1EADB; text-shadow: 0 0 40px rgb(7 17 28 / .7) }
    .title b { font: 400 156px/.9 'Libre Caslon Display'; letter-spacing: .005em }
    .title span { font: 400 37px/1 'Libre Caslon Text'; margin-top: 18px }`,
});
await page.evaluate(async () => {
  const t = document.createElement('div');
  t.className = 'title';
  t.innerHTML = '<b>02:20</b><span>Titanic’s Final Hours</span>';
  document.body.append(t);
  await document.fonts.ready;
});
await page.waitForTimeout(3000);
const png = await page.screenshot();
await browser.close();
// The night is lifted a little: these pictures are mostly seen small, on bright pages.
const { size } = await sharp(png).resize(W, H, { kernel: 'lanczos3' }).gamma(1.0 + 0.25).linear(1.12, 0).jpeg({ quality: 86, mozjpeg: true, chromaSubsampling: '4:4:4' }).toFile(out);
console.log(`${out}: ${W}×${H}, ${Math.round(size / 1024)} KB`);
