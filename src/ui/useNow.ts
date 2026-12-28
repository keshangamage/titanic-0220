import { useEffect, useRef } from 'react';
import { events } from '../data/events';
import { getSceneState } from '../simulation/sceneState';
import type { SceneState } from '../simulation/types';
import { live } from '../scene/live';
import { useClock } from '../state/store';

/** The current state, whether or not a 3D scene is running. */
export function currentState(): SceneState {
  const t = useClock.getState().elapsed;
  return live.state && live.state.t === t ? live.state : getSceneState(t);
}

/** Elapsed time rounded down to `step`, so components rerender only when needed. */
export const useElapsed = (step = 1): number => useClock((s) => Math.floor(s.elapsed / step) * step);

export function eventIndexAt(t: number): number {
  let i = 0;
  while (i + 1 < events.length && events[i + 1].t <= t + 0.01) i++;
  return i;
}
export const useCurrentEvent = () => events[useClock((s) => eventIndexAt(s.elapsed))];

/** Runs `fn` on every change of time without rerendering React. */
export function useTimeEffect(fn: (t: number) => void) {
  const ref = useRef(fn);
  ref.current = fn;
  useEffect(() => {
    ref.current(useClock.getState().elapsed);
    return useClock.subscribe((s) => s.elapsed, (t) => ref.current(t));
  }, []);
}

export function jumpToEvent(direction: 1 | -1) {
  const { elapsed, playing, speed, seek } = useClock.getState();
  if (direction > 0) {
    const next = events.find((e) => e.t > elapsed + 0.5);
    seek(next ? next.t : 9900);
    return;
  }
  // While playing, allow a moment to press again before landing on the same event.
  const grace = playing ? Math.min(60, 1.2 * speed) : 0.5;
  const prev = [...events].reverse().find((e) => e.t < elapsed - grace);
  seek(prev ? prev.t : 0);
}
