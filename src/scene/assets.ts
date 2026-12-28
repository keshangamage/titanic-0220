import { createContext, useContext } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { hullData, loadHullTexture } from './hullTexture';
import { HULL_TABLE } from '../data/ship';
import { setShipLightMap } from './shipMaterials';

export interface Assets {
  ship: THREE.Object3D;
  interior: THREE.Object3D | null;
  /** True when ship.glb could not be read and a plain lofted hull stands in. */
  fallback: boolean;
}

export const AssetContext = createContext<Assets | null>(null);
export function useAssets(): Assets {
  const a = useContext(AssetContext);
  if (!a) throw new Error('Assets are not loaded');
  return a;
}

const url = (p: string) => `${import.meta.env.BASE_URL}assets/${p}`;

/**
 * Loads everything the scene needs, reporting real progress. The app never
 * depends on the network beyond its own static files.
 */
export async function loadAssets(onProgress: (fraction: number) => void): Promise<Assets> {
  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const part = { hull: 0, ship: 0, interior: 0, light: 0 };
  const weight = { hull: 0.03, ship: 0.6, interior: 0.27, light: 0.1 };
  const report = () =>
    onProgress((Object.keys(part) as (keyof typeof part)[]).reduce((s, k) => s + part[k] * weight[k], 0));
  const glb = (file: string, key: 'ship' | 'interior') =>
    loader
      .loadAsync(url(file), (e) => {
        if (e.total > 0) part[key] = Math.min(1, e.loaded / e.total);
        report();
      })
      .then((g) => {
        part[key] = 1;
        report();
        return g.scene as THREE.Object3D;
      });

  const hull = loadHullTexture().then(() => {
    part.hull = 1;
    report();
  });
  const light = new THREE.TextureLoader()
    .loadAsync(url('ship-light.webp'))
    .then((t) => {
      t.colorSpace = THREE.NoColorSpace;
      t.flipY = false;
      t.anisotropy = 4;
      setShipLightMap(t);
    })
    .catch(() => console.warn('ship-light.webp is missing; using flat deck lighting.'))
    .finally(() => {
      part.light = 1;
      report();
    });
  const ship = glb('ship.glb', 'ship').catch((e: unknown) => {
    console.warn('ship.glb could not be read; showing a plain lofted hull.', e);
    return null;
  });
  const interior = glb('interior.glb', 'interior').catch((e: unknown) => {
    console.warn('interior.glb could not be read; the cutaway will show water only.', e);
    return null;
  });

  await Promise.all([hull, light]);
  const [s, i] = await Promise.all([ship, interior]);
  return { ship: s ?? loftFallback(), interior: i, fallback: !s };
}

/** A bare hull lofted from the same lines, so a missing model never blocks. */
function loftFallback(): THREE.Object3D {
  const { nx, ny, x0, x1, y0, y1 } = HULL_TABLE;
  const pos: number[] = [];
  const idx: number[] = [];
  const cols = 200;
  const rows = 60;
  for (const side of [1, -1])
    for (let j = 0; j <= rows; j++)
      for (let i = 0; i <= cols; i++) {
        const u = i / cols;
        const v = (j / rows) * 0.76;
        const b = hullData![Math.min(ny - 1, Math.floor(v * ny)) * nx + Math.min(nx - 1, Math.floor(u * nx))];
        pos.push(x0 + u * (x1 - x0), y0 + v * (y1 - y0), side * b);
      }
  const w = cols + 1;
  for (let k = 0; k < 2; k++)
    for (let j = 0; j < rows; j++)
      for (let i = 0; i < cols; i++) {
        const a = k * w * (rows + 1) + j * w + i;
        idx.push(a, a + 1, a + w, a + 1, a + w + 1, a + w);
      }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  const m = new THREE.MeshBasicMaterial();
  m.name = 'metal_dark';
  const mesh = new THREE.Mesh(g, m);
  const root = new THREE.Group();
  root.add(mesh);
  return root;
}
