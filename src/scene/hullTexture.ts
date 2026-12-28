import * as THREE from 'three';
import { HULL_TABLE } from '../data/ship';
import { U } from './uniforms';

/** Half-breadths in metres, [ny][nx], as exported by tools/blender/hull_lines.py. */
export let hullData: Float32Array | null = null;

export async function loadHullTexture(): Promise<void> {
  const r = await fetch(`${import.meta.env.BASE_URL}assets/hull.bin`);
  if (!r.ok) throw new Error(`hull.bin: ${r.status}`);
  const mm = new Uint16Array(await r.arrayBuffer());
  const { nx, ny } = HULL_TABLE;
  const data = new Float32Array(nx * ny);
  const half = new Uint16Array(nx * ny);
  for (let i = 0; i < data.length; i++) {
    data[i] = mm[i] / 1000;
    half[i] = THREE.DataUtils.toHalfFloat(data[i]);
  }
  hullData = data;
  const t = new THREE.DataTexture(half, nx, ny, THREE.RedFormat, THREE.HalfFloatType);
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  U.uHullTex.value = t;
}
