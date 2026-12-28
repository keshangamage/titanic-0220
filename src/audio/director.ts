import { CaptionWriter } from './captions';
import { type CueHit, CueTracker, plausibleStep } from './cues';
import { airCut, atWreck, type Held, layerLevels, LAYERS, type Levels, partingNow, resolveView, VIEWS, type ViewId } from './mix';
import { COLLISION_T, DURATION } from '../simulation/constants';
import { clamp, clamp01 } from '../simulation/keyframes';
import type { AudioFrame, Caption } from './types';

/** Real seconds the ship's sounds are held shut while the mix changes under them. */
export const SEEK_DIP = 0.09;
/** Real seconds allowed for the last sounds of the ship to fade. */
const SETTLE = 6;

/** How quickly the graph should move to a new plan. */
export type Change =
  /** Ordinary playing: ease along. */
  | 'glide'
  /** The ship has just gone: let what belonged to it fade slowly. */
  | 'settle'
  /** Playback has just paused: fall silent now. */
  | 'pause'
  /** Just resumed, or the view changed: come in promptly. */
  | 'arrive'
  /** The time jumped: cross-fade and drop anything scheduled. */
  | 'jump';

/** Everything the graph needs for one frame. Reused, never reallocated. */
export interface Plan {
  change: Change;
  view: ViewId;
  levels: Levels;
  /** 0 or 1. Closed, no one-shot, machinery or reverb tail can be heard. */
  gate: number;
  seaCut: number;
  shipCut: number;
  steamCut: number;
  verb: number;
  pan: number;
  /** 0–1, for the rate of the engine beat and the pitch of the dynamos. */
  engineRate: number;
  supply: number;
  cues: readonly CueHit[];
  caption: Caption | null;
}

const NO_CUES: readonly CueHit[] = [];

/** Turns frames into plans. Holds all the memory the soundscape needs. */
export class Director {
  private readonly cues = new CueTracker();
  private readonly captions = new CaptionWriter();
  private readonly held: Held = { contact: 0, parting: 0, roar: 0 };
  private epoch = Number.NaN;
  private prevT = 0;
  private wasPlaying = false;
  private wasGone = false;
  private settling = 0;
  private ended = false;
  private dip = 0;
  private readonly plan: Plan = {
    change: 'jump',
    view: 'exterior',
    levels: Object.fromEntries(LAYERS.map((id) => [id, 0])) as Levels,
    gate: 0,
    seaCut: 12000,
    shipCut: 12000,
    steamCut: 9000,
    verb: 0,
    pan: 0,
    engineRate: 0,
    supply: 0,
    cues: NO_CUES,
    caption: null,
  };

  update(f: AudioFrame, dt: number): Plan {
    const step = Number.isFinite(dt) ? clamp(dt, 0, 1) : 0;
    const p = this.plan;
    const s = f.state;
    const view = resolveView(f);
    const down = atWreck(f);

    // A new epoch is the usual sign of a jump. Time running backwards, or
    // further than playing could carry it, is treated the same way.
    const jumped =
      f.seekEpoch !== this.epoch || s.t < this.prevT || s.t - this.prevT > plausibleStep(f.speed, step);

    if (jumped) {
      this.held.contact = 0;
      this.held.parting = 0;
      this.held.roar = 0;
      this.cues.reset(f);
      this.captions.reset();
      this.dip = SEEK_DIP;
      this.settling = 0;
      this.ended = false;
      p.change = 'jump';
    } else {
      // Real-time tails: contact lasts seconds even when the clock runs at 60×.
      const struck = f.playing && this.prevT < COLLISION_T && s.t >= COLLISION_T;
      this.held.contact = struck ? 1 : Math.max(clamp01(s.contact), this.held.contact * Math.exp(-step / 1.1));
      this.held.parting = Math.max(partingNow(s), this.held.parting * Math.exp(-step / 1.4));
      this.held.roar = Math.max(p.levels.steam, this.held.roar * Math.exp(-step / 5));
      this.dip = Math.max(0, this.dip - step);
      this.settling = s.gone && !this.wasGone ? SETTLE : Math.max(0, this.settling - step);
      if (f.playing) this.ended = false;
      // Reaching the final frame stops the clock, but it is an ending, not a pause.
      else if (this.wasPlaying && s.t >= DURATION) this.ended = true;
      if (this.ended && !down && view === p.view) p.change = 'settle';
      else if (f.playing !== this.wasPlaying) p.change = f.playing ? 'arrive' : 'pause';
      else if (view !== p.view) p.change = 'arrive';
      else p.change = this.settling > 0 ? 'settle' : 'glide';
    }

    const v = VIEWS[view];
    p.view = view;
    layerLevels(f, this.held, p.levels);
    p.gate = (f.playing || this.ended) && !down && this.dip === 0 ? 1 : 0;
    p.seaCut = v.seaCut;
    p.shipCut = airCut(v.shipCut, f.distance, v.half);
    p.steamCut = airCut(v.steamCut, f.distance, v.half);
    p.verb = v.verb;
    p.pan = Number.isFinite(f.pan) ? clamp(f.pan, -1, 1) * 0.7 : 0;
    p.engineRate = clamp01(Math.abs(s.engines));
    p.supply = clamp01(s.lights.main);
    p.cues = jumped || down ? NO_CUES : this.cues.update(f, step, p.levels.steam);
    p.caption = down ? null : this.captions.update(f, view, p.levels, p.cues, this.ended, step);

    this.epoch = f.seekEpoch;
    this.prevT = s.t;
    this.wasPlaying = f.playing;
    this.wasGone = s.gone;
    return p;
  }
}
