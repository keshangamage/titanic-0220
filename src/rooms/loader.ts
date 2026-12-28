import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import type { Evidence } from '../data/types';
import { createRoomUniforms, dressRoom, type RoomUniforms } from './materials';
import { setRoomStatus, useRooms } from './store';
import type { RoomData, RoomId } from './types';
import { createWalk, type Walk } from './walk';
import { usePrefs } from '../state/store';

/** What the visitor reads about one thing. `src/data/rooms/<id>-notes.json`. */
export interface Note {
  id: string;
  title: string;
  body: string;
  evidence: Evidence;
  caveat?: string;
  sources: { title: string; institution: string; url: string; supports: string }[];
}

export interface RoomAsset {
  id: RoomId;
  data: RoomData;
  notes: Note[];
  walk: Walk;
  model: THREE.Object3D;
  /** Fixed, solid meshes: what a tap can land on and what hides a marker. */
  solid: THREE.Mesh[];
  uniforms: RoomUniforms;
}

const json = import.meta.glob<{ default: unknown }>('../data/rooms/*.json');
const url = (p: string) => `${import.meta.env.BASE_URL}assets/rooms/${p}`;

const loaded = new Map<RoomId, RoomAsset>();
const waiting = new Map<RoomId, Promise<RoomAsset>>();
export const roomAsset = (id: RoomId): RoomAsset | undefined => loaded.get(id);

async function read<T>(file: string): Promise<T> {
  const get = json[`../data/rooms/${file}.json`];
  if (!get) throw new Error(`${file}.json is missing`);
  return (await get()).default as T;
}

/**
 * Fetches a room the first time it is wanted. The scene then warms it up and
 * marks it ready, so walking in never stutters.
 */
export function loadRoom(id: RoomId): Promise<RoomAsset> {
  const old = waiting.get(id);
  if (old) return old;
  setRoomStatus(id, 'loading');
  const gltf = new GLTFLoader();
  gltf.setMeshoptDecoder(MeshoptDecoder);
  const half = usePrefs.getState().resolvedQuality === 'low' ? '-half' : '';
  const map = (kind: string) =>
    new THREE.TextureLoader().loadAsync(url(`${id}-${kind}${half}.webp`)).then((t) => {
      t.colorSpace = THREE.NoColorSpace;
      t.flipY = false;
      t.anisotropy = 4;
      return t;
    });
  const job = Promise.all([read<RoomData>(id), read<Note[]>(`${id}-notes`), gltf.loadAsync(url(`${id}.glb`)), map('light'), map('mask')])
    .then(([data, notes, g, light, mask]) => {
      const uniforms = createRoomUniforms(data, light, mask);
      const model = g.scene as THREE.Object3D;
      const solid = dressRoom(model, uniforms);
      const asset: RoomAsset = { id, data, notes, walk: createWalk(data), model, solid, uniforms };
      loaded.set(id, asset);
      return asset;
    })
    .catch((e: unknown) => {
      waiting.delete(id);
      setRoomStatus(id, 'failed');
      throw e;
    });
  waiting.set(id, job);
  return job;
}

/** Lets a pointer resting on a button start the download early. */
export const hintRoom = (id: RoomId) => {
  if (useRooms.getState().status[id] === 'idle') void loadRoom(id).catch(() => {});
};
