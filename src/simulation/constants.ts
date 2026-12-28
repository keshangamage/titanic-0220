/**
 * Time and reference constants shared by the whole reconstruction.
 *
 * One number drives everything: `elapsed`, the seconds of ship time since
 * 11:35 PM on 14 April 1912. It runs from 0 to DURATION.
 */
export const DURATION = 9900;
export const COLLISION_T = 300;
export const MIDNIGHT_T = 1500;

/** Ship time at elapsed = 0, in seconds after midnight on 14 April. */
export const START_SECONDS_OF_DAY = 23 * 3600 + 35 * 60;

export const SPEEDS = [1, 5, 10, 30, 60] as const;
export type Speed = (typeof SPEEDS)[number];
export const DEFAULT_SPEED: Speed = 10;

export const KNOT = 0.514444;
