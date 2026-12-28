import { at } from '../simulation/clock';
import { KNOT } from '../simulation/constants';
import type { Key } from '../simulation/keyframes';

/**
 * How the ship moves. ESTIMATED throughout.
 *
 * Trim and list follow the eyewitness-based series published by Samuel Halpern,
 * cross-checked with Fitch, Layton and Wormstedt (2026) and with Hackett and
 * Bedford's 1996 calculations as Halpern reports them. The working, the ranges
 * and the disagreements are in docs/research/flooding.md, section 5.
 */

/** The lights fail, and moments later the hull parts, at about 2:17 AM. */
export const LIGHTS_OUT_T = at(2, 17, 0);
export const BREAK_T = at(2, 17, 12);
/** Frame 25 aft, inside boiler room 1 (Marine Forensics Panel, 2009). */
export const BREAK_X = -22.9;
/** The last visible part goes under here, a breath before the final frame. */
export const GONE_T = at(2, 19, 48);

/** Through the water, m/s. About 22 knots, then a stop, a slow turn ahead, and rest. */
export const SPEED_KEYS: Key[] = [
  [0, 22.4 * KNOT],
  [288, 22.4 * KNOT],
  [300, 21.6 * KNOT],
  [390, 13 * KNOT],
  [480, 7 * KNOT],
  [570, 4.4 * KNOT],
  [660, 3 * KNOT],
  [780, 1.1 * KNOT],
  [960, 0],
];

/**
 * True course. S 86° W, then about two points to port before contact. How far
 * she swung back afterwards is ILLUSTRATIVE.
 */
export const HEADING_KEYS: Key[] = [
  [0, 266],
  [262, 266],
  [286, 252],
  [300, 244.5],
  [308, 243.8],
  [330, 247],
  [380, 256],
  [560, 262],
  [900, 263],
];

/** Trim, degrees, bow down positive. She began very slightly down by the stern. */
export const TRIM_KEYS: Key[] = [
  [0, -0.2],
  [300, -0.2],
  [900, 0.5],
  [1500, 1.0],
  [2400, 2.0],
  [3300, 2.8],
  [4200, 3.1],
  [5100, 3.3],
  [6000, 3.8],
  [6900, 4.4],
  [7800, 5.0],
  [8700, 6.0],
  [9300, 8.0],
  [9600, 10.0],
  [9690, 12.6],
  [BREAK_T, 15.2],
];

/** List, degrees, starboard positive. It crossed to port at about 1:20 AM. */
export const LIST_KEYS: Key[] = [
  [300, 0],
  [900, 5],
  [1500, 5],
  [2400, 4.5],
  [3300, 4],
  [4200, 3],
  [5100, 2],
  [6000, 0.5],
  [6900, -2.5],
  [7800, -8],
  [8700, -10],
  [9300, -10],
  [9540, -9],
  [9660, -4],
  [BREAK_T, -2],
];

/**
 * How far the midship waterline stands above the load line, metres. Negative at
 * first: that night she drew about 0.7 m less than her load draught.
 */
export const SINKAGE_KEYS: Key[] = [
  [0, -0.7],
  [300, -0.7],
  [900, -0.1],
  [1500, 0.3],
  [2400, 1.2],
  [3300, 1.9],
  [4200, 2.1],
  [5100, 2.3],
  [6000, 2.7],
  [6900, 3.2],
  [7800, 3.7],
  [8700, 4.6],
  [9300, 6.3],
  [9600, 8.1],
  [9690, 9.9],
  [BREAK_T, 11.8],
];

/** Accounts of the engine orders conflict. Shown: stop, a short spell ahead, stop. */
export const ENGINE_KEYS: Key[] = [
  [0, 1],
  [292, 1],
  [300, 0.7],
  [390, 0],
  [470, 0],
  [500, 0.32],
  [620, 0.32],
  [660, 0],
];

/** Steam blown off high on the funnels, from about 11:47 PM to 12:58 AM. */
export const STEAM_KEYS: Key[] = [
  [690, 0],
  [745, 1],
  [4500, 0.95],
  [4900, 0.55],
  [4985, 0],
];

export const SMOKE_KEYS: Key[] = [
  [0, 1],
  [300, 1],
  [900, 0.35],
  [3600, 0.22],
  [7800, 0.14],
  [9400, 0.05],
  [9700, 0],
];

/** Full to about 2:00. The timing of the reddening is ILLUSTRATIVE. */
export const LIGHT_KEYS: Key[] = [
  [0, 1],
  [8400, 1],
  [9000, 0.88],
  [9480, 0.7],
  [LIGHTS_OUT_T, 0.5],
];
export const REDNESS_KEYS: Key[] = [
  [8400, 0],
  [9000, 0.3],
  [9480, 0.6],
  [LIGHTS_OUT_T, 0.9],
];

/** Where the iceberg touches, in the ship frame. */
export const ICEBERG_CONTACT = { x: 120, z: 23.6 };

/**
 * Metres the ship is shouldered to port as she scrapes past, so the ice follows
 * the flare of the bow and then falls clear. Illustrative.
 */
export const SHEER_KEYS: Key[] = [
  [300, 0],
  [304, 5.2],
  [312, 7.5],
  [340, 14],
];
