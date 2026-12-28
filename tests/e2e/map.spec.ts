import type { Page } from '@playwright/test';
import { clock, expect, expectClock, now, open, seek, test, view } from './helpers';

const map = (page: Page) => page.locator('.map canvas');
const ship = (page: Page, name: string) => page.locator('.shipname', { has: page.locator('strong', { hasText: new RegExp(`^${name}$`) }) });
const at = async (page: Page, name: string) => (await ship(page, name).boundingBox())!;
const miles = async (page: Page, name: string) => Number(/(\d+) miles?/.exec((await ship(page, name).getAttribute('aria-label')) ?? '')?.[1]);

test('the map opens at the time on the clock, and the ships move with it', async ({ page }) => {
  await open(page);
  await seek(page, 3900);
  await page.getByRole('button', { name: 'Rescue map' }).click();
  await expect(map(page)).toBeVisible();
  expect(await now(page)).toBe(3900);
  await expect(ship(page, 'Carpathia')).toHaveAttribute('aria-label', 'Carpathia. Racing to help. 47 miles from Titanic');
  await expect(ship(page, 'Californian')).toBeVisible();
  await expect(page.locator('.clock__title')).toHaveText('Carpathia turns round');
  const from = await at(page, 'Carpathia');
  await page.evaluate(() => window.titanic.seekTo(8400));
  await expect.poll(async () => miles(page, 'Carpathia')).toBeLessThan(32);
  // The name moves with the next picture, a moment after its words.
  await expect.poll(async () => { const to = await at(page, 'Carpathia'); return Math.hypot(to.x - from.x, to.y - from.y); }).toBeGreaterThan(30);
  await page.evaluate(() => window.titanic.seekTo(3900));
  await expect.poll(async () => miles(page, 'Carpathia')).toBe(47);
  // Closing it leaves the ship as she was.
  await page.getByRole('button', { name: 'Close the map' }).click();
  await expect(map(page)).toHaveCount(0);
  expect(await view(page)).toMatchObject({ camera: 'orbit', over: null });
  await expectClock(page, '12:40 AM');
});

test('time runs on past 2:20 over the map, until the first boat is in', async ({ page }) => {
  await open(page);
  await seek(page, 9895);
  await page.keyboard.press('c');
  await page.keyboard.press('Space');
  await expect.poll(() => now(page)).toBeGreaterThan(9910);
  expect((await clock(page)).elapsed).toBe(9900);
  await expect(page.locator('.ending')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Pause' })).toBeVisible();
  await page.keyboard.press('Space');
  const held = await now(page);
  await page.waitForTimeout(400);
  expect(await now(page)).toBe(held);
  // The timeline reaches further too.
  const line = page.getByRole('slider', { name: 'Ship time' });
  await line.focus();
  await page.keyboard.press('End');
  await expectClock(page, '4:15 AM');
  await expect(line).toHaveAttribute('aria-valuetext', '4:15 AM, 15 April 1912. The first boat comes alongside');
  await expect(ship(page, 'Carpathia')).toHaveAttribute('aria-label', 'Carpathia. Among the lifeboats. 1 mile from Titanic');
  await page.getByRole('button', { name: 'Play again from 11:35 PM' }).click();
  await expect.poll(() => now(page)).toBeLessThan(300);
  expect((await clock(page)).playing).toBe(true);
});

test('from the end of the night to the rescue, and back to 2:20', async ({ page }) => {
  await open(page);
  await seek(page, 9900);
  await page.getByRole('button', { name: 'Follow the rescue' }).click();
  await expect.poll(() => now(page)).toBeGreaterThan(9905);
  await page.keyboard.press('Escape');
  await expect(map(page)).toHaveCount(0);
  await expectClock(page, '2:20 AM');
  await expect(page.getByText('2:20 AM. The ship is gone.')).toBeVisible();
});

test('a ship tells her story, and a far one brings the whole ocean into view', async ({ page }) => {
  await open(page);
  await seek(page, 6900);
  await page.keyboard.press('c');
  await ship(page, 'Californian').click();
  const sheet = page.locator('.sheet');
  await expect(sheet).toContainText('Leyland Line');
  await expect(sheet.locator('.srcs a').first()).toHaveAttribute('href', /^https?:/);
  await expect(ship(page, 'Californian')).toHaveAttribute('aria-pressed', 'true');
  await page.getByRole('button', { name: 'All the ships' }).click();
  await expect(sheet.locator('.ships li')).toHaveCount(11);
  await sheet.getByRole('button', { name: /Olympic/ }).click();
  await expect(page.getByRole('button', { name: 'All ships', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await expect(ship(page, 'Olympic')).toBeVisible();
  // Names never lie over one another, over the panel or over the clock.
  await page.waitForTimeout(1500);
  const wrong = await page.evaluate(() => {
    const box = (e: Element) => e.getBoundingClientRect();
    const names = [...document.querySelectorAll<HTMLElement>('.shipname')].filter((e) => e.style.visibility === 'visible');
    const others = ['.sheet', '.clock', '.mapline', '.views'].map((q) => document.querySelector(q)!);
    const out: string[] = [];
    names.forEach((a, i) => [...names.slice(i + 1), ...others].forEach((b) => {
      const [p, q] = [box(a), box(b)];
      if (Math.min(p.right, q.right) - Math.max(p.left, q.left) > 1 && Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top) > 1) out.push(`${a.textContent} meets ${b.className}`);
    }));
    return names.length < 6 ? [...out, `only ${names.length} names`] : out;
  });
  expect(wrong).toEqual([]);
});

test('the map can be dragged and zoomed, also from a name, and put back', async ({ page }) => {
  await open(page);
  await seek(page, 6900);
  await page.keyboard.press('c');
  await page.waitForTimeout(900);
  const home = await at(page, 'Titanic');
  const near = page.getByRole('button', { name: 'Nearby' });
  await expect(near).toHaveAttribute('aria-pressed', 'true');
  await page.mouse.move(home.x + 20, home.y + 10);
  await page.mouse.down();
  await page.mouse.move(home.x + 140, home.y + 40, { steps: 6 });
  await page.mouse.up();
  await expect.poll(async () => (await at(page, 'Titanic')).x).toBeGreaterThan(home.x + 80);
  await expect(page.locator('.sheet')).toHaveCount(0);
  await expect(near).toHaveAttribute('aria-pressed', 'false');
  const gap = async () => { const [a, b] = [await at(page, 'Titanic'), await at(page, 'Californian')]; return Math.hypot(a.x - b.x, a.y - b.y); };
  const before = await gap();
  await page.mouse.move(640, 260);
  for (let i = 0; i < 5; i++) await page.mouse.wheel(0, -120);
  await expect.poll(gap).toBeGreaterThan(before * 1.2);
  // The ship behind the map has not been turned round by any of this.
  await page.keyboard.press('r');
  await expect.poll(async () => Math.abs((await at(page, 'Titanic')).x - home.x)).toBeLessThan(3);
  await expect(near).toHaveAttribute('aria-pressed', 'true');
});

test('a link opens the map after 2:20', async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as unknown as { copied: string };
    Object.defineProperty(navigator, 'clipboard', { value: { writeText: (s: string) => ((w.copied = s), Promise.resolve()) } });
  });
  await open(page, { quality: 'low' }, '/?at=3:30&view=map');
  await expect(map(page)).toBeVisible();
  await expectClock(page, '3:30 AM');
  expect(await now(page)).toBe(14100);
  await page.evaluate(() => window.titanic.seekTo(15000));
  expect(new URL(page.url()).search).toBe('');
  await page.keyboard.press('l');
  await expect(page.locator('.notice')).toContainText('Link copied: Rescue map, 3:45:00 AM.');
  expect(await page.evaluate(() => (window as unknown as { copied: string }).copied)).toMatch(/\/\?at=3:45&view=map$/);
});

test('a view that the sea has taken is explained when the map closes', async ({ page }) => {
  await open(page);
  await page.keyboard.press('3');
  await page.keyboard.press('c');
  await page.evaluate(() => window.titanic.seekTo(9850));
  await page.waitForTimeout(300);
  await expect(page.locator('.notice')).toHaveCount(0);
  await page.keyboard.press('c');
  await expect(page.locator('.notice')).toContainText('The bridge is under water by now.');
  expect(await view(page)).toMatchObject({ camera: 'cinematic', over: null });
});

test.describe('without 3D', () => {
  test.use({ allowErrors: true });
  test('the map still works', async ({ page }) => {
    await page.addInitScript(() => {
      const real = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, ...rest: unknown[]) {
        return /webgl/.test(kind) ? null : (real as (...a: unknown[]) => unknown).call(this, kind, ...rest);
      } as typeof real;
    });
    await page.goto('/');
    await expect(page.getByText('The night as text')).toBeVisible();
    await page.keyboard.press('p');
    await expect(page.locator('.notice')).toContainText('no picture to save');
    await page.keyboard.press('c');
    await expect(ship(page, 'Carpathia')).toBeVisible();
    await page.evaluate(() => window.titanic.seekTo(9890));
    await page.keyboard.press('Space');
    await expect.poll(() => now(page)).toBeGreaterThan(9910);
  });
});
