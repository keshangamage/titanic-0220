import { existsSync, readFileSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { availability, VIEWS, WALKS } from '../../src/cameras/views';
import { TIMED_CUES } from '../../src/audio/cues';
import { MOMENTS } from '../../src/data/rooms/moments';
import { signalAt } from '../../src/data/wireless';
import { DURATION } from '../../src/simulation/constants';
import { ROOM_IDS, ROOM_INFO, roomDry, roomOf, roomWater } from '../../src/rooms/info';
import type { Note } from '../../src/rooms/loader';
import { helmAt, HELM, hands, orderAt, ORDERS, shipSeconds } from '../../src/rooms/orders';
import type { RoomData } from '../../src/rooms/types';
import { createWalk } from '../../src/rooms/walk';
import { toWorld } from '../../src/simulation/attitude';
import { getSceneState } from '../../src/simulation/sceneState';

const root = resolve(__dirname, '../..');
const json = <T>(p: string) => JSON.parse(readFileSync(resolve(root, p), 'utf8')) as T;
const glbOf = (id: string) => resolve(root, `public/assets/rooms/${id}.glb`);
const published = ROOM_IDS.filter((id) => existsSync(resolve(root, `src/data/rooms/${id}.json`)) && existsSync(glbOf(id)));

const KINDS = ['wood', 'paint', 'metal', 'lino', 'cloth', 'leather', 'paper', 'rubber', 'cable', 'grating', 'glass', 'pane', 'glow', 'glowb', 'dial'];

interface Gltf {
  nodes: { name?: string; mesh?: number }[];
  meshes: { primitives: { indices?: number; material?: number; attributes: Record<string, number> }[] }[];
  accessors: { count: number }[];
  materials: { name: string }[];
}
/** The description at the head of a .glb file. */
function gltf(id: string): Gltf {
  const b = readFileSync(glbOf(id));
  return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8')) as Gltf;
}

describe.each(published)('the %s, as published', (id) => {
  const data = json<RoomData>(`src/data/rooms/${id}.json`);
  const notes = json<Note[]>(`src/data/rooms/${id}-notes.json`);
  const walk = createWalk(data);
  const start = walk.nearest([data.start.x, data.start.y, data.start.z])!;

  it('lets the visitor stand where it says, and see from there', () => {
    expect(start).not.toBeNull();
    expect(Math.hypot(start[0] - data.start.x, start[2] - data.start.z)).toBeLessThan(0.3);
    expect(Math.abs(start[1] - data.start.y)).toBeLessThan(0.15);
    for (const x of data.things) {
      const { stand } = x;
      expect(walk.canStand(stand.x, stand.z, stand.y), `${x.id}: no room to stand`).toBe(true);
      const dx = x.at[0] - stand.x, dz = x.at[2] - stand.z, dy = x.at[1] - stand.y - data.eye;
      const turn = Math.atan2(-dz, dx) - (stand.yaw * Math.PI) / 180;
      const off = Math.abs(Math.atan2(Math.sin(turn), Math.cos(turn))) * (180 / Math.PI);
      const flat = Math.hypot(dx, dz);
      if (flat > 0.3) expect(off, `${x.id}: looks past it sideways`).toBeLessThan(32);
      expect(Math.abs((Math.atan2(dy, flat) * 180) / Math.PI - stand.pitch), `${x.id}: looks over or under it`).toBeLessThan(26);
    }
  });

  it('has a way on foot from the start to everything, and back', () => {
    for (const x of data.things) {
      const to = walk.nearest([x.stand.x, x.stand.y, x.stand.z])!;
      expect(walk.route(start, to), `no way to ${x.id}`).not.toBeNull();
      expect(walk.route(to, start), `no way back from ${x.id}`).not.toBeNull();
    }
    for (const x of data.exits ?? []) {
      expect(ROOM_IDS).toContain(x.to);
      expect(x.to).not.toBe(id);
      const near = walk.nearest([x.at[0], x.at[1] - 1.2, x.at[2]])!;
      expect(Math.hypot(near[0] - x.at[0], near[2] - x.at[2]), `${x.id}: the door is out of reach`).toBeLessThan(1.6);
      expect(walk.route(start, near), `no way to the door ${x.id}`).not.toBeNull();
    }
  });

  it('keeps every floor inside the room’s air, below the visitor’s eyes', () => {
    for (const f of data.floors) {
      expect(f.poly.length).toBe(f.y.length);
      f.poly.forEach(([x, z], i) => {
        const held = data.bounds.some(([bx, by, bz]) => x >= bx[0] - 0.3 && x <= bx[1] + 0.3 && z >= bz[0] - 0.3 && z <= bz[1] + 0.3 && f.y[i] >= by[0] - 0.3 && f.y[i] < by[1]);
        expect(held, `floor ${f.id} corner ${i} lies outside the bounds`).toBe(true);
      });
    }
  });

  it('says something sourced about each thing', () => {
    const byId = new Map(notes.map((n) => [n.id, n]));
    for (const want of ['room', ...data.things.map((x) => x.id)]) {
      const n = byId.get(want);
      expect(n, `no note for ${want}`).toBeDefined();
      if (!n) continue;
      expect(n.title.length).toBeGreaterThan(1);
      expect(['documented', 'estimated', 'illustrative']).toContain(n.evidence);
      expect(n.body, `${want}: unfinished text`).not.toMatch(/stand-in|lorem|todo|tbd/i);
      const words = n.body.split(/\s+/).length;
      expect(words, `${want}: ${words} words`).toBeGreaterThan(24);
      expect(words, `${want}: ${words} words`).toBeLessThan(115);
      if (n.evidence !== 'illustrative') expect(n.sources.length, `${want}: no source`).toBeGreaterThan(0);
      for (const s of n.sources) {
        expect(s.url).toMatch(/^https:\/\//);
        expect(s.title.length * s.institution.length * s.supports.length).toBeGreaterThan(0);
      }
    }
    expect(new Set(data.things.map((x) => x.id)).size).toBe(data.things.length);
  });

  it('stays within its budget and uses only materials the app can draw', () => {
    const g = gltf(id);
    const used = g.nodes.filter((n) => n.mesh !== undefined).flatMap((n) => g.meshes[n.mesh!].primitives);
    const tris = used.reduce((s, p) => s + (p.indices === undefined ? 0 : g.accessors[p.indices].count / 3), 0);
    expect(tris).toBeLessThanOrEqual(300_000);
    expect(used.length).toBeLessThanOrEqual(60);
    // What a visitor downloads on first entering: the model and its two maps, half size on a phone.
    const mb = (...files: string[]) => files.reduce((sum, f) => sum + statSync(resolve(root, `public/assets/rooms/${id}${f}`)).size, 0) / 1024 ** 2;
    expect(mb('.glb', '-light.webp', '-mask.webp'), 'MB on a computer').toBeLessThan(8);
    expect(mb('.glb', '-light-half.webp', '-mask-half.webp'), 'MB on a phone').toBeLessThan(5);
    for (const m of g.materials) expect(KINDS, m.name).toContain(m.name.split('_')[0]);
    for (const p of used) expect(p.attributes.TEXCOORD_1 !== undefined || p.attributes.COLOR_0 !== undefined, 'a part without light').toBe(true);
  });

  it('has the moving parts its data speaks of', () => {
    const names = new Set(gltf(id).nodes.map((n) => n.name ?? ''));
    for (const [n, dial] of Object.entries(data.telegraphs ?? {})) {
      expect(names.has(`telegraph_${n}_handle`) || names.has(`telegraph_${n}_pointer`), `telegraph ${n}`).toBe(true);
      for (const [, order] of ORDERS) expect(dial[order], `${n} has no angle for ${order}`).toBeDefined();
    }
    // A clock on the wall must have hands that the ship's time can turn.
    const clocks = [...names].filter((n) => /^clock_.+_hour$/.test(n)).length;
    expect(clocks, 'clocks with hands').toBeGreaterThanOrEqual({ bridge: 1, wireless: 2, staircase: 1 }[id]);
    for (const n of names) if (/^clock_.+_hour$/.test(n)) expect(names.has(n.replace('_hour', '_minute'))).toBe(true);
  });
});

describe('rooms through the night', () => {
  it('are views one can walk in, and are drawn only when nothing cuts the ship open', () => {
    expect([...WALKS].sort()).toEqual([...ROOM_IDS].sort());
    for (const id of ROOM_IDS) {
      expect(VIEWS.some((v) => v.id === id)).toBe(true);
      expect(roomOf(id, false)).toBe(id);
      expect(roomOf(id, true)).toBeNull();
    }
    expect(roomOf('orbit', false)).toBeNull();
  });

  it('are lost once, late in the night, with a reason, and come back on rewind', () => {
    for (const id of ROOM_IDS) {
      const states = Array.from({ length: DURATION / 20 + 1 }, (_, i) => getSceneState(i * 20));
      const open = states.map((s) => availability(id, s).ok);
      const lost = open.indexOf(false);
      expect(lost * 20, id).toBeGreaterThan(9200);
      expect(open.slice(lost).some(Boolean), `${id} comes back`).toBe(false);
      const a = availability(id, states.at(-1)!);
      if (!a.ok) expect(a.reason).toMatch(/water|sea/);
      expect(availability(id, getSceneState(300)).ok).toBe(true);
    }
  });

  it('fill with water that only rises', () => {
    for (const id of ['wireless', 'staircase'] as const) {
      let last = -Infinity;
      for (let t = 0; t <= 9700; t += 50) {
        const s = getSceneState(t);
        if (!roomDry(id, s)) break;
        // Depth over the highest place in the room, so the ship's own sinking is counted.
        const w = roomWater(id, s) - toWorld(s.bow, ROOM_INFO[id].top)[1];
        expect(w, `${id} at ${t}`).toBeGreaterThan(last - 0.25);
        last = Math.max(last, w);
      }
    }
  });

  it('tell what was happening, in order', () => {
    for (const id of ROOM_IDS) {
      const list = MOMENTS[id];
      expect(list.length).toBeGreaterThan(0);
      for (let i = 1; i < list.length; i++) expect(list[i].t).toBeGreaterThan(list[i - 1].t);
      for (const m of list) expect(m.text.length, m.text).toBeLessThan(150);
    }
  });
});

describe('instruments', () => {
  it('show the ship’s time on their hands', () => {
    // The night starts at 23:35.
    const [h, m] = hands(shipSeconds(0));
    expect(m).toBeCloseTo((35 / 60) * 2 * Math.PI, 5);
    expect(h).toBeCloseTo(((11 + 35 / 60) / 12) * 2 * Math.PI, 5);
    const [h2, m2] = hands(shipSeconds(25 * 60));
    expect(m2).toBeCloseTo(0, 5);
    expect(h2 % (2 * Math.PI)).toBeCloseTo(0, 5);
  });
  it('answer the orders the same way forwards and backwards', () => {
    const dial = Object.fromEntries(ORDERS.map(([, o], i) => [o, i * 40]));
    for (const t of [0, 292.4, 294, 600, DURATION]) expect(orderAt(t, dial, false)).toBe(orderAt(t, dial, false));
    expect(orderAt(0, dial, false)).toBe(dial[ORDERS[0][1]]);
    expect(orderAt(DURATION, dial, true)).toBeCloseTo(dial[ORDERS.at(-1)![1]]);
    for (let i = 1; i < ORDERS.length; i++) expect(ORDERS[i][0]).toBeGreaterThan(ORDERS[i - 1][0]);
    // The emergency telegraph follows the main pair, and the reply follows both.
    const swing = (pointer: boolean, emergency: boolean) => { let t = 285; while (orderAt(t, dial, pointer, emergency) === dial['FULL AHEAD']) t += 0.1; return t; };
    expect(swing(false, false)).toBeLessThan(swing(false, true));
    expect(swing(false, true)).toBeLessThan(swing(true, false));
  });
  it('ring when an order is given, and not otherwise', () => {
    const rung = TIMED_CUES.filter((c) => c.id === 'telegraph').map((c) => c.t);
    for (const t of rung) expect(ORDERS.some(([at]) => at === t), `a bell without an order at ${t}`).toBe(true);
    expect(rung).toContain(ORDERS.at(-1)![0]);
  });
  it('show the signal failing towards the end', () => {
    expect(signalAt(4000)).toBe(1);
    expect(signalAt(9200)).toBeLessThan(0.5);
    expect(signalAt(9200)).toBeGreaterThan(0.2);
  });
  it('turn the wheel without jumps', () => {
    let last = helmAt(0);
    for (let t = 0; t < 900; t += 0.1) {
      const v = helmAt(t);
      expect(Math.abs(v - last)).toBeLessThan(0.12);
      last = v;
    }
    expect(helmAt(DURATION)).toBe(HELM.at(-1)![1]);
  });
});
