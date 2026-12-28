import { clamp01, smoothstep } from '../simulation/keyframes';
import type { SceneState } from '../simulation/types';
import type { AudioFrame } from './types';

/**
 * What should be audible for a frame, as plain numbers. Nothing in this file
 * touches Web Audio.
 */

/** Continuous sounds. The first four are the sea and the air; the rest belong to the ship. */
export const LAYERS = [
  'wash',
  'lap',
  'wind',
  'pressure',
  'bow',
  'churn',
  'engine',
  'hum',
  'steam',
  'scrape',
  'flood',
  'rumble',
  'tear',
] as const;
export type LayerId = (typeof LAYERS)[number];
export type Levels = Record<LayerId, number>;

/** Everything that must fall silent with the electric supply and the boilers. */
export const MACHINERY: readonly LayerId[] = ['engine', 'hum', 'steam'];
/** Allowed once the ship has gone: water, and a little wind. */
export const AFTERMATH: readonly LayerId[] = ['wash', 'lap', 'wind', 'pressure', 'churn'];

export type ViewId = 'exterior' | 'bridge' | 'crowsnest' | 'lifeboat' | 'underwater' | 'cutaway' | 'wireless' | 'staircase' | 'wreck';

interface ViewMix {
  /** Multiplier for each layer. */
  layers: Levels;
  /** Low-pass for the sea and air, Hz. */
  seaCut: number;
  /** Low-pass for everything from the ship, Hz, before distance. */
  shipCut: number;
  /** A second low-pass on the steam alone, Hz: walls, or air over distance. */
  steamCut: number;
  /** Reverb send. */
  verb: number;
  /** How fast the ship fades with distance: metres to half level. Infinity = the camera is aboard. */
  half: number;
  /** One-shot gains. */
  bell: number;
  telegraph: number;
  rocket: number;
  spark: number;
  groan: number;
  creak: number;
  oar: number;
}

export const VIEWS: Record<ViewId, ViewMix> = {
  exterior: {
    layers: {
      wash: 1, lap: 0.12, wind: 0.7, pressure: 0, bow: 1, churn: 1, engine: 0.55, hum: 0.25,
      steam: 1, scrape: 0.9, flood: 0, rumble: 1, tear: 1,
    },
    seaCut: 12000, shipCut: 12000, steamCut: 9000, verb: 0.05, half: 110,
    bell: 0.6, telegraph: 0.1, rocket: 1, spark: 0.5, groan: 0.9, creak: 0.7, oar: 0,
  },
  bridge: {
    layers: {
      wash: 0.45, lap: 0, wind: 0.7, pressure: 0, bow: 0.3, churn: 0.5, engine: 0.7, hum: 0.8,
      steam: 0.5, scrape: 0.7, flood: 0, rumble: 0.9, tear: 0.7,
    },
    seaCut: 2600, shipCut: 7000, steamCut: 750, verb: 0.14, half: Infinity,
    bell: 0.45, telegraph: 1, rocket: 0.9, spark: 0.55, groan: 0.8, creak: 0.35, oar: 0,
  },
  crowsnest: {
    layers: {
      wash: 0.6, lap: 0, wind: 1.6, pressure: 0, bow: 0.7, churn: 0.7, engine: 0.2, hum: 0,
      steam: 0.6, scrape: 0.8, flood: 0, rumble: 0.6, tear: 0.6,
    },
    seaCut: 9000, shipCut: 8000, steamCut: 4200, verb: 0.03, half: Infinity,
    bell: 1, telegraph: 0, rocket: 0.9, spark: 0, groan: 0.5, creak: 0.2, oar: 0,
  },
  lifeboat: {
    layers: {
      wash: 0.8, lap: 1, wind: 0.45, pressure: 0, bow: 0.5, churn: 1, engine: 0.35, hum: 0,
      steam: 0.9, scrape: 0.7, flood: 0, rumble: 1, tear: 0.9,
    },
    seaCut: 9000, shipCut: 6000, steamCut: 2200, verb: 0.08, half: 90,
    bell: 0.5, telegraph: 0, rocket: 0.95, spark: 0, groan: 0.9, creak: 0.6, oar: 1,
  },
  underwater: {
    layers: {
      wash: 1, lap: 0, wind: 0, pressure: 1, bow: 0.9, churn: 1.1, engine: 1, hum: 0.25,
      steam: 0.12, scrape: 1, flood: 0.8, rumble: 1.1, tear: 0.8,
    },
    seaCut: 260, shipCut: 420, steamCut: 300, verb: 0.3, half: 260,
    bell: 0, telegraph: 0, rocket: 0.12, spark: 0, groan: 1, creak: 0, oar: 0,
  },
  cutaway: {
    layers: {
      wash: 0.35, lap: 0, wind: 0.08, pressure: 0.25, bow: 0.3, churn: 0.4, engine: 1, hum: 0.8,
      steam: 0.3, scrape: 1, flood: 1, rumble: 1, tear: 0.8,
    },
    seaCut: 420, shipCut: 900, steamCut: 420, verb: 0.22, half: 700,
    bell: 0.1, telegraph: 0.3, rocket: 0.16, spark: 0, groan: 1, creak: 0, oar: 0,
  },
  // A small room between decks and boilers: the set, the lamps, and the steam through the wall.
  wireless: {
    layers: {
      wash: 0.1, lap: 0, wind: 0.05, pressure: 0, bow: 0, churn: 0.2, engine: 0.55, hum: 1.3,
      steam: 0.7, scrape: 0.35, flood: 0.15, rumble: 0.9, tear: 0.6,
    },
    seaCut: 500, shipCut: 1500, steamCut: 520, verb: 0.08, half: Infinity,
    bell: 0, telegraph: 0, rocket: 0.35, spark: 1.6, groan: 0.8, creak: 0.7, oar: 0,
  },
  // A tall panelled well: quiet, warm, and long in dying away.
  staircase: {
    layers: {
      wash: 0.08, lap: 0, wind: 0, pressure: 0, bow: 0, churn: 0.25, engine: 0.4, hum: 0.55,
      steam: 0.42, scrape: 0.3, flood: 0.7, rumble: 1, tear: 0.8,
    },
    seaCut: 420, shipCut: 1200, steamCut: 480, verb: 0.42, half: Infinity,
    bell: 0, telegraph: 0, rocket: 0.3, spark: 0, groan: 1, creak: 0.8, oar: 0,
  },
  // 3,800 metres down, more than a century later: nothing but the weight of the water. Ours, not a recording.
  wreck: {
    layers: {
      wash: 0.22, lap: 0, wind: 0, pressure: 0.8, bow: 0, churn: 0, engine: 0, hum: 0,
      steam: 0, scrape: 0, flood: 0, rumble: 0, tear: 0,
    },
    seaCut: 170, shipCut: 420, steamCut: 300, verb: 0, half: Infinity,
    bell: 0, telegraph: 0, rocket: 0, spark: 0, groan: 0, creak: 0, oar: 0,
  },
};

/** Whether the visitor is down at the wreck, where the night of 1912 can't be heard. */
export const atWreck = (f: AudioFrame): boolean => (f.passage ?? 0) > 0.5;

/** The cutaway is a drawing of the hull, so it wins over wherever its camera happens to sit. */
export function resolveView(f: AudioFrame): ViewId {
  if (atWreck(f)) return 'wreck';
  if (f.cutaway) return 'cutaway';
  if (f.underwater || f.camera === 'underwater') return 'underwater';
  if (f.camera === 'bridge' || f.camera === 'crowsnest' || f.camera === 'lifeboat' || f.camera === 'wireless' || f.camera === 'staircase') return f.camera;
  return 'exterior';
}

const finite = (x: number, fallback: number) => (Number.isFinite(x) ? x : fallback);

/** 1 alongside, 0.5 at `half` metres. Gentler than nature, so a wide shot is not mute. */
export function attenuation(distance: number, half: number): number {
  if (half === Infinity) return 1;
  return 1 / (1 + (Math.max(0, finite(distance, 0)) / half) ** 1.25);
}

/** Air swallows the top end over distance. */
export const airCut = (cut: number, distance: number, half: number): number =>
  half === Infinity ? cut : cut / (1 + Math.max(0, finite(distance, 0)) / 450);

/** Ship's service speed, m/s, for normalising wind and wash. */
const FULL_AHEAD = 11.5;

/** Zero once the dynamos have stopped. Everything mechanical or electrical is behind it. */
export const powered = (s: SceneState): number => smoothstep(0, 0.06, s.lights.main);

/** Sounds with a real-time tail, so an instant of history is not a click at 60×. */
export interface Held {
  contact: number;
  parting: number;
  /** How loud the steam has lately been, and so how far the ear has shut itself against it. */
  roar: number;
}

/** 0 before and after the break, 1 midway through it. */
export const partingNow = (s: SceneState): number => clamp01(4 * s.parting * (1 - s.parting));

export function churnAmount(s: SceneState): number {
  let most = 0;
  for (const c of s.churn) if (c.amount > most) most = c.amount;
  return clamp01(most);
}

/**
 * The pipes stay loud while the pressure falls, then stop. A straight fade
 * would hide the thing people remarked on: how sudden the quiet was.
 */
export const steamLoudness = (steam: number): number => {
  const s = clamp01(steam);
  return smoothstep(0.04, 0.3, s) * (0.6 + 0.4 * s);
};

/** How far a full roar pushes the sea and wind down. They return slowly after it. */
const DEAFENING = 0.6;

/** Level of the sea while paused, when nothing else sounds. */
export const PAUSED_SEA = 0.4;
/** The same once the ship has gone: the quiet that the visitor is left with. */
export const FINAL_SEA = 0.7;

/** Writes the level of every layer, 0–~1.6, into `out`. Allocates nothing. */
export function layerLevels(f: AudioFrame, held: Held, out: Levels): Levels {
  const s = clamp01(f.passage ?? 0);
  // Down there the clock of 1912 stands still, whether or not it was running.
  if (atWreck(f)) for (const id of LAYERS) out[id] = VIEWS.wreck.layers[id];
  else nightLevels(f, held, out);
  // Halfway there is silence.
  const there = Math.abs(2 * s - 1);
  if (there < 1) for (const id of LAYERS) out[id] *= there;
  return out;
}

function nightLevels(f: AudioFrame, held: Held, out: Levels): Levels {
  const s = f.state;
  const v = VIEWS[resolveView(f)];
  const near = attenuation(f.distance, v.half);
  const way = clamp01(Math.abs(s.speed) / FULL_AHEAD);

  if (!f.playing) {
    for (const id of LAYERS) out[id] = 0;
    out.wash = v.layers.wash * (s.gone ? FINAL_SEA : PAUSED_SEA);
    return out;
  }

  const on = powered(s);
  out.wash = 1;
  out.lap = 1;
  // Almost all of the wind that night was the ship's own way through still air.
  out.wind = 0.28 + 0.72 * way ** 1.3;
  out.pressure = s.gone ? 0.6 : 1;
  out.bow = way ** 1.4 * near;
  out.churn = churnAmount(s) * near;
  out.engine = clamp01(Math.abs(s.engines)) ** 0.8 * on * near;
  out.hum = clamp01(s.lights.main) * on * near;
  out.steam = steamLoudness(s.steam) * on * near;
  out.scrape = clamp01(Math.max(s.contact, held.contact)) * near;
  out.flood = clamp01(s.inrush) ** 0.7 * near;
  out.rumble = clamp01(s.strain) ** 1.3 * near;
  out.tear = clamp01(Math.max(partingNow(s), held.parting) * 0.9 + Math.max(0, s.strain - 0.7) * 0.3) * near;

  if (s.gone) for (const id of LAYERS) if (!AFTERMATH.includes(id)) out[id] = 0;
  for (const id of LAYERS) out[id] *= v.layers[id];
  const hearing = 1 - DEAFENING * clamp01(Math.max(held.roar, out.steam));
  out.wash *= hearing;
  out.wind *= hearing;
  out.lap *= hearing;
  return out;
}
