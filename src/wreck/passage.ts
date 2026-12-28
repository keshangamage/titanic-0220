import type { SectionPose } from '../simulation/types';
import { clamp01, lerp, smoothstep } from '../simulation/keyframes';

/**
 * The way between 1912 and today. One number runs from 0 to 1, and everything
 * that changes on the way is read off it, so it can turn round at any point.
 */
export const passage = {
  s: 0,
  /** Seconds from one end to the other. */
  LONG: 3,
};

/** Where one picture is exchanged for the other: only points of light can be seen then. */
export const HALF = 0.5;

/** How bright the picture is. */
export const fadeAt = (s: number): number => (s <= HALF ? 1 - smoothstep(0.04, 0.4, s) : smoothstep(0.56, 0.98, s)) * 0.996 + 0.004;

/** How much of the points is there: only on the way. */
export const dotsAt = (s: number): number => (s <= HALF ? smoothstep(0.03, 0.36, s) : 1 - smoothstep(0.66, 1, s));

/** How far the lines are drawn. `kept` is what stays of them over the wreck. */
export const linesAt = (s: number, kept: number): number => (s <= HALF ? smoothstep(0.2, 0.46, s) : lerp(1 - smoothstep(0.84, 1, s), 1, kept));

/** How far the points have sunk. */
export const fallAt = (s: number): number => smoothstep(0.6, 1, s);

/** Which way up the room is: as she lay that minute, or as she lies on the sea bed. */
export const settleAt = (s: number): number => smoothstep(0.4, 0.6, s);

const DEG = Math.PI / 180;
/** Upright, about 5° to port, and nearly level fore and aft (docs/research/wreck.md). Where she stands in the world is of no matter here. */
const AT_REST = { pitch: 0, roll: -5 * DEG };

const none = [0, 0, 0] as const;
/** The attitude of the ship round the visitor. */
export function poseAt(s: number, bow: SectionPose): SectionPose {
  const u = settleAt(s);
  if (u <= 0) return bow;
  const mix = (a: number, b: number) => lerp(a, b, u);
  return {
    pivot: bow.pivot,
    position: [mix(bow.position[0], none[0]), mix(bow.position[1], none[1]), mix(bow.position[2], none[2])],
    pitch: mix(bow.pitch, AT_REST.pitch),
    roll: mix(bow.roll, AT_REST.roll),
    yaw: mix(bow.yaw, 0),
  };
}

export const step = (to: 0 | 1, dt: number, still: boolean): number =>
  (passage.s = still ? to : clamp01(passage.s + (Math.sign(to - passage.s) * dt) / passage.LONG));
