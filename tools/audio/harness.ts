/**
 * Runs in a page. Renders the real director and stage through an
 * OfflineAudioContext, faster than life, and hands the samples back.
 */
import type { CueHit } from '../../src/audio/cues';
import { Director, type Plan } from '../../src/audio/director';
import { AudioEngine } from '../../src/audio/engine';
import { LAYERS, type LayerId, type Levels } from '../../src/audio/mix';
import { type Bank, buildBank, Stage } from '../../src/audio/stage';
import type { AudioFrame } from '../../src/audio/types';
import { DURATION } from '../../src/simulation/constants';
import { getSceneState } from '../../src/simulation/sceneState';

const SR = 48000;
/** Real seconds between frames: a whole number of audio blocks, about 31 a second. */
const STEP = 1536 / SR;

type View = Partial<Pick<AudioFrame, 'camera' | 'cutaway' | 'underwater' | 'distance' | 'pan'>>;

export interface Scene {
  name: string;
  seconds: number;
  /** Ship time at the start. */
  t: number;
  speed?: number;
  view?: View;
  /** Changes at a real time: pause, resume, seek to a ship time, or change view. */
  script?: { at: number; playing?: boolean; seek?: number; view?: View }[];
  /** One layer alone at full drive. */
  solo?: LayerId;
  /** One cue alone. */
  shot?: Partial<CueHit> & Pick<CueHit, 'id'>;
  /** A bare tone of this amplitude through the master, to measure the limiter. */
  tone?: number;
}

const encode = (b: AudioBuffer): string[] =>
  [0, 1].map((c) => {
    const bytes = new Uint8Array(b.getChannelData(c).buffer);
    let s = '';
    for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
    return btoa(s);
  });

let bank: Promise<Bank> | undefined;
let bankMs = 0;

async function render(scene: Scene) {
  const ctx = new OfflineAudioContext(2, Math.round(scene.seconds * SR), SR);
  const began = performance.now();
  bank ??= buildBank(ctx, () => Promise.resolve()).then((b) => {
    bankMs = performance.now() - began;
    return b;
  });
  const stage = new Stage(ctx, await bank, ctx.destination);
  stage.setVolume(1);
  stage.setMuted(false);

  const events: string[] = [];
  const director = new Director();
  const frame: AudioFrame = {
    state: getSceneState(scene.t),
    camera: 'orbit',
    cutaway: false,
    underwater: false,
    playing: true,
    speed: scene.speed ?? 1,
    seekEpoch: 0,
    distance: 40,
    pan: 0,
    ...scene.view,
  };
  const levels = Object.fromEntries(LAYERS.map((id) => [id, id === scene.solo ? 1 : 0])) as Levels;
  const fixed: Plan = {
    change: 'jump', view: 'exterior', levels, gate: 1, seaCut: 12000, shipCut: 12000, steamCut: 9000, verb: 0,
    pan: 0, engineRate: 1, supply: 1, cues: [], caption: null,
  };
  if (scene.tone !== undefined) {
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.frequency.value = 1000;
    g.gain.value = scene.tone;
    o.connect(g).connect(stage.sum);
    o.start();
  }

  let t = scene.t;
  const script = [...(scene.script ?? [])];
  const tick = (k: number) => {
    const now = k * STEP;
    if (scene.tone !== undefined) return;
    if (scene.solo || scene.shot) {
      const cues: CueHit[] = scene.shot && k === 10 ? [{ gain: 1, delay: 0, variant: 0, ...scene.shot }] : [];
      stage.apply(k === 0 ? fixed : { ...fixed, change: 'glide', cues });
      return;
    }
    if (k > 0 && frame.playing) t = Math.min(DURATION, t + STEP * frame.speed);
    if (t >= DURATION) frame.playing = false;
    while (script.length > 0 && script[0].at <= now) {
      const s = script.shift()!;
      if (s.playing !== undefined) frame.playing = s.playing;
      if (s.seek !== undefined) {
        t = s.seek;
        frame.seekEpoch++;
      }
      Object.assign(frame, s.view);
    }
    frame.state = getSceneState(t);
    const plan = director.update(frame, k === 0 ? 0 : STEP);
    const stamp = `${now.toFixed(2)}s (t ${t.toFixed(0)})`;
    for (const c of plan.cues) events.push(`${stamp} cue ${c.id} gain ${c.gain.toFixed(2)} delay ${c.delay.toFixed(2)}`);
    if (plan.caption) events.push(`${stamp} caption "${plan.caption.text}"`);
    stage.apply(plan);
  };
  tick(0);
  for (let k = 1; (k + 1) * STEP < scene.seconds; k++)
    void ctx.suspend(k * STEP).then(() => {
      tick(k);
      return ctx.resume();
    });
  const start = performance.now();
  const out = await ctx.startRendering();
  return { rate: SR, channels: encode(out), events, renderMs: performance.now() - start, bankMs };
}

Object.assign(window, { render, AudioEngine, getSceneState });
