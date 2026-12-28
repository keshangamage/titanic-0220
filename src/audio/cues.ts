import { COLLISION_T } from '../simulation/constants';
import { clamp, clamp01, lerp, mulberry32 } from '../simulation/keyframes';
import type { RocketState } from '../simulation/types';
import type { DistressCall } from './morse';
import { signalAt, SOS_FROM } from '../data/wireless';
import { attenuation, powered, resolveView, VIEWS, type ViewId } from './mix';
import type { AudioFrame } from './types';

/**
 * One-shot sounds: which of them fire between two updates. Pure decisions, no
 * Web Audio. "Real" seconds are the listener's; "ship" seconds are the timeline's.
 */
export type CueId =
  | 'bell'
  | 'telegraph'
  | 'rocket-launch'
  | 'rocket-burst'
  | 'spark'
  | 'groan'
  | 'creak'
  | 'oar'
  | 'step'
  | 'wade';

export interface CueHit {
  id: CueId;
  /** 0–1, after view and distance. */
  gain: number;
  /** Real seconds until it is heard: sound takes time to cross water. */
  delay: number;
  /** Which prepared variation to play. */
  variant: number;
  /** Set for sparks only. */
  call?: DistressCall;
}

/**
 * Moments fixed to the timeline. The state does not carry them, so their times
 * live here. All are estimates; the evidence is in docs/research/timeline.md
 * and room-bridge.md.
 *
 * Bell: 45 seconds before contact, after Halpern's 40–45. The British report's
 * figure of 37 comes from later turning trials.
 * Telegraph: what was ordered, and when, is disputed. Trimmer Dillon heard the
 * telegraph a moment before the shock, so it rings there, and says nothing of
 * which order it carried.
 */
export interface TimedCue {
  id: 'bell' | 'telegraph';
  /** Ship seconds. */
  t: number;
  /** Not begun after this: it would run into the collision. */
  until: number;
  /** Real seconds that must fit before `until` at the current speed. */
  needs: number;
  /** Real seconds during which nothing else in its group may start. */
  busy: number;
  approximate: true;
}

export const BELL_T = COLLISION_T - 45;
export const TELEGRAPH_T = COLLISION_T - 10;

export const TIMED_CUES: readonly TimedCue[] = [
  { id: 'bell', t: BELL_T, until: TELEGRAPH_T, needs: 1.15, busy: 1.8, approximate: true },
  { id: 'telegraph', t: TELEGRAPH_T, until: COLLISION_T, needs: 0.8, busy: 2, approximate: true },
  // Stopped, half ahead, and stopped for good: see src/rooms/orders.ts.
  { id: 'telegraph', t: 540, until: 550, needs: 0.8, busy: 2, approximate: true },
  { id: 'telegraph', t: 550, until: 600, needs: 0.8, busy: 2, approximate: true },
  { id: 'telegraph', t: 660, until: 720, needs: 0.8, busy: 2, approximate: true },
];

/** Quieter than this and a cue is neither played nor captioned. */
export const AUDIBLE = 0.06;

/** Real seconds that any cue keeps to itself before an occasional sound may follow. */
const REST = 1.2;

const SPEED_OF_SOUND = 331;
const MAX_TRAVEL = 2.5;

type Group = 'order' | 'rocket' | 'spark' | 'hull' | 'boats' | 'oars';
const GROUPS: readonly Group[] = ['order', 'rocket', 'spark', 'hull', 'boats', 'oars'];

/** Longest leap between updates that still counts as playing on, in ship seconds. */
export const plausibleStep = (speed: number, dt: number): number =>
  Math.max(1, speed) * Math.max(dt, 0.25) * 1.5 + 0.5;

export class CueTracker {
  private now = 0;
  private prevT = 0;
  /** Real time before which none of the occasional sounds may start. */
  private rest = 0;
  /** Real time at which each group is free again. */
  private free: Record<Group, number> = { order: 0, rocket: 0, spark: 0, hull: 0, boats: 0, oars: 0 };
  /** Timed cues whose moment has come but whose group is still sounding. */
  private waiting: TimedCue[] = [];
  /** Rockets in the last frame, and whether each had burst. */
  private rockets = new Map<string, boolean>();
  private random = mulberry32(0x0220);
  private lastVariant = 0;
  private lastFoot = 0;
  private nextCall: DistressCall = 'CQD';
  private readonly hits: CueHit[] = [];

  /** Forget everything pending and take `f` as the new present. Fires nothing. */
  reset(f: AudioFrame): void {
    this.prevT = f.state.t;
    this.waiting.length = 0;
    this.syncRockets(f.state.rockets);
    // Leave a breath after a jump before the occasional sounds start again.
    for (const g of GROUPS) this.free[g] = this.now;
    this.free.hull = this.now + 1 + this.random() * 1.5;
    this.free.boats = this.now + 1.2 + this.random() * 2;
    this.free.oars = this.now + 0.8 + this.random();
    this.free.spark = this.now + 1.5 + this.random() * 1.5;
  }

  /**
   * Cues that begin in this step. The array is reused by the next call.
   * `roar` is how loud the steam is, 0–1: small sounds are lost beneath it.
   */
  update(f: AudioFrame, dt: number, roar = 0): readonly CueHit[] {
    this.hits.length = 0;
    const s = f.state;
    // The rests between sounds do not run out while paused, or they would all
    // come due together when playing resumes.
    if (f.playing) this.now += dt;
    else {
      this.prevT = s.t;
      this.syncRockets(s.rockets);
      return this.hits;
    }

    const view = resolveView(f);
    const v = VIEWS[view];
    const near = attenuation(f.distance, v.half);
    const clear = (1 - clamp01(roar)) ** 1.5;

    // The visitor's own feet. They hold nothing up, and lose to loud steam like any small sound.
    if (f.step) this.tread(f.step === 'wet' ? 'wade' : 'step', 0.5 + 0.5 * clear);
    this.timed(f, v, near);
    this.rocketry(f, v.rocket);
    if (!s.gone) {
      this.wireless(f, view, clear);
      if (s.strain > 0.06 && this.idle('hull')) {
        const force = clamp01(s.strain);
        this.fire('groan', v.groan * near * (0.3 + 0.7 * force) * lerp(0.7, 1, this.random()), 0, 6);
        this.hold('hull', 4 + lerp(9, 0.5, force) + this.random() * lerp(6, 2, force));
      }
      if (this.idle('boats') && s.boats.some((b) => b.status === 'lowering')) {
        this.fire('creak', v.creak * near * clear, 0, 4);
        this.hold('boats', 5 + this.random() * 5);
      }
      if (this.idle('oars') && v.oar > 0 && s.boats.some((b) => b.status === 'afloat')) {
        this.fire('oar', v.oar * clear * lerp(0.6, 1, this.random()), 0, 4);
        this.hold('oars', 3 + this.random() * 1.8);
      }
    }
    this.prevT = s.t;
    return this.hits;
  }

  private timed(f: AudioFrame, v: (typeof VIEWS)[ViewId], near: number): void {
    const t = f.state.t;
    for (const cue of TIMED_CUES) if (this.prevT < cue.t && cue.t <= t) this.waiting.push(cue);
    while (this.waiting.length > 0) {
      const cue = this.waiting[0];
      if ((cue.until - t) / Math.max(1, f.speed) < cue.needs) {
        this.waiting.shift();
        continue;
      }
      if (!this.ready('order')) return;
      this.waiting.shift();
      if (this.fire(cue.id, (cue.id === 'bell' ? v.bell : v.telegraph) * near, 0, 1)) this.hold('order', cue.busy);
    }
  }

  private tread(id: 'step' | 'wade', gain: number): void {
    this.lastFoot = (this.lastFoot + 1 + Math.floor(this.random() * 2)) % 4;
    this.hits.push({ id, gain: gain * lerp(0.7, 1, this.random()), delay: 0, variant: this.lastFoot });
  }

  private rocketry(f: AudioFrame, viewGain: number): void {
    for (const r of f.state.rockets) {
      const was = this.rockets.get(r.id);
      // Fired from the boat deck, heard from the camera.
      const range = Math.hypot(Math.max(0, f.distance), Math.max(0, r.position[1]) * 0.8);
      const gain = viewGain * attenuation(range, 420);
      if (was === undefined && r.burst === 0) {
        const delay = travel(Math.max(0, f.distance));
        if (this.free.rocket <= this.now + delay && this.fire('rocket-launch', gain, delay, 1))
          this.hold('rocket', delay + 0.7);
      } else if (!was && r.burst > 0) {
        const delay = travel(range);
        if (this.free.rocket <= this.now + delay && this.fire('rocket-burst', gain * 0.8, delay, 1))
          this.hold('rocket', delay + 2.5);
      }
    }
    this.syncRockets(f.state.rockets);
  }

  private syncRockets(list: readonly RocketState[]): void {
    if (this.rockets.size > 0)
      for (const id of this.rockets.keys()) if (!list.some((r) => r.id === id)) this.rockets.delete(id);
    for (const r of list) this.rockets.set(r.id, r.burst > 0);
  }

  /** The set is heard through a wall: only on the bridge, or right beside the boat deck. */
  private wireless(f: AudioFrame, view: ViewId, clear: number): void {
    const s = f.state;
    if (s.wireless < 0.2 || powered(s) < 0.5 || !this.idle('spark')) return;
    const reach = view === 'exterior' ? clamp01(1 - f.distance / 80) : 1;
    const call = this.nextCall;
    if (!this.fire('spark', VIEWS[view].spark * reach * clear * lerp(0.5, 1, signalAt(s.t)), 0, 1, call)) return;
    this.nextCall = s.t >= SOS_FROM && call === 'CQD' ? 'SOS' : 'CQD';
    // Beside the set one hears nearly all of it; elsewhere, only now and then.
    this.hold('spark', view === 'wireless' ? 3.4 + this.random() * 3 : 14 + this.random() * 14);
  }

  private ready(g: Group): boolean {
    return this.now >= this.free[g];
  }

  /** For the occasional sounds: free, and nothing else has only just begun. */
  private idle(g: Group): boolean {
    return this.ready(g) && this.now >= this.rest;
  }

  private hold(g: Group, seconds: number): void {
    this.free[g] = this.now + seconds;
  }

  private fire(id: CueId, gain: number, delay: number, variants: number, call?: DistressCall): boolean {
    if (!(gain >= AUDIBLE)) return false;
    let variant = 0;
    if (variants > 1) {
      // Never the same recording twice running.
      variant = (this.lastVariant + 1 + Math.floor(this.random() * (variants - 1))) % variants;
      this.lastVariant = variant;
    }
    this.rest = this.now + delay + REST;
    this.hits.push({ id, gain: clamp(gain, 0, 1), delay, variant, call });
    return true;
  }
}

const travel = (metres: number): number => Math.min(MAX_TRAVEL, metres / SPEED_OF_SOUND);
