import { expect, test, clock, expectClock, open, seek, view } from './helpers';

test('opens paused at 11:35 PM, straight into the scene, with two choices', async ({ page }) => {
  await open(page);
  await expectClock(page, '11:35 PM');
  await expect(page.locator('.clock__date')).toContainText('14 April 1912');
  await expect(page.locator('.opening button')).toHaveText(['Play', 'Jump to collision']);
  expect(await clock(page)).toEqual({ elapsed: 0, playing: false, speed: 10 });
  await page.waitForTimeout(800);
  expect((await clock(page)).elapsed).toBe(0);
});

test('thirty real seconds at 10× reach the collision', async ({ page }) => {
  await open(page);
  // Timed from the first frame that moves, by the page's own clock.
  const seconds = await page.evaluate(
    () =>
      new Promise<number>((done) => {
        const c = window.titanic.clock.getState;
        c().play();
        let from = 0;
        const step = (now: number) => {
          if (!from && c().elapsed > 0) from = now;
          if (c().elapsed >= 300) done((now - from) / 1000);
          else requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
      }),
  );
  expect(seconds).toBeGreaterThan(29);
  expect(seconds).toBeLessThan(31.5);
  await expectClock(page, '11:40 PM');
  await expect(page.locator('.clock__title')).toHaveText('Iceberg collision');
});

test('Jump to collision keeps the paused state', async ({ page }) => {
  await open(page);
  await page.getByRole('button', { name: 'Jump to collision' }).click();
  expect(await clock(page)).toMatchObject({ elapsed: 300, playing: false });
});

test('the date changes at midnight', async ({ page }) => {
  await open(page);
  await seek(page, 1496);
  await expect(page.locator('.clock__date')).toContainText('14 April 1912');
  await page.keyboard.press('Space');
  await expect(page.locator('.clock__date')).toContainText('15 April 1912');
  await expectClock(page, '12:00 AM');
});

test('a paused moment holds still through every view and the open hull', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await expectClock(page, '12:45 AM');
  for (const [name, id] of [['Cinematic', 'cinematic'], ['Orbit', 'orbit'], ['Bridge', 'bridge'], ['Crow’s nest', 'crowsnest'], ['Lifeboat', 'lifeboat'], ['Underwater', 'underwater']]) {
    await page.locator('.view', { hasText: name }).click();
    expect((await view(page)).camera).toBe(id);
    expect(await clock(page)).toEqual({ elapsed: 4200, playing: false, speed: 10 });
  }
  await page.getByRole('button', { name: 'Inside the hull' }).click();
  await expect(page.getByText('Illustrative flooding model.')).toBeVisible();
  await expect(page.locator('.cutlabel')).toHaveCount(16);
  await expect(page.locator('.cutlabel', { hasText: 'Hold 2' })).toContainText('Mostly flooded');
  await expect(page.locator('.cutlabel', { hasText: 'Boiler room 1' })).toContainText('Dry');
  await page.getByRole('button', { name: 'Close the hull' }).click();
  expect(await view(page)).toMatchObject({ camera: 'underwater', cutaway: false, sheet: null });
  expect(await clock(page)).toEqual({ elapsed: 4200, playing: false, speed: 10 });
});

test('1:30 AM back to 11:35 PM leaves nothing behind', async ({ page }) => {
  await open(page);
  const pick = () => page.evaluate(() => JSON.stringify(window.titanic.live.state));
  await page.waitForTimeout(200);
  const before = await pick();
  await seek(page, 6900);
  await page.waitForTimeout(300);
  expect(await pick()).not.toBe(before);
  await page.getByRole('button', { name: 'Return to 11:35 PM' }).click();
  await page.waitForTimeout(300);
  expect(await pick()).toBe(before);
  await expectClock(page, '11:35 PM');
});

test('dragging the timeline holds time, then restores playback', async ({ page }) => {
  await open(page);
  await page.getByRole('button', { name: 'Play', exact: true }).first().click();
  const box = (await page.locator('.timeline__track').boundingBox())!;
  const y = box.y + 27;
  await page.mouse.move(box.x + box.width * 0.3, y);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.6, y, { steps: 6 });
  const held = await clock(page);
  expect(held.playing).toBe(false);
  expect(held.elapsed / 9900).toBeCloseTo(0.6, 2);
  await page.waitForTimeout(400);
  expect((await clock(page)).elapsed).toBe(held.elapsed);
  await expect(page.locator('.timeline__hover')).toBeVisible();
  await page.mouse.up();
  expect((await clock(page)).playing).toBe(true);
  await expect.poll(async () => (await clock(page)).elapsed).toBeGreaterThan(held.elapsed);
});

test('the final minutes stretch, and the end holds until replayed', async ({ page }) => {
  await open(page);
  await page.getByRole('button', { name: 'Final minutes' }).click();
  await expect(page.locator('.timeline')).toHaveAttribute('data-zoomed', 'true');
  await seek(page, 9880);
  await page.keyboard.press('Space');
  await expect(page.getByText('2:20 AM. The ship is gone.')).toBeVisible();
  expect(await clock(page)).toMatchObject({ elapsed: 9900, playing: false });
  await page.waitForTimeout(500);
  expect((await clock(page)).elapsed).toBe(9900);
  await page.getByRole('button', { name: 'Read about the rescue' }).click();
  await expect(page.locator('.sheet')).toContainText('Carpathia');
  await page.keyboard.press('Escape');
  await page.keyboard.press('Space');
  await expect.poll(async () => (await clock(page)).elapsed).toBeLessThan(200);
  expect((await clock(page)).playing).toBe(true);
});

test('a hidden tab freezes history', async ({ page }) => {
  await open(page);
  await page.keyboard.press('Space');
  await page.waitForTimeout(400);
  const jump = await page.evaluate(async () => {
    const c = window.titanic.clock.getState;
    Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });
    document.dispatchEvent(new Event('visibilitychange'));
    const a = c().elapsed;
    const until = performance.now() + 1500;
    // Block the page, as a browser does to a background tab.
    while (performance.now() < until);
    Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
    document.dispatchEvent(new Event('visibilitychange'));
    await new Promise(requestAnimationFrame);
    await new Promise(requestAnimationFrame);
    return c().elapsed - a;
  });
  expect(jump).toBeLessThan(5);
});

test('the whole night draws cleanly in every view, inside and out', async ({ page }) => {
  test.setTimeout(60_000);
  await open(page);
  for (const camera of ['cinematic', 'orbit', 'bridge', 'crowsnest', 'lifeboat', 'underwater', 'hull']) {
    for (let t = 0; t <= 9900; t += 550) {
      await page.evaluate(
        ([t, camera]) => {
          const T = window.titanic as unknown as { clock: { getState(): { seek(t: number): void } }; view: { getState(): { setCamera(c: string): void; setCutaway(on: boolean): void } } };
          T.clock.getState().seek(t as number);
          T.view.getState().setCutaway(camera === 'hull');
          if (camera !== 'hull') T.view.getState().setCamera(camera as string);
          return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
        },
        [t, camera],
      );
    }
  }
  // The clean-console check runs after every test.
  await expect(page.locator('.clock__time')).toBeVisible();
});
