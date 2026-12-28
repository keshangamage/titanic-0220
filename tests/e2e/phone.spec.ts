import { expect, expectClock, test, clock, open, seek, settledIn, view } from './helpers';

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

test('photo mode fits a phone, and hands the picture to its share sheet', async ({ page }) => {
  await page.addInitScript(() => {
    const w = window as unknown as { shared: { type: string; size: number; name: string } };
    Object.defineProperty(navigator, 'canShare', { value: () => true });
    Object.defineProperty(navigator, 'share', { value: (d: ShareData) => { const [f] = d.files!; w.shared = { type: f.type, size: f.size, name: f.name }; return Promise.resolve(); } });
  });
  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height: 700 });
    if (width === 390) await open(page, { quality: 'low' }, '/?at=1:50&view=orbit');
    if (width === 390) await page.getByRole('button', { name: 'Photo mode' }).tap();
    for (const shape of ['Full view', 'Wide', 'Square', 'Tall']) {
      await page.getByRole('button', { name: shape, exact: true }).tap();
      const wrong = await page.evaluate(() => {
        const bar = document.querySelector('.photo__bar')!.getBoundingClientRect();
        const pic = document.querySelector('.canvas')!.getBoundingClientRect();
        const full = document.querySelector<HTMLElement>('.app')!.dataset.shape === 'full';
        const out = [...document.querySelectorAll<HTMLElement>('.photo__bar button')].filter((b) => { const r = b.getBoundingClientRect(); return r.height < 40 || r.width < 40 || r.left < 0 || r.right > innerWidth || b.scrollWidth > b.clientWidth + 1; }).map((b) => `${b.textContent} does not fit`);
        if (!full && pic.top < bar.bottom) out.push('the picture is under the controls');
        if (pic.left < 0 || pic.right > innerWidth + 0.5 || pic.bottom > innerHeight + 0.5) out.push('the picture runs off the screen');
        return out;
      });
      expect(wrong, `${shape} at ${width}`).toEqual([]);
    }
  }
  await page.getByRole('button', { name: 'Save picture' }).tap();
  await expect.poll(() => page.evaluate(() => (window as unknown as { shared?: object }).shared), { timeout: 15_000 }).toMatchObject({ type: 'image/jpeg', name: 'titanic-1-50-00-am.jpg' });
  await page.getByRole('button', { name: 'Leave photo mode' }).tap();
  await expect(page.locator('.dock')).toBeVisible();
});

test('the rescue map fits a phone, and a ship is chosen with a finger', async ({ page }) => {
  await open(page, { quality: 'low' });
  await page.getByRole('button', { name: 'Rescue map' }).tap();
  await page.evaluate(() => window.titanic.seekTo(12000));
  for (const width of [390, 320]) {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 640 });
    await page.waitForTimeout(700);
    const wrong = await page.evaluate(() =>
      [...document.querySelectorAll<HTMLElement>('.top button, .dock button, .dock select')].filter((e) => e.getClientRects().length)
        .filter((e) => { const r = e.getBoundingClientRect(); return r.height < 34 || r.width < 34 || r.left < -1 || r.right > innerWidth + 1 || (e.tagName === 'BUTTON' && !e.matches('.clock__event') && e.scrollWidth > e.clientWidth + 1); })
        .map((e) => e.getAttribute('aria-label') ?? e.textContent));
    expect(wrong, `at ${width}`).toEqual([]);
    const names = await page.locator('.shipname').evaluateAll((all) => all.filter((e) => (e as HTMLElement).style.visibility === 'visible').map((e) => { const r = e.getBoundingClientRect(); return { n: e.textContent, x0: r.left, x1: r.right }; }));
    expect(names.length).toBeGreaterThan(2);
    for (const { n, x0, x1 } of names) expect(x0 >= 0 && x1 <= width, `${n} at ${width}`).toBe(true);
  }
  await page.locator('.shipname', { hasText: 'Carpathia' }).tap();
  await expect(page.locator('.sheet')).toContainText('Cunard Line');
  await page.getByRole('button', { name: 'Close panel' }).tap();
  await page.getByRole('button', { name: 'List' }).tap();
  await expect(page.locator('.ships li')).toHaveCount(11);
  await page.getByRole('button', { name: 'Close panel' }).tap();
  await page.getByRole('button', { name: 'Close the map' }).tap();
  await expect(page.locator('.map')).toHaveCount(0);
  await expectClock(page, '2:20 AM');
});

test('what people said can be read and found by touch', async ({ page }) => {
  await open(page, { quality: 'low', reducedMotion: true });
  await seek(page, 5585);
  const card = page.locator('.said');
  await expect(card).toContainText('Eloise Smith');
  const hide = (await card.getByRole('button', { name: 'Hide this account' }).boundingBox())!;
  expect(Math.min(hide.width, hide.height)).toBeGreaterThanOrEqual(44);
  await card.getByTitle('Read the whole account').tap();
  const sheet = page.locator('.sheet');
  await expect(sheet).toContainText('Eloise Smith');
  await sheet.getByRole('button', { name: /^Next: / }).tap();
  await expect(sheet).toContainText('Frederick Ray');
  await page.getByRole('button', { name: 'Close panel' }).tap();
  await page.getByRole('button', { name: 'Events' }).tap();
  await sheet.getByRole('button', { name: 'Accounts' }).tap();
  await sheet.getByRole('button', { name: /Charles Joughin.*under the water/ }).tap();
  await expectClock(page, '2:19 AM');
  const mark = (await page.locator('.pin button').boundingBox())!;
  expect(mark.y).toBeLessThan((await sheet.boundingBox())!.y);
});

test('the wreck fits a phone: the switch, the years, the outline and the panels', async ({ page }) => {
  await open(page, { quality: 'low', reducedMotion: true }, '/?at=today&view=bridge');
  await settledIn(page, 'bridge', true);
  const wrong = await page.evaluate(() => {
    const seen = [...document.querySelectorAll<HTMLElement>('.top button, .room button, .views--wreck button, .transport--wreck button')]
      .map((e) => ({ name: e.getAttribute('aria-label') ?? e.textContent ?? '', r: e.getBoundingClientRect(), e })).filter(({ r }) => r.width > 0);
    const out = seen.filter(({ r }) => r.left < 0 || r.right > innerWidth + 0.5 || r.height < 44).map(({ name, r }) => `${name} ${Math.round(r.width)}×${Math.round(r.height)}`);
    const words = [...document.querySelectorAll<HTMLElement>('.years span, .clock__event span')].filter((e) => e.children.length === 0 && e.getClientRects().length).map((e) => ({ name: e.textContent ?? '', r: e.getBoundingClientRect() }));
    words.forEach((a, i) => words.slice(i + 1).forEach((b) => {
      if (Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left) > 0 && Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top) > 1) out.push(`${a.name} meets ${b.name}`);
    }));
    return out;
  });
  expect(wrong).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.getByRole('button', { name: '1912 outline' }).tap();
  await expect(page.getByRole('button', { name: '1912 outline' })).toHaveAttribute('aria-pressed', 'true');
  await page.getByRole('button', { name: 'What’s here' }).tap();
  await page.locator('.sheet').getByRole('button', { name: /^The telegraphs/ }).tap();
  await expect(page.locator('.sheet h3')).toHaveText('The telegraphs');
  expect((await page.locator('.sheet').boundingBox())!.y).toBeGreaterThan(200);
  await page.getByRole('button', { name: 'Close panel' }).tap();
  await page.locator('.era').getByRole('button', { name: '1912' }).tap();
  await settledIn(page, 'bridge', false);
  await expectClock(page, '11:35 PM');
});
