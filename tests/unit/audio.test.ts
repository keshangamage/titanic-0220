import { describe, expect, it } from 'vitest';
import { CAPTION_GAP } from '../../src/audio/captions';
import { BELL_T, TELEGRAPH_T, TIMED_CUES } from '../../src/audio/cues';
import { Director } from '../../src/audio/director';
import * as dsp from '../../src/audio/dsp';
import { AudioEngine } from '../../src/audio/engine';
import { AFTERMATH, LAYERS, type LayerId, type Levels, MACHINERY } from '../../src/audio/mix';
import { marks, units } from '../../src/audio/morse';
import type { AudioFrame } from '../../src/audio/types';
import { events } from '../../src/data/events';
import { GONE_T, LIGHTS_OUT_T } from '../../src/data/motion';
import { ROCKET_TIMES } from '../../src/data/rockets';
import { SOS_FROM, WIRELESS_WINDOWS } from '../../src/data/wireless';
import { COLLISION_T, DURATION } from '../../src/simulation/constants';
import { getSceneState } from '../../src/simulation/sceneState';

type Look = Partial<Omit<AudioFrame, 'state' | 'seekEpoch' | 'speed' | 'playing'>>;
interface Fired {
  id: string;
  /** Ship time and real time at which it fired. */
  t: number;
  real: number;
  call?: string;
  delay: number;
}

/** Drives a director the way the render loop does, and keeps what it decided. */
class Listener {
  readonly director = new Director();
  readonly fired: Fired[] = [];
  readonly captions: { text: string; real: number; t: number }[] = [];
  readonly frame: AudioFrame;
  real = 0;
  levels!: Levels;
  gate = 0;
  constructor(t: number, speed = 10, look: Look = {}) {
    this.frame = {
      state: getSceneState(t), camera: 'orbit', cutaway: false, underwater: false, distance: 40, pan: 0, ...look,
      playing: true, speed, seekEpoch: 0,
    };
    this.step(0);
  }
  step(dt = 1 / 60): this {
    const f = this.frame;
    if (f.playing) f.state = getSceneState(f.state.t + dt * f.speed);
    if (f.state.t >= DURATION) f.playing = false;
    this.real += dt;
    const plan = this.director.update(f, dt);
    this.levels = { ...plan.levels };
    this.gate = plan.gate;
    for (const c of plan.cues) this.fired.push({ id: c.id, t: f.state.t, real: this.real, call: c.call, delay: c.delay });
    if (plan.caption) this.captions.push({ text: plan.caption.text, real: this.real, t: f.state.t });
    return this;
  }
  run(seconds: number, dt = 1 / 60): this {
    for (let k = Math.round(seconds / dt); k > 0; k--) this.step(dt);
    return this;
  }
  seek(t: number): this {
    this.frame.state = getSceneState(t);
    this.frame.seekEpoch++;
    return this.step();
  }
  set(change: Partial<AudioFrame>): this {
    Object.assign(this.frame, change);
    return this.step();
  }
  times(id: string): Fired[] {
    return this.fired.filter((c) => c.id === id);
  }
}

const sounding = (l: Levels): LayerId[] => LAYERS.filter((id) => l[id] > 0.001);

describe('cue times', () => {
  it('follow the researched record', () => {
    expect(BELL_T).toBe(events.find((e) => e.id === 'bells')!.t);
    expect(TELEGRAPH_T).toBeGreaterThan(BELL_T);
    expect(TELEGRAPH_T).toBeLessThan(COLLISION_T);
    expect(TIMED_CUES.every((c) => c.approximate)).toBe(true);
  });

  it('ring the bell once, then the telegraph, before the collision', () => {
    const l = new Listener(200, 10, { camera: 'bridge', distance: 0 }).run(12);
    expect(l.times('bell')).toHaveLength(1);
    expect(l.times('telegraph')).toHaveLength(1);
    expect(l.times('bell')[0].t).toBeCloseTo(BELL_T, 0);
    expect(l.times('telegraph')[0].t).toBeLessThan(COLLISION_T);
  });

  it('drop the bell rather than run it into the collision at 60×', () => {
    const l = new Listener(200, 60, { camera: 'crowsnest', distance: 0 }).run(3);
    expect(l.times('bell')).toHaveLength(0);
    expect(l.levels.scrape).toBeGreaterThan(0);
  });

  it('hear every rocket launch and burst at natural speed, the burst after its climb', () => {
    const l = new Listener(ROCKET_TIMES[3] - 2, 1, { distance: 60 }).run(20);
    expect(l.times('rocket-launch')).toHaveLength(1);
    expect(l.times('rocket-burst')).toHaveLength(1);
    expect(l.times('rocket-burst')[0].t - l.times('rocket-launch')[0].t).toBeGreaterThan(5);
  });

  it('delay a rocket by its distance', () => {
    const near = new Listener(ROCKET_TIMES[3] - 2, 1, { distance: 10 }).run(4).times('rocket-launch')[0];
    const far = new Listener(ROCKET_TIMES[3] - 2, 1, { distance: 400 }).run(4).times('rocket-launch')[0];
    expect(near.delay).toBeLessThan(0.05);
    expect(far.delay).toBeCloseTo(400 / 331, 1);
  });

  it('send CQD alone until SOS joins it, only near the set and only while it transmits', () => {
    const bridge: Look = { camera: 'bridge', distance: 0 };
    const [[from, to]] = WIRELESS_WINDOWS;
    const early = new Listener(from - 40, 1, bridge).run(160, 1 / 20).times('spark');
    expect(early.length).toBeGreaterThan(2);
    expect(early.every((c) => c.t >= from && c.call === 'CQD')).toBe(true);
    const later = new Listener(SOS_FROM + 100, 1, bridge).run(120, 1 / 20).times('spark');
    expect(new Set(later.map((c) => c.call))).toEqual(new Set(['CQD', 'SOS']));
    expect(new Listener(to + 5, 1, bridge).run(60, 1 / 20).times('spark')).toHaveLength(0);
    expect(new Listener(from + 100, 1, { camera: 'lifeboat', distance: 200 }).run(60, 1 / 20).times('spark')).toHaveLength(0);
  });
});

describe('jumping about in time', () => {
  it('fires nothing for what a seek passes over', () => {
    const l = new Listener(100, 1);
    l.fired.length = 0;
    l.seek(DURATION - 500).step();
    expect(l.fired).toHaveLength(0);
    l.seek(BELL_T + 1).run(3);
    expect(l.times('bell')).toHaveLength(0);
    l.seek(ROCKET_TIMES[4] + 9).run(4);
    expect(l.fired.filter((c) => c.id.startsWith('rocket'))).toHaveLength(0);
  });

  it('fires nothing while time runs backwards, even without a new epoch', () => {
    const l = new Listener(ROCKET_TIMES[4] + 30, 1);
    l.fired.length = 0;
    for (let t = ROCKET_TIMES[4] + 30; t > ROCKET_TIMES[4] - 30; t -= 0.5) {
      l.frame.state = getSceneState(t);
      l.director.update(l.frame, 1 / 60).cues.forEach((c) => l.fired.push({ id: c.id, t, real: 0, delay: 0 }));
    }
    expect(l.fired).toHaveLength(0);
  });

  it('treats an unannounced leap as a seek', () => {
    const l = new Listener(100, 1).run(1);
    l.frame.state = getSceneState(BELL_T + 20);
    const plan = l.director.update(l.frame, 1 / 60);
    expect(plan.change).toBe('jump');
    expect(plan.cues).toHaveLength(0);
  });

  it('leaves no future sound behind after going back to the start', () => {
    const l = new Listener(LIGHTS_OUT_T + 5, 1, { distance: 30 }).run(8);
    expect(l.levels.rumble).toBeGreaterThan(0.1);
    l.fired.length = 0;
    l.seek(0);
    expect(sounding(l.levels).sort()).toEqual(['bow', 'engine', 'hum', 'lap', 'wash', 'wind']);
    expect(l.gate).toBe(0);
    l.run(20);
    expect(l.gate).toBe(1);
    expect(l.fired).toHaveLength(0);
    for (const id of ['steam', 'scrape', 'flood', 'rumble', 'tear', 'churn'] as const) expect(l.levels[id]).toBe(0);
  });

  it('gives the same mix however a moment is reached', () => {
    const played = new Listener(980, 1).run(20);
    const sought = new Listener(9000, 1).run(5).seek(played.frame.state.t).run(8);
    played.run(8);
    for (const id of LAYERS) expect(sought.levels[id]).toBeCloseTo(played.levels[id], 1);
  });
});

describe('fast playback', () => {
  it('never crowds cues, even across the whole night at 60×', () => {
    for (const look of [{ distance: 30 }, { camera: 'bridge', distance: 0 }, { camera: 'lifeboat', distance: 150 }] as Look[]) {
      const l = new Listener(0, 60, look).run(DURATION / 60 + 5);
      expect(l.times('bell').length).toBeLessThanOrEqual(1);
      for (const id of ['groan', 'creak', 'oar', 'spark', 'rocket-launch', 'rocket-burst']) {
        const at = l.times(id).map((c) => c.real + c.delay);
        for (let k = 1; k < at.length; k++) expect(at[k] - at[k - 1]).toBeGreaterThan(2.5);
      }
      // No more than three beginnings of any kind in one second.
      for (const c of l.fired) expect(l.fired.filter((o) => o.real >= c.real && o.real < c.real + 1).length).toBeLessThanOrEqual(3);
    }
  });

  it('still lets the grinding last in real time', () => {
    const l = new Listener(COLLISION_T - 30, 60, { distance: 20 }).run(1.5);
    expect(l.frame.state.t).toBeGreaterThan(COLLISION_T + 30);
    expect(l.levels.scrape).toBeGreaterThan(0.1);
    l.run(8);
    expect(l.levels.scrape).toBeLessThan(0.01);
  });
});

describe('what may be heard', () => {
  it('is only a quiet sea while paused', () => {
    for (const t of [30, 1000, 4000, LIGHTS_OUT_T + 5]) {
      const l = new Listener(t, 1).run(1);
      const sea = l.levels.wash;
      l.set({ playing: false });
      expect(sounding(l.levels)).toEqual(['wash']);
      expect(l.levels.wash).toBeLessThanOrEqual(Math.max(0.4, sea));
      expect(l.gate).toBe(0);
      l.fired.length = 0;
      l.run(30);
      expect(l.fired).toHaveLength(0);
    }
  });

  it('has no machinery or wireless once the lights have failed', () => {
    const l = new Listener(LIGHTS_OUT_T + 6, 1, { camera: 'bridge', distance: 0 });
    for (const id of MACHINERY) expect(l.levels[id]).toBe(0);
    // Even if some other record said they were still going.
    l.frame.state = { ...l.frame.state, engines: 1, steam: 1, wireless: 1 };
    const plan = l.director.update(l.frame, 0);
    for (const id of MACHINERY) expect(plan.levels[id]).toBe(0);
    expect(l.run(60, 1 / 20).times('spark')).toHaveLength(0);
  });

  it('is water and a little wind after the ship has gone, in every view', () => {
    for (const look of [{ distance: 100 }, { camera: 'lifeboat', distance: 200 }, { camera: 'underwater', underwater: true }, { cutaway: true }] as Look[]) {
      const l = new Listener(GONE_T + 2, 1, look);
      expect(l.frame.state.gone).toBe(true);
      expect(sounding(l.levels).every((id) => AFTERMATH.includes(id))).toBe(true);
      l.run(20);
      expect(l.fired).toHaveLength(0);
    }
  });

  it('goes suddenly quiet when the steam stops, and the sea comes back slowly', () => {
    const l = new Listener(4850, 10).run(1);
    expect(l.levels.steam).toBeGreaterThan(0.5);
    while (l.levels.steam > 0) l.step();
    const hushed = l.levels.wash;
    l.run(15);
    expect(hushed).toBeLessThan(0.85);
    expect(l.levels.wash).toBeGreaterThan(0.95);
  });

  it('muffles steam indoors and thins it over distance', () => {
    const cut = (look: Look) => {
      const l = new Listener(1000, 1, look);
      return { cut: l.director.update(l.frame, 0).steamCut, level: l.levels.steam };
    };
    const near = cut({ distance: 20 });
    expect(cut({ camera: 'bridge', distance: 0 }).cut).toBeLessThan(near.cut / 5);
    expect(cut({ camera: 'lifeboat', distance: 300 }).level).toBeLessThan(near.level / 3);
  });

  it('keeps finite, sane levels whatever it is told', () => {
    const l = new Listener(1000, 1, { distance: Number.NaN, pan: Number.POSITIVE_INFINITY });
    const plan = l.director.update(l.frame, Number.NaN);
    for (const id of LAYERS) expect(plan.levels[id]).toSatisfy((v: number) => v >= 0 && v < 2);
    expect(plan.pan).toBe(0);
  });
});

describe('captions', () => {
  it('are spaced, numbered in order and never repeat a line on pause and resume', () => {
    const l = new Listener(0, 10).run(20);
    const before = l.captions.map((c) => c.text);
    expect(before[0]).toBe('The beat of the engines');
    for (let k = 0; k < 6; k++) l.set({ playing: false }).run(2).set({ playing: true });
    expect(l.captions.map((c) => c.text)).toEqual(before);
  });

  it('keep their distance through the whole night', () => {
    const l = new Listener(0, 30, { distance: 30 }).run(DURATION / 30 + 8);
    expect(l.captions.length).toBeGreaterThan(12);
    for (let k = 1; k < l.captions.length; k++) {
      expect(l.captions[k].real - l.captions[k - 1].real).toBeGreaterThan(2.9);
      const same = l.captions.slice(0, k).findLast((c) => c.text === l.captions[k].text);
      if (same) expect(l.captions[k].real - same.real).toBeGreaterThan(24);
    }
    expect(CAPTION_GAP).toBeGreaterThan(3);
    expect(l.captions.at(-1)!.text).toBe('Quiet water, and a little wind');
  });

  it('do not mistake the last flicker for the end of the lights', () => {
    const l = new Listener(LIGHTS_OUT_T - 44, 1, { distance: 20 }).run(60);
    const dark = l.captions.find((c) => c.text.includes('electric hum'));
    expect(dark!.t).toBeGreaterThan(LIGHTS_OUT_T);
  });

  it('never mention people, music or a blast', () => {
    const l = new Listener(0, 10, { distance: 20 }).run(DURATION / 10 + 8, 1 / 20);
    for (const c of l.captions) expect(c.text).not.toMatch(/voice|scream|cry|cries|crowd|people|band|music|explo|blast/i);
  });
});

describe('inside the rooms', () => {
  const ROOMS = ['bridge', 'wireless', 'staircase'] as const;
  const aboard = (camera: (typeof ROOMS)[number], t: number, speed = 1) => new Listener(t, speed, { camera, distance: 0 });

  it('gives each room its own sound while the ship has power', () => {
    for (const room of ROOMS) {
      const l = aboard(room, 4400).run(6);
      expect(l.levels.hum, room).toBeGreaterThan(0.001);
      expect(l.levels.lap, `${room}: small waves are for a boat`).toBeLessThanOrEqual(0.001);
    }
    // The wheelhouse is open to the night; the staircase is deep in the ship.
    expect(aboard('bridge', 60).run(6).levels.wind).toBeGreaterThan(aboard('staircase', 60).run(6).levels.wind);
  });

  it('puts the visitor’s feet on the deck, or in the water', () => {
    for (const room of ROOMS) {
      const l = aboard(room, 4400).run(2);
      l.set({ step: 'dry' }).set({ step: null }).run(0.5);
      expect(l.times('step'), room).toHaveLength(1);
      expect(l.times('wade'), room).toHaveLength(0);
      l.set({ step: 'wet' }).set({ step: null }).run(0.5);
      expect(l.times('wade'), room).toHaveLength(1);
    }
  });

  it('rings the engine telegraph on the bridge only', () => {
    const rings = (room: (typeof ROOMS)[number]) => aboard(room, TELEGRAPH_T - 5).run(30).times('telegraph').length;
    expect(rings('bridge')).toBeGreaterThan(0);
    expect(rings('wireless')).toBe(0);
    expect(rings('staircase')).toBe(0);
  });

  it('is loudest with the spark beside the set, and never keys without power', () => {
    const sparks = (room: (typeof ROOMS)[number], t: number) => aboard(room, t).run(60).times('spark').length;
    const beside = sparks('wireless', 5000);
    expect(beside).toBeGreaterThan(sparks('bridge', 5000));
    expect(sparks('staircase', 5000)).toBe(0);
    expect(sparks('wireless', LIGHTS_OUT_T + 5)).toBe(0);
    expect(sparks('wireless', 60), 'before the first call for help').toBe(0);
  });
});

describe('down at the wreck', () => {
  const below = (t: number, playing = true) => {
    const l = new Listener(t, 10, { camera: 'wireless', distance: 0 }).run(3);
    l.frame.playing = playing;
    // The clock of 1912 waits while the visitor is there.
    const { state } = l.frame;
    const wait = (s: number) => { for (let i = 0; i < s * 60; i++) { l.frame.state = state; l.frame.speed = 0; l.step(); } return l; };
    return { l, wait };
  };

  it('plays only the deep water, and nothing of that night', () => {
    for (const t of [60, 5000, 7200, DURATION]) {
      const { l, wait } = below(t);
      l.set({ passage: 1, step: 'dry' });
      l.fired.length = l.captions.length = 0;
      wait(20);
      expect(sounding(l.levels).sort(), `${t}`).toEqual(['pressure', 'wash']);
      expect(l.gate, `${t}`).toBe(0);
      expect(l.fired, `${t}`).toEqual([]);
      expect(l.captions, `${t}`).toEqual([]);
    }
  });

  it('sounds the same whether or not the night was paused', () => {
    const [a, b] = [below(5000, true), below(5000, false)].map(({ l, wait }) => { l.set({ passage: 1 }); return wait(2).levels; });
    expect(a).toEqual(b);
  });

  it('falls silent half way there, and brings the night back afterwards', () => {
    const { l } = below(5000);
    const loud = sounding(l.levels);
    l.set({ passage: 0.5 });
    expect(sounding(l.levels)).toEqual([]);
    l.set({ passage: 1 });
    l.set({ passage: 0 }).run(1);
    expect(sounding(l.levels)).toEqual(loud);
    expect(l.gate).toBe(1);
  });
});

describe('samples', () => {
  it('key Morse in standard proportions', () => {
    // One unbroken signal, so shorter than three separate letters (27).
    expect(units('SOS')).toBe(23);
    expect(units('CQD')).toBe(37);
    expect(marks('SOS').map((m) => m.length)).toEqual([1, 1, 1, 3, 3, 3, 1, 1, 1]);
    expect(marks('CQD').map((m) => m.length)).toEqual([3, 1, 3, 1, 3, 3, 1, 3, 3, 1, 1]);
  });

  it('are repeatable, finite, inside full scale and free of steps at the ends', () => {
    const shots = [dsp.bell, dsp.telegraph, dsp.rocketLaunch, dsp.rocketBurst, () => dsp.spark('CQD'), () => dsp.spark('SOS'), () => dsp.groan(2), () => dsp.creak(1), () => dsp.oar(3), () => dsp.footstep(0), () => dsp.footstep(3), () => dsp.wading(1)];
    for (const make of shots) {
      const [a] = make();
      const [b] = make();
      let peak = 0;
      let same = true;
      for (let i = 0; i < a.length; i++) {
        if (!Number.isFinite(a[i])) throw new Error('not finite');
        peak = Math.max(peak, Math.abs(a[i]));
        same &&= a[i] === b[i];
      }
      expect(same).toBe(true);
      expect(peak).toBeGreaterThan(0.1);
      expect(peak).toBeLessThanOrEqual(0.8001);
      expect(Math.abs(a[0])).toBeLessThan(0.02);
      expect(Math.abs(a[a.length - 1])).toBeLessThan(1e-4);
    }
  });

  it('loop without a seam or a standing offset', () => {
    for (const make of [dsp.pink, dsp.brown, dsp.bubbles, dsp.laps, dsp.grind, dsp.tearing])
      for (const x of make()) {
        let sum = 0;
        let energy = 0;
        for (let i = 0; i < x.length; i++) {
          sum += x[i];
          if (i) energy += (x[i] - x[i - 1]) ** 2;
        }
        expect(Math.abs(sum / x.length)).toBeLessThan(1e-5);
        const typical = Math.sqrt(energy / x.length);
        expect(Math.abs(x[0] - x[x.length - 1])).toBeLessThan(typical * 5);
      }
  });
});

describe('engine without Web Audio', () => {
  it('stays off, keeps captioning and never throws', async () => {
    const engine = new AudioEngine();
    const heard: string[] = [];
    const ids: number[] = [];
    const stop = engine.onCaption((c) => {
      heard.push(c.text);
      ids.push(c.id);
    });
    await engine.enable();
    expect(engine.enabled).toBe(false);
    engine.setVolume(0.5);
    const frame: AudioFrame = {
      state: getSceneState(0), camera: 'orbit', cutaway: false, underwater: false, playing: true, speed: 10, seekEpoch: 0, distance: 40, pan: 0,
    };
    const play = (seconds: number) => {
      for (let k = 0; k < seconds * 30; k++) {
        frame.state = getSceneState(frame.state.t + 10 / 30);
        engine.update(frame, 1 / 30);
      }
    };
    play(40);
    expect(heard.length).toBeGreaterThan(2);
    expect(ids).toEqual([...ids].sort((a, b) => a - b));
    stop();
    const count = heard.length;
    play(40);
    expect(heard).toHaveLength(count);
    engine.disable();
    engine.dispose();
    engine.dispose();
    engine.update(frame, 1 / 30);
  });
});
