import { startCall } from './keying';
import { clamp } from '../simulation/keyframes';
import { Director } from './director';
import { type Bank, buildBank, Stage } from './stage';
import type { AudioFrame, Caption } from './types';

export type { AudioFrame, Caption } from './types';

/** Real seconds between attempts to win back a context the browser has stopped. */
const RETRY = 2;
/** Milliseconds for the mute ramp to finish before the context is suspended. */
const MUTE_MS = 40;

type ContextClass = new (options?: AudioContextOptions) => AudioContext;

function contextClass(): ContextClass | undefined {
  if (typeof window === 'undefined') return undefined;
  return window.AudioContext ?? (window as unknown as { webkitAudioContext?: ContextClass }).webkitAudioContext;
}

const isHidden = (): boolean => typeof document !== 'undefined' && document.visibilityState === 'hidden';
const wait = (ms: number): Promise<void> => new Promise((done) => setTimeout(done, ms));

/** Perceived loudness is nearer a power of the slider than the slider itself. */
const loudness = (v: number): number => v ** 1.6;

/**
 * The public face of the soundscape. Decides nothing about what is heard (see
 * Director) and builds no sound (see Stage); it owns the context's life.
 */
export class AudioEngine {
  private readonly director = new Director();
  private readonly listeners = new Set<(c: Caption) => void>();
  private ctx: AudioContext | null = null;
  private stage: Stage | null = null;
  private building: Promise<void> | null = null;
  /** The visitor has asked for sound. */
  private wanted = false;
  private disposed = false;
  private volume = 0.8;
  /** Plans went unheard for a while, so the next one must be applied in full. */
  private stale = true;
  private sleepTimer: ReturnType<typeof setTimeout> | undefined;
  private sinceRetry = 0;

  get enabled(): boolean {
    return this.wanted;
  }

  async enable(): Promise<void> {
    if (this.disposed) return;
    clearTimeout(this.sleepTimer);
    if (!this.ctx && !this.open()) return;
    this.wanted = true;
    // Must be asked for inside the gesture, before anything is awaited.
    const awake = this.wake();
    this.building ??= this.build();
    await this.building;
    // Without a real gesture a browser may leave this pending for ever.
    await Promise.race([awake, wait(1500)]);
    this.unmute();
  }

  disable(): void {
    this.wanted = false;
    this.sleep();
  }

  setVolume(v: number): void {
    this.volume = Number.isFinite(v) ? clamp(v, 0, 1) : 0;
    this.stage?.setVolume(loudness(this.volume));
  }

  update(frame: AudioFrame, dt: number): void {
    if (this.disposed) return;
    const plan = this.director.update(frame, dt);
    if (plan.caption) for (const tell of this.listeners) tell(plan.caption);
    // The spark is seen as well as heard, with or without sound.
    for (const hit of plan.cues) if (hit.id === 'spark' && hit.call) startCall(hit.call);

    if (!this.wanted || !this.ctx || !this.stage) return;
    if (this.ctx.state === 'running') {
      this.stage.apply(plan, this.stale);
      this.stale = false;
      return;
    }
    this.stale = true;
    this.sinceRetry += dt;
    if (this.sinceRetry > RETRY && !isHidden()) {
      this.sinceRetry = 0;
      void this.wake();
    }
  }

  onCaption(cb: (c: Caption) => void): () => void {
    this.listeners.add(cb);
    return () => {
      this.listeners.delete(cb);
    };
  }

  dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.wanted = false;
    clearTimeout(this.sleepTimer);
    this.listeners.clear();
    if (typeof window !== 'undefined') {
      document.removeEventListener('visibilitychange', this.onVisibility);
      window.removeEventListener('pointerdown', this.onGesture);
      window.removeEventListener('keydown', this.onGesture);
    }
    this.stage?.dispose();
    this.stage = null;
    const ctx = this.ctx;
    this.ctx = null;
    if (ctx) {
      ctx.removeEventListener('statechange', this.onState);
      if (ctx.state !== 'closed') void ctx.close().catch(() => undefined);
    }
  }

  /* ---------------------------------------------------------------- */

  private open(): boolean {
    const Context = contextClass();
    if (!Context) return false;
    try {
      this.ctx = new Context({ latencyHint: 'interactive' });
    } catch {
      return false;
    }
    this.ctx.addEventListener('statechange', this.onState);
    document.addEventListener('visibilitychange', this.onVisibility);
    window.addEventListener('pointerdown', this.onGesture, { passive: true });
    window.addEventListener('keydown', this.onGesture);
    return true;
  }

  private async build(): Promise<void> {
    const ctx = this.ctx;
    if (!ctx) return;
    const bank: Bank = await buildBank(ctx, () => wait(0));
    if (this.disposed || this.ctx !== ctx) return;
    this.stage = new Stage(ctx, bank, ctx.destination);
    this.stage.setVolume(loudness(this.volume));
    this.stale = true;
  }

  private async wake(): Promise<void> {
    const ctx = this.ctx;
    if (!ctx || ctx.state === 'running' || ctx.state === 'closed') return;
    try {
      await ctx.resume();
    } catch {
      /* Refused for now. The next gesture or retry will ask again. */
    }
  }

  private unmute(): void {
    if (!this.wanted || !this.stage || isHidden() || this.ctx?.state !== 'running') return;
    clearTimeout(this.sleepTimer);
    this.stage.setMuted(false);
  }

  /** Silent at once, then stop the clock so that nothing runs unheard. */
  private sleep(): void {
    this.stale = true;
    const ctx = this.ctx;
    this.stage?.setMuted(true);
    this.stage?.hush();
    clearTimeout(this.sleepTimer);
    if (!ctx) return;
    this.sleepTimer = setTimeout(() => {
      if (ctx.state === 'running') void ctx.suspend().catch(() => undefined);
    }, MUTE_MS);
  }

  /** Browsers stop a context for calls, sleep and device changes, and may restart it unasked. */
  private readonly onState = (): void => {
    if (this.ctx?.state !== 'running') this.stale = true;
    else if (this.wanted && !isHidden()) this.unmute();
    // Muted or hidden before a slow start had finished.
    else this.sleep();
  };

  private readonly onVisibility = (): void => {
    if (!this.wanted) return;
    if (isHidden()) {
      this.sleep();
      return;
    }
    clearTimeout(this.sleepTimer);
    void this.wake().then(() => this.unmute());
  };

  private readonly onGesture = (): void => {
    if (this.wanted && !isHidden()) void this.wake();
  };
}
