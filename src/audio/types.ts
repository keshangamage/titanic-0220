import type { SceneState } from '../simulation/types';
import type { CameraId } from '../state/store';

export interface AudioFrame {
  state: SceneState;
  camera: CameraId;
  cutaway: boolean;
  /** Camera is under the surface. */
  underwater: boolean;
  playing: boolean;
  /** Playback speed, 1..60. */
  speed: number;
  /**
   * Increments on every seek, scrub or restart. A change means: cancel stale
   * cues, crossfade the ambience, do not fire skipped events.
   */
  seekEpoch: number;
  /** Metres from the camera to the nearest part of the ship. */
  distance: number;
  /** -1 left … 1 right, where the ship lies relative to the view. */
  pan: number;
  /** The visitor, on foot, put a foot down in this frame: on the deck, or in water. */
  step?: 'dry' | 'wet' | null;
}

export interface Caption {
  id: number;
  text: string;
}
