import { readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { beforeEach, describe, expect, it } from 'vitest';
import { availability } from '../../src/cameras/views';
import { ROOM_IDS } from '../../src/rooms/info';
import type { RoomData } from '../../src/rooms/types';
import { getSceneState } from '../../src/simulation/sceneState';
import type { Vec3 } from '../../src/simulation/types';
import { readLink, writeLink } from '../../src/state/link';
import { useClock, useView } from '../../src/state/store';
import { ROOMY } from '../../src/wreck/diver';
import { strew, unpack } from '../../src/wreck/field';
import { dotsAt, fadeAt, HALF, linesAt, passage, poseAt, step } from '../../src/wreck/passage';
import type { WreckData, WreckNotes } from '../../src/wreck/types';
import { FATE_LABEL, FATE_MEANING, fatesOf, lastSeen } from '../../src/wreck/words';

const root = resolve(__dirname, '../..');
const json = <T>(p: string) => JSON.parse(readFileSync(resolve(root, p), 'utf8')) as T;
const file = (id: string, ext: string) => resolve(root, `public/assets/rooms/${id}-wreck.${ext}`);

describe.each(ROOM_IDS)('the %s in the wreck, as published', (id) => {
  const data = json<WreckData>(`src/data/rooms/${id}-wreck.json`);
  const notes = json<WreckNotes>(`src/data/rooms/${id}-wreck-notes.json`);
  const old = json<RoomData>(`src/data/rooms/${id}.json`);
  const raw = readFileSync(file(id, 'bin'));
  const { field, outline } = unpack(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength) as ArrayBuffer);
  const start: Vec3 = [data.start.x, data.start.y, data.start.z];

  it('has a note for everything one can go to, and nothing else', () => {
    expect(notes.things.map((n) => n.id)).toEqual(data.things.map((t) => t.id));
  });

  it('says what became of everything there was to see in 1912', () => {
    for (const { id: thing } of old.things) {
      const parts = fatesOf(notes, thing);
      expect(parts.length, thing).toBeGreaterThan(0);
      for (const { fate } of parts) expect(FATE_LABEL[fate] && FATE_MEANING[fate], thing).toBeTruthy();
    }
  });

  it('gives a source for every statement, and quotes nobody', () => {
    const said = [notes.room, ...notes.things];
    for (const n of said) {
      expect(n.body.length, n.id).toBeGreaterThan(20);
      expect(`${n.title} ${n.body} ${n.caveat ?? ''}`, n.id).not.toMatch(/[“”"]/);
      expect(['documented', 'estimated', 'illustrative'], n.id).toContain(n.evidence);
    }
    for (const n of [...said, ...notes.visits]) {
      expect(n.sources.length, JSON.stringify(n).slice(0, 80)).toBeGreaterThan(0);
      for (const s of n.sources) {
        expect(s.url).toMatch(/^https?:\/\/[^\s]+$/);
        expect(s.title && s.institution && s.supports).toBeTruthy();
      }
    }
  });

  it('says that the picture is ours, and how old the newest report is', () => {
    expect(notes.room.evidence).toBe('illustrative');
    const years = notes.visits.map((v) => v.year);
    expect(years).toEqual([...new Set(years)].sort((a, b) => a - b));
    expect(years[0]).toBeGreaterThanOrEqual(1985);
    expect(notes.honest).toContain('Our drawing');
    expect(notes.honest).toContain('isn’t known');
    for (const y of [years[0], lastSeen(notes)]) expect(notes.honest).toContain(String(y));
  });

  it('gives a year only where there is a report, and none where nothing was found', () => {
    for (const n of notes.things) {
      if (n.seen) expect(Number(n.seen), n.id).toBeGreaterThanOrEqual(1985);
      // What nobody reported on may still have been in dispute, but then the note says so.
      if (n.fate === 'unknown' && n.seen) expect(n.caveat, n.id).toContain('disagree');
    }
  });

  it('draws in lines only what is no longer in its place', () => {
    for (const n of notes.things) {
      if (!n.stood) continue;
      expect(n.fate, n.id).not.toBe('there');
      expect(n.stood.length, n.id).toBeLessThanOrEqual(5);
      for (const [x, y, z, r] of n.stood) {
        expect(r, n.id).toBeGreaterThan(0.2);
        // There are lines at that place.
        let near = 0;
        for (let i = 0; i < outline.lines && near < 4; i++) {
          const p = [0, 1, 2].map((a) => outline.from[a] + ((outline.data[i * 8 + a] + outline.data[i * 8 + 4 + a]) / 2 / 65535) * (outline.to[a] - outline.from[a]));
          if (Math.hypot(p[0] - x, p[1] - y, p[2] - z) < r) near++;
        }
        expect(near, `${n.id} at ${x}, ${y}, ${z}`).toBeGreaterThanOrEqual(4);
      }
    }
  });

  it('has open water at the start and at every thing, and a way between them all', () => {
    expect(field.at(start)).toBeGreaterThan(ROOMY);
    for (const { id: thing, stand, at, r } of data.things) {
      const eye: Vec3 = [stand.x, stand.y, stand.z];
      expect(field.at(eye), thing).toBeGreaterThan(ROOMY * 0.9);
      const way = field.route(start, eye, ROOMY);
      expect(way, thing).not.toBeNull();
      const end = way!.at(-1)!;
      expect(Math.hypot(end[0] - eye[0], end[1] - eye[1], end[2] - eye[2]), thing).toBeLessThan(0.3);
      let from = start;
      for (const p of way!) {
        expect(field.clear(from, p, ROOMY * 0.6), `${thing}: nothing in the way`).toBe(true);
        from = p;
      }
      // One faces the thing, or its place.
      const yaw = (stand.yaw * Math.PI) / 180;
      const [dx, dz] = [at[0] - eye[0], at[2] - eye[2]];
      if (Math.hypot(dx, dz) > r) expect((dx * Math.cos(yaw) - dz * Math.sin(yaw)) / Math.hypot(dx, dz), thing).toBeGreaterThan(0.6);
    }
  });

  it('never lets the visitor into something solid, wherever they push', () => {
    let s = 11;
    const next = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let n = 0; n < 24; n++) {
      let eye: Vec3 = start;
      const [a, b] = [next() * Math.PI * 2, (next() - 0.5) * 2];
      const dir = [Math.cos(a) * Math.cos(b), Math.sin(b), Math.sin(a) * Math.cos(b)];
      for (let i = 0; i < 240; i++) eye = field.keepOff([eye[0] + dir[0] * 0.05, eye[1] + dir[1] * 0.05, eye[2] + dir[2] * 0.05], ROOMY);
      expect(field.at(eye), `${dir.map((v) => v.toFixed(2))}`).toBeGreaterThan(ROOMY * 0.6);
    }
  });

  it('strews its points along the lines, so that a first part of them is a thinner whole', () => {
    const all = strew(outline, 4000);
    expect(strew(outline, 1000)).toEqual(all.subarray(0, 4000));
    const spread = (d: Uint16Array, a: number) => { let lo = 65535; let hi = 0; for (let i = a; i < d.length; i += 4) { lo = Math.min(lo, d[i]); hi = Math.max(hi, d[i]); } return hi - lo; };
    for (const a of [0, 1, 2]) expect(spread(all.subarray(0, 4000), a)).toBeGreaterThan(65535 * 0.75);
  });

  it('is light enough to fetch and to draw', () => {
    const b = readFileSync(file(id, 'glb'));
    const g = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8')) as { meshes: { primitives: { indices: number }[] }[]; accessors: { count: number }[] };
    const triangles = g.meshes.flatMap((m) => m.primitives).reduce((n, p) => n + g.accessors[p.indices].count / 3, 0);
    expect(triangles).toBeGreaterThan(50_000);
    expect(triangles).toBeLessThan(400_000);
    expect(statSync(file(id, 'glb')).size + raw.length).toBeLessThan(4.2e6);
  });
});

describe('the way between 1912 and today', () => {
  const bow = getSceneState(5400).bow;

  it('ends exactly where each side begins', () => {
    expect(poseAt(0, bow)).toBe(bow);
    expect(fadeAt(0)).toBe(1);
    expect(fadeAt(1)).toBe(1);
    expect(dotsAt(0)).toBe(0);
    expect(dotsAt(1)).toBe(0);
    expect(linesAt(0, 1)).toBe(0);
    expect(linesAt(1, 0)).toBe(0);
    expect(linesAt(1, 1)).toBe(1);
  });

  it('exchanges the rooms in the dark, with only the lines to be seen', () => {
    expect(fadeAt(HALF)).toBeLessThan(0.01);
    expect(dotsAt(HALF)).toBe(1);
    expect(linesAt(HALF, 0)).toBe(1);
  });

  it('comes to rest the same way whatever the hour it was left', () => {
    const [a, b] = [poseAt(1, bow), poseAt(1, getSceneState(0).bow)];
    expect([a.pitch, a.roll, a.yaw, a.position]).toEqual([b.pitch, b.roll, b.yaw, b.position]);
    expect((a.roll * 180) / Math.PI).toBeCloseTo(-5);
  });

  it('has no jump in it, and can turn round at any point', () => {
    let was = [fadeAt(0), dotsAt(0), linesAt(0, 0.4), poseAt(0, bow).pitch];
    for (let i = 1; i <= 600; i++) {
      const s = i / 600;
      const now = [fadeAt(s), dotsAt(s), linesAt(s, 0.4), poseAt(s, bow).pitch];
      now.forEach((v, k) => expect(Math.abs(v - was[k]), `${k} at ${s}`).toBeLessThan(0.03));
      was = now;
    }
    passage.s = 0;
    for (let i = 0; i < 40; i++) step(1, 1 / 60, false);
    const reached = passage.s;
    expect(reached).toBeCloseTo(40 / 60 / passage.LONG);
    for (let i = 0; i < 40; i++) step(0, 1 / 60, false);
    expect(passage.s).toBeCloseTo(0);
    expect(step(1, 1 / 60, true), 'at once, where movement is not wanted').toBe(1);
    passage.s = 0;
  });
});

describe('choosing today', () => {
  beforeEach(() => {
    useClock.getState().seek(4200);
    useView.setState({ camera: 'orbit', cutaway: false, today: false, outline: false, over: null, sheet: null });
  });
  const v = () => useView.getState();
  const clock = () => { const { elapsed, playing, speed } = useClock.getState(); return { elapsed, playing, speed }; };

  it('is only possible inside a room', () => {
    v().setToday(true);
    expect(v().today).toBe(false);
    v().setCamera('staircase');
    v().setToday(true);
    expect(v().today).toBe(true);
  });

  it('never touches the clock, and lasts from room to room but not outside', () => {
    useClock.getState().play();
    const before = clock();
    v().visitWreck('bridge');
    v().setCamera('wireless');
    expect(v().today).toBe(true);
    v().setCamera('orbit');
    expect(v().today).toBe(false);
    expect(clock()).toEqual(before);
    useClock.getState().pause();
  });

  it('ends when one jumps to a moment of that night', () => {
    v().visitWreck('staircase');
    useClock.getState().seek(6000);
    expect(v()).toMatchObject({ today: false, camera: 'staircase' });
  });

  it('is open even when the room of 1912 is under water', () => {
    const late = 9800;
    expect(ROOM_IDS.some((id) => !availability(id, getSceneState(late)).ok)).toBe(true);
    useClock.getState().seek(late);
    for (const id of ROOM_IDS) {
      v().visitWreck(id);
      expect(v()).toMatchObject({ camera: id, today: true });
    }
  });
});

describe('links to the wreck', () => {
  it('say today in place of a time', () => {
    expect(writeLink({ t: 0, view: 'bridge', look: null, today: true })).toBe('?at=today&view=bridge');
    const place = { t: 0, view: 'wireless' as const, look: [44.25, -3.05, 30.4, -146, -12, 1], today: true as const };
    expect(readLink(writeLink(place))).toEqual(place);
  });

  it('lead to the staircase where the room is left out or is not one', () => {
    for (const q of ['?at=today', '?at=Today&view=orbit', '?at=today&view=galley&look=1,2,3']) expect(readLink(q)).toEqual({ t: 0, view: 'staircase', look: null, today: true });
  });
});
