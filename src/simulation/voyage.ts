import { HEADING_KEYS, SHEER_KEYS, SPEED_KEYS } from '../data/motion';
import { COLLISION_T, DURATION } from './constants';
import { linearTrack, smoothTrack } from './keyframes';

/**
 * Speed, course and track through the water, integrated once at start-up into a
 * table so any moment can be looked up directly.
 */
export const speedAt = smoothTrack(SPEED_KEYS);
export const headingAt = smoothTrack(HEADING_KEYS);
const sheerAt = smoothTrack(SHEER_KEYS);

const N = DURATION + 1;
const travelTable = new Float64Array(N);
const trackX = new Float64Array(N);
const trackZ = new Float64Array(N);
const DEG = Math.PI / 180;
const HEADING_0 = headingAt(0);

for (let i = 1; i < N; i++) {
  const v = Math.max(0, speedAt(i - 0.5));
  const psi = (headingAt(i - 0.5) - HEADING_0) * DEG;
  travelTable[i] = travelTable[i - 1] + v;
  trackX[i] = trackX[i - 1] + v * Math.cos(psi);
  trackZ[i] = trackZ[i - 1] + v * Math.sin(psi);
}

function sample(table: Float64Array, t: number): number {
  if (t <= 0) return 0;
  if (t >= DURATION) return table[DURATION];
  const i = Math.floor(t);
  return table[i] + (table[i + 1] - table[i]) * (t - i);
}

/** Metres run through the water since 11:35 PM. */
export const travelAt = (t: number): number => sample(travelTable, t);

/**
 * Where a fixed object in the sea lies relative to the ship. The iceberg stays
 * put; the ship's own track and turn carry it past the starboard bow. It is
 * placed so that it touches at COLLISION_T.
 */
export function icebergAt(
  t: number,
  contact: { x: number; z: number },
): { x: number; z: number; yaw: number } {
  const psi = (s: number) => (headingAt(s) - HEADING_0) * DEG;
  const p0 = psi(COLLISION_T);
  // Contact point carried from the ship frame at impact into the water frame.
  const bx = sample(trackX, COLLISION_T) + contact.x * Math.cos(p0) - contact.z * Math.sin(p0);
  const bz = sample(trackZ, COLLISION_T) + contact.x * Math.sin(p0) + contact.z * Math.cos(p0);
  const dx = bx - sample(trackX, t);
  const dz = bz - sample(trackZ, t);
  const p = psi(t);
  return {
    x: dx * Math.cos(p) + dz * Math.sin(p),
    z: -dx * Math.sin(p) + dz * Math.cos(p) + sheerAt(t),
    yaw: p,
  };
}

export { linearTrack };
