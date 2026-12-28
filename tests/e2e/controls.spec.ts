import { expect, test, clock, open, seek, view } from './helpers';

test('keys work, and stay out of the way of native controls', async ({ page }) => {
  await open(page);
  await page.keyboard.press('ArrowRight');
  expect((await clock(page)).elapsed).toBe(10);
  await page.keyboard.press('ArrowLeft');
  expect((await clock(page)).elapsed).toBe(0);
  await seek(page, 4200);
  for (const [k, id] of [['1', 'cinematic'], ['2', 'orbit'], ['3', 'bridge'], ['4', 'crowsnest'], ['5', 'lifeboat'], ['7', 'wireless'], ['8', 'staircase'], ['6', 'underwater']]) {
    await page.keyboard.press(k);
    expect((await view(page)).camera).toBe(id);
  }
  await page.keyboard.press('x');
  expect((await view(page)).cutaway).toBe(true);
  await page.keyboard.press('Escape');
  expect(await view(page)).toMatchObject({ cutaway: false, camera: 'underwater' });

  const speed = page.locator('.speed select');
  await speed.focus();
  await page.keyboard.press('1');
  expect((await view(page)).camera).toBe('underwater');
  await speed.selectOption('60');
  expect((await clock(page)).speed).toBe(60);
  await speed.evaluate((e: HTMLElement) => e.blur());

  // A focused button takes Space for itself.
  await page.getByRole('button', { name: 'Settings', exact: true }).focus();
  await page.keyboard.press('Space');
  expect(await view(page)).toMatchObject({ sheet: 'settings' });
  expect((await clock(page)).playing).toBe(false);
});

test('a view that isn’t there says why and offers the way to it', async ({ page }) => {
  await open(page);
  await page.locator('.view', { hasText: 'Lifeboat' }).click();
  await expect(page.locator('.sheet')).toContainText('No boat has been lowered yet');
  expect((await view(page)).camera).toBe('orbit');
  await page.getByRole('button', { name: /Go to the first boat/ }).click();
  expect((await view(page)).camera).toBe('lifeboat');
  expect((await clock(page)).elapsed).toBeGreaterThan(3900);
});

test('a view the sea takes moves outside, explains, and returns on rewind', async ({ page }) => {
  await open(page);
  await page.keyboard.press('3');
  await seek(page, 9870);
  await expect(page.locator('.notice')).toContainText('The bridge is under water by now');
  expect((await view(page)).camera).toBe('cinematic');
  await expect(page.locator('.view', { hasText: 'Bridge' })).toHaveAttribute('data-off', 'true');
  await seek(page, 300);
  await expect(page.locator('.view', { hasText: 'Bridge' })).not.toHaveAttribute('data-off', 'true');
  await page.keyboard.press('3');
  expect((await view(page)).camera).toBe('bridge');
});

test('the cutaway closes itself at the breakup and says why', async ({ page }) => {
  await open(page);
  await seek(page, 9715);
  await page.keyboard.press('x');
  expect((await view(page)).cutaway).toBe(true);
  await page.keyboard.press('Space');
  await expect(page.locator('.notice')).toContainText('The hull has parted');
  expect(await view(page)).toMatchObject({ cutaway: false, camera: 'orbit' });
});

test('touching a compartment opens its story', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  await page.keyboard.press('x');
  await expect.poll(() => page.evaluate(() => window.titanic.live.cut)).toBe(1);
  await page.waitForTimeout(700);
  const b = (await page.locator('.cutlabel', { hasText: 'Boiler room 4' }).boundingBox())!;
  await page.mouse.click(b.x + b.width / 2, b.y - 26);
  await expect(page.locator('.sheet h3')).toHaveText('Boiler room 4');
  await expect(page.locator('.sheet')).toContainText('How water got here');
  expect(await page.locator('.sheet').innerText()).not.toMatch(/\d\s?%/);
});

test('sound starts muted, turns on with a click and off again', async ({ page }) => {
  await open(page);
  const on = page.getByRole('button', { name: 'Turn sound on' });
  await expect(on).toHaveAttribute('aria-pressed', 'false');
  await on.click();
  await expect(page.getByRole('button', { name: 'Mute sound' })).toBeVisible();
  await page.waitForTimeout(1200);
  await expect(page.getByRole('button', { name: 'Mute sound' })).toBeVisible();
  await page.keyboard.press('m');
  await expect(on).toBeVisible();
  // A new visit always starts quiet.
  await page.keyboard.press('m');
  await page.reload();
  await page.waitForFunction(() => window.titanic?.ready === true);
  await expect(on).toBeVisible();
});

test('full screen, settings and saved preferences', async ({ page }) => {
  await open(page);
  await page.getByRole('button', { name: 'Full screen' }).click();
  await expect.poll(() => page.evaluate(() => document.fullscreenElement !== null)).toBe(true);
  await page.evaluate(() => document.exitFullscreen());
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.getByRole('switch', { name: /Reduce motion/ }).check();
  await page.getByRole('button', { name: 'Visibility assist' }).click();
  await page.reload();
  await page.waitForFunction(() => window.titanic?.ready === true);
  expect(await page.evaluate(() => { const p = window.titanic.prefs.getState(); return [p.reducedMotion, p.visibilityAssist]; })).toEqual([true, true]);
  // With motion reduced, views change at once.
  await page.keyboard.press('x');
  await page.waitForTimeout(80);
  expect(await page.evaluate(() => window.titanic.live.cut)).toBe(1);
});

test('nothing overlaps or leaves the window as it is resized', async ({ page }) => {
  await open(page);
  await seek(page, 4200);
  for (const [width, height] of [[1280, 720], [1920, 1080], [1024, 768], [820, 1180], [844, 390]]) {
    await page.setViewportSize({ width, height });
    await page.waitForTimeout(250);
    const bad = await page.evaluate(() => {
      const box = (s: string) => [...document.querySelectorAll<HTMLElement>(s)].filter((e) => e.offsetParent !== null || e.getClientRects().length).map((e) => ({ s, r: e.getBoundingClientRect() })).filter((x) => x.r.width > 1);
      const parts = ['.mark', '.top__tools', '.clock__time', '.clock__event', '.views', '.timeline__track', '.transport'].flatMap(box);
      const out: string[] = [];
      for (const { s, r } of parts) if (r.left < -11 || r.right > innerWidth + 11 || r.top < 0 || r.bottom > innerHeight + 1) out.push(`${s} leaves the window`);
      for (let i = 0; i < parts.length; i++)
        for (let j = i + 1; j < parts.length; j++) {
          const a = parts[i].r;
          const b = parts[j].r;
          if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) out.push(`${parts[i].s} over ${parts[j].s}`);
        }
      return out;
    });
    expect(bad, `${width}×${height}`).toEqual([]);
  }
});

test('without WebGL the night is still readable and the clock still runs', async ({ page }) => {
  await page.addInitScript(() => {
    const real = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function (this: HTMLCanvasElement, kind: string, ...rest: unknown[]) {
      return kind.startsWith('webgl') ? null : (real as (...a: unknown[]) => unknown).call(this, kind, ...rest);
    } as typeof real;
  });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'The night as text' })).toBeVisible();
  await expect(page.locator('.plain')).toContainText('WebGL 2 is unavailable');
  await page.locator('.plain .events button', { hasText: 'Iceberg collision' }).click();
  await expect(page.locator('.clock__title')).toHaveText('Iceberg collision');
  await page.locator('.ib--play').click();
  await expect.poll(async () => (await clock(page)).elapsed).toBeGreaterThan(303);
});
