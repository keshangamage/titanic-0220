import { create } from 'zustand';

/** The shapes a picture can have, as width over height. Null takes the whole window. */
export const SHAPES = [
  { id: 'full', name: 'Full view', ratio: null },
  { id: 'wide', name: 'Wide', ratio: 16 / 9 },
  { id: 'square', name: 'Square', ratio: 1 },
  { id: 'tall', name: 'Tall', ratio: 4 / 5 },
] as const;
export type ShapeId = (typeof SHAPES)[number]['id'];

export interface Job {
  /** Drawn pixels per CSS pixel while the picture is taken. */
  dpr: number;
  /** How much finer that is than the screen, for effects measured in drawn pixels. */
  finer: number;
  /** Called with the finished frame, inside the same task that drew it. */
  take(frame: HTMLCanvasElement): void;
}

interface Photo {
  shape: ShapeId;
  caption: boolean;
  /** Set while a picture is being taken. Time stands still for as long. */
  job: Job | null;
}
export const usePhoto = create<Photo>()(() => ({ shape: 'full', caption: true, job: null }));
