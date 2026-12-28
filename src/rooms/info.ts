import { toWorld } from '../simulation/attitude';
import { COMPARTMENTS } from '../data/compartments';
import type { SceneState, Vec3 } from '../simulation/types';
import type { CameraId } from '../state/store';
import type { RoomId } from './types';

export const ROOM_IDS: readonly RoomId[] = ['bridge', 'wireless', 'staircase'];
export const isRoom = (id: string | null | undefined): id is RoomId => ROOM_IDS.includes(id as RoomId);

interface RoomInfo {
  /** Eye of someone at the highest place in the room, ship frame. While this is dry, the room exists. */
  top: Vec3;
  /** Which compartment's water rises beneath it. Null: the open sea comes in directly. */
  over: string | null;
  /** Nothing outside can be seen from here, so nothing outside is drawn. */
  enclosed: boolean;
  /** Brightness of the electric light once baked, chosen by eye. */
  gain: number;
  second: number;
  /** How far the visitor leans with the ship: 0 stands plumb, 1 is fixed to the deck. */
  lean: number;
}

const under = (x: number): string => COMPARTMENTS.find((c) => x >= Math.min(c.x0, c.x1) && x < Math.max(c.x0, c.x1))!.id;

export const ROOM_INFO: Record<RoomId, RoomInfo> = {
  // With the list to port, the starboard wing is the last of it to go.
  bridge: { top: [67.5, 30.85, 13.5], over: null, enclosed: false, gain: 1.1, second: 0.26, lean: 0.6 },
  wireless: { top: [42.5, 30.3, 0], over: under(42.5), enclosed: true, gain: 0.95, second: 1.5, lean: 0 },
  staircase: { top: [31, 30.1, 0], over: under(31), enclosed: true, gain: 0.95, second: 0.5, lean: 0 },
};

/** World height of the water in a room: the level of the space beneath it, which ends as the level of the sea. */
export function roomWater(id: RoomId, s: SceneState): number {
  const { over } = ROOM_INFO[id];
  if (over === null) return 0;
  return s.compartments.find((c) => c.id === over)?.surfaceY ?? -1000;
}

/** Whether anyone could still stand somewhere in the room with their head above water. */
export function roomDry(id: RoomId, s: SceneState): boolean {
  return !s.broken && toWorld(s.bow, ROOM_INFO[id].top)[1] > roomWater(id, s) + 0.5;
}

export const roomOf = (camera: CameraId, cutaway: boolean): RoomId | null => (!cutaway && isRoom(camera) ? camera : null);
