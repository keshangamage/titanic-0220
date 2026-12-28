import layout from './ship-layout.json';

/**
 * White distress rockets, from about 12:47 to 1:52 AM. The number is disputed:
 * the British inquiry accepted about eight, a later study argues for about
 * twelve. Twelve evenly spaced firings are shown. ESTIMATED.
 */
const FIRST = 4320;
const LAST = 8220;
const COUNT = 12;
export const ROCKET_TIMES: number[] = Array.from({ length: COUNT }, (_, i) =>
  Math.round(FIRST + ((LAST - FIRST) * i) / (COUNT - 1)),
);
export const ROCKET_ORIGIN = layout.rocket;
