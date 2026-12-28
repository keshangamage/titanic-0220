import { useFrame } from '@react-three/fiber';
import { useRef } from 'react';
import { usePhoto } from '../photo/store';

/** Frames to let pass at the finer size, while buffers grow and effects are rebuilt to match. */
const SETTLE = 8;

/** Hands over the finished frame when a picture is asked for. Runs after the effects have drawn it. */
export function Shutter() {
  const settled = useRef(0);
  useFrame(({ gl }) => {
    const { job } = usePhoto.getState();
    if (!job || Math.abs(gl.getPixelRatio() - job.dpr) > 1e-3) {
      settled.current = 0;
      return;
    }
    if (++settled.current < SETTLE) return;
    settled.current = 0;
    job.take(gl.domElement);
  }, 2);
  return null;
}
