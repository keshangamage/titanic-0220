import {
  bell, brown, bubbles, type Channels, creak, CREAKS, grind, groan, GROANS, impulse, laps, oar, OARS, pink, RATE,
  footstep, rocketBurst, rocketLaunch, spark, tearing, telegraph, wading,
} from './dsp';
import type { CueHit, CueId } from './cues';
import type { Change, Plan } from './director';
import { LAYERS, type LayerId } from './mix';

/**
 * The Web Audio graph. It makes no decisions: it is handed a plan and moves
 * towards it. It works on any BaseAudioContext, so the offline checks in
 * tools/audio hear exactly what a visitor does.
 *
 *   sea and air ── low-pass ─────────────────────────────┐
 *   ship layers ─┬─ low-pass ─ pan ─┬──────────┬─ gate ──┼─ limiter ─ soft clip ─ volume ─ mute
 *   one-shots ───┘                  └─ reverb ─┘
 */

type LoopId = 'pink' | 'brown' | 'bubbles' | 'laps' | 'grind' | 'tearing';

export interface Bank {
  loops: Record<LoopId, AudioBuffer>;
  shots: Record<CueId, AudioBuffer[]>;
  impulse: AudioBuffer;
}

function toBuffer(ctx: BaseAudioContext, channels: Channels, rate: number): AudioBuffer {
  const b = ctx.createBuffer(channels.length, channels[0].length, rate);
  channels.forEach((x, c) => b.copyToChannel(x, c));
  return b;
}

/** Synthesises every sound, yielding between them so the page keeps moving. */
export async function buildBank(ctx: BaseAudioContext, breathe: () => Promise<void>): Promise<Bank> {
  const make = async (channels: () => Channels): Promise<AudioBuffer> => {
    const b = toBuffer(ctx, channels(), RATE);
    await breathe();
    return b;
  };
  const several = async (n: number, f: (k: number) => Channels): Promise<AudioBuffer[]> => {
    const out: AudioBuffer[] = [];
    for (let k = 0; k < n; k++) out.push(await make(() => f(k)));
    return out;
  };
  return {
    loops: {
      pink: await make(pink),
      brown: await make(brown),
      bubbles: await make(bubbles),
      laps: await make(laps),
      grind: await make(grind),
      tearing: await make(tearing),
    },
    shots: {
      bell: [await make(bell)],
      telegraph: [await make(telegraph)],
      'rocket-launch': [await make(rocketLaunch)],
      'rocket-burst': [await make(rocketBurst)],
      spark: [await make(() => spark('CQD')), await make(() => spark('SOS'))],
      groan: await several(GROANS, groan),
      creak: await several(CREAKS, creak),
      oar: await several(OARS, oar),
      step: await several(4, footstep),
      wade: await several(4, wading),
    },
    impulse: toBuffer(ctx, impulse(ctx.sampleRate), ctx.sampleRate),
  };
}

/** Level of each layer at full drive. Set from the measurements in tools/audio. */
const LAYER_GAIN: Record<LayerId, number> = {
  wash: 0.67, lap: 0.32, wind: 0.48, pressure: 0.47, bow: 0.42, churn: 0.85, engine: 0.5, hum: 0.45,
  steam: 1.6, scrape: 0.9, flood: 0.6, rumble: 1.25, tear: 0.8,
};

const SHOT_GAIN: Record<CueId, number> = {
  bell: 0.6, telegraph: 0.3, 'rocket-launch': 0.5, 'rocket-burst': 0.45, spark: 0.13, groan: 0.34, creak: 0.22, oar: 0.3, step: 0.16, wade: 0.2,
};

/** Seconds, as exponential time constants: ×5 is effectively there. */
const TAU: Record<Change, number> = { glide: 0.28, settle: 1.3, pause: 0.011, arrive: 0.12, jump: 0.02 };
const SEA_TAU: Record<Change, number> = { glide: 0.5, settle: 1.3, pause: 0.12, arrive: 0.25, jump: 0.14 };
const MAX_VOICES = 6;

/** An AudioParam that is only written when its target really moves. */
class Glide {
  private last = Number.NaN;
  constructor(private readonly param: AudioParam) {}
  to(value: number, now: number, tau: number, force: boolean): void {
    const moved = Math.abs(value - this.last);
    if (!force && (moved === 0 || (value !== 0 && moved < 0.015 * Math.abs(this.last)))) return;
    this.last = value;
    this.param.setTargetAtTime(value, now, tau);
  }
}

interface Voice {
  source: AudioBufferSourceNode;
  gain: GainNode;
  /** Belongs to the place it was heard in, and stays behind when the view changes. */
  local: boolean;
}
const LOCAL: readonly CueId[] = ['telegraph', 'spark', 'creak', 'oar', 'step', 'wade'];

const SEA: readonly LayerId[] = ['wash', 'lap', 'wind', 'pressure'];

export class Stage {
  private readonly levels: Record<LayerId, Glide>;
  private readonly gate: Glide;
  private readonly seaCut: Glide;
  private readonly shipCut: Glide;
  private readonly steamCut: Glide;
  private readonly verb: Glide;
  private readonly pan: Glide | null;
  private readonly beat: Glide;
  private readonly dynamo: Glide[] = [];
  /** Where everything meets. The offline checks also feed test tones in here. */
  readonly sum: GainNode;
  private readonly shots: GainNode;
  private readonly volume: GainNode;
  private readonly mute: GainNode;
  private readonly running: AudioScheduledSourceNode[] = [];
  private readonly voices = new Set<Voice>();
  private view: Plan['view'] | null = null;
  private readonly offsets = new Map<AudioBufferSourceNode, number>();

  constructor(
    private readonly ctx: BaseAudioContext,
    private readonly bank: Bank,
    destination: AudioNode,
  ) {
    /* Master. */
    const sum = (this.sum = this.gain(1));
    const trim = this.gain(UNDO_MAKEUP);
    const rumbleGuard = this.filter('highpass', 26, 0.7);
    const limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = LIMIT.threshold;
    limiter.knee.value = LIMIT.knee;
    limiter.ratio.value = LIMIT.ratio;
    limiter.attack.value = 0.004;
    limiter.release.value = 0.28;
    const clip = ctx.createWaveShaper();
    clip.curve = softClip();
    this.volume = this.gain(0.7);
    this.mute = this.gain(0);
    chain(sum, rumbleGuard, limiter, trim, clip, this.volume, this.mute, destination);

    /* Sea and air. */
    const seaBus = this.gain(1);
    const seaCut = this.filter('lowpass', 12000, 0.5);
    chain(seaBus, seaCut, sum);
    this.seaCut = new Glide(seaCut.frequency);

    /* The ship: layers, one-shots and the space around them, all behind one gate. */
    const shipBus = this.gain(1);
    const shipCut = this.filter('lowpass', 12000, 0.5);
    const gate = this.gain(0);
    this.shots = this.gain(1);
    this.shots.connect(shipBus);
    let placed: AudioNode = shipCut;
    shipBus.connect(shipCut);
    if (typeof ctx.createStereoPanner === 'function') {
      const pan = ctx.createStereoPanner();
      shipCut.connect(pan);
      placed = pan;
      this.pan = new Glide(pan.pan);
    } else {
      this.pan = null;
    }
    const send = this.gain(0);
    const room = ctx.createConvolver();
    room.normalize = false;
    room.buffer = bank.impulse;
    placed.connect(gate);
    chain(placed, send, room, gate, sum);
    this.shipCut = new Glide(shipCut.frequency);
    this.gate = new Glide(gate.gain);
    this.verb = new Glide(send.gain);

    /* Layers. */
    const level = {} as Record<LayerId, GainNode>;
    this.levels = {} as Record<LayerId, Glide>;
    for (const id of LAYERS) {
      level[id] = this.gain(0);
      level[id].connect(SEA.includes(id) ? seaBus : shipBus);
      this.levels[id] = new Glide(level[id].gain);
    }

    const air = this.loop('pink', 1);
    const airSlow = this.loop('pink', 0.71, 4.1);
    const deep = this.loop('brown', 1);

    // Flat calm: a wide slow heave underneath, and a thin breath of water over it.
    const heave = this.breathing(0.75, [0.061, 0.16], [0.097, 0.09]);
    chain(airSlow, this.filter('lowpass', 420, 0.4), heave, level.wash);
    const breath = this.breathing(0.2, [0.083, 0.09], [0.137, 0.06]);
    chain(air, this.filter('bandpass', 1500, 0.35), breath, level.wash);

    chain(this.loop('laps', 1), level.lap);

    const gust = this.breathing(0.8, [0.11, 0.14], [0.043, 0.1]);
    const windBand = this.filter('bandpass', 430, 0.6);
    this.wobble(0.071, 90, windBand.frequency);
    chain(airSlow, windBand, gust, level.wind);

    // Pressure underwater: felt more than heard, two low tones slowly beating.
    const press = this.gain(1);
    chain(this.tone('sine', 52), this.gain(0.05), press);
    chain(this.tone('sine', 52.23), this.gain(0.04), press);
    chain(this.tone('sine', 104.3), this.gain(0.012), press);
    chain(deep, this.filter('lowpass', 150, 0.5), this.gain(0.4), press);
    press.connect(level.pressure);

    chain(air, this.filter('highpass', 420, 0.5), this.filter('lowpass', 3600, 0.4), level.bow);
    const boil = this.breathing(0.75, [0.31, 0.12], [0.53, 0.1]);
    chain(airSlow, this.filter('bandpass', 520, 0.35), boil, level.churn);
    chain(this.loop('bubbles', 0.8, 2), this.gain(0.6), level.churn);

    // Reciprocating engines at about 75 turns: two soft beats a turn over a low hum of plates.
    const beat = this.gain(0.66);
    const turning = this.tone('sine', 2.5);
    chain(turning, this.gain(0.3), beat.gain);
    this.beat = new Glide(turning.frequency);
    chain(this.tone('triangle', 41), this.gain(0.06), beat);
    chain(this.tone('sine', 82.4), this.gain(0.06), beat);
    chain(this.tone('sine', 123.1), this.gain(0.045), beat);
    chain(this.tone('sine', 165.3), this.gain(0.025), beat);
    chain(deep, this.filter('bandpass', 150, 0.5), this.gain(1), beat);
    beat.connect(level.engine);

    // Dynamos and fans. Direct current, so no mains note: a machine's own low drone.
    const drone = this.breathing(0.85, [0.21, 0.1], [0.077, 0.06]);
    for (const [hz, g] of [[92, 0.05], [184.6, 0.03], [277, 0.012], [461, 0.005]] as const) {
      const o = this.tone('sine', hz);
      this.dynamo.push(new Glide(o.detune));
      chain(o, this.gain(g), drone);
    }
    chain(air, this.filter('bandpass', 620, 0.7), this.gain(0.14), drone);
    drone.connect(level.hum);

    // Steam from the pipes beside the funnels: broad, dense and unsteady.
    const steamCut = this.filter('lowpass', 9000, 0.4);
    this.steamCut = new Glide(steamCut.frequency);
    const jet = this.breathing(0.85, [0.7, 0.06], [2.9, 0.05]);
    chain(air, this.filter('highpass', 300, 0.4), this.filter('peaking', 1300, 0.6, 7), jet);
    chain(this.loop('pink', 1.37, 6.3), this.filter('highpass', 1800, 0.4), this.gain(0.6), jet);
    chain(deep, this.filter('bandpass', 130, 0.6), this.gain(1.1), jet);
    chain(jet, steamCut, level.steam);

    chain(this.loop('grind', 1), level.scrape);
    chain(airSlow, this.filter('bandpass', 260, 0.5), this.gain(0.25), level.scrape);

    chain(this.loop('bubbles', 1), level.flood);
    chain(deep, this.filter('bandpass', 170, 0.5), this.breathing(0.6, [0.19, 0.18], [0.41, 0.1]), level.flood);

    chain(this.loop('brown', 0.8, 3), this.filter('lowpass', 105, 0.7), this.breathing(0.8, [0.23, 0.14], [0.57, 0.06]), level.rumble);
    chain(this.loop('tearing', 1), level.tear);

    for (const s of this.running)
      if (s instanceof AudioBufferSourceNode) s.start(0, this.offsets.get(s) ?? 0);
      else s.start();
  }

  /** Move towards a plan. `fresh` rewrites every target, after a time when plans went unheard. */
  apply(plan: Plan, fresh = false): void {
    const now = this.ctx.currentTime;
    const change = fresh ? 'arrive' : plan.change;
    const force = change !== 'glide' && change !== 'settle';
    const tau = TAU[change];
    const seaTau = SEA_TAU[change];

    if (change === 'jump' || change === 'pause') this.hush();
    else if (plan.view !== this.view) this.hush(true);
    this.view = plan.view;
    this.gate.to(plan.gate, now, plan.gate === 0 ? 0.011 : 0.07, force);
    for (const id of LAYERS)
      this.levels[id].to(plan.levels[id] * LAYER_GAIN[id], now, SEA.includes(id) ? seaTau : tau, force);
    this.seaCut.to(plan.seaCut, now, seaTau, force);
    this.shipCut.to(plan.shipCut, now, tau, force);
    this.steamCut.to(plan.steamCut, now, tau, force);
    this.verb.to(plan.verb, now, tau, force);
    this.pan?.to(plan.pan, now, Math.max(tau, 0.06), force);
    this.beat.to(0.6 + 1.9 * plan.engineRate, now, 0.4, false);
    // The note sinks as the supply fails.
    const cents = -900 * (1 - plan.supply);
    for (const d of this.dynamo) d.to(cents, now, 0.2, false);

    for (const hit of plan.cues) this.fire(hit);
  }

  setVolume(v: number): void {
    this.volume.gain.setTargetAtTime(v, this.ctx.currentTime, 0.03);
  }

  /** `true` is silent within 30 ms; `false` returns gently. */
  setMuted(muted: boolean): void {
    this.mute.gain.setTargetAtTime(muted ? 0 : 1, this.ctx.currentTime, muted ? 0.0045 : 0.12);
  }

  /** Drop one-shots, sounding or still to come: all of them, or only those tied to a place. */
  hush(localOnly = false): void {
    const now = this.ctx.currentTime;
    for (const v of this.voices) {
      if (localOnly && !v.local) continue;
      v.gain.gain.setTargetAtTime(0, now, 0.011);
      v.source.stop(now + 0.09);
      this.voices.delete(v);
    }
  }

  dispose(): void {
    this.hush();
    for (const s of this.running) s.stop();
    this.mute.disconnect();
  }

  private fire(hit: CueHit): void {
    if (this.voices.size >= MAX_VOICES) return;
    const takes = this.bank.shots[hit.id];
    const source = this.ctx.createBufferSource();
    source.buffer = takes[hit.id === 'spark' ? (hit.call === 'SOS' ? 1 : 0) : hit.variant % takes.length];
    const gain = this.gain(hit.gain * SHOT_GAIN[hit.id]);
    chain(source, gain, this.shots);
    const voice: Voice = { source, gain, local: LOCAL.includes(hit.id) };
    this.voices.add(voice);
    source.onended = () => {
      this.voices.delete(voice);
      gain.disconnect();
    };
    source.start(this.ctx.currentTime + hit.delay);
  }

  /* Small makers. */

  private gain(value: number): GainNode {
    const g = this.ctx.createGain();
    g.gain.value = value;
    return g;
  }

  private filter(type: BiquadFilterType, hz: number, q: number, boost = 0): BiquadFilterNode {
    const f = this.ctx.createBiquadFilter();
    f.type = type;
    f.frequency.value = hz;
    f.Q.value = q;
    f.gain.value = boost;
    return f;
  }

  /** A looping bed. Different rates and starting points keep shared material from lining up. */
  private loop(id: LoopId, rate: number, offset = 0): AudioBufferSourceNode {
    const s = this.ctx.createBufferSource();
    s.buffer = this.bank.loops[id];
    s.loop = true;
    s.playbackRate.value = rate;
    this.offsets.set(s, offset);
    this.running.push(s);
    return s;
  }

  private tone(type: OscillatorType, hz: number): OscillatorNode {
    const o = this.ctx.createOscillator();
    o.type = type;
    o.frequency.value = hz;
    this.running.push(o);
    return o;
  }

  private wobble(hz: number, depth: number, param: AudioParam): void {
    chain(this.tone('sine', hz), this.gain(depth)).connect(param);
  }

  /** A gain that swells and falls by itself: [rate Hz, depth] pairs around `rest`. */
  private breathing(rest: number, ...swells: readonly (readonly [number, number])[]): GainNode {
    const g = this.gain(rest);
    for (const [hz, depth] of swells) this.wobble(hz, depth, g.gain);
    return g;
  }
}

function chain(first: AudioNode, ...rest: (AudioNode | AudioParam)[]): AudioNode {
  let at = first;
  for (const next of rest) {
    if (next instanceof AudioParam) {
      at.connect(next);
      return at;
    }
    at.connect(next);
    at = next;
  }
  return at;
}

const LIMIT = { threshold: -12, knee: 8, ratio: 10 };
/** The compressor adds make-up gain of its own, 4.8 dB at these settings (measured). This takes it off. */
const UNDO_MAKEUP = 0.575;

/** Straight through at ordinary levels, then a smooth shoulder that never reaches full scale. */
function softClip(): Float32Array<ArrayBuffer> {
  const n = 2049;
  const c = new Float32Array(n);
  const knee = 0.6;
  for (let i = 0; i < n; i++) {
    const x = (i / (n - 1)) * 2 - 1;
    const a = Math.abs(x);
    c[i] = Math.sign(x) * (a <= knee ? a : knee + (0.95 - knee) * Math.tanh((a - knee) / (0.95 - knee)));
  }
  return c;
}
