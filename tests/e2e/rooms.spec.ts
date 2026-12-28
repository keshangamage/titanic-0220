import { expect, test, clock, open, seek, view } from './helpers';
import type { Page } from '@playwright/test';

const feet = (page: Page) =>
  page.evaluate(() => {
    const { pos, yaw, pitch, path } = window.titanic.walker;
    return { x: pos[0], y: pos[1], z: pos[2], yaw, pitch, walking: path !== null };
  });
const inRoom = (page: Page, id: string | null) => expect.poll(() => page.evaluate(() => window.titanic.rooms.getState().shown), { timeout: 30_000 }).toBe(id);
const far = (a: { x: number; z: number }, b: { x: number; z: number }) => Math.hypot(a.x - b.x, a.z - b.z);
const settled = async (page: Page) => {
  await expect.poll(async () => (await feet(page)).walking, { timeout: 25_000 }).toBe(false);
  await page.waitForTimeout(250);
};

test('one can walk about with the keys, and the clock takes no notice', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await page.keyboard.press('7');
  await inRoom(page, 'wireless');
  await expect(page.locator('.room')).toContainText('W A S D');
  const { speed } = await clock(page);
  const a = await feet(page);
  await page.keyboard.down('w');
  await page.waitForTimeout(500);
  await page.keyboard.up('w');
  const b = await feet(page);
  expect(far(a, b)).toBeGreaterThan(0.3);
  // Up and down walk too; left and right still belong to time.
  await page.keyboard.down('ArrowDown');
  await page.waitForTimeout(400);
  await page.keyboard.up('ArrowDown');
  expect(far(b, await feet(page))).toBeGreaterThan(0.2);
  await page.keyboard.press('ArrowRight');
  expect(await clock(page)).toMatchObject({ elapsed: 4210, playing: false, speed });
  // Held against a wall one never gets out.
  await page.keyboard.down('Shift');
  await page.keyboard.down('w');
  await page.waitForTimeout(2500);
  await page.keyboard.up('w');
  await page.keyboard.up('Shift');
  const held = await page.evaluate(() => { const { asset, pos } = window.titanic.walker; return asset!.walk.canStand(pos[0], pos[2], pos[1]); });
  expect(held).toBe(true);
});

test('dragging looks round and a click on the floor walks there', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await page.keyboard.press('7');
  await inRoom(page, 'wireless');
  await page.waitForTimeout(500);
  const a = await feet(page);
  await page.mouse.move(420, 420);
  await page.mouse.down();
  await page.mouse.move(580, 450, { steps: 6 });
  await page.mouse.up();
  await page.waitForTimeout(500);
  const b = await feet(page);
  expect(Math.abs(b.yaw - a.yaw)).toBeGreaterThan(0.1);
  expect(far(a, b)).toBeLessThan(0.02);
  // The same when the drag happens to begin on a marker, which then takes no click.
  await page.evaluate(() => { const { start } = window.titanic.walker.asset!.data; window.titanic.placeWalker([start.x, start.y, start.z], start.yaw, start.pitch); });
  await page.waitForTimeout(700);
  const from = await feet(page);
  const mark = (await page.locator('.markr:visible').first().boundingBox())!;
  await page.mouse.move(mark.x + 22, mark.y + 22);
  await page.mouse.down();
  await page.mouse.move(mark.x - 120, mark.y + 22, { steps: 6 });
  await page.mouse.up();
  await page.waitForTimeout(500);
  expect(Math.abs((await feet(page)).yaw - from.yaw)).toBeGreaterThan(0.1);
  expect((await view(page)).sheet).toBeNull();
  // Look down the length of the room and click the floor ahead.
  await page.evaluate(() => { const { start } = window.titanic.walker.asset!.data; window.titanic.placeWalker([start.x, start.y, start.z], start.yaw, -32); });
  await page.waitForTimeout(400);
  const c = await feet(page);
  await page.mouse.click(640, 330);
  await expect.poll(async () => far(c, await feet(page)), { timeout: 8000 }).toBeGreaterThan(0.4);
  await settled(page);
});

for (const [key, id] of [['3', 'bridge'], ['7', 'wireless'], ['8', 'staircase']] as const) {
  test(`everything in the ${id} can be walked up to and read about`, async ({ page }) => {
    await open(page, { quality: 'low', reducedMotion: true });
    await seek(page, 4200);
    await page.keyboard.press(key);
    await inRoom(page, id);
    await page.getByRole('button', { name: 'What’s here' }).click();
    const list = page.locator('.sheet .things button');
    const things = await page.evaluate(() => window.titanic.walker.asset!.data.things);
    expect(await list.count()).toBeGreaterThanOrEqual(things.length);
    await list.first().click();
    for (let i = 0; i < things.length; i++) {
      await expect(page.locator('.sheet .when')).toContainText(`${i + 1} of ${things.length}`);
      await expect(page.locator('.sheet h3')).not.toBeEmpty();
      const at = await feet(page);
      expect(far(at, things[i].stand), things[i].id).toBeLessThan(0.35);
      await page.locator('.steps button').last().click();
    }
    expect(await clock(page)).toMatchObject({ elapsed: 4200, playing: false });
  });
}

test('a door leads to the next room, and one comes back to where one stood', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await page.keyboard.press('8');
  await inRoom(page, 'staircase');
  await page.waitForTimeout(400);
  await page.keyboard.down('w');
  await page.waitForTimeout(500);
  await page.keyboard.up('w');
  await page.waitForTimeout(300);
  const before = await feet(page);
  await page.getByRole('button', { name: 'What’s here' }).click();
  await page.locator('.sheet .things button', { hasText: 'Go on to the' }).first().click();
  await expect.poll(async () => (await view(page)).camera).not.toBe('staircase');
  await expect(page.locator('.sheet')).toHaveCount(0);
  await inRoom(page, (await view(page)).camera);
  await page.keyboard.press('8');
  await inRoom(page, 'staircase');
  expect(far(before, await feet(page))).toBeLessThan(0.05);
  expect((await clock(page)).elapsed).toBe(4200);
});

test('rooms go under one by one, say so, and are there again on rewind', async ({ page }) => {
  await open(page);
  await seek(page, 9000);
  await page.keyboard.press('8');
  await inRoom(page, 'staircase');
  await seek(page, 9860);
  await expect(page.locator('.notice')).toContainText('under water');
  expect((await view(page)).camera).toBe('cinematic');
  await inRoom(page, null);
  await page.keyboard.press('7');
  await expect(page.locator('.sheet')).toContainText('The sea has reached the wireless room');
  await seek(page, 4200);
  await page.keyboard.press('8');
  await inRoom(page, 'staircase');
});

test('one does not end up under the water as it rises, nor stay put on a drowned floor', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await page.keyboard.press('8');
  await inRoom(page, 'staircase');
  // Walk down to the lowest place there is, then let the water come.
  await page.evaluate(() => {
    const { floors } = window.titanic.walker.asset!.data;
    const low = [...floors].sort((a, b) => Math.min(...a.y) - Math.min(...b.y))[0];
    const n = low.poly.length;
    window.titanic.placeWalker([low.poly.reduce((s, p) => s + p[0], 0) / n, Math.min(...low.y), low.poly.reduce((s, p) => s + p[1], 0) / n], 0, 0);
  });
  await page.waitForTimeout(300);
  const low = await feet(page);
  await seek(page, 9560);
  await page.waitForTimeout(800);
  const up = await feet(page);
  expect(up.y).toBeGreaterThan(low.y + 1);
  expect((await view(page)).camera).toBe('staircase');
});

test.describe('a room that will not load', () => {
  test.use({ allowErrors: true });
  test('leaves the rest of the night working', async ({ page }) => {
    await page.route('**/rooms/wireless.glb', (r) => r.abort());
    await open(page);
    await seek(page, 4200);
    await page.keyboard.press('7');
    await expect(page.locator('.notice')).toBeVisible({ timeout: 15_000 });
    await page.keyboard.press('2');
    expect((await view(page)).camera).toBe('orbit');
    await page.keyboard.press('ArrowRight');
    expect((await clock(page)).elapsed).toBe(4210);
    // Once the line is back, asking again works.
    await page.unroute('**/rooms/wireless.glb');
    await page.keyboard.press('7');
    await inRoom(page, 'wireless');
  });
});
