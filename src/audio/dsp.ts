import { mulberry32 } from '../simulation/keyframes';
import { type DistressCall, DOT, marks, units } from './morse';

/**
 * Sample generators. Plain arithmetic on arrays, seeded, so every visit hears
 * the same material and it can be checked without a browser.
 *
 * Everything is made at one modest rate. The material is dark by design, and
 * the browser resamples it to whatever the device wants.
 */
export const RATE = 24000;

type Random = () => number;
export type Channels = Float32Array<ArrayBuffer>[];

const seconds = (s: number): number => Math.round(s * RATE);
const buffer = (s: number): Float32Array<ArrayBuffer> => new Float32Array(seconds(s));
const TAU = Math.PI * 2;

/* ---------------------------------------------------------------- */
/* Building blocks                                                   */
/* ---------------------------------------------------------------- */

function removeMean(x: Float32Array): void {
  let sum = 0;
  for (let i = 0; i < x.length; i++) sum += x[i];
  const mean = sum / x.length;
  for (let i = 0; i < x.length; i++) x[i] -= mean;
}

function scaleToRms(x: Float32Array, rms: number): void {
  let e = 0;
  for (let i = 0; i < x.length; i++) e += x[i] * x[i];
  const k = rms / Math.sqrt(e / x.length || 1);
  for (let i = 0; i < x.length; i++) x[i] *= k;
}

function scaleToPeak(x: Float32Array, peak: number): void {
  let m = 0;
  for (let i = 0; i < x.length; i++) m = Math.max(m, Math.abs(x[i]));
  if (m > 0) for (let i = 0; i < x.length; i++) x[i] *= peak / m;
}

/** Ease the last stretch to nothing, so a one-shot never stops on a step. */
function fadeEnd(x: Float32Array, s: number): void {
  const n = Math.min(x.length, seconds(s));
  for (let i = 0; i < n; i++) x[x.length - 1 - i] *= 0.5 - 0.5 * Math.cos((Math.PI * i) / n);
}

/** Every one-shot ends here: no standing offset, no step at either end, a known peak. */
function finish(x: Float32Array, fade: number, peak: number): void {
  thin(x, 18);
  fadeEnd(x, fade);
  scaleToPeak(x, peak);
}

/** Folds the overhang of a too-long take back over its start: a loop without a seam. */
function closeLoop(long: Float32Array, length: number): Float32Array<ArrayBuffer> {
  const out = new Float32Array(length);
  out.set(long.subarray(0, length));
  const over = long.length - length;
  for (let i = 0; i < over; i++) {
    const u = (i / over) * (Math.PI / 2);
    out[i] = long[i] * Math.sin(u) + long[length + i] * Math.cos(u);
  }
  return out;
}

/** One-pole low-pass, in place. */
function soften(x: Float32Array, hz: number): void {
  const a = 1 - Math.exp((-TAU * hz) / RATE);
  let y = 0;
  for (let i = 0; i < x.length; i++) x[i] = y += a * (x[i] - y);
}

/** One-pole high-pass, in place. */
function thin(x: Float32Array, hz: number): void {
  const a = 1 - Math.exp((-TAU * hz) / RATE);
  let y = 0;
  for (let i = 0; i < x.length; i++) {
    y += a * (x[i] - y);
    x[i] -= y;
  }
}

interface Mode {
  hz: number;
  /** Seconds to fall 60 dB. */
  t60: number;
  gain: number;
}

/** Rings a set of damped resonances with `drive`, adding to `out`. */
function resonate(drive: Float32Array, modes: readonly Mode[], out: Float32Array): void {
  for (const m of modes) {
    const r = Math.exp(-6.91 / (m.t60 * RATE));
    const a1 = 2 * r * Math.cos((TAU * m.hz) / RATE);
    const a2 = -r * r;
    const g = m.gain * (1 - r) * 2;
    let y1 = 0;
    let y2 = 0;
    for (let i = 0; i < drive.length; i++) {
      const y = g * drive[i] + a1 * y1 + a2 * y2;
      y2 = y1;
      y1 = y;
      out[i] += y;
    }
  }
}

/**
 * Stick and slip: metal or timber dragging in small uneven jerks. `rate` and
 * `level` are functions of 0–1 through the sound. The unevenness is what keeps
 * it from ever sounding like a pitch, or a voice.
 */
function stickSlip(
  n: number,
  rate: (u: number) => number,
  level: (u: number) => number,
  roughness: number,
  random: Random,
): Float32Array {
  const x = new Float32Array(n);
  let next = 0;
  while (next < n) {
    const u = next / n;
    const force = level(u) * (0.45 + 0.55 * random());
    const width = 8 + Math.floor(random() * 26);
    for (let i = 0; i < width && next + i < n; i++)
      x[next + i] += force * Math.sin((Math.PI * i) / width) * (1 + roughness * (random() * 2 - 1));
    next += Math.max(24, Math.floor((RATE / rate(u)) * (0.6 + 0.8 * random())));
  }
  thin(x, 120);
  // The last jerk may have been cut short.
  fadeEnd(x, 0.01);
  return x;
}

/* ---------------------------------------------------------------- */
/* Continuous beds                                                   */
/* ---------------------------------------------------------------- */

function pinkTake(n: number, random: Random): Float32Array {
  const x = new Float32Array(n);
  let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
  for (let i = 0; i < n; i++) {
    const w = random() * 2 - 1;
    b0 = 0.99886 * b0 + w * 0.0555179;
    b1 = 0.99332 * b1 + w * 0.0750759;
    b2 = 0.969 * b2 + w * 0.153852;
    b3 = 0.8665 * b3 + w * 0.3104856;
    b4 = 0.55 * b4 + w * 0.5329522;
    b5 = -0.7616 * b5 - w * 0.016898;
    x[i] = b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362;
    b6 = w * 0.115926;
  }
  return x;
}

function brownTake(n: number, random: Random): Float32Array {
  const x = new Float32Array(n);
  let y = 0;
  for (let i = 0; i < n; i++) x[i] = y = y * 0.996 + (random() * 2 - 1) * 0.06;
  return x;
}

function noiseLoop(take: typeof pinkTake, length: number, channels: number, seed: number): Channels {
  return Array.from({ length: channels }, (_, c) => {
    const n = seconds(length);
    const x = closeLoop(take(n + seconds(0.6), mulberry32(seed + c * 101)), n);
    removeMean(x);
    scaleToRms(x, 0.1);
    return x;
  });
}

export const pink = (): Channels => noiseLoop(pinkTake, 11, 2, 11);
export const brown = (): Channels => noiseLoop(brownTake, 7.3, 2, 23);

/** Adds `piece` into a loop, wrapping past its end. */
function drop(loop: Float32Array, piece: Float32Array, at: number, gain: number): void {
  for (let i = 0; i < piece.length; i++) loop[(at + i) % loop.length] += piece[i] * gain;
}

/** A bubble: a short sine that rises a little as it shrinks. */
function bubble(hz: number, length: number): Float32Array {
  const x = buffer(length);
  let phase = 0;
  for (let i = 0; i < x.length; i++) {
    const u = i / x.length;
    phase += (TAU * hz * (1 + 0.18 * u)) / RATE;
    x[i] = Math.sin(phase) * Math.min(1, i / 40) * Math.exp(-5 * u) * (1 - u);
  }
  return x;
}

/** Water finding its way through a structure: many small low bubbles over a slow rush. */
export function bubbles(): Channels {
  return [0, 1].map((c) => {
    const random = mulberry32(301 + c);
    const n = seconds(9);
    const x = new Float32Array(n);
    for (let k = 0; k < 190; k++) {
      const hz = 110 * 6 ** random();
      drop(x, bubble(hz, 0.03 + 9 / hz), Math.floor(random() * n), (0.25 + 0.75 * random()) * (180 / hz) ** 0.4);
    }
    const rush = closeLoop(brownTake(n + seconds(0.5), random), n);
    scaleToRms(x, 0.1);
    scaleToRms(rush, 0.06);
    for (let i = 0; i < n; i++) x[i] += rush[i] * (1 + 0.4 * Math.sin((TAU * 3 * i) / n + c));
    removeMean(x);
    scaleToRms(x, 0.1);
    return x;
  });
}

/** Small unhurried laps against planking, with long gaps. */
export function laps(): Channels {
  const n = seconds(13);
  const out: Channels = [new Float32Array(n), new Float32Array(n)];
  const random = mulberry32(401);
  for (let at = 0.4; at < 12.4; at += 1.1 + random() * 1.7) {
    const length = 0.5 + random() * 0.6;
    const lap = buffer(length);
    for (let i = 0; i < lap.length; i++) {
      const u = i / lap.length;
      lap[i] = (random() * 2 - 1) * Math.sin(Math.PI * Math.min(1, u * 3.4) * 0.5) ** 2 * (1 - u) ** 2.4;
    }
    soften(lap, 900);
    soften(lap, 1500);
    thin(lap, 160);
    for (let k = 0; k < 4; k++)
      drop(lap, bubble(240 + random() * 420, 0.05), Math.floor((0.1 + 0.4 * random()) * lap.length), 0.02 + 0.03 * random());
    const side = 0.3 + 0.4 * random();
    const gain = 0.5 + 0.5 * random();
    drop(out[0], lap, seconds(at), gain * Math.sqrt(1 - side));
    drop(out[1], lap, seconds(at), gain * Math.sqrt(side));
  }
  for (const x of out) {
    removeMean(x);
    scaleToRms(x, 0.06);
  }
  return out;
}

/** Ice along plating: a dull, uneven grind. */
export function grind(): Channels {
  const n = seconds(5);
  const random = mulberry32(501);
  const drive = stickSlip(n + seconds(0.5), (u) => 21 + 9 * Math.sin(u * 17), () => 1, 0.8, random);
  const grit = pinkTake(drive.length, random);
  for (let i = 0; i < drive.length; i++) drive[i] += grit[i] * 0.05;
  const x = new Float32Array(drive.length);
  resonate(drive, [
    { hz: 74, t60: 0.2, gain: 0.5 },
    { hz: 121, t60: 0.18, gain: 0.8 },
    { hz: 203, t60: 0.14, gain: 1 },
    { hz: 347, t60: 0.1, gain: 0.9 },
    { hz: 631, t60: 0.06, gain: 0.7 },
    { hz: 1130, t60: 0.04, gain: 0.4 },
    { hz: 2070, t60: 0.02, gain: 0.2 },
  ], x);
  const loop = closeLoop(x, n);
  removeMean(loop);
  scaleToRms(loop, 0.1);
  return [loop];
}

/** Plates and frames giving way far inside: low knocks and strained ticks, no blast. */
export function tearing(): Channels {
  const n = seconds(7);
  const random = mulberry32(601);
  const loop = new Float32Array(n);
  for (let k = 0; k < 26; k++) {
    const m = seconds(0.35 + random() * 0.7);
    const start = 18 + random() * 20;
    const drive = stickSlip(m, (u) => start * (1 - 0.5 * u), (u) => Math.sin(Math.PI * u) ** 0.7, 0.7, random);
    const piece = new Float32Array(m + seconds(0.4));
    const tail = new Float32Array(piece.length);
    tail.set(drive);
    const size = 0.75 + random() * 0.6;
    resonate(tail, [
      { hz: 61 * size, t60: 0.4, gain: 0.6 },
      { hz: 103 * size, t60: 0.34, gain: 1 },
      { hz: 179 * size, t60: 0.24, gain: 1 },
      { hz: 311 * size, t60: 0.16, gain: 0.7 },
      { hz: 587 * size, t60: 0.1, gain: 0.4 },
      { hz: 1043 * size, t60: 0.05, gain: 0.18 },
    ], piece);
    fadeEnd(piece, 0.15);
    drop(loop, piece, Math.floor(random() * n), 0.4 + 0.6 * random());
  }
  removeMean(loop);
  scaleToRms(loop, 0.1);
  return [loop];
}

/* ---------------------------------------------------------------- */
/* One-shots                                                         */
/* ---------------------------------------------------------------- */

function strike(out: Float32Array, at: number, hz: number, gain: number, ring: number, random: Random): void {
  // Partials of a cast bell: hum, prime, tierce, quint, nominal and upwards.
  const partials: readonly (readonly [number, number, number])[] = [
    [0.5, 0.34, 1], [1, 0.5, 0.7], [1.19, 0.42, 0.55], [1.5, 0.16, 0.4], [2, 0.62, 0.42],
    [2.51, 0.2, 0.24], [2.99, 0.24, 0.2], [4.1, 0.1, 0.11],
  ];
  for (const [ratio, amp, life] of partials) {
    const f = hz * ratio * (1 + (random() - 0.5) * 0.002);
    const split = 1 + 0.0009 + random() * 0.0008;
    const decay = 6.91 / (ring * life * RATE);
    const phase = random() * TAU;
    for (let i = 0; at + i < out.length; i++) {
      const env = Math.exp(-decay * i);
      if (env < 1e-4) break;
      const attack = Math.min(1, i / 48);
      const w = (TAU * f * i) / RATE;
      out[at + i] += gain * amp * attack * env * (0.6 * Math.sin(w + phase) + 0.4 * Math.sin(w * split + phase));
    }
  }
}

/** Seconds between strokes of the lookout's bell. */
export const STROKE = 0.56;

export function bell(): Channels {
  const random = mulberry32(701);
  const x = buffer(STROKE * 2 + 3.6);
  for (let k = 0; k < 3; k++) strike(x, seconds(k * STROKE), 880, 0.85 + 0.15 * random(), 3.2, random);
  finish(x, 0.8, 0.7);
  return [x];
}

/** The gong inside a telegraph head: quick strokes as the handle sweeps, then the reply. */
export function telegraph(): Channels {
  const random = mulberry32(702);
  const x = buffer(2.3);
  let at = 0;
  for (let k = 0; k < 7; k++) {
    strike(x, seconds(at), 1480, 0.7 + 0.3 * random(), 0.5, random);
    at += 0.085 + random() * 0.02;
  }
  at += 0.35;
  for (let k = 0; k < 4; k++) {
    strike(x, seconds(at), 1310, 0.4 + 0.15 * random(), 0.5, random);
    at += 0.09 + random() * 0.02;
  }
  soften(x, 5200);
  finish(x, 0.3, 0.6);
  return [x];
}

/** A socket signal leaving its mortar: a dull thump and a fading rush. */
export function rocketLaunch(): Channels {
  const random = mulberry32(711);
  const x = buffer(1.7);
  const rush = buffer(1.7);
  let phase = 0;
  for (let i = 0; i < x.length; i++) {
    const t = i / RATE;
    phase += (TAU * (44 + 62 * Math.exp(-t * 16))) / RATE;
    x[i] = Math.sin(phase) * Math.min(1, t / 0.004) * Math.exp(-t * 9);
    rush[i] = (random() * 2 - 1) * (Math.min(1, t / 0.006) * Math.exp(-t * 26) + 0.16 * Math.min(1, t / 0.12) * Math.exp(-t * 3.4));
  }
  soften(rush, 700);
  soften(rush, 1400);
  for (let i = 0; i < x.length; i++) x[i] += rush[i] * 1.5;
  finish(x, 0.4, 0.8);
  return [x];
}

/** The burst overhead: a small dry crack softened by distance, and its roll over the water. */
export function rocketBurst(): Channels {
  const random = mulberry32(712);
  const x = buffer(2.6);
  const crack = buffer(2.6);
  for (let i = 0; i < x.length; i++) {
    const t = i / RATE;
    const w = random() * 2 - 1;
    crack[i] = w * Math.min(1, t / 0.002) * Math.exp(-t * 34);
    const roll = Math.min(1, t / 0.09) * Math.exp(-t * 2.3) * (0.7 + 0.3 * Math.sin(t * 9 + 2 * Math.sin(t * 5.3)));
    x[i] = w * roll * 0.55;
  }
  soften(crack, 1500);
  soften(crack, 2600);
  soften(x, 210);
  soften(x, 420);
  for (let i = 0; i < x.length; i++) x[i] = x[i] * 1.6 + crack[i] * 1.3 + 0.35 * Math.sin((TAU * 66 * i) / RATE) * Math.min(1, i / 60) * Math.exp((-15 * i) / RATE);
  finish(x, 0.7, 0.6);
  return [x];
}

/**
 * The rotary spark, keyed by hand. 840 Hz is the note usually worked out for
 * the ship's disc discharger; how it sounded through the wall is a guess.
 */
export const SPARK_HZ = 840;

export function spark(call: DistressCall): Channels {
  const random = mulberry32(call === 'CQD' ? 721 : 722);
  const lead = 0.02;
  const x = buffer(lead + units(call) * DOT + 0.25);
  let wander = 0;
  for (const mark of marks(call)) {
    const from = seconds(lead + mark.start * DOT);
    const n = seconds(mark.length * DOT);
    for (let i = 0; i < n; i++) {
      const edge = Math.min(1, i / 90, (n - i) / 130);
      const t = (from + i) / RATE;
      wander = wander * 0.999 + (random() - 0.5) * 0.004;
      // A burst of hiss on every spark: a buzz on a note, not a clean whistle.
      const cycle = (t * SPARK_HZ) % 1;
      const body = Math.exp(-cycle * 5) - 0.2;
      const tone = 0.55 * Math.sin(TAU * SPARK_HZ * t) + 0.3 * Math.sin(TAU * 2 * SPARK_HZ * t + 1);
      x[from + i] = edge * (0.55 + wander) * (tone + body * (0.35 + 0.65 * (random() * 2 - 1)));
    }
  }
  soften(x, 2600);
  thin(x, 350);
  finish(x, 0.1, 0.5);
  return [x];
}

export const GROANS = 6;

/** Long low complaints of riveted steel. Nothing above a few hundred hertz carries. */
export function groan(variant: number): Channels {
  const random = mulberry32(731 + variant * 7);
  const length = 2.4 + random() * 1.6;
  const n = seconds(length);
  const from = 13 + random() * 9;
  const swell = 8 + random() * 13;
  const drive = stickSlip(
    n,
    (u) => from + swell * Math.sin(Math.PI * u ** 0.8),
    (u) => Math.sin(Math.PI * Math.min(1, u * 1.15)) ** 1.4,
    0.5,
    random,
  );
  const x = new Float32Array(n + seconds(0.6));
  const padded = new Float32Array(x.length);
  padded.set(drive);
  const size = 0.8 + random() * 0.5;
  resonate(padded, [
    { hz: 53 * size, t60: 0.5, gain: 0.7 },
    { hz: 89 * size, t60: 0.42, gain: 1.1 },
    { hz: 147 * size, t60: 0.32, gain: 1.2 },
    { hz: 239 * size, t60: 0.22, gain: 0.8 },
    { hz: 397 * size, t60: 0.13, gain: 0.4 },
    { hz: 691 * size, t60: 0.06, gain: 0.14 },
  ], x);
  finish(x, 0.5, 0.7);
  return [x];
}

export const CREAKS = 4;

/** Falls running through blocks, and timber taking the load. */
export function creak(variant: number): Channels {
  const random = mulberry32(751 + variant * 5);
  const pulls = 2 + Math.floor(random() * 2);
  const x = buffer(0.75 * pulls + 0.5);
  for (let k = 0; k < pulls; k++) {
    const n = seconds(0.4 + random() * 0.3);
    const base = 17 + random() * 12;
    const drive = stickSlip(n, (u) => base * (1 + 0.8 * u), (u) => Math.sin(Math.PI * u) ** 0.8, 0.9, random);
    const piece = new Float32Array(n + seconds(0.1));
    const padded = new Float32Array(piece.length);
    padded.set(drive);
    const size = 0.85 + random() * 0.3;
    resonate(padded, [
      { hz: 310 * size, t60: 0.05, gain: 0.8 },
      { hz: 540 * size, t60: 0.04, gain: 1 },
      { hz: 1010 * size, t60: 0.03, gain: 0.7 },
      { hz: 1930 * size, t60: 0.02, gain: 0.35 },
    ], piece);
    fadeEnd(piece, 0.05);
    drop(x, piece, seconds(0.72 * k + random() * 0.08), 0.6 + 0.4 * random());
  }
  finish(x, 0.2, 0.5);
  return [x];
}

export const OARS = 4;

/** Loom against rowlock, then the blade through the water. */
export function oar(variant: number): Channels {
  const random = mulberry32(771 + variant * 3);
  const x = buffer(1.9);
  for (const at of [0.03, 0.12 + random() * 0.03]) {
    const drive = new Float32Array(seconds(0.12));
    for (let i = 0; i < 50; i++) drive[i] = Math.sin((Math.PI * i) / 50);
    const knock = new Float32Array(drive.length);
    resonate(drive, [
      { hz: 172, t60: 0.06, gain: 1 },
      { hz: 405, t60: 0.04, gain: 0.6 },
      { hz: 890, t60: 0.02, gain: 0.25 },
    ], knock);
    fadeEnd(knock, 0.03);
    drop(x, knock, seconds(at), 0.5 + 0.3 * random());
  }
  const pull = buffer(1.2);
  for (let i = 0; i < pull.length; i++) {
    const u = i / pull.length;
    pull[i] = (random() * 2 - 1) * Math.sin(Math.PI * u ** 0.6) ** 2;
  }
  soften(pull, 1100);
  soften(pull, 2000);
  thin(pull, 260);
  drop(x, pull, seconds(0.3), 0.9);
  for (let k = 0; k < 7; k++) drop(x, bubble(420 + random() * 900, 0.035), seconds(1.05 + random() * 0.6), 0.02 + random() * 0.05);
  finish(x, 0.25, 0.45);
  return [x];
}

/** A leather sole on planking: the heel, then the ball of the foot. */
export function footstep(variant: number): Channels {
  const random = mulberry32(811 + variant * 7);
  const x = buffer(0.34);
  for (const [at, force, size] of [[0, 1, 1], [0.085 + random() * 0.025, 0.5, 1.35]]) {
    const n = seconds(0.14);
    const hit = new Float32Array(n);
    for (let i = 0; i < seconds(0.006); i++) hit[i] = (random() * 2 - 1) * (1 - i / seconds(0.006));
    const piece = new Float32Array(n);
    const s = (0.9 + random() * 0.2) * size;
    resonate(hit, [
      { hz: 92 * s, t60: 0.09, gain: 1 },
      { hz: 188 * s, t60: 0.06, gain: 0.7 },
      { hz: 410 * s, t60: 0.035, gain: 0.35 },
      { hz: 1250 * s, t60: 0.014, gain: 0.16 },
    ], piece);
    fadeEnd(piece, 0.03);
    drop(x, piece, seconds(at), force);
  }
  finish(x, 0.2, 0.5);
  return [x];
}

/** A leg pushed through knee-deep water: a rush, and a few drops after it. */
export function wading(variant: number): Channels {
  const random = mulberry32(877 + variant * 11);
  const x = buffer(0.9);
  const n = seconds(0.5);
  let low = 0;
  let slow = 0;
  for (let i = 0; i < n; i++) {
    const u = i / n;
    low += ((random() * 2 - 1) - low) * (0.16 + 0.2 * Math.sin(Math.PI * u));
    slow += (low - slow) * 0.02;
    x[i] += (low - slow) * Math.sin(Math.PI * u ** 0.7) ** 1.4;
  }
  for (let k = 0; k < 7; k++) {
    const m = seconds(0.035);
    const drip = new Float32Array(m);
    const f = 700 + random() * 1500;
    for (let i = 0; i < m; i++) drip[i] = Math.sin((2 * Math.PI * f * i * (1 + (0.7 * i) / m)) / RATE) * (1 - i / m) ** 3;
    drop(x, drip, seconds(0.12 + random() * 0.6), 0.12 + random() * 0.14);
  }
  finish(x, 0.2, 0.5);
  return [x];
}

/**
 * A dark, short space for the inside of a steel hull. Unlike the rest it must
 * be made at the device's own rate, which convolution insists on.
 */
export function impulse(rate: number): Channels {
  return [0, 1].map((c) => {
    const random = mulberry32(801 + c);
    const x = new Float32Array(Math.round(1.3 * rate));
    let y = 0;
    for (let i = 0; i < x.length; i++) {
      const t = i / rate;
      // Darkens as it decays, as a real room does.
      const a = 1 - Math.exp((-TAU * (180 + 2600 * Math.exp(-t * 7))) / rate);
      y += a * (random() * 2 - 1 - y);
      x[i] = y * Math.min(1, t / 0.008) * Math.exp(-t * 5.2);
    }
    fadeEnd(x, 0.3);
    let e = 0;
    for (let i = 0; i < x.length; i++) e += x[i] * x[i];
    const k = 1 / Math.sqrt(e);
    for (let i = 0; i < x.length; i++) x[i] *= k;
    return x;
  });
}
