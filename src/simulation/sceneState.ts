import { BOATS, type BoatRecord } from '../data/boats';
import { COMPARTMENTS } from '../data/compartments';
import * as M from '../data/motion';
import { ROCKET_ORIGIN, ROCKET_TIMES } from '../data/rockets';
import { DRAUGHT } from '../data/ship';
import { WIRELESS_WINDOWS } from '../data/wireless';
import { intactPose, repivot, toWorld } from './attitude';
import { clampElapsed } from './clock';
import { COLLISION_T } from './constants';
import { clamp, clamp01, hash1, lerp, smoothstep, smoothTrack, type Key } from './keyframes';
import type {
  BoatState,
  Churn,
  CompartmentState,
  FloodStage,
  RocketState,
  SceneState,
  SectionPose,
  Vec3,
} from './types';
import { headingAt, icebergAt, speedAt, travelAt } from './voyage';

export { headingAt, icebergAt, speedAt, travelAt } from './voyage';
export type * from './types';

/* ------------------------------------------------------------------ */
/* Tracks                                                              */
/* ------------------------------------------------------------------ */

const trimAt = smoothTrack(M.TRIM_KEYS);
const listAt = smoothTrack(M.LIST_KEYS);
const sinkageAt = smoothTrack(M.SINKAGE_KEYS);
const engineAt = smoothTrack(M.ENGINE_KEYS);
const steamAt = smoothTrack(M.STEAM_KEYS);
const smokeAt = smoothTrack(M.SMOKE_KEYS);
const lightAt = smoothTrack(M.LIGHT_KEYS);
const rednessAt = smoothTrack(M.REDNESS_KEYS);
const headTracks = COMPARTMENTS.map((c) => smoothTrack(c.head));

/* ------------------------------------------------------------------ */
/* The final minutes. One plausible interpretation (ESTIMATED).        */
/* ------------------------------------------------------------------ */

const { BREAK_T, BREAK_X, GONE_T } = M;
const DEG = Math.PI / 180;
const atBreak = intactPose(trimAt(BREAK_T), listAt(BREAK_T), sinkageAt(BREAK_T));

const BOW_PIVOT: Vec3 = [55, 10, 0];
const STERN_PIVOT: Vec3 = [-82, 11, 0];
const bow0 = repivot(atBreak, BOW_PIVOT);
const stern0 = repivot(atBreak, STERN_PIVOT);
const p0 = atBreak.pitch / DEG;
const r0 = atBreak.roll / DEG;

/** Continue at the speed the unbroken hull already had, so nothing jerks. */
const rate = (fn: (t: number) => number) => (fn(BREAK_T) - fn(BREAK_T - 20)) / 20;
const pitchRate = -rate(trimAt);
const abs = (dt: number) => BREAK_T + dt;
const sternVy = (toWorld(intactPose(trimAt(BREAK_T), listAt(BREAK_T), sinkageAt(BREAK_T)), STERN_PIVOT)[1] -
  toWorld(intactPose(trimAt(BREAK_T - 10), listAt(BREAK_T - 10), sinkageAt(BREAK_T - 10)), STERN_PIVOT)[1]) / 10;
const bowVy = (bow0.position[1] -
  toWorld(intactPose(trimAt(BREAK_T - 10), listAt(BREAK_T - 10), sinkageAt(BREAK_T - 10)), BOW_PIVOT)[1]) / 10;

const span = GONE_T - BREAK_T;

const bowPitch = smoothTrack([
  [abs(0), p0], [abs(6), p0 + pitchRate * 6 - 1], [abs(20), p0 - 12], [abs(45), p0 - 20], [abs(150), p0 - 24],
]);
const bowY = smoothTrack([
  [abs(0), bow0.position[1]], [abs(5), bow0.position[1] + bowVy * 5 - 1.5], [abs(15), bow0.position[1] - 16],
  [abs(35), bow0.position[1] - 70], [abs(70), bow0.position[1] - 210], [abs(150), bow0.position[1] - 520],
]);
/** Stern: eases back towards level, floods from the break, tips up, then goes. */
const sternPitch = smoothTrack([
  [abs(0), p0], [abs(4), p0 + pitchRate * 3], [abs(16), p0 * 0.62], [abs(30), -6.5], [abs(44), -8], [abs(62), -19],
  [abs(84), -41], [abs(104), -58], [abs(124), -66], [abs(span), -70], [abs(span + 40), -72],
]);
const sternY = smoothTrack([
  [abs(0), stern0.position[1]], [abs(3), stern0.position[1] + sternVy * 2], [abs(16), 5.4], [abs(30), 1.6],
  [abs(44), -0.2], [abs(62), -2.2], [abs(84), -6], [abs(104), -15], [abs(124), -33], [abs(span), -62],
  [abs(span + 40), -120],
]);
const sternRoll = smoothTrack([[abs(0), r0], [abs(30), r0 * 0.9], [abs(62), r0 * 1.5], [abs(110), r0 * 1.9], [abs(150), r0 * 2]]);
const sternYaw = smoothTrack([[abs(0), 0], [abs(40), 0], [abs(90), 9], [abs(150), 22]]);

function sections(t: number, whole: SectionPose): { bow: SectionPose; stern: SectionPose } {
  if (t < BREAK_T) return { bow: whole, stern: whole };
  return {
    bow: {
      pivot: BOW_PIVOT,
      position: [bow0.position[0] + (t - BREAK_T) * 0.25, bowY(t), bow0.position[2]],
      pitch: bowPitch(t) * DEG,
      roll: r0 * DEG,
      yaw: 0,
    },
    stern: {
      pivot: STERN_PIVOT,
      position: [stern0.position[0], sternY(t), stern0.position[2]],
      pitch: sternPitch(t) * DEG,
      roll: sternRoll(t) * DEG,
      yaw: sternYaw(t) * DEG,
    },
  };
}

/** Outline points used to ask what is still above water. */
const BOW_TOPS: Vec3[] = [[130, 25.6, 0], [88, 24, 0], [62, 32.5, 0], [30, 30, 0], [-10, 30, 0], [35, 52, 0], [84, 62, 0]];
const STERN_TOPS: Vec3[] = [[-28, 30, 0], [-60, 28, 0], [-104, 24, 0], [-138, 24.3, 0], [-126, 1, 0], [-138, 20, 0]];

function highest(points: Vec3[], pose: SectionPose): number {
  let y = -Infinity;
  for (const p of points) y = Math.max(y, toWorld(pose, p)[1]);
  return y;
}

/* ------------------------------------------------------------------ */
/* Lights                                                              */
/* ------------------------------------------------------------------ */

function lightsAt(t: number): SceneState['lights'] {
  const out = M.LIGHTS_OUT_T;
  let main = lightAt(t);
  if (t > out - 45 && t < out) {
    // Failing supply: brief, repeatable dips that work in both directions.
    const n = Math.floor(t * 5);
    const chance = smoothstep(out - 45, out, t) * 0.55;
    if (hash1(n) < chance) main *= 0.25 + 0.5 * hash1(n + 0.5);
  } else if (t >= out) {
    // Out, one momentary return, then dark for good.
    const back = smoothstep(out + 2.6, out + 2.9, t) * (1 - smoothstep(out + 3.5, out + 3.9, t));
    main = lerp(main, 0, smoothstep(out, out + 0.35, t)) + back * 0.42;
  }
  return {
    main,
    redness: rednessAt(t),
    bow: main,
    stern: main,
    nav: t < out ? clamp01(main * 1.2) : 0,
  };
}

/* ------------------------------------------------------------------ */
/* Flooding                                                            */
/* ------------------------------------------------------------------ */

function stageOf(head: number): FloodStage {
  if (head < 0.004) return 'dry';
  if (head < 0.15) return 'entering';
  if (head < 0.75) return 'flooding';
  return 'flooded';
}

function compartmentsAt(t: number, pose: SectionPose): CompartmentState[] {
  return COMPARTMENTS.map((c, i) => {
    const head = clamp01(headTracks[i](t));
    const mid = (c.x0 + c.x1) / 2;
    const floorY = toWorld(pose, [mid, c.floor, 0])[1];
    const dry = head < 0.004;
    return {
      id: c.id,
      head: dry ? 0 : head,
      surfaceY: dry ? null : floorY + (0 - floorY) * head,
      stage: stageOf(head),
    };
  });
}

function inrushAt(t: number): number {
  let sum = 0;
  for (const f of headTracks) sum += Math.max(0, f(t + 20) - f(t - 20));
  return clamp01(sum * 6) * smoothstep(COLLISION_T - 1, COLLISION_T + 8, t);
}

/* ------------------------------------------------------------------ */
/* Lifeboats                                                           */
/* ------------------------------------------------------------------ */

const LOWER_SECONDS = 330;
/** Centre of a boat hanging clear of the side: half the ship, half the boat, and a hand's breadth. */
const OUTBOARD = 15.9;

interface BoatPlan {
  b: BoatRecord;
  launchWorld: Vec3;
  out: number;
  drift: [number, number];
  bearing: number;
}

const boatPlans: BoatPlan[] = BOATS.map((b, i) => {
  const s = b.side === 'port' ? -1 : 1;
  const pose = intactPose(trimAt(b.launch), listAt(b.launch), sinkageAt(b.launch));
  const w = toWorld(pose, [b.x, b.y, b.how === 'lowered' ? s * OUTBOARD : b.z]);
  const r1 = hash1(i * 3.1 + 1);
  const r2 = hash1(i * 7.7 + 2);
  // Rowed out on a repeatable bearing, mostly abeam and a little ahead or astern.
  const along = (r1 - 0.45) * 1.1;
  const reach = b.how === 'lowered' ? 190 + r2 * 330 : 26 + r2 * 22;
  return {
    b,
    launchWorld: [w[0], 0, w[2]],
    out: reach,
    drift: [Math.sin(along) * reach, s * Math.cos(along) * reach],
    bearing: Math.atan2(-s * Math.cos(along), Math.sin(along)),
  };
});

function boatAt(p: BoatPlan, t: number): BoatState {
  const { b } = p;
  const s = b.side === 'port' ? -1 : 1;
  const base = { id: b.id, inverted: false };
  if (b.how === 'lowered') {
    const swing = smoothstep(b.launch - LOWER_SECONDS - 420, b.launch - LOWER_SECONDS - 240, t);
    if (t < b.launch) {
      const u = smoothstep(b.launch - LOWER_SECONDS, b.launch, t);
      const pose = intactPose(trimAt(t), listAt(t), sinkageAt(t));
      const zOut = lerp(b.z, s * OUTBOARD, swing);
      const top = toWorld(pose, [b.x, b.y, zOut])[1];
      // Lowered plumb in the ship frame until it reaches the sea.
      const y = b.y - u * (top - 0.05) / Math.max(0.5, Math.cos(pose.roll) * Math.cos(pose.pitch));
      return {
        ...base,
        status: swing <= 0 ? 'stowed' : u <= 0 ? 'swung-out' : 'lowering',
        frame: 'ship',
        position: [b.x, y, zOut],
        yaw: 0,
      };
    }
  } else if (t < b.launch) {
    return { ...base, status: 'stowed', frame: 'ship', position: [b.x, b.y, b.z], yaw: 0 };
  }
  const age = t - b.launch;
  const u = 1 - Math.exp(-age / 900);
  const turn = smoothstep(4, 70, age);
  return {
    ...base,
    inverted: b.how === 'capsized',
    status: b.how === 'lowered' ? 'afloat' : 'floated-off',
    frame: 'world',
    position: [p.launchWorld[0] + p.drift[0] * u, 0, p.launchWorld[2] + p.drift[1] * u],
    yaw: p.bearing * turn,
  };
}

/* ------------------------------------------------------------------ */
/* Rockets                                                             */
/* ------------------------------------------------------------------ */

/** Lightoller saw the forward funnel fall after the bridge went under. */
const FUNNEL_1_T = 9660;

const CLIMB = 7;
const FALL = 9;

function rocketsAt(t: number): RocketState[] {
  const out: RocketState[] = [];
  ROCKET_TIMES.forEach((t0, i) => {
    const age = t - t0;
    if (age < 0 || age > CLIMB + FALL) return;
    const pose = intactPose(trimAt(t0), listAt(t0), sinkageAt(t0));
    const o = toWorld(pose, [ROCKET_ORIGIN.x, ROCKET_ORIGIN.y, ROCKET_ORIGIN.z]);
    const climb = clamp01(age / CLIMB);
    const h = 215 * (1 - (1 - climb) ** 2);
    const lean = (hash1(i + 0.3) - 0.5) * 26;
    const burst = clamp01((age - CLIMB) / FALL);
    out.push({
      id: `rocket-${i + 1}`,
      age,
      position: [o[0] + lean * climb, o[1] + h - burst * 26, o[2] + 20 * climb],
      burst,
      light: age < CLIMB ? 0.09 : (1 - burst) ** 1.6,
    });
  });
  return out;
}

/* ------------------------------------------------------------------ */
/* Assembly                                                            */
/* ------------------------------------------------------------------ */

const bump = (t: number, a: number, b: number, c: number, d: number) =>
  smoothstep(a, b, t) * (1 - smoothstep(c, d, t));

const fall = (t: number, start: number, secs: number) => clamp01((t - start) / secs) ** 2.2;

function churnAt(t: number, bow: SectionPose, stern: SectionPose, highestPoint: number): Churn[] {
  const list: Churn[] = [];
  // Where the forward decks are slipping under.
  const boil = bump(t, 9300, 9560, BREAK_T + 40, BREAK_T + 110);
  if (boil > 0) {
    const s = Math.sin(-bow.pitch);
    const x = s > 0.02 ? clamp(bow.position[0] + (bow.position[1] + 14) / s, -30, 90) : 60;
    list.push({ x, z: 0, radius: 46, amount: boil * 0.5 });
  }
  if (t >= BREAK_T) {
    const parted = bump(t, BREAK_T, BREAK_T + 5, BREAK_T + 60, BREAK_T + 130);
    list.push({ x: BREAK_X, z: 0, radius: 40, amount: parted * 0.6 });
    const sx = stern.position[0];
    list.push({ x: sx, z: 0, radius: 42, amount: bump(t, BREAK_T + 40, GONE_T - 6, GONE_T + 2, GONE_T + 40) * 0.75 });
  }
  if (highestPoint < 0) list.push({ x: stern.position[0], z: 0, radius: 60, amount: 0.35 * (1 - smoothstep(GONE_T, GONE_T + 60, t)) });
  return list.slice(0, 4);
}

/**
 * The whole historical scene at one instant. Pure: the same elapsed time always
 * gives the same answer, whichever way the visitor arrived at it.
 */
export function getSceneState(elapsed: number): SceneState {
  const t = clampElapsed(elapsed);
  const trim = trimAt(Math.min(t, BREAK_T));
  const list = listAt(Math.min(t, BREAK_T));
  const sinkage = sinkageAt(Math.min(t, BREAK_T));
  const whole = intactPose(trim, list, sinkage);
  const broken = t >= BREAK_T;
  const { bow, stern } = sections(t, whole);
  const highestPoint = Math.max(highest(BOW_TOPS, bow), highest(STERN_TOPS, stern));
  const berg = icebergAt(t, M.ICEBERG_CONTACT);
  const strainKeys = bump(t, 9300, BREAK_T - 8, BREAK_T + 10, BREAK_T + 60);

  return {
    t,
    speed: Math.max(0, speedAt(t)),
    travel: travelAt(t),
    heading: headingAt(t),
    trim,
    list,
    sinkage,
    broken,
    parting: clamp01((t - BREAK_T) / 12),
    bow,
    stern,
    gone: highestPoint < 0,
    highestPoint,
    engines: clamp01(engineAt(t)),
    steam: clamp01(steamAt(t)),
    smoke: clamp01(smokeAt(t)),
    lights: lightsAt(t),
    iceberg: { visible: Math.hypot(berg.x, berg.z) < 6000, ...berg },
    contact: t < COLLISION_T - 1.2 ? 0 : smoothstep(COLLISION_T - 1.2, COLLISION_T, t) * (1 - smoothstep(COLLISION_T + 5, COLLISION_T + 11, t)),
    deckIce: smoothstep(COLLISION_T, COLLISION_T + 4, t),
    compartments: compartmentsAt(t, whole),
    inrush: inrushAt(t),
    boats: boatPlans.map((p) => boatAt(p, t)),
    rockets: rocketsAt(t),
    wireless: WIRELESS_WINDOWS.some(([a, b]) => t >= a && t <= b) ? 1 : 0,
    funnelFall: [
      fall(t, FUNNEL_1_T, 7),
      fall(t, BREAK_T - 14, 6),
      fall(t, BREAK_T + 1, 5),
      fall(t, BREAK_T + 14, 6),
    ],
    strain: strainKeys,
    churn: churnAt(t, bow, stern, highestPoint),
  };
}

export type { Key };
export { DRAUGHT };
