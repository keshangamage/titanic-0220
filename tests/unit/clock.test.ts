import { describe, expect, it } from 'vitest';
import * as c from '../../src/simulation/clock';
import { COLLISION_T, DEFAULT_SPEED, DURATION, MIDNIGHT_T, SPEEDS } from '../../src/simulation/constants';

const run = (s: c.ClockState, realSeconds: number, hz = 60) => {
  for (let i = 0; i < realSeconds * hz; i++) s = c.tick(s, 1 / hz);
  return s;
};

describe('clock', () => {
  it('opens paused at 11:35 PM on 14 April at 10×', () => {
    expect(c.initialClock).toMatchObject({ elapsed: 0, playing: false, speed: 10 });
    expect(c.formatClock(0)).toBe('11:35 PM');
    expect(c.formatDate(0)).toBe('14 April 1912');
  });

  it('reaches the collision after 30 real seconds at 10×, at any frame rate', () => {
    for (const hz of [24, 60, 120]) {
      const s = run(c.play(c.initialClock), 30, hz);
      expect(s.elapsed).toBeCloseTo(COLLISION_T, 3);
      expect(c.formatClock(s.elapsed)).toBe('11:40 PM');
    }
  });

  it('changes the date at midnight and nowhere else', () => {
    expect(c.formatClock(MIDNIGHT_T - 1)).toBe('11:59 PM');
    expect(c.formatDate(MIDNIGHT_T - 1)).toBe('14 April 1912');
    expect(c.formatClock(MIDNIGHT_T)).toBe('12:00 AM');
    expect(c.formatDate(MIDNIGHT_T)).toBe('15 April 1912');
  });

  it.each([[0, '11:35 PM'], [300, '11:40 PM'], [1500, '12:00 AM'], [4200, '12:45 AM'], [6900, '1:30 AM'], [9300, '2:10 AM'], [9900, '2:20 AM']])(
    'shows checkpoint %i as %s', (t, text) => expect(c.formatClock(t)).toBe(text));

  it('runs every speed at its stated rate', () => {
    for (const speed of SPEEDS) {
      const s = run(c.play(c.setSpeed(c.initialClock, speed)), 2);
      expect(s.elapsed).toBeCloseTo(2 * speed, 3);
    }
  });

  it('stops at the end, does not loop, and replays from the opening', () => {
    let s = c.seek(c.play(c.initialClock), DURATION - 5);
    s = run(s, 5);
    expect(s).toMatchObject({ elapsed: DURATION, playing: false });
    expect(run(s, 5).elapsed).toBe(DURATION);
    expect(c.play(s)).toMatchObject({ elapsed: 0, playing: true });
  });

  it('holds while the scrubber is dragged, then restores what came before', () => {
    for (const playing of [true, false]) {
      let s: c.ClockState = { ...c.initialClock, playing };
      s = c.scrubTo(c.beginScrub(s), 4200);
      expect(run(s, 3).elapsed).toBe(4200);
      expect(c.endScrub(s)).toMatchObject({ elapsed: 4200, playing });
    }
  });

  it('keeps play state and speed through seeks, and pauses on restart', () => {
    const s = c.setSpeed(c.play(c.initialClock), 30);
    expect(c.seek(s, 5000)).toMatchObject({ playing: true, speed: 30 });
    expect(c.restart(c.seek(s, 5000))).toMatchObject({ elapsed: 0, playing: false, speed: 30 });
  });

  it('clamps bad input and never leaps after a stall', () => {
    expect(c.seek(c.initialClock, -50).elapsed).toBe(0);
    expect(c.seek(c.initialClock, 1e9).elapsed).toBe(DURATION);
    expect(c.seek(c.initialClock, NaN).elapsed).toBe(0);
    expect(c.tick(c.play(c.initialClock), 600).elapsed).toBeLessThanOrEqual(DEFAULT_SPEED);
  });

  it('gives the same time in any viewer time zone', () => {
    const old = process.env.TZ;
    for (const tz of ['UTC', 'Asia/Colombo', 'America/New_York', 'Pacific/Apia']) {
      process.env.TZ = tz;
      expect(c.formatClock(4200, true)).toBe(c.formatClock(4200, true));
      expect(c.formatClock(4200)).toBe('12:45 AM');
    }
    process.env.TZ = old;
  });
});
