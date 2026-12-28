import { BREAK_T, GONE_T } from '../data/motion';
import { at } from '../simulation/clock';
import { COLLISION_T, DURATION } from '../simulation/constants';

/**
 * Authored shots for the Cinematic view. Each is a slow move between two camera
 * positions, placed on the historical clock so rewinding replays it backwards.
 * World frame, metres. `h` is the horizontal field of view in degrees.
 */
export interface Shot {
  t0: number;
  t1: number;
  a: { p: [number, number, number]; l: [number, number, number]; h: number };
  b: { p: [number, number, number]; l: [number, number, number]; h: number };
}

const shot = (t0: number, t1: number, a: Shot['a'], b: Shot['b']): Shot => ({ t0, t1, a, b });

export const SHOTS: Shot[] = [
  shot(0, 130,
    { p: [232, 9, 96], l: [28, 17, 0], h: 44 },
    { p: [205, 12, 118], l: [18, 17, 0], h: 46 }),
  shot(130, 232,
    { p: [-96, 11, 74], l: [40, 20, 0], h: 52 },
    { p: [-20, 14, 86], l: [70, 18, 0], h: 54 }),
  shot(232, COLLISION_T - 8,
    { p: [70, 26, 92], l: [128, 9, 6], h: 58 },
    { p: [50, 21, 84], l: [120, 9, 9], h: 59 }),
  // Ahead of the bow, so the ice slides down her starboard side in plain sight.
  shot(COLLISION_T - 8, COLLISION_T + 34,
    { p: [236, 35, 10], l: [92, 17, 7], h: 60 },
    { p: [208, 25, 4], l: [84, 20, 5], h: 64 }),
  shot(COLLISION_T + 34, 900,
    { p: [-190, 16, 118], l: [-40, 14, 10], h: 50 },
    { p: [-120, 24, 170], l: [0, 14, 0], h: 56 }),
  shot(900, at(0, 25),
    { p: [150, 7, 92], l: [60, 14, 0], h: 48 },
    { p: [186, 10, 70], l: [54, 14, 0], h: 48 }),
  shot(at(0, 25), at(0, 46),
    { p: [58, 27, 74], l: [18, 24, 0], h: 56 },
    { p: [-40, 24, 86], l: [0, 21, 0], h: 60 }),
  // Far enough back to hold the ship and her first rockets in one frame.
  shot(at(0, 46), at(0, 55),
    { p: [470, 5, 440], l: [20, 112, 0], h: 56 },
    { p: [430, 5, 490], l: [10, 112, 0], h: 56 }),
  shot(at(0, 55), at(1, 25),
    { p: [128, 3.4, 176], l: [10, 22, 0], h: 60 },
    { p: [40, 3.2, 226], l: [0, 22, 0], h: 62 }),
  shot(at(1, 25), at(1, 50),
    { p: [196, 6, -64], l: [40, 12, 0], h: 50 },
    { p: [176, 9, -112], l: [20, 14, 0], h: 54 }),
  shot(at(1, 50), at(2, 8),
    { p: [-206, 12, 84], l: [-20, 18, 0], h: 50 },
    { p: [-168, 8, 148], l: [-10, 18, 0], h: 58 }),
  shot(at(2, 8), BREAK_T - 90,
    { p: [96, 4, 146], l: [6, 15, 0], h: 60 },
    { p: [40, 4, 186], l: [-16, 16, 0], h: 62 }),
  shot(BREAK_T - 90, BREAK_T + 44,
    { p: [22, 5, 214], l: [-34, 22, 0], h: 60 },
    { p: [-30, 6, 226], l: [-56, 18, 0], h: 58 }),
  shot(BREAK_T + 44, GONE_T - 4,
    { p: [-34, 4, 232], l: [-84, 24, 0], h: 54 },
    { p: [-60, 4, 236], l: [-84, 14, 0], h: 46 }),
  shot(GONE_T - 4, DURATION + 1,
    { p: [-60, 4, 236], l: [-84, 10, 0], h: 46 },
    { p: [-62, 4.4, 240], l: [-84, 22, 0], h: 52 }),
];

export function shotAt(t: number): { shot: Shot; index: number; u: number } {
  let index = SHOTS.findIndex((s) => t < s.t1);
  if (index < 0) index = SHOTS.length - 1;
  const s = SHOTS[index];
  return { shot: s, index, u: Math.min(1, Math.max(0, (t - s.t0) / (s.t1 - s.t0))) };
}
