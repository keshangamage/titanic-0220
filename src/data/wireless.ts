import { at } from '../simulation/clock';
import { linearTrack } from '../simulation/keyframes';

/** The Marconi set calling for help, from about 12:27 to 2:09 AM. ESTIMATED. */
export const WIRELESS_WINDOWS: [number, number][] = [[at(0, 27), at(2, 9)]];
/** Mount Temple logs the newer signal, SOS, beside CQD from here. */
export const SOS_FROM = at(0, 57);

const ramp = linearTrack([
  [at(1, 45), 1],
  [at(2, 0), 0.7],
  [at(2, 9), 0.35],
]);
/**
 * Strength of the signal, 0–1. Mount Temple lost her at 1:49 AM, Asian at 2:00,
 * and Virginian then heard her "calling very faintly". The curve is ESTIMATED.
 */
export const signalAt = (t: number): number => ramp(t);
