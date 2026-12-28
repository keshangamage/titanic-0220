import layout from '../data/ship-layout.json';
import { BOATS } from '../data/boats';
import { BREAK_T } from '../data/motion';
import { toWorld } from '../simulation/attitude';
import type { SceneState, Vec3 } from '../simulation/types';
import { roomDry } from '../rooms/info';
import type { CameraId } from '../state/store';

export interface ViewInfo {
  id: CameraId;
  name: string;
  /** What the visitor sees from here. */
  hint: string;
  key: string;
}

export const VIEWS: ViewInfo[] = [
  { id: 'cinematic', name: 'Cinematic', hint: 'Follows the ship through the night', key: '1' },
  { id: 'orbit', name: 'Orbit', hint: 'Drag to move around the ship, scroll to zoom', key: '2' },
  { id: 'bridge', name: 'Bridge', hint: 'Walk about the bridge and wheelhouse, open to the night', key: '3' },
  { id: 'crowsnest', name: 'Crow’s nest', hint: 'The lookouts’ view, high on the foremast', key: '4' },
  { id: 'lifeboat', name: 'Lifeboat', hint: 'At water level, from the first boat away', key: '5' },
  { id: 'underwater', name: 'Underwater', hint: 'The hull below the waterline', key: '6' },
  { id: 'wireless', name: 'Wireless room', hint: 'Walk about the Marconi rooms, where the calls for help were sent', key: '7' },
  { id: 'staircase', name: 'Grand staircase', hint: 'Walk about the first-class staircase, from the boat deck down', key: '8' },
];
/** Views where one is on foot. The rest look on from a fixed place or from outside. */
export const WALKS: readonly CameraId[] = ['bridge', 'wireless', 'staircase'];

export const viewName = (id: CameraId): string => VIEWS.find((v) => v.id === id)!.name;

/** Eye points, ship frame. */
export const BRIDGE_EYE: Vec3 = [layout.bridgeEye.x, layout.bridgeEye.y, layout.bridgeEye.z];
export const NEST_EYE: Vec3 = [layout.crowsNest.x + 0.35, layout.crowsNest.eyeY + 0.1, 0];

const firstBoat = BOATS.filter((b) => b.how === 'lowered').sort((a, b) => a.launch - b.launch)[0];
/** A little after the first boat reaches the water, once it has pulled clear. */
export const LIFEBOAT_FROM = firstBoat ? firstBoat.launch + 90 : 4000;
export const LIFEBOAT_ID = firstBoat?.id ?? '';

export type Availability =
  | { ok: true }
  | { ok: false; reason: string; jump?: { t: number; label: string } };

const YES: Availability = { ok: true };

/** Whether a view exists at this moment, and if not, why. */
export function availability(id: CameraId, s: SceneState): Availability {
  switch (id) {
    case 'bridge':
      if (!roomDry('bridge', s))
        return { ok: false, reason: 'The bridge is under water by now. Go back in time to stand here again.' };
      return YES;
    case 'crowsnest':
      if (s.broken || toWorld(s.bow, NEST_EYE)[1] < 1.2)
        return { ok: false, reason: 'The foremast has gone under by now. Go back in time to return to the lookout.' };
      return YES;
    case 'lifeboat':
      if (s.t < LIFEBOAT_FROM)
        return {
          ok: false,
          reason: 'No boat has been lowered yet. The first pulled away at about 12:40 to 12:45 AM.',
          jump: { t: LIFEBOAT_FROM, label: 'Go to the first boat' },
        };
      return YES;
    case 'wireless':
      if (!roomDry('wireless', s))
        return { ok: false, reason: 'The sea has reached the wireless room by now. Go back in time to walk about it again.' };
      return YES;
    case 'staircase':
      if (!roomDry('staircase', s))
        return { ok: false, reason: 'The staircase is under water by now. Go back in time to walk about it again.' };
      return YES;
    default:
      return YES;
  }
}

/** The cutaway needs one continuous hull. */
export function cutawayAvailability(s: SceneState): Availability {
  if (s.t >= BREAK_T)
    return {
      ok: false,
      reason:
        'The hull has parted. How each half flooded after that isn’t known well enough to draw, so the cutaway ends here.',
      jump: { t: BREAK_T - 150, label: 'Go to before the breakup' },
    };
  return YES;
}
