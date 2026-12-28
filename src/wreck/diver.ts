import { useRooms } from '../rooms/store';
import type { Stand } from '../rooms/types';
import { near, walker } from '../rooms/walker';
import type { Vec3 } from '../simulation/types';
import type { V3 } from './field';
import type { WreckAsset } from './loader';

/**
 * Moving about in the wreck. The visitor hangs in the water like a small robot:
 * forward is wherever they look, and everything starts and stops slowly.
 */

const DEG = Math.PI / 180;
/** Room the visitor needs on every side, metres. */
export const ROOMY = 0.32;
const DRIFT = 0.95;
const HURRY = 1.9;

const lengthOf = (from: Vec3, path: Vec3[]) =>
  path.reduce((s, p, i) => {
    const a = i ? path[i - 1] : from;
    return s + Math.hypot(p[0] - a[0], p[1] - a[1], p[2] - a[2]);
  }, 0);

export function placeDiver(eye: Vec3, yaw?: number, pitch?: number) {
  const w = walker;
  if (!w.wreck) return;
  w.eye = w.wreck.field.open(eye, ROOMY) ?? [w.wreck.data.start.x, w.wreck.data.start.y, w.wreck.data.start.z];
  if (yaw !== undefined) w.yaw = w.yawTo = yaw * DEG;
  if (pitch !== undefined) w.pitch = w.pitchTo = pitch * DEG;
  w.drift = [0, 0, 0];
  w.path = null;
  w.end = null;
}

export function enterWreck(asset: WreckAsset, eye: Vec3 | null) {
  walker.wreck = asset;
  const { start } = asset.data;
  if (eye) placeDiver(eye);
  else placeDiver([start.x, start.y, start.z], start.yaw, start.pitch);
}

/** Glides to a place; with a `stand`, turns to what is there on the way. Says whether there is a way. */
export function glideTo(p: Vec3, stand: Stand | null, instant: boolean): boolean {
  const { wreck } = walker;
  if (!wreck) return false;
  const path = wreck.field.route(walker.eye, p, ROOMY);
  if (!path) return false;
  useRooms.setState({ walked: true });
  if (instant) {
    placeDiver(path.at(-1)!, stand?.yaw, stand?.pitch);
    return true;
  }
  walker.path = path;
  walker.end = stand;
  walker.whole = lengthOf(walker.eye, path);
  return true;
}

export function updateDiver(dt: number, still: boolean) {
  const w = walker;
  const { keys, wreck } = w;
  if (!wreck) return;
  const k = still ? 1 : 1 - Math.exp(-dt * 6);
  w.yawTo += keys.turn * dt * 1.2;
  if (keys.forward || keys.right) {
    w.path = null;
    w.end = null;
    useRooms.setState((r) => (r.thing || !r.walked ? { thing: null, walked: true } : r));
  }
  const want: V3 = [0, 0, 0];
  if (w.path) {
    const [x, y, z] = w.path[0];
    const d = Math.hypot(x - w.eye[0], y - w.eye[1], z - w.eye[2]);
    const left = lengthOf(w.eye, w.path);
    const pace = Math.min(2.6, Math.max(DRIFT, w.whole / 4), 0.12 + left * 1.1);
    if (d < (w.path.length > 1 ? 0.35 : 0.05)) {
      w.path = w.path.slice(1);
      if (!w.path.length) w.path = null;
    } else {
      want[0] = ((x - w.eye[0]) / d) * pace;
      want[1] = ((y - w.eye[1]) / d) * pace;
      want[2] = ((z - w.eye[2]) / d) * pace;
    }
    if (w.end) {
      const s = 1 - Math.exp(-dt * 1.9);
      // Looks where it is going for most of a long way, then at the thing.
      const next = w.path?.[0];
      const flat = next ? Math.hypot(next[0] - w.eye[0], next[2] - w.eye[2]) : 0;
      const ahead = next && left > Math.max(1.8, w.whole * 0.55) && flat > 0.6;
      w.yawTo += (near(w.yawTo, ahead ? Math.atan2(-(next[2] - w.eye[2]), next[0] - w.eye[0]) : w.end.yaw * DEG) - w.yawTo) * s;
      w.pitchTo += ((ahead ? Math.atan2(next[1] - w.eye[1], flat) * 0.6 : w.end.pitch * DEG) - w.pitchTo) * s;
    }
  } else if (w.end) {
    const s = 1 - Math.exp(-dt * 2.6);
    w.yawTo += (near(w.yawTo, w.end.yaw * DEG) - w.yawTo) * s;
    w.pitchTo += (w.end.pitch * DEG - w.pitchTo) * s;
    if (Math.abs(near(w.yawTo, w.end.yaw * DEG) - w.yawTo) < 0.004) w.end = null;
  } else if (keys.forward || keys.right) {
    const top = (keys.hurry ? HURRY : DRIFT) / Math.max(1, Math.hypot(keys.forward, keys.right));
    const [cy, sy, cp, sp] = [Math.cos(w.yaw), Math.sin(w.yaw), Math.cos(w.pitch), Math.sin(w.pitch)];
    want[0] = (keys.forward * cy * cp + keys.right * sy) * top;
    want[1] = keys.forward * sp * top;
    want[2] = (-keys.forward * sy * cp + keys.right * cy) * top;
  }
  const e = still ? 1 : 1 - Math.exp(-dt * (w.path ? 4 : 1.9));
  for (let i = 0; i < 3; i++) w.drift[i] += (want[i] - w.drift[i]) * e;
  if (Math.hypot(...w.drift) > 0.002) {
    const to: Vec3 = [w.eye[0] + w.drift[0] * dt, w.eye[1] + w.drift[1] * dt, w.eye[2] + w.drift[2] * dt];
    // On a way that is known to be clear, a little nearer is allowed than when feeling one's way.
    w.eye = wreck.field.keepOff(to, w.path ? ROOMY * 0.7 : ROOMY);
  }
  w.yaw += (w.yawTo - w.yaw) * k;
  w.pitch += (w.pitchTo - w.pitch) * k;
}
