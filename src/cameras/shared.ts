import type { CameraId } from '../state/store';

/** Small facts about the camera that the sound, labels and tests need. */
export const cameraShared = {
  distance: 200,
  pan: 0,
  transitions: 0,
  reset: () => {},
  /** The compartment labels, moved by the cutaway while it is open. */
  labels: null as HTMLElement | null,
  tap: null as ((x: number, y: number) => void) | null,
  /** The same while walking about a room. */
  roomTap: null as ((x: number, y: number) => void) | null,
  /** And while drifting through the wreck of one. */
  wreckTap: null as ((x: number, y: number) => void) | null,
  /** The markers on things in a room, moved by the scene. */
  markers: null as HTMLElement | null,
  /** The mark where a speaker stood, moved by the scene. */
  pin: null as HTMLElement | null,
  /** Turns or walks to face something without leaving the view. The same numbers as for a link. */
  turnTo: (_: number[]) => {},
  /** Where the visitor stands and faces, as numbers for a link. Null where the view is as it opened. */
  look: (): number[] | null => null,
  /** What a link asked for, until its view is on screen. */
  arriving: null as { mode: CameraId | 'cutaway'; look: number[] } | null,
  /** Places the orbit view directly. Degrees and metres. */
  orbit: (_: { az?: number; el?: number; dist?: number; tx?: number; ty?: number }) => {},
  /** Narrows or widens the view in a room or from a fixed place. 1 is normal. */
  zoom: (_: number) => {},
  /** Places the cutaway view directly. */
  section: (_: { cx?: number; cy?: number; zoom?: number }) => {},
};
