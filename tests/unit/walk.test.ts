import { describe, expect, it } from 'vitest';
import type { Vec3 } from '../../src/simulation/types';
import { createWalk, RADIUS } from '../../src/rooms/walk';

/** A hall, a stair rising 2.4 m along +x beside it, and a gallery above half of the hall. */
const room = {
  floors: [
    { id: 'hall', poly: [[0, 0], [10, 0], [10, 6], [0, 6]] as [number, number][], y: [0, 0, 0, 0] },
    { id: 'stair', poly: [[10, 0], [14, 0], [14, 2], [10, 2]] as [number, number][], y: [0, 2.4, 2.4, 0] },
    { id: 'landing', poly: [[14, 0], [16, 0], [16, 6], [14, 6]] as [number, number][], y: [2.4, 2.4, 2.4, 2.4] },
    { id: 'gallery', poly: [[4, 4], [14, 4], [14, 6], [4, 6]] as [number, number][], y: [2.4, 2.4, 2.4, 2.4] },
  ],
  blocks: [
    { poly: [[3, 0], [3.4, 0], [3.4, 4], [3, 4]] as [number, number][], y0: 0, y1: 2 },
    { poly: [[6, 2], [7, 2], [7, 3], [6, 3]] as [number, number][], y0: 0, y1: 0.8 },
  ],
};
const w = createWalk(room);
const length = (from: Vec3, path: Vec3[]) => path.reduce((s, p, i) => s + Math.hypot(...p.map((v, k) => v - (i ? path[i - 1] : from)[k])), 0);

describe('walking', () => {
  it('stands on floors, clear of edges and furniture', () => {
    expect(w.canStand(1.5, 3, 0)).toBe(true);
    expect(w.canStand(0.1, 3, 0)).toBe(false);
    expect(w.canStand(3.2, 2, 0)).toBe(false);
    expect(w.canStand(3.4 + RADIUS - 0.1, 2, 0)).toBe(false);
    expect(w.canStand(6.5, 2.5, 0)).toBe(false);
    expect(w.canStand(20, 3, 0)).toBe(false);
  });

  it('knows which level it is on', () => {
    expect(w.floor(6, 5, 0)).toBeCloseTo(0);
    expect(w.floor(6, 5, 2.4)).toBeCloseTo(2.4);
    expect(w.floor(12, 1, 1)).toBeCloseTo(1.2);
    expect(w.floor(6, 1, 2.4)).toBeNull();
  });

  it('slides along a wall instead of stopping dead, and never goes through it', () => {
    let p: Vec3 = [2.4, 0, 1];
    for (let i = 0; i < 40; i++) p = w.move(p, 0.05, 0.05);
    expect(p[0]).toBeLessThan(3 - RADIUS + 0.13);
    expect(p[2]).toBeGreaterThan(1.8);
  });

  it('climbs the stair to the gallery by walking', () => {
    let p: Vec3 = [9, 0, 1];
    for (let i = 0; i < 120; i++) p = w.move(p, 0.05, 0);
    expect(p[0]).toBeGreaterThan(14);
    expect(p[1]).toBeCloseTo(2.4, 1);
  });

  it('finds the way round a wall and up the stair, and only through places one can stand', () => {
    const from: Vec3 = [1, 0, 1];
    const to: Vec3 = [5, 2.4, 5];
    const path = w.route(from, to)!;
    expect(path).not.toBeNull();
    expect(path.at(-1)![0]).toBeCloseTo(5);
    expect(path.at(-1)![1]).toBeCloseTo(2.4);
    expect(length(from, path)).toBeLessThan(32);
    let y = 0;
    [from, ...path].reduce((a, b) => {
      for (let k = 0; k <= 40; k++) {
        const x = a[0] + ((b[0] - a[0]) * k) / 40, z = a[2] + ((b[2] - a[2]) * k) / 40;
        // Two centimetres of slack, for the corner of a grid cell.
        expect([[0, 0], [0.02, 0], [-0.02, 0], [0, 0.02], [0, -0.02]].some(([a_, b_]) => w.canStand(x + a_, z + b_, y))).toBe(true);
        y = w.floor(x, z, y)!;
      }
      return b;
    });
  });

  it('goes to the nearest free spot when asked for the inside of a table', () => {
    const path = w.route([5, 0, 1], [6.5, 0, 2.5])!;
    const end = path.at(-1)!;
    expect(w.canStand(end[0], end[2], 0)).toBe(true);
    expect(Math.hypot(end[0] - 6.5, end[2] - 2.5)).toBeLessThan(1.2);
  });

  it('keeps out of forbidden places, such as deep water', () => {
    const dry = (p: Vec3) => p[1] > 1;
    expect(w.nearest([1, 0, 1], dry)![1]).toBeGreaterThan(1);
    expect(w.route([15, 2.4, 1], [1, 0, 1], dry)!.every(dry)).toBe(true);
    const p = w.move([12, 1.2, 1], -3, 0, dry);
    expect(p[1]).toBeGreaterThan(1);
  });

  it('answers quickly on a deck-sized place', () => {
    const big = createWalk({ floors: [{ id: 'd', poly: [[0, 0], [30, 0], [30, 18], [0, 18]], y: [0, 0.3, 0.3, 0] }], blocks: [{ poly: [[14, 1], [15, 1], [15, 18], [14, 18]], y0: 0, y1: 2 }] });
    const t = performance.now();
    expect(big.route([1, 0, 17], [29, 0.3, 17])).not.toBeNull();
    expect(performance.now() - t).toBeLessThan(120);
  });
});
