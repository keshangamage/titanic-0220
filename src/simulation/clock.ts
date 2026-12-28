import { DEFAULT_SPEED, DURATION, START_SECONDS_OF_DAY, type Speed } from './constants';

/**
 * The authoritative transport. Pure functions over a small immutable state, so
 * the same code runs in the render loop, in the UI and in unit tests.
 */
export interface ClockState {
  /** Seconds of ship time since 11:35 PM, 14 April 1912. */
  readonly elapsed: number;
  readonly playing: boolean;
  readonly speed: Speed;
  /** Set while the visitor drags the scrubber. Remembers whether to resume. */
  readonly scrub: { readonly resume: boolean } | null;
}

export const initialClock: ClockState = {
  elapsed: 0,
  playing: false,
  speed: DEFAULT_SPEED,
  scrub: null,
};

export const clampElapsed = (t: number): number =>
  Number.isFinite(t) ? Math.min(DURATION, Math.max(0, t)) : 0;

export const isAtEnd = (s: ClockState): boolean => s.elapsed >= DURATION;

/** Longest real-time step honoured, so a stalled or hidden tab never leaps. */
export const MAX_REAL_STEP = 0.25;

export function tick(s: ClockState, realSeconds: number): ClockState {
  if (!s.playing || s.scrub || realSeconds <= 0) return s;
  const elapsed = clampElapsed(s.elapsed + Math.min(realSeconds, MAX_REAL_STEP) * s.speed);
  return { ...s, elapsed, playing: elapsed < DURATION };
}

/** Playing from the final frame replays from the opening. */
export function play(s: ClockState): ClockState {
  if (isAtEnd(s)) return { ...s, elapsed: 0, playing: true, scrub: null };
  return s.playing ? s : { ...s, playing: true };
}

export const pause = (s: ClockState): ClockState => (s.playing ? { ...s, playing: false } : s);

export const togglePlay = (s: ClockState): ClockState => (s.playing ? pause(s) : play(s));

/** Seek keeps the play state, except that the final frame is always at rest. */
export function seek(s: ClockState, t: number): ClockState {
  const elapsed = clampElapsed(t);
  return { ...s, elapsed, playing: s.playing && elapsed < DURATION };
}

export const step = (s: ClockState, delta: number): ClockState => seek(s, s.elapsed + delta);

export const setSpeed = (s: ClockState, speed: Speed): ClockState => ({ ...s, speed });

export const restart = (s: ClockState): ClockState => ({
  ...s,
  elapsed: 0,
  playing: false,
  scrub: null,
});

export function beginScrub(s: ClockState): ClockState {
  return s.scrub ? s : { ...s, playing: false, scrub: { resume: s.playing } };
}

export function scrubTo(s: ClockState, t: number): ClockState {
  return { ...s, elapsed: clampElapsed(t) };
}

export function endScrub(s: ClockState): ClockState {
  if (!s.scrub) return s;
  return { ...s, scrub: null, playing: s.scrub.resume && s.elapsed < DURATION };
}

/* ------------------------------------------------------------------ */
/* Ship time. Derived arithmetically, so the viewer's timezone and     */
/* daylight-saving rules can never leak into the displayed clock.      */
/* ------------------------------------------------------------------ */

export interface ShipTime {
  day: 14 | 15;
  hour24: number;
  minute: number;
  second: number;
  hour12: number;
  meridiem: 'AM' | 'PM';
}

export const shipTime = (elapsed: number): ShipTime => clockAt(clampElapsed(elapsed));

/** The same for any moment, also after 2:20 AM, where the rescue map goes on. */
export function clockAt(seconds: number): ShipTime {
  const total = START_SECONDS_OF_DAY + Math.floor(seconds + 1e-6);
  const day = total >= 86400 ? 15 : 14;
  const s = total % 86400;
  const hour24 = Math.floor(s / 3600);
  return {
    day,
    hour24,
    minute: Math.floor((s % 3600) / 60),
    second: s % 60,
    hour12: hour24 % 12 === 0 ? 12 : hour24 % 12,
    meridiem: hour24 < 12 ? 'AM' : 'PM',
  };
}

const pad = (n: number) => String(n).padStart(2, '0');

export const formatClock = (elapsed: number, withSeconds = false): string => formatLate(clampElapsed(elapsed), withSeconds);

/** Not held to the last frame of the main clock. */
export function formatLate(seconds: number, withSeconds = false): string {
  const t = clockAt(seconds);
  return `${t.hour12}:${pad(t.minute)}${withSeconds ? `:${pad(t.second)}` : ''} ${t.meridiem}`;
}

export const formatDate = (elapsed: number): string => `${shipTime(elapsed).day} April 1912`;

/** Elapsed seconds for a ship time after 11:35 PM, e.g. at(0, 45) → 4200. */
export function at(hour24: number, minute: number, second = 0): number {
  const s = hour24 * 3600 + minute * 60 + second;
  return s >= START_SECONDS_OF_DAY ? s - START_SECONDS_OF_DAY : s + 86400 - START_SECONDS_OF_DAY;
}
