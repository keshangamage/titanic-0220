import { expect, test, clock, open, seek, view } from './helpers';

test('fits a phone, with targets big enough to touch', async ({ page }) => {
  await open(page);
  const small = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>('.top button, .dock button, .dock select, .opening button')]
      .filter((e) => e.getClientRects().length)
      .map((e) => ({ name: e.getAttribute('aria-label') ?? e.textContent, r: e.getBoundingClientRect() }))
      .filter(({ r }) => r.height < 34 || r.width < 34 || r.right > innerWidth + 1 || r.left < -1)
      .map(({ name, r }) => `${name} ${Math.round(r.width)}×${Math.round(r.height)} at ${Math.round(r.left)}`));
  expect(small).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.getByRole('button', { name: 'Play', exact: true }).first().tap();
  await expect.poll(async () => (await clock(page)).elapsed).toBeGreaterThan(3);
});

test('a moment goes to the phone’s own share sheet', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'share', { value: (d: ShareData) => { (window as unknown as { shared: ShareData }).shared = d; return Promise.reject(new DOMException('', 'AbortError')); } });
  });
  await open(page, { quality: 'low' }, '/?at=2:10&view=orbit');
  await page.getByRole('button', { name: 'Share this moment' }).tap();
  await expect.poll(() => page.evaluate(() => (window as unknown as { shared?: ShareData }).shared)).toMatchObject({ text: 'Titanic’s final hours: 2:10 AM' });
  expect(await page.evaluate(() => (window as unknown as { shared: ShareData }).shared.url)).toMatch(/\/\?at=2:10&view=orbit$/);
  // Closing the sheet is a choice, not a fault, so nothing is said about it.
  await expect(page.locator('.notice')).toHaveCount(0);
});

test('nothing runs together on the smallest phones', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await open(page, { quality: 'low' }, '/?at=2:10&view=orbit');
  const wrong = await page.evaluate(() => {
    const seen = [...document.querySelectorAll<HTMLElement>('.top button, .mark, .transport button, .transport select, .opening button')]
      .map((e) => ({ name: e.getAttribute('aria-label') ?? e.textContent ?? '', r: e.getBoundingClientRect() })).filter(({ r }) => r.width > 0);
    const tight = [...document.querySelectorAll<HTMLElement>('.top button, .transport button, .opening button')].filter((e) => e.scrollWidth > e.clientWidth + 1);
    const out = seen.filter(({ r }) => r.left < 0 || r.right > innerWidth || r.height > 60).map(({ name }) => `${name} does not fit`);
    seen.forEach((a, i) => seen.slice(i + 1).forEach((b) => {
      if (Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left) > 1 && Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top) > 1) out.push(`${a.name} meets ${b.name}`);
    }));
    return [...out, ...tight.map((e) => `the words in ${e.textContent} do not fit`)];
  });
  expect(wrong).toEqual([]);
});

test('views and panels open from the bottom and close again', async ({ page }) => {
  await open(page);
  await page.getByRole('button', { name: 'Orbit' }).tap();
  const sheet = page.locator('.sheet');
  await expect(sheet).toBeVisible();
  await page.locator('.cams button', { hasText: 'Bridge' }).tap();
  expect((await view(page)).camera).toBe('bridge');
  await expect(sheet).toHaveCount(0);
  await page.getByRole('button', { name: 'Events' }).tap();
  await page.locator('.events button', { hasText: 'Midnight' }).tap();
  expect((await clock(page)).elapsed).toBe(1500);
  await page.getByRole('button', { name: 'Close panel' }).tap();
  await expect(sheet).toHaveCount(0);
});

test('one finger turns the view, two zoom it, and time stands still', async ({ page }) => {
  await open(page);
  await seek(page, 1500);
  const cdp = await page.context().newCDPSession(page);
  const touch = (type: string, pts: [number, number][]) =>
    cdp.send('Input.dispatchTouchEvent', { type: type as 'touchStart', touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
  const distance = () => page.evaluate(() => (window.titanic as unknown as { camera: { distance: number } }).camera.distance);
  const from = await distance();
  await touch('touchStart', [[120, 260], [260, 260]]);
  for (let i = 1; i <= 8; i++) await touch('touchMove', [[120 - i * 10, 260], [260 + i * 10, 260]]);
  await touch('touchEnd', []);
  await expect.poll(distance).toBeLessThan(from - 10);
  expect(await clock(page)).toMatchObject({ elapsed: 1500, playing: false });
});

test('a room is walked with a finger: drag to look, tap the floor or a marker to go', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await page.getByRole('button', { name: 'Orbit' }).tap();
  await page.locator('.cams button', { hasText: 'Wireless room' }).tap();
  await expect.poll(() => page.evaluate(() => window.titanic.rooms.getState().shown), { timeout: 30_000 }).toBe('wireless');
  await expect(page.locator('.room')).toContainText('Tap the floor');
  // The names of things stay on the screen, and off one another.
  await page.waitForTimeout(600);
  const names = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>('.markr[data-near]')]
      .filter((e) => e.style.visibility === 'visible')
      .map((e) => { const r = e.querySelector('span')!.getBoundingClientRect(); return { name: e.textContent, x0: r.left, x1: r.right, y0: r.top, y1: r.bottom }; }));
  expect(names.length).toBeGreaterThan(2);
  for (const n of names) {
    expect(n.x0, `${n.name} runs off the left`).toBeGreaterThanOrEqual(0);
    expect(n.x1, `${n.name} runs off the right`).toBeLessThanOrEqual(390);
    for (const m of names) if (m !== n) expect(n.x0 < m.x1 && m.x0 < n.x1 && n.y0 < m.y1 && m.y0 < n.y1, `${n.name} covers ${m.name}`).toBe(false);
  }
  const feet = () => page.evaluate(() => { const { pos, yaw } = window.titanic.walker; return { x: pos[0], z: pos[2], yaw }; });
  const cdp = await page.context().newCDPSession(page);
  const touch = (type: string, x: number, y: number) =>
    cdp.send('Input.dispatchTouchEvent', { type: type as 'touchStart', touchPoints: type === 'touchEnd' ? [] : [{ x, y, id: 0 }] });
  // A drag looks round without a step, wherever it begins.
  const a = await feet();
  await touch('touchStart', 300, 300);
  for (let i = 1; i <= 8; i++) await touch('touchMove', 300 - i * 14, 300);
  await touch('touchEnd', 0, 0);
  await page.waitForTimeout(500);
  const b = await feet();
  expect(Math.abs(b.yaw - a.yaw)).toBeGreaterThan(0.1);
  expect(Math.hypot(b.x - a.x, b.z - a.z)).toBeLessThan(0.02);
  // The list opens as a sheet, leads to a thing, and its panel leaves the thing in sight.
  await page.getByRole('button', { name: 'What’s here' }).tap();
  await page.locator('.things button').first().tap();
  await expect(page.locator('.sheet .when')).toContainText('1 of');
  await expect.poll(async () => page.evaluate(() => window.titanic.walker.path), { timeout: 20_000 }).toBeNull();
  const top = (await page.locator('.sheet').boundingBox())!.y;
  expect(top).toBeGreaterThan(200);
  await page.getByRole('button', { name: 'Close panel' }).tap();
  await expect(page.locator('.sheet')).toHaveCount(0);
  // Everything touchable in a room is big enough.
  const small = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>('.room button, .markr')].filter((e) => getComputedStyle(e).visibility !== 'hidden')
      .map((e) => e.getBoundingClientRect()).filter((r) => r.height < 40 || r.width < 40).length);
  expect(small).toBe(0);
  expect(await clock(page)).toMatchObject({ elapsed: 4200, playing: false });
});
