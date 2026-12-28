import { expect, test as base, type Page } from '@playwright/test';
import type { RoomData } from '../../src/rooms/types';

interface Handle {
  ready: boolean;
  clock: { getState(): { elapsed: number; playing: boolean; speed: number; seek(t: number): void; play(): void; pause(): void; setSpeed(s: number): void } };
  view: { getState(): { camera: string; cutaway: boolean; today: boolean; outline: boolean; over: string | null; sheet: { kind: string; id?: string } | null; setOver(o: 'map' | 'photo' | null): void } };
  nowOnScreen(): number;
  seekTo(t: number): void;
  prefs: { getState(): Record<string, unknown> & { set(p: Record<string, unknown>): void } };
  live: { state: Record<string, unknown>; cut: number };
  getSceneState(t: number): unknown;
  rooms: { getState(): { shown: string | null; thing: string | null; today: boolean } };
  passage: { s: number };
  walker: {
    eye: [number, number, number];
    wreck: null | { field: { at(p: [number, number, number]): number } };
    pos: [number, number, number]; yaw: number; pitch: number; path: unknown[] | null;
    asset: null | {
      data: RoomData;
      walk: { canStand(x: number, z: number, y: number): boolean };
    };
  };
  placeWalker(p: [number, number, number], yaw: number, pitch: number): void;
}
declare global {
  interface Window { titanic: Handle }
}

/** Every test fails if the page logs an error or a file is missing. */
export const test = base.extend<{ allowErrors: boolean; cleanConsole: void }>({
  allowErrors: [false, { option: true }],
  cleanConsole: [
    async ({ page, allowErrors }, use) => {
      const errors: string[] = [];
      page.on('console', (m) => m.type() === 'error' && errors.push(m.text()));
      page.on('pageerror', (e) => errors.push(String(e)));
      page.on('response', (r) => r.status() >= 400 && errors.push(`${r.status()} ${r.url()}`));
      await use();
      if (!allowErrors) expect(errors, 'console errors').toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };

/** Opens the app at low detail, so several can run side by side. */
export async function open(page: Page, prefs: Record<string, unknown> = { quality: 'low' }, path = '/'): Promise<void> {
  await page.addInitScript((p) => {
    if (!sessionStorage.getItem('seeded')) localStorage.setItem('titanic-0220:prefs', JSON.stringify(p));
    sessionStorage.setItem('seeded', '1');
  }, prefs);
  await page.goto(path);
  await page.waitForFunction(() => window.titanic?.ready === true, null, { timeout: 40_000 });
}
export const clock = (page: Page) =>
  page.evaluate(() => {
    const { elapsed, playing, speed } = window.titanic.clock.getState();
    return { elapsed, playing, speed };
  });
export const view = (page: Page) =>
  page.evaluate(() => {
    const { camera, cutaway, over, sheet } = window.titanic.view.getState();
    return { camera, cutaway, over, sheet: sheet?.kind ?? null };
  });
export const seek = (page: Page, t: number) => page.evaluate((x) => window.titanic.clock.getState().seek(x), t);
export const time = (page: Page) => page.locator('.clock__time');

export async function expectClock(page: Page, label: string) {
  await expect(time(page)).toHaveAttribute('aria-label', `Ship time ${label}`);
}
/** The time on screen, which over the rescue map goes on after 2:20 AM. */
export const now = (page: Page) => page.evaluate(() => window.titanic.nowOnScreen());

/** Waits until the room on screen is the one of that night, or the one in the wreck, with nothing in between. */
export const settledIn = (page: Page, room: string, today: boolean) =>
  page.waitForFunction(([r, d]) => { const s = window.titanic.rooms.getState(); return s.shown === r && s.today === d && window.titanic.passage.s === (d ? 1 : 0); }, [room, today] as const, { timeout: 30_000 });
