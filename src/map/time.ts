import { useSyncExternalStore } from 'react';
import { create } from 'zustand';
import { events } from '../data/events';
import { MAX_REAL_STEP } from '../simulation/clock';
import { DURATION } from '../simulation/constants';
import { clamp } from '../simulation/keyframes';
import { useBoot } from '../state/boot';
import { useClock, useView } from '../state/store';
import { MOMENTS } from './moments';
import { RESCUE_END } from './ships';

/**
 * One clock runs everything until 2:20 AM, where it stops. The map goes on from
 * there on a small count of its own, which exists only while the map is open.
 */
interface Later {
  /** Seconds after 2:20 AM. */
  after: number;
  playing: boolean;
  /** Set while the timeline is dragged over the map. Remembers whether to go on. */
  resume: boolean | null;
}
export const useLater = create<Later>()(() => ({ after: 0, playing: false, resume: null }));

const onMap = () => useView.getState().over === 'map';
export const isPlaying = () => useClock.getState().playing || useLater.getState().playing;

/** The time on screen: up to 4:15 AM over the map, up to 2:20 everywhere else. */
export const nowOnScreen = (): number => useClock.getState().elapsed + useLater.getState().after;

/* The clock stops itself at 2:20. Over the map, time carries on. */
useClock.subscribe((s, was) => {
  if (s.elapsed < DURATION) {
    if (useLater.getState().after || useLater.getState().playing) useLater.setState({ after: 0, playing: false });
  } else if (was.playing && !s.playing && onMap()) useLater.setState({ playing: true });
});
useView.subscribe((s) => s.over, (over) => {
  if (over !== 'map') useLater.setState({ after: 0, playing: false, resume: null });
});

/** Moves the hours after 2:20 on. Called by the map for every frame it is open. */
export function tickLater(realSeconds: number): void {
  const { after, playing } = useLater.getState();
  if (!playing) return;
  const next = Math.min(RESCUE_END - DURATION, after + Math.min(realSeconds, MAX_REAL_STEP) * useClock.getState().speed);
  useLater.setState({ after: next, playing: next < RESCUE_END - DURATION });
}

function seekOnMap(to: number): void {
  const t = clamp(to, 0, RESCUE_END);
  const go = isPlaying();
  const clock = useClock.getState();
  clock.seek(t);
  if (t < DURATION) {
    if (go) clock.play();
    return;
  }
  useLater.setState({ after: t - DURATION, playing: go && t < RESCUE_END });
}

/* What the buttons, the timeline and the keys do. The same everywhere; only the map reaches further. */

/** Words about a sound belong to the moment it was heard in. */
const hush = () => useBoot.getState().caption && useBoot.setState({ caption: null });

export function seekTo(t: number): void {
  hush();
  if (onMap()) seekOnMap(t);
  else useClock.getState().seek(t);
}

export const stepBy = (seconds: number): void => seekTo(nowOnScreen() + seconds);

export function restart(): void {
  if (!onMap()) return useClock.getState().restart();
  useLater.setState({ playing: false });
  useClock.getState().restart();
}

export function togglePlay(): void {
  const clock = useClock.getState();
  if (!onMap() || clock.elapsed < DURATION) return clock.toggle();
  const { playing, after } = useLater.getState();
  if (playing) useLater.setState({ playing: false });
  else if (after >= RESCUE_END - DURATION) clock.play();
  else useLater.setState({ playing: true });
}

export function beginScrub(): void {
  if (!onMap()) return useClock.getState().beginScrub();
  const resume = isPlaying();
  useClock.getState().pause();
  useLater.setState({ playing: false, resume });
}
export function scrubTo(t: number): void {
  hush();
  if (onMap()) seekOnMap(t);
  else useClock.getState().scrubTo(t);
}
export function endScrub(): void {
  const { resume } = useLater.getState();
  if (resume === null) return useClock.getState().endScrub();
  useLater.setState({ resume: null });
  if (resume && nowOnScreen() < RESCUE_END) togglePlay();
}

/** To the next event, or the last, or on the map to the next thing that happens there. */
export function jump(direction: 1 | -1): void {
  const list: readonly { t: number }[] = onMap() ? MOMENTS : events;
  const now = nowOnScreen();
  if (direction > 0) return seekTo(list.find((e) => e.t > now + 0.5)?.t ?? (onMap() ? RESCUE_END : DURATION));
  // While playing, allow a moment to press again before landing on the same event.
  const grace = isPlaying() ? Math.min(60, 1.2 * useClock.getState().speed) : 0.5;
  seekTo([...list].reverse().find((e) => e.t < now - grace)?.t ?? 0);
}

const watch = (fn: () => void) => {
  const off = [useClock.subscribe(fn), useLater.subscribe(fn), useView.subscribe((s) => s.over, fn)];
  return () => off.forEach((f) => f());
};
/** The time on screen, rounded down to `step`, for words that need not change with every frame. */
export const useNowOnScreen = (step = 1): number => useSyncExternalStore(watch, () => Math.floor(nowOnScreen() / step) * step);
export const usePlaying = (): boolean => useSyncExternalStore(watch, () => isPlaying() || (useClock.getState().scrub?.resume ?? false) || (useLater.getState().resume ?? false));
export const useAtEnd = (): boolean => useSyncExternalStore(watch, () => nowOnScreen() >= (onMap() ? RESCUE_END : DURATION));
/** Runs `fn` on every change of time without rerendering React. */
export const watchTime = watch;
