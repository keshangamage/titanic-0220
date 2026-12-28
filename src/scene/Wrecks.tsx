import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { cameraShared } from '../cameras/shared';
import { useRooms } from '../rooms/store';
import type { RoomId } from '../rooms/types';
import { walker } from '../rooms/walker';
import type { Vec3 } from '../simulation/types';
import { usePrefs, useView, type ResolvedQuality } from '../state/store';
import { loadWreck, setWreckStatus, type WreckAsset } from '../wreck/loader';
import { glideTo } from '../wreck/diver';
import { strew } from '../wreck/field';
import { createDotMaterial, createShadeMaterial, createWreckMaterials, createWreckUniforms, makeGrit, type DotUniforms, type WreckUniforms } from '../wreck/material';
import { dotsAt, fallAt, linesAt, passage, poseAt } from '../wreck/passage';
import { live } from './live';
import { markers } from './markers';
import { applyPose } from './Ship';
import { U } from './uniforms';

const DEG = Math.PI / 180;
const SNOW = 2600;
/** Points of light on the way between then and now. */
const DOTS = 64000;

/** Shadows, in texels a side: of the lamp in hand, and of the one above. */
const SHADE: Record<ResolvedQuality, [number, number]> = { high: [1024, 2048], medium: [768, 1536], low: [512, 1024] };

interface Lamp {
  camera: THREE.PerspectiveCamera;
  target: THREE.WebGLRenderTarget;
  mesh: THREE.Mesh;
  scene: THREE.Scene;
  vp: THREE.Matrix4;
}

/** A room of the wreck once it is in the scene. */
interface Live {
  asset: WreckAsset;
  root: THREE.Group;
  /** Everything but the outline, which is also seen on the way there. */
  solid: THREE.Group;
  dots: THREE.Points;
  lines: THREE.LineSegments;
  dotU: DotUniforms;
  u: WreckUniforms;
  lamp: Lamp;
  high: Lamp;
  /** The lamp above has been drawn for once; it only moves where there is power to spare. */
  still: boolean;
  /** How far the lamp in hand is turned up. */
  power: number;
  /** The thing whose old place is drawn. */
  stood: string | null;
}

/** Where one feels ahead to see how near things are: right and up of the middle. */
const LOOKS = [[0, 0], [-0.4, -0.1], [0.4, -0.1], [0, -0.35], [0, 0.2]] as const;

const v = new THREE.Vector3();
const inv = new THREE.Matrix4();
const right = new THREE.Vector3();
const up = new THREE.Vector3();
const ahead = new THREE.Vector3();
const ray = new THREE.Raycaster();

function makeLamp(geometry: THREE.BufferGeometry, local: { value: THREE.Matrix4 }, size: number, fov: number, near: number, far: number): Lamp {
  const depth = new THREE.DepthTexture(size, size, THREE.UnsignedIntType);
  depth.compareFunction = THREE.LessEqualCompare;
  depth.minFilter = depth.magFilter = THREE.LinearFilter;
  const target = new THREE.WebGLRenderTarget(size, size, { depthTexture: depth, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const mesh = new THREE.Mesh(geometry, createShadeMaterial(local));
  mesh.frustumCulled = false;
  const scene = new THREE.Scene();
  scene.add(mesh);
  const vp = (mesh.material as THREE.ShaderMaterial).uniforms.uVP.value as THREE.Matrix4;
  return { camera: new THREE.PerspectiveCamera(fov, 1, near, far), target, mesh, scene, vp };
}

/** Draws what a lamp can see, for its shadows. Everything is in the frame of the ship. */
function shade(gl: THREE.WebGLRenderer, lamp: Lamp, at: THREE.Vector3, dir: THREE.Vector3) {
  const { camera, target, scene, vp } = lamp;
  camera.position.copy(at);
  camera.up.set(Math.abs(dir.y) > 0.95 ? 1 : 0, Math.abs(dir.y) > 0.95 ? 0 : 1, 0);
  camera.lookAt(v.copy(at).add(dir));
  camera.updateMatrixWorld(true);
  vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  const was = gl.getRenderTarget();
  gl.setRenderTarget(target);
  gl.clear(false, true, false);
  gl.render(scene, camera);
  gl.setRenderTarget(was);
}

function build(asset: WreckAsset, scale: { value: number }, grit: THREE.Texture, quality: ResolvedQuality): Live {
  const u = createWreckUniforms(asset.data, grit, U.uAssist);
  const { geometry } = asset.mesh;
  u.uLocal.value.copy(asset.mesh.matrixWorld);
  const m = createWreckMaterials(u, scale, quality);
  const root = new THREE.Group();
  const solid = new THREE.Group();
  const at = (mesh: THREE.Object3D) => {
    mesh.matrixAutoUpdate = false;
    mesh.matrix.copy(u.uLocal.value);
    return mesh;
  };
  const first = at(new THREE.Mesh(geometry, m.depth));
  first.renderOrder = -2;
  const wreck = at(new THREE.Mesh(geometry, m.solid));
  wreck.renderOrder = -1;
  // The water behind everything: a shell round the eye, moved along with it.
  const water = new THREE.Mesh(new THREE.SphereGeometry(60, 24, 16), m.water);
  water.name = 'water';
  water.renderOrder = 1;
  const snow = new THREE.Points(snowGeometry(quality === 'low' ? SNOW / 2 : SNOW), m.snow);
  snow.renderOrder = 3;
  solid.add(first, wreck, water, snow);

  const { outline } = asset;
  const place = (data: Uint16Array) => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('aAt', new THREE.BufferAttribute(data, 4, true));
    // three asks for positions even where the shader has its own.
    g.setAttribute('position', g.getAttribute('aAt'));
    return g;
  };
  const dot = createDotMaterial(new THREE.Vector3(...outline.from), new THREE.Vector3(...outline.to), scale);
  const dots = new THREE.Points(place(strew(outline, quality === 'low' ? DOTS * 0.45 : DOTS)), dot.material);
  const lines = new THREE.LineSegments(place(outline.data), dot.lines);
  dots.renderOrder = lines.renderOrder = 4;
  root.add(solid, dots, lines);
  root.traverse((o) => (o.frustumCulled = false));
  root.visible = false;

  const [a, b] = SHADE[quality];
  const { above } = asset.data;
  const span = v.set(...above.to).distanceTo(u.uHigh.value);
  const lamp = makeLamp(geometry, u.uLocal, a, 112, 0.12, 16);
  const high = makeLamp(geometry, u.uLocal, b, above.angle + 1, Math.max(1, span * 0.3), span * 1.35);
  u.uLampVP.value = lamp.vp;
  u.uHighVP.value = high.vp;
  u.uLampMap.value = lamp.target.depthTexture;
  u.uHighMap.value = high.target.depthTexture;
  return { asset, root, solid, dots, lines, dotU: dot.uniforms, u, lamp, high, still: false, power: 1, stood: null };
}

function snowGeometry(n: number) {
  const g = new THREE.BufferGeometry();
  const seed = new Float32Array(n * 4);
  // The same specks for everyone, so that a picture can be taken again.
  let s = 7;
  for (let i = 0; i < seed.length; i++) seed[i] = (s = (s * 16807) % 2147483647) / 2147483647;
  const a = new THREE.BufferAttribute(seed, 4);
  g.setAttribute('aSeed', a);
  g.setAttribute('position', a);
  g.setDrawRange(0, n);
  return g;
}

/** Compiles and uploads it all before it is shown, so that the lamp comes on without a stutter. */
async function warm(gl: THREE.WebGLRenderer, camera: THREE.Camera, scene: THREE.Scene, r: Live) {
  shade(gl, r.high, r.u.uHigh.value, r.u.uHighDir.value);
  shade(gl, r.lamp, r.u.uHigh.value, r.u.uHighDir.value);
  const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType });
  const was = gl.getRenderTarget();
  const all = new THREE.Scene();
  all.add(r.root);
  r.root.visible = true;
  gl.setRenderTarget(target);
  await gl.compileAsync(all, camera, scene);
  gl.render(all, camera);
  gl.setRenderTarget(was);
  r.root.visible = false;
  all.remove(r.root);
  target.dispose();
}

/**
 * The same rooms as they lie at the bottom of the sea. Each is fetched on first
 * use and drawn only while the visitor is there, or on the way.
 */
export function Wrecks() {
  const { gl, camera, scene, size } = useThree();
  const status = useRooms((s) => s.wreck);
  const quality = usePrefs((s) => s.resolvedQuality);
  const [rooms, setRooms] = useState<Partial<Record<RoomId, Live>>>({});
  const scale = useMemo(() => ({ value: 600 }), []);
  const grit = useRef<THREE.WebGLRenderTarget | null>(null);
  const begun = useRef(new Set<RoomId>());

  useEffect(() => {
    for (const id of Object.keys(status) as RoomId[]) {
      if (status[id] !== 'loading' || begun.current.has(id)) continue;
      begun.current.add(id);
      loadWreck(id)
        .then(async (asset) => {
          grit.current ??= makeGrit(gl, usePrefs.getState().resolvedQuality === 'low' ? 512 : 1024);
          const room = build(asset, scale, grit.current.texture, usePrefs.getState().resolvedQuality);
          await warm(gl, camera, scene, room);
          setRooms((r) => ({ ...r, [id]: room }));
          setWreckStatus(id, 'ready');
        })
        .catch((e: unknown) => {
          console.warn(`The wreck of the ${id} could not be loaded.`, e);
          setWreckStatus(id, 'failed');
          begun.current.delete(id);
        });
    }
  }, [status, gl, camera, scene, scale]);

  useFrame(() => {
    const { shown, thing } = useRooms.getState();
    const { outline } = useView.getState();
    const cam = camera as THREE.PerspectiveCamera;
    scale.value = (size.height * gl.getPixelRatio()) / (2 * Math.tan((cam.fov * DEG) / 2));
    const { s } = passage;
    for (const r of Object.values(rooms)) {
      const on = r.asset.id === shown && (live.today || s > 0);
      r.root.visible = on;
      if (!on) continue;
      applyPose(r.root, poseAt(s, live.state.bow));
      r.root.updateMatrixWorld(true);
      inv.copy(r.root.matrixWorld).invert();

      kept += ((outline ? 1 : 0) - kept) * (usePrefs.getState().reducedMotion ? 1 : 1 - Math.exp(-live.dt * 3));
      const { dotU, u } = r;
      dotU.uAmount.value = dotsAt(s);
      dotU.uFall.value = fallAt(s);
      dotU.uDraw.value = linesAt(s, kept) * 0.4;
      // The picture is dimmed as a whole on the way. The points are not.
      dotU.uBoost.value = 1.1 / Math.max(0.004, U.uFade.value);
      dotU.uDeep.value = 0.03;
      dotU.uTime.value = live.wall;
      // What is no longer here is drawn in lines while one looks at its place.
      const stood = (s === 1 && thing && r.asset.notes.things.find((n) => n.id === thing)?.stood) || null;
      if (stood && r.stood !== thing) {
        dotU.uStood.value.forEach((q, i) => (stood[i] ? q.set(...stood[i]) : q.set(0, 0, 0, 0.01)));
        dotU.uStoodOn.value = 0;
        r.stood = thing;
      }
      dotU.uStoodOn.value += ((stood ? (stood[0][3] > 3 ? 0.5 : 1.15) : 0) - dotU.uStoodOn.value) * (usePrefs.getState().reducedMotion ? 1 : 1 - Math.exp(-live.dt * 1.6));
      r.dots.visible = dotU.uAmount.value > 0.01;
      r.lines.visible = Math.max(dotU.uDraw.value, dotU.uStoodOn.value) > 0.004;
      r.solid.visible = live.today;
      if (!live.today) continue;

      u.uInv.value.copy(inv);
      u.uTime.value = live.wall;
      u.uEye.value.copy(cam.position).applyMatrix4(inv);
      right.setFromMatrixColumn(cam.matrixWorld, 0).transformDirection(inv);
      up.setFromMatrixColumn(cam.matrixWorld, 1).transformDirection(inv);
      ahead.setFromMatrixColumn(cam.matrixWorld, 2).negate().transformDirection(inv);
      // The lamp sits above the eye and to one side, or shadows would hide behind the things that cast them.
      // Close to a wall it is drawn in.
      const arm = Math.min(1, Math.max(0.15, (r.asset.field.at(u.uEye.value.toArray() as Vec3) - 0.12) / 0.62));
      u.uLamp.value.copy(u.uEye.value).addScaledVector(up, 0.46 * arm).addScaledVector(right, -0.42 * arm).addScaledVector(ahead, -0.05);
      u.uLampDir.value.copy(ahead).addScaledVector(right, 0.05).addScaledVector(up, -0.09).normalize();
      // Turned down when something is close in front of it, as one would by hand.
      const eye = u.uEye.value.toArray() as Vec3;
      let open = 0;
      for (const [a, b] of LOOKS) {
        v.copy(ahead).addScaledVector(right, a).addScaledVector(up, b).normalize();
        open += r.asset.field.reach(eye, [v.x, v.y, v.z], 3.6, 0.08) / LOOKS.length;
      }
      const want = 0.24 + 0.76 * Math.min(1, Math.max(0, (open - 0.4) / 2.8)) ** 1.15;
      const now = s < 1 || usePrefs.getState().reducedMotion;
      r.power += (want - r.power) * (now ? 1 : 1 - Math.exp(-live.dt * 2.2));
      u.uLampOn.value = r.power;
      shade(gl, r.lamp, u.uLamp.value, u.uLampDir.value);
      const { above } = r.asset.data;
      const fine = usePrefs.getState().resolvedQuality === 'high' && !usePrefs.getState().reducedMotion;
      if (fine || !r.still) {
        // It holds its place in the current as well as such a thing can.
        const t = live.wall;
        if (fine) u.uHigh.value.set(above.at[0] + Math.sin(t * 0.09) * 0.8, above.at[1], above.at[2] + Math.sin(t * 0.07 + 1) * 0.8);
        u.uHighDir.value.set(...above.to).sub(u.uHigh.value).normalize();
        shade(gl, r.high, u.uHigh.value, u.uHighDir.value);
        r.still = true;
      }
      const water = r.solid.children[2];
      water.position.copy(u.uEye.value);
      water.updateMatrixWorld(true);

      const { field, data } = r.asset;
      markers(`${r.asset.id}*`, data.things, r.root, cam, size.width, size.height, (from, at, near) => {
        const a = v.copy(from).applyMatrix4(inv).toArray() as Vec3;
        const b = ahead.copy(at).applyMatrix4(inv).sub(v);
        const far = b.length() - near - 0.25;
        b.normalize();
        return far > 0 && field.reach(a, [b.x, b.y, b.z], far, 0.07) < far;
      }, 13);
    }
  }, -2);

  // A tap on the picture goes there.
  useEffect(() => {
    cameraShared.wreckTap = (x, y) => {
      const { wreck } = walker;
      const room = wreck && rooms[wreck.id];
      if (!wreck || !room) return;
      ray.setFromCamera(new THREE.Vector2((x / size.width) * 2 - 1, 1 - (y / size.height) * 2), camera);
      const from = room.root.worldToLocal(ray.ray.origin.clone()).toArray() as Vec3;
      const d = ray.ray.direction.clone().transformDirection(room.root.matrixWorld.clone().invert());
      // Short of what is there, so that one can look at it.
      const far = Math.max(0.4, wreck.field.reach(from, [d.x, d.y, d.z], 9, 0.1) - 0.9);
      if (glideTo([from[0] + d.x * far, from[1] + d.y * far, from[2] + d.z * far], null, usePrefs.getState().reducedMotion)) useRooms.setState({ thing: null });
    };
    return () => {
      cameraShared.wreckTap = null;
    };
  }, [rooms, camera, size]);

  // A new level of detail is a new set of shaders.
  useEffect(() => {
    for (const r of Object.values(rooms))
      r.solid.traverse((o) => {
        if (o instanceof THREE.Mesh || o instanceof THREE.Points) {
          const m = o.material as THREE.ShaderMaterial;
          if (!m.defines?.STEPS) return;
          const now = createWreckMaterials(r.u, scale, quality);
          Object.assign(m.defines, now.solid.defines);
          m.needsUpdate = true;
        }
      });
  }, [quality, rooms, scale]);

  return (
    <>
      {Object.values(rooms).map((r) => (
        <primitive key={r.asset.id} object={r.root} />
      ))}
    </>
  );
}

let kept = 0;
