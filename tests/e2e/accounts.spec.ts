import type { Page } from '@playwright/test';
import { clock, expect, expectClock, now, open, seek, test, view } from './helpers';

const shown = (page: Page, room: string) => page.waitForFunction((r) => window.titanic.rooms.getState().shown === r, room, { timeout: 30_000 });
const card = (page: Page) => page.locator('.said');
const panel = (page: Page) => page.locator('.sheet');
const mark = (page: Page) => page.locator('.pin button');

test('on the bridge just after the collision, an officer says what happened there', async ({ page }) => {
  await open(page, { quality: 'low' }, '/?at=11:40:40&view=bridge');
  await shown(page, 'bridge');
  await expect(page.getByText('Joseph Boxhall')).toHaveCount(0);
  await page.getByRole('button', { name: 'Play from here' }).click();
  await expect(card(page)).toContainText('“The first Officer said, ‘An iceberg, Sir.');
  await expect(card(page)).toContainText('Joseph Boxhall Fourth officer. On the bridge.');
  await page.keyboard.press('Space');
  const { elapsed } = await clock(page);
  await card(page).getByTitle('Read the whole account').click();
  await expect(panel(page)).toContainText('I have closed the watertight doors.’”');
  // Reading never moves the clock or the visitor.
  expect((await clock(page)).elapsed).toBe(elapsed);
  expect((await view(page)).camera).toBe('bridge');
  const source = panel(page).getByRole('link', { name: 'Testimony of Joseph Boxhall' });
  await expect(source).toHaveAttribute('href', 'https://www.titanicinquiry.org/BOTInq/BOTInq13Boxhall01.php');
  await expect(panel(page)).toContainText('question 15355');
});

test('the same words come back when time goes back', async ({ page }) => {
  await open(page);
  await seek(page, 5585);
  await expect(card(page)).toContainText('Eloise Smith');
  await seek(page, 9000);
  await expect(card(page)).not.toContainText('Eloise Smith');
  await seek(page, 5585);
  await expect(card(page)).toContainText('Eloise Smith');
});

test('the list goes to the time and the place, and on to the next', async ({ page }) => {
  await open(page, { quality: 'low', reducedMotion: true });
  await page.keyboard.press('t');
  await expect(panel(page)).toContainText('Evidence given in 1912');
  await panel(page).getByRole('button', { name: /Emily Ryerson.*that boy goes with his mother/ }).click();
  await expectClock(page, '1:47 AM');
  expect(await view(page)).toMatchObject({ camera: 'orbit', sheet: 'account' });
  await expect(mark(page)).toBeVisible();
  const at = await mark(page).boundingBox();
  const side = await panel(page).boundingBox();
  expect(at!.x).toBeGreaterThan(200);
  expect(at!.x).toBeLessThan(side!.x);
  await expect(panel(page).getByRole('button', { name: 'Go to this moment' })).toHaveCount(0);

  await panel(page).getByRole('button', { name: 'Next: Archibald Gracie' }).click();
  await expectClock(page, '1:49 AM');
  await panel(page).getByRole('button', { name: 'Back', exact: true }).click();
  await expect(panel(page)).toContainText('Emily Ryerson');
  await seek(page, 3000);
  await panel(page).getByRole('button', { name: 'Go to this moment' }).click();
  await expectClock(page, '1:47 AM');
});

test('an account opens the room and the hull it was spoken of', async ({ page }) => {
  await open(page, { quality: 'low', reducedMotion: true });
  await page.keyboard.press('t');
  await panel(page).getByRole('button', { name: /Robert Hichens/ }).first().click();
  await shown(page, 'bridge');
  await expectClock(page, '11:40 PM');
  await expect(mark(page)).toBeVisible();
  await panel(page).getByRole('button', { name: 'All accounts' }).click();
  await panel(page).getByRole('button', { name: /Frederick Barrett.*Water came pouring/ }).click();
  expect((await view(page)).cutaway).toBe(true);
  await expect(mark(page)).toBeVisible();
});

test('on the rescue map, the words of the other ships', async ({ page }) => {
  await open(page, { quality: 'low', reducedMotion: true });
  await page.keyboard.press('t');
  await panel(page).getByRole('button', { name: /Arthur Rostron.*still be afloat/ }).click();
  await expect.poll(() => view(page)).toMatchObject({ over: 'map', sheet: 'account' });
  expect(await now(page)).toBeGreaterThan(9900);
  await expect(panel(page)).toContainText('Arthur Rostron');
  await expect(mark(page)).toHaveCount(0);
});

test('one can be hidden, and Settings turns them all off for good', async ({ page }) => {
  await open(page);
  await seek(page, 5585);
  await card(page).getByRole('button', { name: 'Hide this account' }).click();
  await expect(card(page)).toHaveCount(0);
  await seek(page, 6000);
  await seek(page, 7565);
  await expect(card(page)).toContainText('Mahala Douglas');
  await page.getByRole('button', { name: 'Settings' }).click();
  await panel(page).getByRole('switch', { name: /Accounts/ }).uncheck();
  await expect(card(page)).toHaveCount(0);
  await page.reload();
  await page.waitForFunction(() => window.titanic?.ready === true);
  await seek(page, 7565);
  await expect(page.locator('.clock__time')).toBeVisible();
  await expect(card(page)).toHaveCount(0);
  // They can still be read.
  await page.keyboard.press('t');
  await expect(panel(page)).toContainText('Mahala Douglas');
});

test('a photograph has no words over it', async ({ page }) => {
  await open(page);
  await seek(page, 5585);
  await expect(card(page)).toBeVisible();
  await page.evaluate(() => window.titanic.view.getState().setOver('photo'));
  await expect(card(page)).toHaveCount(0);
  await expect(mark(page)).toHaveCount(0);
});

test('a link can open an account', async ({ page }) => {
  await open(page, { quality: 'low' }, '/?read=hart-cold');
  await shown(page, 'staircase');
  await expect(panel(page)).toContainText('John Hart');
  expect(await clock(page)).toMatchObject({ playing: false });
  await expectClock(page, '12:52 AM');
  await expect(mark(page)).toBeVisible();
});

test('the words never cover the controls', async ({ page }) => {
  await open(page);
  await page.evaluate(() => window.titanic.clock.getState().play());
  await page.evaluate(() => window.titanic.clock.getState().pause());
  for (const [w, h] of [[1280, 720], [1600, 900], [1024, 768], [820, 1180], [844, 390]]) {
    await page.setViewportSize({ width: w, height: h });
    for (const t of [345, 5585, 9270]) {
      await seek(page, t);
      await expect(card(page)).toBeVisible();
      const meets = await page.evaluate(async () => {
        const said = document.querySelector('.said')!;
        await Promise.all(said.getAnimations().map((a) => a.finished));
        const c = said.getBoundingClientRect();
        // The words themselves, since a line of text reaches across the whole column.
        const words = (e: Element) => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); };
        const out = [...document.querySelectorAll<HTMLElement>('.top button, .dock button, .dock select, .clock > *, .captions > *')]
          .filter((e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }))
          .filter((e) => { const r = e.closest('.clock') ? words(e) : e.getBoundingClientRect(); return r.width > 0 && Math.min(r.right, c.right) - Math.max(r.left, c.left) > 1 && Math.min(r.bottom, c.bottom) - Math.max(r.top, c.top) > 1; })
          .map((e) => e.getAttribute('aria-label') ?? e.textContent);
        return c.left < 0 || c.right > innerWidth || c.top < 0 || c.bottom > innerHeight ? ['outside the window', ...out] : out;
      });
      expect(meets, `${w}×${h} at ${t}`).toEqual([]);
    }
  }
});
