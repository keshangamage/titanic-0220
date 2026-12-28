/**
 * Deterministic interpolation. Every animated quantity in the reconstruction is
 * a function of elapsed time, evaluated from timestamped keys, so playing,
 * seeking and rewinding always agree.
 */
export type Key = readonly [t: number, v: number];

export const clamp = (x: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, x));
export const clamp01 = (x: number): number => clamp(x, 0, 1);
export const lerp = (a: number, b: number, u: number): number => a + (b - a) * u;
export const smoothstep = (a: number, b: number, x: number): number => {
  if (a === b) return x < a ? 0 : 1;
  const u = clamp01((x - a) / (b - a));
  return u * u * (3 - 2 * u);
};

function findSegment(keys: readonly Key[], t: number): number {
  let lo = 0;
  let hi = keys.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (keys[mid][0] <= t) lo = mid;
    else hi = mid;
  }
  return lo;
}

export function linearTrack(keys: readonly Key[]): (t: number) => number {
  return (t) => {
    const n = keys.length;
    if (t <= keys[0][0]) return keys[0][1];
    if (t >= keys[n - 1][0]) return keys[n - 1][1];
    const i = findSegment(keys, t);
    const [t0, v0] = keys[i];
    const [t1, v1] = keys[i + 1];
    return lerp(v0, v1, (t - t0) / (t1 - t0));
  };
}

/**
 * Monotone cubic (Fritsch–Carlson). Smooth, and never overshoots its keys: a
 * compartment cannot briefly drain and the bow cannot bob back up between two
 * keys that both go down.
 */
export function smoothTrack(keys: readonly Key[]): (t: number) => number {
  const n = keys.length;
  if (n < 3) return linearTrack(keys);
  const d: number[] = [];
  for (let i = 0; i < n - 1; i++) d.push((keys[i + 1][1] - keys[i][1]) / (keys[i + 1][0] - keys[i][0]));
  const m: number[] = new Array(n);
  m[0] = d[0];
  m[n - 1] = d[n - 2];
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) {
      m[i] = 0;
      m[i + 1] = 0;
      continue;
    }
    const a = m[i] / d[i];
    const b = m[i + 1] / d[i];
    const s = a * a + b * b;
    if (s > 9) {
      const k = 3 / Math.sqrt(s);
      m[i] = k * a * d[i];
      m[i + 1] = k * b * d[i];
    }
  }
  return (t) => {
    if (t <= keys[0][0]) return keys[0][1];
    if (t >= keys[n - 1][0]) return keys[n - 1][1];
    const i = findSegment(keys, t);
    const h = keys[i + 1][0] - keys[i][0];
    const u = (t - keys[i][0]) / h;
    const u2 = u * u;
    const u3 = u2 * u;
    return (
      (2 * u3 - 3 * u2 + 1) * keys[i][1] +
      (u3 - 2 * u2 + u) * h * m[i] +
      (-2 * u3 + 3 * u2) * keys[i + 1][1] +
      (u3 - u2) * h * m[i + 1]
    );
  };
}

/** Small seeded generator for repeatable variation. */
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let x = Math.imul(a ^ (a >>> 15), 1 | a);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

/** Repeatable 0–1 hash of a number, for flicker that survives rewinding. */
export function hash1(n: number): number {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
}
