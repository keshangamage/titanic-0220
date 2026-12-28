import type { Vec3 } from '../simulation/types';
import { ROOM_IDS } from './info';
import type { RoomAsset } from './loader';
import { useRooms } from './store';
import type { RoomId, Stand } from './types';
import type { WreckAsset } from '../wreck/loader';

/**
 * The visitor on foot. Plain mutable state in the ship frame, moved once a
 * frame by the camera rig. It never touches the clock.
 */

const DEG = Math.PI / 180;
/** Unhurried, and quick. Metres a second. */
const WALK = 1.7;
const HURRY = 3.1;

interface Memory {
  pos: Vec3;
  yaw: number;
  pitch: number;
}

export const walker = {
  asset: null as RoomAsset | null,
  /** Set while the visitor drifts through the same room in the wreck. */
  wreck: null as WreckAsset | null,
  /** Their eye there, and how it moves. */
  eye: [0, 0, 0] as Vec3,
  drift: [0, 0, 0] as [number, number, number],
  pos: [0, 0, 0] as Vec3,
  /** Where the eyes point, radians, and where they are being turned to. */
  yaw: 0,
  pitch: 0,
  yawTo: 0,
  pitchTo: 0,
  /** What is held down: forward, right, turning left. −1 to 1. */
  keys: { forward: 0, right: 0, turn: 0, hurry: false },
  vel: [0, 0] as [number, number],
  path: null as Vec3[] | null,
  end: null as Stand | null,
  /** Metres left when the walk began. */
  whole: 0,
  /** Steps taken, for the rise and fall of the head and the sound of feet. */
  stride: 0,
  /** Standing in water. */
  wading: false,
  /** Which spots are still above water. Set every frame. */
  dry: null as ((p: Vec3) => boolean) | null,
};

const memory = new Map<RoomId, Memory>();

export const near = (a: number, goal: number): number => {
  // The short way round.
  const d = ((goal - a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  return a + d;
};

function place(p: Vec3, yaw: number, pitch: number) {
  walker.pos = p;
  walker.yaw = walker.yawTo = yaw;
  walker.pitch = walker.pitchTo = pitch;
  walker.path = null;
  walker.end = null;
  walker.vel = [0, 0];
}

/** Puts the visitor somewhere at once. For captures and tests. */
export function placeWalker(p: Vec3, yaw: number, pitch: number) {
  const to = walker.asset?.walk.nearest(p);
  if (to) place(to, yaw * DEG, pitch * DEG);
}

function standAt(asset: RoomAsset, s: Stand): Vec3 {
  return asset.walk.nearest([s.x, s.y, s.z], walker.dry ?? undefined) ?? [s.x, s.y, s.z];
}

/** Steps into a room: where the visitor last stood in it, or at its usual starting place. */
export function enterRoom(asset: RoomAsset, fresh = false) {
  walker.asset = asset;
  walker.keys.forward = walker.keys.right = walker.keys.turn = 0;
  const m = memory.get(asset.id);
  const { start } = asset.data;
  if (m && !fresh && (!walker.dry || walker.dry(m.pos))) place(m.pos, m.yaw, m.pitch);
  else place(standAt(asset, start), start.yaw * DEG, start.pitch * DEG);
}

export function leaveRoom() {
  const { asset } = walker;
  if (asset) memory.set(asset.id, { pos: walker.pos, yaw: walker.yawTo, pitch: walker.pitchTo });
  walker.asset = null;
  walker.wreck = null;
  walker.path = null;
  walker.end = null;
}

export function forgetRooms() {
  for (const id of ROOM_IDS) memory.delete(id);
}

const lengthOf = (from: Vec3, path: Vec3[]) =>
  path.reduce((s, p, i) => s + Math.hypot(p[0] - (i ? path[i - 1] : from)[0], p[2] - (i ? path[i - 1] : from)[2]), 0);

/** Walks to a spot; with a `stand`, turns to face what is there on arrival. Says whether there is a way. */
export function walkTo(p: Vec3, stand: Stand | null, instant: boolean): boolean {
  const { asset } = walker;
  if (!asset) return false;
  const path = asset.walk.route(walker.pos, p, walker.dry ?? undefined);
  if (!path) return false;
  useRooms.setState({ walked: true });
  if (instant) {
    const end = path.at(-1) ?? walker.pos;
    place(end, stand ? stand.yaw * DEG : walker.yawTo, stand ? stand.pitch * DEG : walker.pitchTo);
    return true;
  }
  walker.path = path;
  walker.end = stand;
  walker.whole = lengthOf(walker.pos, path);
  return true;
}

/** Moves and turns the visitor by one frame. */
export function updateWalker(dt: number, still: boolean) {
  const w = walker;
  const { asset, keys } = w;
  if (!asset) return;
  const k = still ? 1 : 1 - Math.exp(-dt * 11);
  w.yawTo += keys.turn * dt * 1.7;

  if (keys.forward || keys.right) {
    w.path = null;
    w.end = null;
    useRooms.setState((r) => (r.thing || !r.walked ? { thing: null, walked: true } : r));
  }

  let went = 0;
  if (w.path) {
    // Longer walks go faster, so crossing the bridge takes seconds rather than half a minute.
    const top = Math.min(4.6, Math.max(WALK, w.whole / 3));
    const left = lengthOf(w.pos, w.path);
    const pace = Math.min(top, 0.35 + left * 2.4, 0.5 + (w.whole - left) * 3 + top * 0.25);
    let step = pace * dt;
    while (step > 0 && w.path && w.path.length) {
      const [x, y, z] = w.path[0];
      const d = Math.hypot(x - w.pos[0], z - w.pos[2]);
      if (d <= step) {
        w.pos = [x, y, z];
        w.path.shift();
        step -= d;
        went += d;
      } else {
        const nx = w.pos[0] + ((x - w.pos[0]) / d) * step;
        const nz = w.pos[2] + ((z - w.pos[2]) / d) * step;
        w.pos = [nx, asset.walk.floor(nx, nz, w.pos[1]) ?? w.pos[1], nz];
        went += step;
        step = 0;
      }
    }
    if (w.end) {
      // Look where one is going, then turn to the thing over the last stretch.
      const now = lengthOf(w.pos, w.path);
      const u = Math.min(1, Math.max(0, 1 - now / Math.max(1.6, w.whole * 0.45)));
      const next = w.path[0];
      const ahead = next && now > 1.2 ? Math.atan2(-(next[2] - w.pos[2]), next[0] - w.pos[0]) : w.end.yaw * DEG;
      const goal = u > 0.35 ? w.end.yaw * DEG : ahead;
      w.yawTo += (near(w.yawTo, goal) - w.yawTo) * (1 - Math.exp(-dt * 3.4));
      w.pitchTo += ((u > 0.35 ? w.end.pitch * DEG : -0.06) - w.pitchTo) * (1 - Math.exp(-dt * 3.4));
    }
    if (!w.path.length && (!w.end || Math.abs(near(w.yawTo, w.end.yaw * DEG) - w.yawTo) < 0.01)) {
      w.path = null;
      w.end = null;
    }
    w.vel = [0, 0];
  } else {
    const top = keys.hurry ? HURRY : WALK;
    const n = Math.hypot(keys.forward, keys.right) || 1;
    const f = (keys.forward / Math.max(1, n)) * top;
    const r = (keys.right / Math.max(1, n)) * top;
    // Forward is towards +x at yaw 0 and towards −z at a quarter turn to port.
    const c = Math.cos(w.yaw);
    const s = Math.sin(w.yaw);
    const e = still ? 1 : 1 - Math.exp(-dt * 9);
    w.vel[0] += (f * c + r * s - w.vel[0]) * e;
    w.vel[1] += (-f * s + r * c - w.vel[1]) * e;
    if (Math.hypot(...w.vel) > 0.02) {
      const to = asset.walk.move(w.pos, w.vel[0] * dt, w.vel[1] * dt, w.dry ?? undefined);
      went = Math.hypot(to[0] - w.pos[0], to[2] - w.pos[2]);
      w.pos = to;
    }
  }
  w.stride += went;
  w.yaw += (w.yawTo - w.yaw) * k;
  w.pitch += (w.pitchTo - w.pitch) * k;
}
