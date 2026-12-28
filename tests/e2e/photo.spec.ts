import { readFile } from 'node:fs/promises';
import type { Page } from '@playwright/test';
import sharp from 'sharp';
import { clock, expect, expectClock, open, seek, test, view } from './helpers';

const bar = (page: Page) => page.locator('.photo__bar');
const save = async (page: Page) => {
  const [d] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Save picture' }).click()]);
  const bytes = await readFile(await d.path());
  return { name: d.suggestedFilename(), bytes, ...(await sharp(bytes).metadata()) };
};
/** How bright a part of a picture is, from 0 to 255. Parts are fractions of the width and height. */
const light = async (bytes: Buffer, x: number, y: number, w: number, h: number) => {
  const m = await sharp(bytes).metadata();
  const part = await sharp(bytes).extract({ left: Math.round(x * m.width), top: Math.round(y * m.height), width: Math.round(w * m.width), height: Math.round(h * m.height) }).greyscale().png().toBuffer();
  return (await sharp(part).stats()).channels[0];
};

test('photo mode clears the screen, saves the picture sharper than the screen, and moves nothing', async ({ page }) => {
  await open(page, { quality: 'low' }, '/?at=1:50&view=orbit');
  await page.getByRole('button', { name: 'Photo mode' }).click();
  await expect(bar(page)).toBeVisible();
  for (const gone of ['.top', '.dock', '.opening']) await expect(page.locator(gone)).toBeHidden();
  const p = await save(page);
  expect(p.name).toBe('titanic-1-50-00-am.jpg');
  expect(p.format).toBe('jpeg');
  expect(p.width).toBeGreaterThan(1280 * 1.6);
  expect(p.width! / p.height!).toBeCloseTo(1280 / 720, 2);
  await expect(page.locator('.notice')).toContainText(`Picture saved: ${p.width} × ${p.height}.`);
  // Something is there: a lit ship in the middle, and words in the corner.
  expect((await light(p.bytes, 0.3, 0.3, 0.4, 0.4)).max).toBeGreaterThan(200);
  expect((await light(p.bytes, 0.02, 0.83, 0.13, 0.12)).max).toBeGreaterThan(200);
  expect(await clock(page)).toMatchObject({ elapsed: 8100, playing: false });
  await page.keyboard.press('Escape');
  await expect(page.locator('.dock')).toBeVisible();
  await expectClock(page, '1:50 AM');
  expect(await view(page)).toMatchObject({ camera: 'orbit', over: null });
});

test('the picture takes the chosen shape, without its caption if asked, and time goes on afterwards', async ({ page }) => {
  await open(page, { quality: 'low' }, '/?at=1:50&view=orbit');
  await page.keyboard.press('p');
  await page.getByRole('button', { name: 'Square', exact: true }).click();
  await page.getByRole('switch', { name: 'Caption' }).click();
  await expect(page.locator('.photo__caption')).toHaveCount(0);
  const shown = (await page.locator('.canvas').boundingBox())!;
  expect(shown.width).toBeCloseTo(shown.height, 0);
  expect(shown.y).toBeGreaterThan((await bar(page).boundingBox())!.y + 40);
  await page.waitForTimeout(400);
  const p = await save(page);
  expect(p.width).toBe(p.height);
  expect((await light(p.bytes, 0.02, 0.83, 0.13, 0.12)).max).toBeLessThan(140);
  // Space still plays, and taking a picture does not stop the night.
  await page.mouse.click(640, 400);
  await page.keyboard.press('Space');
  await expect.poll(async () => (await clock(page)).elapsed).toBeGreaterThan(8102);
  await save(page);
  const { elapsed, playing } = await clock(page);
  expect(playing).toBe(true);
  await expect.poll(async () => (await clock(page)).elapsed).toBeGreaterThan(elapsed + 1);
});

test('the controls leave the picture alone, and come back at a touch', async ({ page }) => {
  await open(page);
  await page.keyboard.press('p');
  await page.mouse.move(500, 400);
  await expect(page.locator('.photo')).toHaveAttribute('data-quiet', '', { timeout: 8000 });
  await expect(bar(page)).toHaveCSS('opacity', '0');
  await page.mouse.move(560, 420);
  await expect(bar(page)).toHaveCSS('opacity', '1');
  await page.keyboard.press('p');
  await expect(bar(page)).toHaveCount(0);
});

test('views change behind the frame, and nothing opens over it', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await page.keyboard.press('p');
  await page.keyboard.press('x');
  expect(await view(page)).toMatchObject({ cutaway: true, over: 'photo' });
  await page.waitForTimeout(2200);
  await page.mouse.click(700, 430);
  await page.keyboard.press('7');
  await page.waitForFunction(() => window.titanic.rooms.getState().shown === 'wireless', null, { timeout: 30_000 });
  await expect(page.locator('.sheet')).toHaveCount(0);
  await expect(page.locator('.markr').first()).toBeHidden();
  expect(await view(page)).toMatchObject({ camera: 'wireless', over: 'photo', sheet: null });
});
