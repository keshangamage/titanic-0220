import type { SceneState } from '../simulation/sceneState';

/**
 * The current frame, shared by reference. The Director fills it before anything
 * else runs, and scene components read it inside useFrame. React never sees it.
 */
export const live = {
  state: null as unknown as SceneState,
  /** Real seconds since the previous frame, clamped. */
  dt: 0,
  wall: 0,
  /** Cutaway opening, 0 closed – 1 open. A viewing state, not history. */
  cut: 0,
  /** Metres of sea passing per real second at the current playback speed. */
  apparentSpeed: 0,
  /** In a room with no view out, so nothing outside is drawn. */
  enclosed: false,
  /** The wreck is on screen, at the bottom of the sea, and nothing of that night is. */
  today: false,
  /** Behind the rescue map, so nothing at all is drawn. Time and sound go on. */
  covered: false,
};
