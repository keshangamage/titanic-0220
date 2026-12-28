/**
 * node tools/audio/live.mjs
 *
 * Drives the real AudioEngine in a running AudioContext and records its output:
 * gesture, mute, interruption, hidden tab, disposal, and no Web Audio at all.
 */
import { openHarness } from './bundle.mjs';

const { browser, page, problems } = await openHarness();
let failed = 0;
const check = (name, ok, detail = '') => {
  if (!ok) failed++;
  console.log(`${ok ? 'pass' : 'FAIL'}  ${name}${detail === '' ? '' : `  (${detail})`}`);
};

try {
  await page.evaluate(() => {
    const Real = window.AudioContext;
    const w = window;
    w.made = 0;
    w.meter = [];
    // Everything the engine sends to the speakers passes through a meter first.
    w.AudioContext = class extends Real {
      constructor(options) {
        super(options);
        w.made++;
        w.ctx = this;
        this.tap = new GainNode(this);
        this.tap.connect(super.destination);
        const code = `registerProcessor('meter', class extends AudioWorkletProcessor {
          process([input]) { let p = 0; for (const c of input) for (const v of c) p = Math.max(p, Math.abs(v));
            this.port.postMessage([currentTime, p]); return true; } });`;
        void this.audioWorklet?.addModule(URL.createObjectURL(new Blob([code], { type: 'text/javascript' }))).then(() => {
          const m = new AudioWorkletNode(this, 'meter');
          m.port.onmessage = (e) => w.meter.push(e.data);
          this.tap.connect(m).connect(super.destination);
        });
      }
      get destination() {
        return this.tap ?? super.destination;
      }
    };
    w.engine = new w.AudioEngine();
    w.captions = [];
    w.engine.onCaption((c) => w.captions.push(c.text));
    w.frame = {
      state: w.getSceneState(1000), camera: 'orbit', cutaway: false, underwater: false, playing: true,
      speed: 1, seekEpoch: 0, distance: 30, pan: 0,
    };
    let last = performance.now();
    w.cost = [];
    const loop = () => {
      const now = performance.now();
      const dt = (now - last) / 1000;
      last = now;
      if (w.frame.playing) w.frame.state = w.getSceneState(w.frame.state.t + dt * w.frame.speed);
      const a = performance.now();
      w.engine.update(w.frame, dt);
      w.cost.push(performance.now() - a);
      requestAnimationFrame(loop);
    };
    loop();
    document.querySelector('button').onclick = () => {
      w.enabling = Promise.all([w.engine.enable(), w.engine.enable()]);
    };
    w.sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    /** Loudest sample between two context times. */
    w.peak = (from, to = Infinity) => w.meter.reduce((m, [t, p]) => (t >= from && t < to ? Math.max(m, p) : m), 0);
    w.show = (state) => {
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => state });
      document.dispatchEvent(new Event('visibilitychange'));
    };
  });

  check('makes no context before a gesture', (await page.evaluate(() => window.made)) === 0);
  await page.click('button');
  const on = await page.evaluate(async () => {
    const began = performance.now();
    await window.enabling;
    const ms = performance.now() - began;
    await window.sleep(1200);
    return { ms, made: window.made, enabled: window.engine.enabled, state: window.ctx.state, peak: window.peak(window.ctx.currentTime - 0.5), captions: window.captions };
  });
  check('enable() twice makes one running context', on.made === 1 && on.enabled && on.state === 'running', `${Math.round(on.ms)} ms`);
  check('steam is sounding', on.peak > 0.05, `peak ${on.peak.toFixed(3)}`);
  check('captions arrive', on.captions.length > 0, on.captions.join(' | '));

  const off = await page.evaluate(async () => {
    const at = window.ctx.currentTime;
    window.engine.disable();
    await window.sleep(400);
    return { after: window.peak(at + 0.04), state: window.ctx.state, enabled: window.engine.enabled };
  });
  check('disable() silences within 40 ms of the call and suspends', off.after < 0.002 && off.state === 'suspended' && !off.enabled, `peak after ${off.after.toFixed(5)}`);

  const again = await page.evaluate(async () => {
    await window.engine.enable();
    await window.sleep(700);
    return { peak: window.peak(window.ctx.currentTime - 0.3), made: window.made };
  });
  check('enable() again brings it back', again.peak > 0.05 && again.made === 1, `peak ${again.peak.toFixed(3)}`);

  const race = await page.evaluate(async () => {
    window.engine.disable();
    await window.sleep(300);
    void window.engine.enable();
    window.engine.disable();
    await window.sleep(500);
    const state = window.ctx.state;
    await window.engine.enable();
    await window.sleep(500);
    return state;
  });
  check('on and off again at once ends off', race === 'suspended');

  const pause = await page.evaluate(async () => {
    window.frame.playing = false;
    const at = window.ctx.currentTime;
    await window.sleep(400);
    const quiet = window.peak(at + 0.1);
    window.frame.playing = true;
    await window.sleep(500);
    return { quiet, back: window.peak(window.ctx.currentTime - 0.2) };
  });
  check('pause leaves only a quiet sea, resume restores', pause.quiet < 0.08 && pause.back > 0.05, `${pause.quiet.toFixed(3)} then ${pause.back.toFixed(3)}`);

  const interrupted = await page.evaluate(async () => {
    await window.ctx.suspend();
    const began = performance.now();
    while (window.ctx.state !== 'running' && performance.now() - began < 4000) await window.sleep(50);
    const ms = performance.now() - began;
    await window.sleep(500);
    return { ms, state: window.ctx.state, peak: window.peak(window.ctx.currentTime - 0.2) };
  });
  check('recovers when something else stops the context', interrupted.state === 'running' && interrupted.peak > 0.05, `${Math.round(interrupted.ms)} ms`);

  const hidden = await page.evaluate(async () => {
    window.show('hidden');
    await window.sleep(300);
    const asleep = window.ctx.state;
    await window.sleep(2300);
    const still = window.ctx.state;
    window.show('visible');
    await window.sleep(700);
    return { asleep, still, awake: window.ctx.state, peak: window.peak(window.ctx.currentTime - 0.2) };
  });
  check('sleeps in a hidden tab and wakes with it', hidden.asleep === 'suspended' && hidden.still === 'suspended' && hidden.awake === 'running' && hidden.peak > 0.05);

  const hiddenMute = await page.evaluate(async () => {
    window.show('hidden');
    window.engine.disable();
    window.show('visible');
    await window.sleep(400);
    return window.ctx.state;
  });
  check('a mute given while hidden is kept', hiddenMute === 'suspended');

  const cost = await page.evaluate(() => {
    const c = window.cost.slice(60).sort((a, b) => a - b);
    return { mean: c.reduce((a, b) => a + b, 0) / c.length, p99: c[Math.floor(c.length * 0.99)] };
  });
  check('update() is cheap', cost.mean < 0.2, `mean ${(cost.mean * 1000).toFixed(0)} µs, 99th centile ${(cost.p99 * 1000).toFixed(0)} µs`);

  const gone = await page.evaluate(async () => {
    window.engine.dispose();
    window.engine.dispose();
    await window.sleep(200);
    return window.ctx.state;
  });
  check('dispose() closes the context', gone === 'closed');

  const without = await page.evaluate(async () => {
    delete window.AudioContext;
    window.AudioContext = undefined;
    const e = new window.AudioEngine();
    const got = [];
    e.onCaption((c) => got.push(c.text));
    await e.enable();
    e.update(window.frame, 0.016);
    e.disable();
    return { enabled: e.enabled, got };
  });
  check('without Web Audio there are still captions', !without.enabled && without.got.length > 0);
} finally {
  await browser.close();
}
check('nothing on the console', problems.length === 0, problems.join(' | '));
process.exitCode = failed ? 1 : 0;
