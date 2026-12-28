import { beforeEach, describe, expect, it } from 'vitest';
import { sourceById } from '../../src/data/sources';
import coast from '../../src/map/coast.json';
import { course, fromChart, miles, reckon, spell, toChart, type Spot } from '../../src/map/geo';
import { MOMENTS, momentAt } from '../../src/map/moments';
import { CONTACTS, HER_ROCKETS, milesOff, ny, OTHERS, RESCUE_END, saysAt, SENT, SENT_FIRST, shipById, SHIPS, spotAt, WRECK } from '../../src/map/ships';
import { beginScrub, endScrub, isPlaying, jump, nowOnScreen, restart, scrubTo, seekTo, stepBy, tickLater, togglePlay } from '../../src/map/time';
import { finest } from '../../src/photo/take';
import { at, formatLate } from '../../src/simulation/clock';
import { DURATION } from '../../src/simulation/constants';
import { readLink, writeLink } from '../../src/state/link';
import { useClock, useView } from '../../src/state/store';

const ship = (id: string) => shipById(id)!;
const toSent = (id: string, t: number) => miles(spotAt(ship(id), t), SENT);

describe('navigation', () => {
  it('measures as a navigator would', () => {
    expect(miles({ lat: 41, lon: -50 }, { lat: 42, lon: -50 })).toBeCloseTo(60, 0);
    expect(course({ lat: 41, lon: -50 }, { lat: 41, lon: -49 })).toBeCloseTo(90, 0);
    const there = reckon(SENT, 128, 58);
    expect(miles(SENT, there)).toBeCloseTo(58, 0);
    expect(course(there, SENT)).toBeCloseTo(308, 0);
  });
  it('puts places on the chart and reads them back', () => {
    for (const s of [WRECK, SENT, { lat: 52, lon: -70 }, { lat: 36, lon: -30 }]) {
      const back = fromChart(...toChart(s));
      expect(back.lat).toBeCloseTo(s.lat, 6);
      expect(back.lon).toBeCloseTo(s.lon, 6);
    }
    expect(spell(WRECK)).toBe('41° 44′ N, 49° 57′ W');
  });
});

describe('the ships', () => {
  it('stand where the records put them', () => {
    // The distances each ship reported were to the position sent, not to where Titanic lay.
    expect(miles(SENT, WRECK)).toBeCloseTo(13, 0);
    expect(miles(SENT_FIRST, WRECK)).toBeCloseTo(20, 0);
    expect(toSent('carpathia', ny(22, 38))).toBeCloseTo(58, 0);
    expect(Math.abs(toSent('mount-temple', ny(22, 40)) - 49)).toBeLessThan(2);
    expect(toSent('birma', ny(0, 25))).toBeCloseTo(70, 0);
    expect(Math.abs(toSent('birma', ny(1, 58)) - 50)).toBeLessThan(1);
    expect(Math.abs(toSent('frankfurt', ny(22, 40)) - 153)).toBeLessThan(8);
    expect(toSent('virginian', ny(23, 30))).toBeCloseTo(170, 0);
    expect(Math.abs(toSent('baltic', ny(23, 5)) - 243)).toBeLessThan(12);
    expect(Math.abs(toSent('olympic', ny(23, 24)) - 505)).toBeLessThan(12);
  });
  it('reach the boats with Carpathia at 4:05, and leave her far off at 2:20', () => {
    expect(milesOff(ship('carpathia'), at(4, 5))).toBeLessThan(2);
    expect(milesOff(ship('carpathia'), at(2, 20))).toBeGreaterThan(20);
    for (const s of SHIPS) if (!['titanic', 'carpathia'].includes(s.id)) expect(milesOff(s, RESCUE_END), s.name).toBeGreaterThan(20);
  });
  it('never go faster than they could, and never cross land', () => {
    const onLand = ({ lat, lon }: Spot) => (coast as number[][]).some((line) => {
      let odd = false;
      for (let i = 0, j = line.length - 2; i < line.length; j = i, i += 2) {
        const [ax, ay, bx, by] = [line[i], line[i + 1], line[j], line[j + 1]];
        if (ay > lat !== by > lat && lon < ((bx - ax) * (lat - ay)) / (by - ay) + ax) odd = !odd;
      }
      return odd;
    });
    const TOP: Record<string, number> = { titanic: 23, olympic: 23, carpathia: 17.5, baltic: 17.5, virginian: 18 };
    for (const s of SHIPS) for (let t = 0; t < RESCUE_END; t += 300) {
      const knots = miles(spotAt(s, t), spotAt(s, t + 300)) * 12;
      expect(knots, `${s.name} at ${formatLate(t)}`).toBeLessThanOrEqual(TOP[s.id] ?? 14);
      if (s.id !== 'cape-race') expect(onLand(spotAt(s, t)), `${s.name} at ${formatLate(t)}`).toBe(false);
    }
  });
  it('hear before they turn, and say so in order', () => {
    for (const s of SHIPS) {
      if (s.turned !== undefined) expect(s.turned, s.name).toBeGreaterThanOrEqual(s.heard!);
      expect(s.says[0][0]).toBe(0);
      for (let i = 1; i < s.says.length; i++) expect(s.says[i][0], s.name).toBeGreaterThan(s.says[i - 1][0]);
      if (s.turned !== undefined) expect(saysAt(s, s.turned).stage, s.name).toBe('coming');
      for (let i = 1; i < s.track.length; i++) expect(s.track[i][0], s.name).toBeGreaterThan(s.track[i - 1][0]);
    }
    for (const [t, id] of CONTACTS) expect(t, id).toBeGreaterThanOrEqual(ship(id).heard ?? 0);
    expect(ship('californian').heard).toBeUndefined();
    expect(CONTACTS.some(([, id]) => id === 'californian')).toBe(false);
    expect(HER_ROCKETS.every((t) => t > DURATION && t < at(4, 5))).toBe(true);
  });
  it('have sources, and say nothing the brief rules out', () => {
    for (const s of SHIPS) {
      expect(s.sources.length, s.name).toBeGreaterThan(0);
      for (const u of s.sources) expect(sourceById(u.id), u.id).toBeTruthy();
    }
    const text = JSON.stringify([SHIPS, MOMENTS, OTHERS]).toLowerCase();
    for (const myth of ['300-foot', 'unsinkable', 'explod', 'explosion']) expect(text).not.toContain(myth);
  });
});

describe('the moments', () => {
  it('run in order to the first boat', () => {
    for (let i = 1; i < MOMENTS.length; i++) expect(MOMENTS[i].t, MOMENTS[i].title).toBeGreaterThan(MOMENTS[i - 1].t);
    expect(MOMENTS.at(-1)!.t).toBe(RESCUE_END);
    for (const m of MOMENTS) {
      expect(ship(m.ship), m.title).toBeTruthy();
      expect(momentAt(m.t)).toBe(m);
    }
  });
});

describe('time over the map', () => {
  beforeEach(() => {
    useView.getState().setOver(null);
    useClock.getState().restart();
    useClock.getState().setSpeed(10);
  });
  const run = (seconds: number) => {
    for (let s = 0; s < seconds; s += 0.1) {
      useClock.getState().tick(0.1);
      tickLater(0.1);
    }
  };

  it('stops at 2:20 without the map, and goes on to 4:15 with it', () => {
    seekTo(DURATION - 5);
    togglePlay();
    run(2);
    expect([nowOnScreen(), isPlaying()]).toEqual([DURATION, false]);

    useView.getState().setOver('map');
    seekTo(DURATION - 5);
    expect(isPlaying()).toBe(false);
    togglePlay();
    run(2);
    expect(isPlaying()).toBe(true);
    expect(nowOnScreen()).toBeGreaterThan(DURATION + 5);
    expect(useClock.getState().elapsed).toBe(DURATION);
    seekTo(RESCUE_END - 5);
    expect(isPlaying()).toBe(true);
    run(2);
    expect([nowOnScreen(), isPlaying()]).toEqual([RESCUE_END, false]);
    togglePlay();
    expect([nowOnScreen(), isPlaying()]).toEqual([0, true]);
  });

  it('goes back over 2:20 as easily as on', () => {
    useView.getState().setOver('map');
    seekTo(at(3, 0));
    togglePlay();
    seekTo(at(1, 0));
    expect([useClock.getState().elapsed, isPlaying()]).toEqual([at(1, 0), true]);
    togglePlay();
    seekTo(DURATION + 4);
    stepBy(-10);
    expect(nowOnScreen()).toBe(DURATION - 6);
    stepBy(10);
    expect(nowOnScreen()).toBe(DURATION + 4);
    expect(isPlaying()).toBe(false);
    restart();
    expect(nowOnScreen()).toBe(0);
  });

  it('leaves the ship’s own clock at 2:20 when the map closes', () => {
    useView.getState().setOver('map');
    seekTo(at(3, 0));
    togglePlay();
    useView.getState().setOver(null);
    expect([nowOnScreen(), isPlaying()]).toEqual([DURATION, false]);
  });

  it('holds while the timeline is dragged, then goes on if it was playing', () => {
    useView.getState().setOver('map');
    togglePlay();
    beginScrub();
    scrubTo(at(3, 30));
    run(1);
    expect([nowOnScreen(), isPlaying()]).toEqual([at(3, 30), false]);
    endScrub();
    expect(isPlaying()).toBe(true);
    togglePlay();
    beginScrub();
    scrubTo(at(0, 30));
    endScrub();
    expect([nowOnScreen(), isPlaying()]).toEqual([at(0, 30), false]);
  });

  it('jumps between the moments of the map', () => {
    useView.getState().setOver('map');
    const seen = [0];
    for (let i = 1; i < MOMENTS.length; i++) {
      jump(1);
      seen.push(nowOnScreen());
    }
    expect(seen).toEqual(MOMENTS.map((m) => m.t));
    jump(-1);
    expect(nowOnScreen()).toBe(MOMENTS.at(-2)!.t);
  });
});

describe('links to the map', () => {
  it('reach past 2:20, which other links do not', () => {
    expect(readLink('?at=3:30&view=map')).toEqual({ t: at(3, 30), view: 'map', look: null });
    expect(readLink('?at=4:16&view=map')!.t).toBe(0);
    expect(readLink('?at=3:30&view=orbit')!.t).toBe(0);
    for (let t = 0; t <= RESCUE_END; t += 7) expect(readLink(writeLink({ t, view: 'map', look: null }))).toEqual({ t, view: 'map', look: null });
  });
});

describe('the size of a picture', () => {
  const px = (w: number, h: number, screen: number, q: 'high' | 'medium' | 'low', phone = false) => {
    const k = finest(w, h, screen, q, phone, 8192);
    return [Math.round(w * k), Math.round(h * k)];
  };
  it('is 4K on a good computer, and smaller where that would be too much', () => {
    expect(px(1280, 720, 1, 'high')).toEqual([3840, 2160]);
    expect(px(1280, 720, 1, 'low')[0]).toBeLessThan(2400);
    const [w, h] = px(390, 844, 2, 'high', true);
    expect(w * h).toBeLessThan(5.1e6);
  });
  it('is never coarser than the screen', () => expect(px(2560, 1440, 2, 'low')).toEqual([5120, 2880]));
});
