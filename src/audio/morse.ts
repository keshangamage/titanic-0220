/** International Morse, only the letters used here. */
const CODE: Readonly<Record<string, string>> = {
  C: '-.-.',
  Q: '--.-',
  D: '-..',
  S: '...',
  O: '---',
};

export type DistressCall = 'CQD' | 'SOS';

/** One dot, in seconds: about 15 words a minute, 1.2 / wpm. */
export const DOT = 0.08;

export interface Mark {
  /** Both in dot units. */
  start: number;
  length: number;
}

/**
 * Key-down marks for a call. A dash is three dots, the gap inside a letter is
 * one and between letters three. SOS is sent as one unbroken signal, so its
 * letters are a single dot apart.
 */
export function marks(call: DistressCall): Mark[] {
  const letterGap = call === 'SOS' ? 1 : 3;
  const out: Mark[] = [];
  let at = 0;
  for (const letter of call) {
    for (const symbol of CODE[letter]) {
      const length = symbol === '-' ? 3 : 1;
      out.push({ start: at, length });
      at += length + 1;
    }
    at += letterGap - 1;
  }
  return out;
}

/** Length of a call in dot units, from first key-down to last key-up. */
export function units(call: DistressCall): number {
  const m = marks(call);
  const last = m[m.length - 1];
  return last.start + last.length;
}
