import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { useRooms, type RoomStatus } from '../rooms/store';
import type { RoomId } from '../rooms/types';
import { unpack, type Field, type Outline } from './field';
import type { WreckData, WreckNotes } from './types';

export interface WreckAsset {
  id: RoomId;
  data: WreckData;
  notes: WreckNotes;
  field: Field;
  outline: Outline;
  mesh: THREE.Mesh;
}

const json = import.meta.glob<{ default: unknown }>('../data/rooms/*-wreck*.json');
const url = (p: string) => `${import.meta.env.BASE_URL}assets/rooms/${p}`;

const loaded = new Map<RoomId, WreckAsset>();
const waiting = new Map<RoomId, Promise<WreckAsset>>();
export const wreckAsset = (id: RoomId): WreckAsset | undefined => loaded.get(id);

async function read<T>(file: string): Promise<T> {
  const get = json[`../data/rooms/${file}.json`];
  if (!get) throw new Error(`${file}.json is missing`);
  return (await get()).default as T;
}

async function bytes(file: string): Promise<ArrayBuffer> {
  const r = await fetch(url(file));
  if (!r.ok) throw new Error(`${file}: ${r.status}`);
  return r.arrayBuffer();
}

export const setWreckStatus = (id: RoomId, s: RoomStatus) => useRooms.setState((r) => ({ wreck: { ...r.wreck, [id]: s } }));

/** Fetches the wreck of a room the first time it is wanted. The scene warms it up and marks it ready. */
export function loadWreck(id: RoomId): Promise<WreckAsset> {
  const old = waiting.get(id);
  if (old) return old;
  setWreckStatus(id, 'loading');
  const gltf = new GLTFLoader();
  gltf.setMeshoptDecoder(MeshoptDecoder);
  const job = Promise.all([read<WreckData>(`${id}-wreck`), read<WreckNotes>(`${id}-wreck-notes`), gltf.loadAsync(url(`${id}-wreck.glb`)), bytes(`${id}-wreck.bin`)])
    .then(([data, notes, g, bin]) => {
      let mesh: THREE.Mesh | null = null;
      g.scene.updateMatrixWorld(true);
      g.scene.traverse((o) => {
        if (o instanceof THREE.Mesh) mesh ??= o;
      });
      if (!mesh) throw new Error('nothing in the file');
      const asset: WreckAsset = { id, data, notes, mesh, ...unpack(bin) };
      loaded.set(id, asset);
      return asset;
    })
    .catch((e: unknown) => {
      waiting.delete(id);
      setWreckStatus(id, 'failed');
      throw e;
    });
  waiting.set(id, job);
  return job;
}

/** Starts the download early, when a pointer rests on the way there. */
export const hintWreck = (id: RoomId) => {
  if (useRooms.getState().wreck[id] === 'idle') void loadWreck(id).catch(() => {});
};
