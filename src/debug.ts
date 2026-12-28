import { cameraShared } from './cameras/shared';
import { live } from './scene/live';
import { nowOnScreen, seekTo } from './map/time';
import { getSceneState } from './simulation/sceneState';
import { useRooms } from './rooms/store';
import { placeWalker, walker } from './rooms/walker';
import { useClock, usePrefs, useView } from './state/store';
import { placeDiver } from './wreck/diver';
import { passage } from './wreck/passage';

/** A small console and test handle: window.titanic */
export function exposeDebug() {
  const api = { clock: useClock, view: useView, prefs: usePrefs, live, getSceneState, camera: cameraShared, rooms: useRooms, walker, placeWalker, placeDiver, passage, nowOnScreen, seekTo, ready: false, gl: null as unknown, fps: 0 };
  (window as unknown as { titanic: typeof api }).titanic = api;
  return api;
}

export type DebugApi = ReturnType<typeof exposeDebug>;
export const debugApi = (): DebugApi | undefined => (window as unknown as { titanic?: DebugApi }).titanic;
