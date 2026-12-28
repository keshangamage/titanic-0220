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
