import type { Page } from '@playwright/test';
import { clock, expect, expectClock, open, seek, settledIn, test, view } from './helpers';

const today = (page: Page) => page.locator('.era').getByRole('button', { name: 'Today' });
const then = (page: Page) => page.locator('.era').getByRole('button', { name: '1912' });
const eye = (page: Page) => page.evaluate(() => { const { eye, yaw, pitch, path, wreck } = window.titanic.walker; return { eye, yaw, pitch, path, clear: wreck?.field.at(eye) ?? null }; });
const far = (a: readonly number[], b: readonly number[]) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const STILL = { quality: 'low', reducedMotion: true };

test('one stands on the staircase and goes to today and back, and the night waits', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await page.keyboard.press('8');
  await settledIn(page, 'staircase', false);
  await page.evaluate(() => window.titanic.clock.getState().play());
  await today(page).click();
  await settledIn(page, 'staircase', true);
  await expect(page.locator('.clock__time')).toHaveText('Today');
  await expect(page.locator('.room')).toContainText('How it looks this year isn’t known');
  await expect(page.locator('.timeline')).toHaveCount(0);
  // The clock is still set to run, but no time of that night goes by down here.
  const held = await clock(page);
  expect(held.playing).toBe(true);
  await page.waitForTimeout(900);
  await page.keyboard.press(' ');
  await page.keyboard.press('ArrowRight');
  expect(await clock(page)).toEqual(held);
  await page.getByRole('button', { name: 'Back to 1912' }).click();
  await settledIn(page, 'staircase', false);
  await expect.poll(async () => (await clock(page)).elapsed).toBeGreaterThan(held.elapsed);
  expect(await clock(page)).toMatchObject({ playing: true, speed: held.speed });
});

test('the way there can be turned round half way', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await page.keyboard.press('7');
  await settledIn(page, 'wireless', false);
  await today(page).hover();
  await today(page).click();
  await page.waitForFunction(() => window.titanic.passage.s > 0.2, null, { timeout: 30_000 });
  // The switch has not moved from under the pointer.
  await then(page).click();
  await settledIn(page, 'wireless', false);
  expect(await page.evaluate(() => window.titanic.rooms.getState().today)).toBe(false);
  expect(await clock(page)).toMatchObject({ elapsed: 4200, playing: false });
});

test('keys: N for the time, O for the outline, Escape to go back', async ({ page }) => {
  await open(page, STILL);
  // From outside, N leads to the staircase as it is now.
  await page.keyboard.press('n');
  await settledIn(page, 'staircase', true);
  const outline = page.getByRole('button', { name: '1912 outline' });
  await expect(outline).toHaveAttribute('aria-pressed', 'false');
  await page.keyboard.press('o');
  await expect(outline).toHaveAttribute('aria-pressed', 'true');
  await outline.click();
  await expect(outline).toHaveAttribute('aria-pressed', 'false');
  await page.getByRole('button', { name: 'Who has looked' }).click();
  await expect(page.locator('.sheet')).toContainText('Nobody publishes a survey');
  await page.keyboard.press('Escape');
  await expect(page.locator('.sheet')).toHaveCount(0);
  expect((await page.evaluate(() => window.titanic.view.getState())).today).toBe(true);
  await page.keyboard.press('Escape');
  await settledIn(page, 'staircase', false);
  await expectClock(page, '11:35 PM');
});

test('drifting: the keys, a drag and a click, and never into the wreck', async ({ page }) => {
  await open(page, { quality: 'low' }, '/?at=today&view=bridge');
  await settledIn(page, 'bridge', true);
  await expect(page.locator('.room')).toContainText('to drift');
  const a = await eye(page);
  await page.keyboard.down('w');
  await page.waitForTimeout(900);
  await page.keyboard.up('w');
  await page.waitForTimeout(600);
  const b = await eye(page);
  expect(far(a.eye, b.eye)).toBeGreaterThan(0.25);
  await page.mouse.move(700, 300);
  await page.mouse.down();
  await page.mouse.move(520, 330, { steps: 6 });
  await page.mouse.up();
  await page.waitForTimeout(500);
  const c = await eye(page);
  expect(Math.abs(c.yaw - b.yaw)).toBeGreaterThan(0.1);
  await page.mouse.click(640, 330);
  await expect.poll(async () => far(c.eye, (await eye(page)).eye), { timeout: 8000 }).toBeGreaterThan(0.3);
  // Pushing on for as long as one likes.
  await page.keyboard.down('Shift');
  for (const k of ['w', 'a', 's', 'd']) {
    await page.keyboard.down(k);
    await page.waitForTimeout(900);
    await page.keyboard.up(k);
    expect((await eye(page)).clear!, k).toBeGreaterThan(0.18);
  }
  await page.keyboard.up('Shift');
});

test('a thing that is gone is shown where it stood, and can be seen in 1912', async ({ page }) => {
  await open(page, STILL, '/?at=today&view=bridge');
  await settledIn(page, 'bridge', true);
  await page.getByRole('button', { name: 'What’s here' }).click();
  const sheet = page.locator('.sheet');
  await expect(sheet).toContainText('Nothing here shows what belonged to the people who died');
  await sheet.getByRole('button', { name: /^The wheel/ }).click();
  await expect(sheet).toContainText('Brought up');
  await expect(sheet).toContainText('The lines show how it was in 1912.');
  await expect(sheet.locator('a[href^="http"]').first()).toBeVisible();
  await sheet.getByRole('button', { name: 'See it in 1912' }).click();
  await settledIn(page, 'bridge', false);
  await expect(sheet.locator('h3')).toHaveText(/wheel/i);
  // And from there to what became of it. The column behind the wheel had another fate.
  await expect(sheet.getByRole('button', { name: 'The steering column today: still there' })).toBeVisible();
  await sheet.getByRole('button', { name: 'The wheel today: brought up' }).click();
  await settledIn(page, 'bridge', true);
  await expect(sheet).toContainText('Last report');
});

test('every thing in every room can be reached and read', async ({ page }) => {
  for (const room of ['bridge', 'wireless', 'staircase']) {
    await open(page, STILL, `/?at=today&view=${room}`);
    await settledIn(page, room, true);
    await page.getByRole('button', { name: 'What’s here' }).click();
    const sheet = page.locator('.sheet');
    const count = await sheet.locator('.things button').count();
    expect(count, room).toBe(10);
    await sheet.locator('.things button').first().click();
    const seen = new Set<string>();
    for (let i = 0; i < count; i++) {
      const title = (await sheet.locator('h3').textContent())!;
      seen.add(title);
      expect((await eye(page)).clear!, `${room}: ${title}`).toBeGreaterThan(0.25);
      const next = sheet.getByRole('button', { name: /^Next: / });
      await next.click();
      await expect(sheet.locator('h3')).not.toHaveText(title);
    }
    expect(seen.size, room).toBe(count);
  }
});

test('the years: who looked, and since when nobody has', async ({ page }) => {
  await open(page, STILL, '/?at=today&view=staircase');
  await settledIn(page, 'staircase', true);
  await expect(page.locator('.years')).toContainText('No report since');
  const year = page.locator('.years').getByRole('button', { name: '1995' });
  const box = (await year.boundingBox())!;
  await page.mouse.click(box.x + box.width / 2, box.y + 24);
  await expect(year).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('.sheet')).toContainText('1995');
  // By keyboard as well.
  await page.locator('.years').getByRole('button', { name: '2005' }).focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('.years').getByRole('button', { name: '2005' })).toHaveAttribute('aria-pressed', 'true');
});

test('one goes from room to room down there, and out of it to the ship', async ({ page }) => {
  await open(page, STILL, '/?at=today&view=staircase');
  await settledIn(page, 'staircase', true);
  for (const [name, id] of [['Bridge', 'bridge'], ['Wireless room', 'wireless']]) {
    await page.locator('.views--wreck').getByRole('button', { name, exact: true }).click();
    await settledIn(page, id, true);
    expect(await view(page)).toMatchObject({ camera: id });
  }
  await page.keyboard.press('2');
  await expect.poll(async () => (await view(page)).camera).toBe('orbit');
  await expectClock(page, '11:35 PM');
  await expect(page.locator('.timeline')).toBeVisible();
});

test('a room under water that night can still be seen today', async ({ page }) => {
  await open(page, STILL);
  await seek(page, 9840);
  await page.keyboard.press('5');
  // Lies beneath the sea by then: the way to it says so, and offers the wreck.
  await page.evaluate(() => (window.titanic.view.getState() as unknown as { openSheet(s: { kind: string }): void }).openSheet({ kind: 'cameras' }));
  await page.locator('.sheet').getByRole('button', { name: 'In the wreck today' }).first().click();
  await expect.poll(() => page.evaluate(() => window.titanic.rooms.getState().today), { timeout: 30_000 }).toBe(true);
  // There is no going back into a flooded room. One is told why and shown another view.
  await page.getByRole('button', { name: 'Back to 1912' }).click();
  await expect(page.locator('.notice')).toBeVisible();
  await expect.poll(async () => ['bridge', 'wireless', 'staircase'].includes((await view(page)).camera)).toBe(false);
  expect(await clock(page)).toMatchObject({ elapsed: 9840, playing: false });
});

test('a link leads straight to the wreck, and the place one stands in can be passed on', async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as unknown as { copied: string[] };
    w.copied = [];
    Object.defineProperty(navigator, 'clipboard', { value: { writeText: (s: string) => (w.copied.push(s), Promise.resolve()) } });
  });
  await open(page, STILL, '/?at=today&view=wireless');
  await settledIn(page, 'wireless', true);
  await page.getByRole('button', { name: 'What’s here' }).click();
  await page.locator('.sheet').getByRole('button', { name: /^The switchboard/ }).click();
  await page.waitForTimeout(400);
  const a = await eye(page);
  await page.keyboard.press('l');
  await expect.poll(() => page.evaluate(() => (window as unknown as { copied: string[] }).copied.at(-1) ?? '')).toMatch(/\?at=today&view=wireless&look=/);
  const link = new URL(await page.evaluate(() => (window as unknown as { copied: string[] }).copied.at(-1)!));
  await open(page, STILL, `/${link.search}`);
  await settledIn(page, 'wireless', true);
  await page.waitForTimeout(400);
  const b = await eye(page);
  expect(far(a.eye, b.eye)).toBeLessThan(0.15);
  expect(Math.abs(a.yaw - b.yaw)).toBeLessThan(0.03);
});

test('at the end of the night there is a way down to the wreck', async ({ page }) => {
  await open(page, STILL);
  await seek(page, 9900);
  await page.getByRole('button', { name: 'See the wreck today' }).first().click();
  await settledIn(page, 'staircase', true);
  await page.keyboard.press('p');
  await expect(page.locator('.photo__bar')).toBeVisible();
  await expect(page.locator('.photo__caption')).toBeVisible();
  const saved = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Save picture' }).click();
  expect((await saved).suggestedFilename()).toBe('titanic-wreck-staircase.jpg');
  await page.keyboard.press('Escape');
  expect((await page.evaluate(() => window.titanic.view.getState())).today).toBe(true);
});

test.describe('when the wreck does not load', () => {
  test.use({ allowErrors: true });
  test('the room of 1912 stays, says so, and tries again when asked', async ({ page }) => {
    let broken = true;
    await page.route('**/staircase-wreck.glb', (r) => (broken ? r.abort() : r.continue()));
    await open(page, STILL);
    await seek(page, 4200);
    await page.keyboard.press('8');
    await settledIn(page, 'staircase', false);
    await today(page).click();
    await expect(page.locator('.notice')).toContainText('The wreck didn’t load');
    await expect(then(page)).toHaveAttribute('aria-pressed', 'true');
    await settledIn(page, 'staircase', false);
    broken = false;
    await today(page).click();
    await settledIn(page, 'staircase', true);
  });
});
