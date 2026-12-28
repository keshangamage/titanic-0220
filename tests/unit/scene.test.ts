import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { availability, cutawayAvailability, LIFEBOAT_FROM, VIEWS } from '../../src/cameras/views';
import { SHOTS, shotAt } from '../../src/cameras/cinematic';
import { BOATS } from '../../src/data/boats';
import { BULKHEADS, COMPARTMENTS, DAMAGE } from '../../src/data/compartments';
import { BREAK_T, ICEBERG_CONTACT, LIGHTS_OUT_T } from '../../src/data/motion';
import { HULL_TABLE } from '../../src/data/ship';
import { toShip, toWorld } from '../../src/simulation/attitude';
import * as c from '../../src/simulation/clock';
import { COLLISION_T, DURATION } from '../../src/simulation/constants';
import { getSceneState, icebergAt } from '../../src/simulation/sceneState';

const deg = (r: number) => (r * 180) / Math.PI;
const EVERY = Array.from({ length: 100 }, (_, i) => i * 100);

describe('getSceneState', () => {
  it('depends on nothing but the time asked for', () => {
    const first = EVERY.map((t) => JSON.stringify(getSceneState(t)));
    const shuffled = [...EVERY].sort((a, b) => Math.sin(a) - Math.sin(b));
    for (const t of shuffled) expect(JSON.stringify(getSceneState(t))).toBe(first[t / 100]);
  });

  it('is the same reached by playing, seeking or rewinding', () => {
    let played = c.play(c.setSpeed(c.initialClock, 60));
    while (played.elapsed < 6900) played = c.tick(played, 1 / 8);
    const t = played.elapsed;
    const sought = c.seek(c.initialClock, t);
    const rewound = c.seek(c.seek(c.initialClock, DURATION), t);
    const want = JSON.stringify(getSceneState(t));
    expect(JSON.stringify(getSceneState(sought.elapsed))).toBe(want);
    expect(JSON.stringify(getSceneState(rewound.elapsed))).toBe(want);
  });

  it('returns fully to the opening after 1:30 AM', () => {
    const opening = getSceneState(0);
    getSceneState(6900);
    const again = getSceneState(c.restart(c.seek(c.initialClock, 6900)).elapsed);
    expect(again).toEqual(opening);
    expect(again.compartments.every((k) => k.stage === 'dry' && k.surfaceY === null)).toBe(true);
    expect(again.boats.every((b) => b.status === 'stowed')).toBe(true);
    expect(again.rockets).toHaveLength(0);
    expect(again.broken).toBe(false);
    expect(again.lights.main).toBeCloseTo(1);
  });

  it('has no missing or broken numbers at any moment', () => {
    const check = (v: unknown, path: string): void => {
      if (typeof v === 'number') expect(Number.isFinite(v), path).toBe(true);
      else if (v && typeof v === 'object') for (const [k, x] of Object.entries(v)) check(x, `${path}.${k}`);
    };
    for (const t of [...EVERY, BREAK_T, BREAK_T + 1, DURATION]) check(getSceneState(t), String(t));
  });

  it('moves smoothly, with no jump between seconds', () => {
    for (let t = 0; t < DURATION; t += 1) {
      const a = getSceneState(t);
      const b = getSceneState(t + 1);
      if (a.broken !== b.broken) continue;
      const pa = toWorld(a.stern, [-100, 12, 0]);
      const pb = toWorld(b.stern, [-100, 12, 0]);
      expect(Math.hypot(pa[0] - pb[0], pa[1] - pb[1], pa[2] - pb[2]), `stern at ${t}`).toBeLessThan(6);
    }
  }, 20000);
});

describe('the sinking', () => {
  it('keeps the bow going down and never lists absurdly', () => {
    let last = -1;
    for (const t of [900, 1500, 3000, 4200, 6000, 6900, 8000, 9000, 9600]) {
      const s = getSceneState(t);
      const trim = -deg(s.bow.pitch);
      expect(trim).toBeGreaterThan(last);
      last = trim;
      expect(Math.abs(deg(s.bow.roll))).toBeLessThan(13);
    }
  });

  it('leaves nothing of the ship above water at 2:20 AM', () => {
    const s = getSceneState(DURATION);
    for (const p of [[-138, 25, 0], [-103, 60, 0], [-60, 30, 12], [-23, 30, 0]] as const)
      expect(toWorld(s.stern, p)[1]).toBeLessThan(0);
    expect(s.gone).toBe(true);
    expect(s.lights.main).toBe(0);
  });

  it('loses its lights just before the hull parts', () => {
    expect(getSceneState(LIGHTS_OUT_T - 120).lights.main).toBeGreaterThan(0.1);
    expect(getSceneState(BREAK_T).lights.main).toBe(0);
  });

  it('joins bow and stern exactly at the moment of parting', () => {
    const s = getSceneState(BREAK_T);
    const p = [-23, 2, 0] as const;
    const a = toWorld(s.bow, p);
    const b = toWorld(s.stern, p);
    expect(Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])).toBeLessThan(1.5);
  });

  it('converts between ship and world frames without loss', () => {
    const pose = getSceneState(9300).bow;
    const p = [70, 20, -9] as const;
    toShip(pose, toWorld(pose, p)).forEach((v, i) => expect(v).toBeCloseTo(p[i], 6));
  });
});

describe('flooding', () => {
  it('matches compartments to the bulkheads between them', () => {
    expect(COMPARTMENTS).toHaveLength(16);
    BULKHEADS.forEach((b, i) => {
      expect(COMPARTMENTS[i].x0).toBe(b.x);
      expect(COMPARTMENTS[i + 1].x1).toBe(b.x);
    });
  });

  it('never rises above the sea outside or falls below the floor', () => {
    for (const t of EVERY) {
      const s = getSceneState(t);
      s.compartments.forEach((k, i) => {
        if (k.surfaceY === null) return;
        const q = COMPARTMENTS[i];
        const floor = toWorld(s.bow, [(q.x0 + q.x1) / 2, q.floor, 0])[1];
        expect(k.surfaceY).toBeLessThanOrEqual(1e-6);
        expect(k.surfaceY).toBeGreaterThanOrEqual(floor - 1e-6);
      });
    }
  });

  it('never drains, and only starts after the collision', () => {
    expect(getSceneState(COLLISION_T).compartments.every((k) => k.head === 0)).toBe(true);
    COMPARTMENTS.forEach((_, i) => {
      let last = 0;
      for (const t of EVERY) {
        const h = getSceneState(t).compartments[i].head;
        expect(h).toBeGreaterThanOrEqual(last - 1e-9);
        last = h;
      }
    });
  });

  it('keeps the damage to small separate openings in the forward spaces', () => {
    const forward = COMPARTMENTS.filter((k) => k.struck);
    expect(forward.map((k) => k.id)).toEqual(['forepeak', 'hold1', 'hold2', 'hold3', 'br6', 'br5']);
    expect(DAMAGE.length).toBeGreaterThan(1);
    for (const d of DAMAGE) expect(d.x1 - d.x0).toBeLessThan(15);
  });
});

describe('the iceberg', () => {
  const raw = readFileSync('public/assets/hull.bin');
  const mm = new Uint16Array(raw.buffer, raw.byteOffset, raw.length / 2);
  const half = (x: number, y: number) => {
    const { nx, ny, x0, x1, y0, y1 } = HULL_TABLE;
    const i = Math.round(((x - x0) / (x1 - x0)) * nx - 0.5);
    const j = Math.round(((y - y0) / (y1 - y0)) * ny - 0.5);
    return i < 0 || i >= nx ? 0 : mm[j * nx + i] / 1000;
  };
  it('comes closest at the bow, then clears the side', () => {
    const gap = (t: number) => {
      const p = icebergAt(t, ICEBERG_CONTACT);
      let g = Infinity;
      for (let x = -130; x <= 130; x += 2) if (Math.abs(x - p.x) < 25) g = Math.min(g, p.z - 14.6 - half(x, 10));
      return g;
    };
    // Above the water the ice passes within two metres. The contact itself is below.
    expect(gap(300)).toBeLessThan(2);
    for (let t = 296; t < 330; t++) expect(gap(t), `t=${t}`).toBeGreaterThan(-0.8);
    expect(gap(312)).toBeGreaterThan(gap(302));
    expect(gap(318)).toBeGreaterThan(5);
  });
});

describe('boats', () => {
  it('carries twenty, each with a time and place', () => {
    expect(BOATS).toHaveLength(20);
    expect(new Set(BOATS.map((b) => b.id)).size).toBe(20);
  });
  it('hangs them outside the ship’s side all the way down', () => {
    for (const b of BOATS.filter((q) => q.how === 'lowered'))
      for (let t = b.launch - 325; t < b.launch; t += 25) {
        const k = getSceneState(t).boats.find((q) => q.id === b.id)!;
        expect(k.frame).toBe('ship');
        // Beam 28.2 m, boats about 2.7 m wide.
        expect(Math.abs(k.position[2]), `boat ${b.id} at ${t}`).toBeGreaterThan(14.1 + 1.35);
      }
  });
  it('has them all away or afloat by the end, clear of the hull', () => {
    const s = getSceneState(9600);
    for (const b of s.boats) expect(['afloat', 'floated-off', 'swung-out', 'stowed', 'lowering']).toContain(b.status);
    const end = getSceneState(DURATION);
    for (const b of end.boats) expect(b.frame).toBe('world');
  });
});

describe('views', () => {
  it('offers the lifeboat only once one is away, with a way to get there', () => {
    const early = availability('lifeboat', getSceneState(0));
    expect(early.ok).toBe(false);
    if (!early.ok) expect(early.jump?.t).toBe(LIFEBOAT_FROM);
    expect(availability('lifeboat', getSceneState(LIFEBOAT_FROM)).ok).toBe(true);
  });
  it('closes the bridge and crow’s nest when the sea takes them, and gives them back on rewind', () => {
    for (const id of ['bridge', 'crowsnest'] as const) {
      expect(availability(id, getSceneState(4200)).ok).toBe(true);
      const lost = availability(id, getSceneState(DURATION));
      expect(lost.ok).toBe(false);
      if (!lost.ok) expect(lost.reason.length).toBeGreaterThan(20);
      expect(availability(id, getSceneState(300)).ok).toBe(true);
    }
  });
  it('ends the cutaway at the breakup and explains why', () => {
    expect(cutawayAvailability(getSceneState(BREAK_T - 1)).ok).toBe(true);
    const a = cutawayAvailability(getSceneState(BREAK_T));
    expect(a.ok).toBe(false);
  });
  it('covers the whole night with cinematic shots, without gaps', () => {
    expect(SHOTS[0].t0).toBe(0);
    for (let i = 1; i < SHOTS.length; i++) expect(SHOTS[i].t0).toBe(SHOTS[i - 1].t1);
    expect(SHOTS.at(-1)!.t1).toBeGreaterThan(DURATION);
    expect(shotAt(DURATION).index).toBe(SHOTS.length - 1);
    expect(VIEWS).toHaveLength(8);
    expect(VIEWS.map((v) => v.key)).toEqual(['1', '2', '3', '4', '5', '6', '7', '8']);
  });
});
