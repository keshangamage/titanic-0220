import { describe, expect, it } from 'vitest';
import { lookFor, outside, whereIs } from '../../src/accounts/go';
import { accountAt, belongsTo, readingSeconds, schedule } from '../../src/accounts/schedule';
import { availability, cutawayAvailability } from '../../src/cameras/views';
import { accountById, ACCOUNTS, PEOPLE, personOf, saidAt } from '../../src/data/accounts';
import { RESCUE_END } from '../../src/map/ships';
import { formatLate } from '../../src/simulation/clock';
import { DURATION, SPEEDS } from '../../src/simulation/constants';
import { getSceneState } from '../../src/simulation/sceneState';
import { readLink, writeLink, type LinkView } from '../../src/state/link';
import type { CameraId } from '../../src/state/store';

const VIEWS_SHOWN: LinkView[] = ['cinematic', 'orbit', 'hull', 'bridge', 'crowsnest', 'lifeboat', 'wireless', 'staircase', 'map'];
/** Without the mark that closes speech inside speech, which stands earlier where the card is shorter. */
const plain = (s: string) => s.replace(/”$/, '');

describe('the accounts', () => {
  it('are in the order of the night, each with its own name', () => {
    expect(new Set(ACCOUNTS.map((a) => a.id)).size).toBe(ACCOUNTS.length);
    ACCOUNTS.forEach((a, i) => i && expect(a.t, a.id).toBeGreaterThanOrEqual(ACCOUNTS[i - 1].t));
    for (const a of ACCOUNTS) expect(accountById(a.id)).toBe(a);
  });

  it('use every person listed, and nobody else', () => {
    expect(new Set(ACCOUNTS.map((a) => a.who))).toEqual(new Set(Object.keys(PEOPLE)));
    for (const a of ACCOUNTS) expect(personOf(a).role, a.id).toBeTruthy();
  });

  it('show on the card only words that are in the full account', () => {
    for (const a of ACCOUNTS) expect(a.words.some((w) => w.includes(plain(a.line))), a.id).toBe(true);
  });

  it('say about the same time as the clock', () => {
    for (const a of ACCOUNTS) {
      const said = /^(About )?(\d+:\d\d) ([AP]M)$/.exec(a.when);
      if (!said) continue;
      const near = [-120, -60, 0, 60, 120].map((d) => formatLate(a.t + d));
      expect(near, `${a.id}: ${a.when}`).toContain(`${said[2]} ${said[3]}`);
    }
  });

  it('link to a transcript of one of the two inquiries, with its date', () => {
    for (const a of ACCOUNTS) {
      const s = saidAt(a);
      expect(s.url, a.id).toMatch(/^https:\/\/www\.titanicinquiry\.org\/(USInq|BOTInq)\/\w+\.php(#\w+)?$/);
      expect(s.where, a.id).toMatch(/\d{1,2} (April|May|June|July) 1912/);
    }
  });
});

describe('where an account belongs', () => {
  it('is a view that can be stood in at that moment', () => {
    for (const a of ACCOUNTS) {
      if (a.view === 'map') {
        expect(a.t, a.id).toBeLessThanOrEqual(RESCUE_END);
        continue;
      }
      expect(a.t, a.id).toBeLessThan(DURATION);
      const s = getSceneState(a.t);
      expect(a.view === 'hull' ? cutawayAvailability(s) : availability(a.view as CameraId, s), a.id).toMatchObject({ ok: true });
    }
  });

  it('has a place that is still above the water, on deck or in a boat', () => {
    for (const a of ACCOUNTS) {
      if (!a.spot || a.view === 'hull') continue;
      const w = whereIs(a, getSceneState(a.t));
      expect(w, a.id).not.toBeNull();
      expect(w![1], a.id).toBeGreaterThan(0);
    }
  });

  it('is seen from somewhere, unless the view already looks that way', () => {
    for (const a of ACCOUNTS) {
      const look = lookFor(a);
      if (a.view === 'orbit') expect(look, a.id).toHaveLength(5);
      else if (a.view === 'hull') expect(look, a.id).toHaveLength(3);
      else if (['bridge', 'wireless', 'staircase'].includes(a.view)) expect(look, a.id).toHaveLength(6);
      else expect(look, a.id).toBeNull();
      expect(look?.every(Number.isFinite) ?? true, a.id).toBe(true);
    }
  });

  it('comes to the middle of the outside view, from either side of the ship', () => {
    for (const [p, az] of [[[40, 20, 14], 52], [[40, 20, -14], 52], [[-80, 12, 14], 126], [[10, 2, 16], 52]] as const) {
      const [a, el, d, tx, ty] = outside(p, az, 12, 66);
      const [ra, re] = [(a * Math.PI) / 180, (el * Math.PI) / 180];
      const cam = [tx + Math.cos(ra) * Math.cos(re) * d, Math.max(0, ty) * 0.35 + Math.sin(re) * d, Math.sin(ra) * Math.cos(re) * d];
      // The line from the camera to its target, where it passes the side of the ship.
      const u = (p[2] - cam[2]) / -cam[2];
      expect(cam[0] + (tx - cam[0]) * u).toBeCloseTo(p[0], 3);
      expect(cam[1] + (ty - cam[1]) * u).toBeCloseTo(p[1], 3);
    }
  });
});

describe('which account is on screen', () => {
  it.each(SPEEDS)('gives each one time to be read at %i×', (speed) => {
    for (const view of VIEWS_SHOWN) {
      const shown = schedule(view, speed);
      expect(shown.length, view).toBeGreaterThan(0);
      shown.forEach((s, i) => {
        expect(belongsTo(s.a, view)).toBe(true);
        const next = shown[i + 1]?.from ?? Infinity;
        expect(s.to, `${view} ${s.a.id}`).toBeLessThanOrEqual(next);
        // As long as it takes to read, in real seconds, whatever the speed.
        expect((s.to - s.from) / speed, `${view} ${s.a.id}`).toBeGreaterThanOrEqual(Math.min(readingSeconds(s.a), (next - s.from) / speed) - 1e-9);
        if (next < Infinity) expect((next - s.from) / speed).toBeGreaterThanOrEqual(readingSeconds(s.a) - 1e-9);
      });
    }
  });

  it('shows the main ones in the view they belong to, at every speed up to the usual one', () => {
    for (const speed of [1, 5, 10])
      for (const view of VIEWS_SHOWN) {
        const shown = new Set(schedule(view, speed).map((s) => s.a.id));
        const own = ACCOUNTS.filter((a) => a.lead && a.view === view);
        expect(own.filter((a) => !shown.has(a.id)).map((a) => a.id), `${view} at ${speed}×`).toEqual([]);
      }
  });

  it('leaves out, at a normal pace, only some of those who spoke of the same few seconds', () => {
    const seen = new Set(VIEWS_SHOWN.flatMap((v) => schedule(v, 1).map((s) => s.a.id)));
    for (const a of ACCOUNTS.filter((x) => !seen.has(x.id)))
      expect(ACCOUNTS.some((b) => b !== a && seen.has(b.id) && Math.abs(b.t - a.t) < 30), a.id).toBe(true);
  });

  it('is the same going forwards and backwards', () => {
    const times = Array.from({ length: 2000 }, (_, i) => i * 5);
    const there = times.map((t) => accountAt(t, 'orbit', 10)?.id);
    const back = [...times].reverse().map((t) => accountAt(t, 'orbit', 10)?.id).reverse();
    expect(back).toEqual(there);
    expect(new Set(there).size).toBeGreaterThan(15);
  });

  it('never appears before its moment, and leaves the ending alone', () => {
    for (let t = 0; t < DURATION; t += 7) {
      const a = accountAt(t, 'cinematic', 10);
      if (a) expect(a.t).toBeLessThanOrEqual(t);
    }
    for (const v of VIEWS_SHOWN) if (v !== 'map') expect(accountAt(DURATION, v, 10)).toBeNull();
  });
});

describe('a link to an account', () => {
  it('needs only its name', () => {
    expect(readLink('?read=hichens-wheel')).toMatchObject({ t: accountById('hichens-wheel')!.t, view: 'bridge', read: 'hichens-wheel' });
    expect(readLink('?read=Hichens-Wheel ')).toMatchObject({ read: 'hichens-wheel' });
    expect(readLink('?read=nobody')).toBeNull();
    expect(readLink('?at=1:30&read=nobody')).toEqual({ t: 6900, view: 'cinematic', look: null });
  });

  it('reads back as it was written', () => {
    for (const a of ACCOUNTS) {
      const place = { t: a.t, view: a.view, look: null, read: a.id };
      expect(readLink(writeLink(place)), a.id).toEqual(place);
    }
  });
});
