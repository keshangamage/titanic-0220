import { DOT, marks, units, type DistressCall } from './morse';

/**
 * Whether the key is down at this instant, for the light of the spark. The
 * sound engine starts a call here at the moment it starts one in the speakers,
 * so what is seen and what is heard are the same letters.
 */
export const MORSE = {
  /** 0 or 1, with a little life in it while the spark burns. */
  level: 0,
  call: null as DistressCall | null,
  /** Seconds since the call began. */
  at: 0,
};

export function startCall(call: DistressCall) {
  MORSE.call = call;
  MORSE.at = 0;
}

export function stopCall() {
  MORSE.call = null;
  MORSE.level = 0;
}

export function stepCall(dt: number, playing: boolean) {
  if (!playing) stopCall();
  if (!MORSE.call) return;
  MORSE.at += dt;
  const now = MORSE.at / DOT;
  if (now > units(MORSE.call)) return stopCall();
  const down = marks(MORSE.call).some((m) => now >= m.start && now < m.start + m.length);
  MORSE.level = down ? 0.8 + 0.2 * Math.sin(MORSE.at * 260) : 0;
}
