import type { Page } from '@playwright/test';
import { clock, expect, expectClock, open, seek, test, view } from './helpers';

/** Keeps copied text on the page, so that tests never touch the computer's own clipboard. */
const holdClipboard = (page: Page, works = true) =>
  page.addInitScript((ok) => {
    const w = window as unknown as { copied: string[] };
    w.copied = [];
    Object.defineProperty(navigator, 'clipboard', { value: { writeText: (s: string) => (ok ? (w.copied.push(s), Promise.resolve()) : Promise.reject(new Error('no'))) } });
    document.execCommand = () => false;
  }, works);
const copied = (page: Page) => page.evaluate(() => (window as unknown as { copied: string[] }).copied.at(-1) ?? '');
const shown = (page: Page, room: string) => page.waitForFunction((r) => window.titanic.rooms.getState().shown === r, room, { timeout: 30_000 });
const notice = (page: Page) => page.locator('.notice');

test('a link opens the staircase at 2:16:20, paused', async ({ page }) => {
  await open(page, { quality: 'low' }, '/?at=2:16:20&view=staircase');
  await expectClock(page, '2:16 AM');
  await shown(page, 'staircase');
  expect(await clock(page)).toMatchObject({ elapsed: 9680, playing: false });
  await expect(page.getByRole('button', { name: 'Start at 11:35 PM' })).toBeVisible();
  await page.getByRole('button', { name: 'Play from here' }).click();
  await expect.poll(async () => (await clock(page)).elapsed).toBeGreaterThan(9680);
  await expect(page.getByRole('button', { name: 'Start at 11:35 PM' })).toHaveCount(0);
  expect(new URL(page.url()).search).toBe('');
  expect((await view(page)).camera).toBe('staircase');
});

test('the whole trip: walk, look, copy, open', async ({ page }) => {
  await holdClipboard(page);
  await open(page, { quality: 'low' }, '/?at=1:50&view=staircase');
  await shown(page, 'staircase');
  const stood = await page.evaluate(() => {
    const { walker, placeWalker } = window.titanic;
    const far = walker.asset!.data.things.at(-1)!.stand;
    placeWalker([far.x, far.y, far.z], 33, -12);
    return walker.pos;
  });
  await page.keyboard.press('l');
  await expect(notice(page)).toContainText('Link copied: Grand staircase, 1:50:00 AM.');
  expect(await clock(page)).toMatchObject({ elapsed: 8100, playing: false });
  const link = await copied(page);
  expect(link).toContain('/?at=1:50&view=staircase&look=');

  await page.goto(link);
  await page.waitForFunction(() => window.titanic?.ready === true);
  await shown(page, 'staircase');
  const now = await page.evaluate(() => ({ pos: window.titanic.walker.pos, yaw: window.titanic.walker.yaw, pitch: window.titanic.walker.pitch }));
  now.pos.forEach((n, i) => expect(n).toBeCloseTo(stood[i], 1));
  expect((now.yaw * 180) / Math.PI).toBeCloseTo(33, 0);
  expect((now.pitch * 180) / Math.PI).toBeCloseTo(-12, 0);
});

test('outside views keep where the visitor looked', async ({ page }) => {
  await holdClipboard(page);
  for (const link of ['/?at=2:10&view=orbit&look=140,4,190,20,8', '/?at=1:30&view=hull&look=60,5,2.5', '/?at=1:30&view=lifeboat&look=10,3,0.8', '/?at=12:30&view=underwater&look=-20,3,1.4']) {
    await open(page, { quality: 'low' }, link);
    await page.getByRole('button', { name: 'Copy a link to this moment' }).click();
    await expect.poll(() => copied(page)).toBe(new URL(link, page.url()).href);
  }
});

test('a view as it opened makes a short link', async ({ page }) => {
  await holdClipboard(page);
  await open(page);
  await seek(page, 4200);
  await page.getByRole('button', { name: 'Copy a link to this moment' }).click();
  await expect.poll(() => copied(page)).toMatch(/\/\?at=12:45&view=orbit$/);
});

test('copying never stops the clock', async ({ page }) => {
  await holdClipboard(page);
  await open(page);
  await page.evaluate(() => window.titanic.clock.getState().play());
  await page.keyboard.press('l');
  await expect(notice(page)).toContainText('Link copied: Orbit');
  expect((await clock(page)).playing).toBe(true);
});

test('where copying is refused, the link goes in the address bar until time moves', async ({ page }) => {
  await holdClipboard(page, false);
  await open(page);
  await seek(page, 4200);
  await page.keyboard.press('l');
  await expect(notice(page)).toContainText('The link is in the address bar.');
  expect(new URL(page.url()).search).toBe('?at=12:45&view=orbit');
  await seek(page, 4300);
  expect(new URL(page.url()).search).toBe('');
});

test('a room already under water explains itself', async ({ page }) => {
  await open(page, { quality: 'low' }, '/?at=2:19&view=staircase&look=1,2,3,4,5,1');
  await expect(notice(page)).toContainText('Showing Cinematic instead.');
  expect((await view(page)).camera).toBe('cinematic');
  await expectClock(page, '2:19 AM');
});

test('a link that makes no sense opens the front page, and other parts of the address stay', async ({ page }) => {
  await open(page, { quality: 'low' }, '/?at=noon&view=galley&look=x');
  expect(await clock(page)).toMatchObject({ elapsed: 0, playing: false });
  expect((await view(page)).camera).toBe('orbit');
  await open(page, { quality: 'low' }, '/?utm_source=a&at=2:00&view=orbit&look=0,900,-5,9999,1');
  await seek(page, 9000);
  expect(new URL(page.url()).search).toBe('?utm_source=a');
});

test('the page says what to show where a link is posted', async ({ page, request }) => {
  await page.goto('/');
  const tag = (name: string) => page.locator(`meta[property="og:${name}"]`).getAttribute('content');
  expect(await tag('title')).toContain('Titanic’s Final Hours');
  expect(await page.locator('meta[property="og:url"]').count()).toBe(0);
  const picture = await request.get(new URL((await tag('image'))!.split('/').at(-1)!, page.url()).href);
  expect(picture.headers()['content-type']).toBe('image/jpeg');
});
