import { headingAt } from '../simulation/voyage';
import { START_SECONDS_OF_DAY } from '../simulation/constants';

/** Seconds past midnight by the ship's clocks. */
export const shipSeconds = (t: number): number => (START_SECONDS_OF_DAY + t) % 86400;

/** Angles of the hour and minute hands, radians clockwise from 12. */
export function hands(seconds: number): [number, number] {
  const m = (seconds / 60) % 60;
  return [(((seconds / 3600) % 12) / 12) * 2 * Math.PI, (m / 60) * 2 * Math.PI];
}

/** True course at a moment, radians. */
export const courseAt = (t: number): number => (headingAt(t) * Math.PI) / 180;

/* ------------------------------------------------------------------ */
/* The bridge's instruments, from docs/research/room-bridge.md, section 9. */
/* What was ordered is documented. No witness timed an order to the second, */
/* so every time here is ESTIMATED.                                         */
/* ------------------------------------------------------------------ */

/** The dials had no "Finished with engines". */
type Order = 'FULL AHEAD' | 'HALF AHEAD' | 'STOP' | 'FULL ASTERN';

/** When each order was rung on the main telegraphs. Full astern is Boxhall's; Dillon and Scott knew only slow. */
export const ORDERS: [number, Order][] = [
  [0, 'FULL AHEAD'],
  [290, 'STOP'],
  [294, 'FULL ASTERN'],
  [540, 'STOP'],
  [550, 'HALF AHEAD'],
  [660, 'STOP'],
];
/** The emergency telegraph was rung just after the main pair, and the engine room answered a few seconds later. */
const EMERGENCY_LAG = 2;
const REPLY_LAG = 4;

const ease = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));

/** Where a telegraph's lever or pointer stands, degrees clockwise. */
export function orderAt(t: number, dial: Record<string, number>, pointer: boolean, emergency = false): number {
  const late = (pointer ? REPLY_LAG : 0) + (emergency ? EMERGENCY_LAG : 0);
  let from = dial[ORDERS[0][1]] ?? 0;
  for (const [at, order] of ORDERS.slice(1)) {
    const to = dial[order] ?? 0;
    from += (to - from) * ease((t - at - late) / 0.9);
  }
  return from;
}

/** The wheel, in turns, clockwise as the helmsman sees it. How many turns is ILLUSTRATIVE. */
export const HELM: [number, number][] = [
  [262, 0],
  [270, -2.4],
  [304, -2.4],
  [316, 2.4],
  [380, 2.4],
  [410, 0],
];

export function helmAt(t: number): number {
  // Until the order he held her "not more than a degree on either side", with small turns of the wheel.
  let v = 0.045 * Math.sin(t / 2.9) * Math.sin(t / 7.3 + 1) * (1 - ease((t - 254) / 8));
  for (let i = 1; i < HELM.length; i++) {
    const [a, x] = HELM[i - 1];
    const [b, y] = HELM[i];
    if (t >= a) v = x + (y - x) * ease((t - a) / (b - a));
  }
  return v;
}
