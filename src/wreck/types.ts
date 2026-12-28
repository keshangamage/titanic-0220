import type { Note } from '../rooms/loader';
import type { RoomId, Stand } from '../rooms/types';
import type { Vec3 } from '../simulation/types';

/** What became of a thing, by the last report anyone could read. */
export type Fate = 'there' | 'fallen' | 'raised' | 'gone' | 'unknown';

export interface WreckThing {
  id: string;
  at: Vec3;
  r: number;
  /** Where to hold still and look at it. Here `y` is the height of the eye, not of the feet. */
  stand: Stand;
}

/** `src/data/rooms/<id>-wreck.json`, written by tools/blender/rooms/wreck.py. Ship frame, metres. */
export interface WreckData {
  id: RoomId;
  start: Stand;
  /** The water one can move about in. */
  roam: [[number, number], [number, number], [number, number]];
  /** The lamp that hovers above. */
  above: { at: Vec3; to: Vec3; angle: number };
  things: WreckThing[];
}

/** `src/data/rooms/<id>-wreck-notes.json`. */
export interface WreckNote extends Note {
  fate: Fate;
  /** Year of the last report of it. Left out where there is none. */
  seen?: string;
  /** The things of 1912 this note is about, by id. */
  of?: string[];
  /** Where it stood in 1912, if it is no longer in its place: middle and reach, metres. Drawn there in lines. */
  stood?: [x: number, y: number, z: number, r: number][];
}

/** A dive that looked into this room. */
export interface Visit {
  year: number;
  text: string;
  sources: Note['sources'];
}

export interface WreckNotes {
  room: WreckNote;
  /** The one line that is always on the screen. */
  honest: string;
  things: WreckNote[];
  visits: Visit[];
}
