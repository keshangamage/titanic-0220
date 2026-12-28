import { create } from 'zustand';

/** How far the scene has got. Separate from history and from viewing choices. */
interface Boot {
  progress: number;
  ready: boolean;
  /** Drawn pixels per CSS pixel, chosen by the quality manager. */
  dpr: number;
  /** Why the 3D scene is not running, in words for the visitor. */
  failure: string | null;
  caption: { id: number; text: string } | null;
}
export const useBoot = create<Boot>()(() => ({ progress: 0, ready: false, dpr: 1, failure: null, caption: null }));
