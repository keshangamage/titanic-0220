import type { Vec3 } from '../simulation/types';

/** The places one can walk through. `bridge` is also one of the camera views. */
export type RoomId = 'bridge' | 'wireless' | 'staircase';

export type Box = [[number, number], [number, number], [number, number]];

export interface Stand {
  x: number;
  y: number;
  z: number;
  /** Degrees. 0 faces the bow, positive turns to port. */
  yaw: number;
  /** Degrees, positive looks up. */
  pitch: number;
}

/** Something to walk up to and read about. */
export interface Thing {
  id: string;
  at: Vec3;
  r: number;
  stand: Stand;
}

export interface Exit {
  id: string;
  to: RoomId;
  at: Vec3;
  r: number;
}

/** `src/data/rooms/<id>.json`, described in docs/ROOMS-CONTRACT.md. Ship frame, metres. */
export interface RoomData {
  id: RoomId;
  eye: number;
  start: Stand;
  /** What the light maps were divided by. */
  light: { scale: number; second: number };
  bounds: Box[];
  hide?: Box[];
  floors: { id: string; poly: [number, number][]; y: number[] }[];
  blocks: { poly: [number, number][]; y0: number; y1: number }[];
  things: Thing[];
  exits?: Exit[];
  lamps: { at: Vec3; r: number; power: number; second?: boolean }[];
  /** Angle of each order on each telegraph, degrees clockwise as the viewer sees it. */
  telegraphs?: Record<string, Record<string, number>>;
}
