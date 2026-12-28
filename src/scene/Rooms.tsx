import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { MORSE } from '../audio/keying';
import { signalAt } from '../data/wireless';
import { cameraShared } from '../cameras/shared';
import { usePrefs } from '../state/store';
import { ROOM_INFO, roomWater } from '../rooms/info';
import { loadRoom, type RoomAsset } from '../rooms/loader';
import { createWaterMaterial, indexSolid } from '../rooms/materials';
import { courseAt, hands, helmAt, orderAt, shipSeconds } from '../rooms/orders';
import { setRoomStatus, useRooms } from '../rooms/store';
import type { RoomId } from '../rooms/types';
import { walker, walkTo } from '../rooms/walker';
import { live } from './live';
import { applyPose } from './Ship';
import { U } from './uniforms';

/** Volts fall towards the end, and the light goes from gold to ember. */
const EMBER = new THREE.Color(1, 0.36, 0.13);
const WHITE = new THREE.Color(1, 1, 1);
/** Indoors the eye gets used to lamplight, so most of its orange is taken back out. */
const BALANCE = new THREE.Color(0.98, 1.46, 2.75);
const STARLIGHT = new THREE.Color(0x8fb4d8);
const SPARK = new THREE.Color(0.62, 0.78, 1);
const LAMP = new THREE.Color(1, 0.74, 0.46);
/** The same as an eye adapted to it sees it on white paint. */
const BALANCED = new THREE.Color(1, 0.8, 0.56);

interface Part {
  node: THREE.Object3D;
  rest: THREE.Quaternion;
  /** Turn about the node's own z, radians anticlockwise as the viewer sees it. */
  angle(t: number): number;
}

/** A room once it is in the scene: its moving parts, its water and the light on it. */
interface Live {
  asset: RoomAsset;
  root: THREE.Group;
  parts: Part[];
  key: THREE.Object3D | null;
  spark: THREE.Object3D | null;
  water: THREE.Mesh;
  /** Shows where a tap has sent the visitor. */
  ring: THREE.Mesh;
  halo: THREE.Points;
}

const DEG = Math.PI / 180;
const Z = new THREE.Vector3(0, 0, 1);
const q = new THREE.Quaternion();
const hue = new THREE.Color();
const ray = new THREE.Raycaster();
const eye = new THREE.Vector3();
const v = new THREE.Vector3();
const dir = new THREE.Vector3();

function findParts(asset: RoomAsset): Part[] {
  const out: Part[] = [];
  asset.model.traverse((node) => {
    const add = (angle: Part['angle']) => out.push({ node, rest: node.quaternion.clone(), angle });
    const clock = /^clock_(gmt_|ny_)?\w+_(hour|minute)$/.exec(node.name);
    if (clock) add((t) => -hands(shipSeconds(t) + ZONES[clock[1] ?? ''])[clock[2] === 'hour' ? 0 : 1]);
    const bell = /^telegraph_(\w+)_(handle|pointer)$/.exec(node.name);
    const dial = bell && asset.data.telegraphs?.[bell[1]];
    if (dial) add((t) => -orderAt(t, dial, bell[2] === 'pointer', /emerg/.test(bell[1])) * DEG);
    if (/^wheel_\w+$/.test(node.name)) add((t) => -helmAt(t) * 2 * Math.PI);
    if (/^compass_\w+$/.test(node.name)) add((t) => courseAt(t));
    // The magnetic detector's clockwork drew its band of wire along at about 8 cm a second.
    if (/^turn_\w+$/.test(node.name)) add(() => live.wall * (/detector/.test(node.name) ? 1.45 : 0.35));
  });
  return out;
}
/** What to add to the ship's clocks that night, in seconds, for Greenwich and for New York. */
const ZONES: Record<string, number> = { '': 0, gmt_: (2 * 60 + 58) * 60, ny_: 86400 - (2 * 60 + 2) * 60 };

const HALO_VERT = /* glsl */ `
  attribute float aSize; attribute float aSecond; uniform float uScale; varying float vSecond; varying float vFade;
  void main(){ vec4 p = modelViewMatrix * vec4(position, 1.); vSecond = aSecond; vFade = clamp((-p.z - .3) / .9, 0., 1.);
    gl_Position = projectionMatrix * p; gl_PointSize = clamp(aSize * uScale / max(-p.z, .2), 2., 420.); }`;
const HALO_FRAG = /* glsl */ `
  uniform vec3 uGlow; uniform vec3 uGlowB; varying float vSecond; varying float vFade;
  void main(){ float r = length(gl_PointCoord - .5) * 2.; float g = pow(max(1. - r, 0.), 3.);
    gl_FragColor = vec4((vSecond > .5 ? uGlowB : uGlow) * vec3(1., .74, .46) * g * .20 * vFade, 1.); }`;

/** A soft bloom round each bare lamp, so it reads as light and not as a white shape. */
function halos(asset: RoomAsset, scale: { value: number }): THREE.Points {
  const g = new THREE.BufferGeometry();
  const { lamps } = asset.data;
  g.setAttribute('position', new THREE.Float32BufferAttribute(lamps.flatMap((l) => [...l.at]), 3));
  g.setAttribute('aSize', new THREE.Float32BufferAttribute(lamps.map((l) => Math.min(0.9, 0.25 + l.r * 4)), 1));
  g.setAttribute('aSecond', new THREE.Float32BufferAttribute(lamps.map((l) => (l.second ? 1 : 0)), 1));
  const p = new THREE.Points(
    g,
    new THREE.ShaderMaterial({
      name: 'room-halo', vertexShader: HALO_VERT, fragmentShader: HALO_FRAG, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uScale: scale, uGlow: asset.uniforms.uGlow, uGlowB: asset.uniforms.uGlowB },
    }),
  );
  p.renderOrder = 5;
  return p;
}

/** How far the eye has settled on one dark thing, 0–1. */
let peer = 0;

/** Sets the lamps for one moment. */
function light(asset: RoomAsset) {
  const s = live.state;
  const u = asset.uniforms;
  const info = ROOM_INFO[asset.id];
  const a = U.uAssist.value;
  const on = s.lights.bow;
  // The eye makes up for some of the loss, but not all of it.
  const level = on ** 0.8;
  // With the power gone nothing at all would be seen in here. A trace of light keeps the shapes, and the caption says so.
  const dark = info.enclosed ? 1 - THREE.MathUtils.smoothstep(on, 0, 0.2) : 0;
  hue.copy(WHITE).lerp(EMBER, s.lights.redness * 0.8);
  u.uMain.value.copy(hue).multiply(BALANCE).multiplyScalar(info.gain * level);
  u.uGlow.value.copy(hue).multiplyScalar(on);
  // The bridge was stored with its own lamps lit. By night its brass shows the same shapes in starlight.
  if (asset.id === 'bridge') u.uShine.value.copy(BALANCED).multiplyScalar(a * on).add(hue.copy(STARLIGHT).multiplyScalar(0.5 + peer * 0.5));
  else u.uShine.value.copy(hue).multiplyScalar(level).add(hue.copy(STARLIGHT).multiplyScalar(dark * 0.35));
  const spark = asset.id === 'wireless' ? MORSE.level * on * signalAt(s.t) : 0;
  if (asset.id === 'wireless') u.uSecond.value.copy(SPARK).multiplyScalar(info.second * spark);
  else if (asset.id === 'bridge') u.uSecond.value.copy(BALANCED).multiplyScalar(info.second * a * on);
  else u.uSecond.value.copy(u.uGlow.value).multiplyScalar(info.second);
  u.uGlowB.value.copy(asset.id === 'wireless' ? SPARK : LAMP).multiplyScalar(asset.id === 'wireless' ? spark : asset.id === 'bridge' ? a * on : on);
  // On the bridge starlight is all there is to see by. Eyes used to the dark make out shapes in it,
  // and more of them when they rest on one thing.
  const rest = asset.id === 'bridge' && useRooms.getState().thing !== null && !a ? 1 : 0;
  peer += (rest - peer) * (1 - Math.exp(-live.dt * 1.5));
  u.uSky.value.copy(STARLIGHT).multiplyScalar(0.14 + a * 0.03 + peer * 0.14).add(U.uFlash.value);
  u.uFill.value.copy(STARLIGHT).multiplyScalar(info.enclosed ? 0.006 + dark * 0.085 + a * 0.07 : 0.05);
  u.uWater.value = roomWater(asset.id, s);
}

/**
 * The rooms one can walk through. Each is fetched on first use, warmed up out of
 * sight, and drawn only while the visitor is in it.
 */
export function Rooms() {
  const { gl, camera, scene, size } = useThree();
  const status = useRooms((s) => s.status);
  const [rooms, setRooms] = useState<Partial<Record<RoomId, Live>>>({});
  const scale = useMemo(() => ({ value: 600 }), []);

  const begun = useRef(new Set<RoomId>());

  useEffect(() => {
    for (const id of Object.keys(status) as RoomId[]) {
      if (status[id] !== 'loading' || begun.current.has(id)) continue;
      begun.current.add(id);
      loadRoom(id)
        .then(async (asset) => {
          const room = build(asset, scale);
          await warm(gl, camera, scene, room);
          setRooms((r) => ({ ...r, [id]: room }));
          setRoomStatus(id, 'ready');
        })
        .catch((e: unknown) => {
          console.warn(`The ${id} could not be loaded.`, e);
          setRoomStatus(id, 'failed');
          begun.current.delete(id);
        });
    }
  }, [status, gl, camera, scene, scale]);

  useFrame(() => {
    const { shown } = useRooms.getState();
    const cam = camera as THREE.PerspectiveCamera;
    scale.value = (size.height * gl.getPixelRatio()) / (2 * Math.tan((cam.fov * DEG) / 2));
    U.uHideN.value = 0;
    for (const r of Object.values(rooms)) {
      const on = r.asset.id === shown;
      r.root.visible = on;
      r.water.visible = false;
      if (!on) continue;
      const s = live.state;
      applyPose(r.root, s.bow);
      r.root.updateMatrixWorld(true);
      const u = r.asset.uniforms;
      u.uRoomInv.value.copy(r.root.matrixWorld).invert();
      light(r.asset);
      for (const p of r.parts) p.node.quaternion.copy(p.rest).multiply(q.setFromAxisAngle(Z, p.angle(s.t)));
      if (r.spark) r.spark.visible = MORSE.level > 0.05;
      if (r.key) r.key.rotation.z = MORSE.level * -0.03;
      const end = walker.path?.at(-1);
      r.ring.visible = Boolean(end) && !walker.end;
      if (end && r.ring.visible) {
        r.ring.position.set(end[0], end[1] + 0.012, end[2]);
        const left = Math.hypot(end[0] - walker.pos[0], end[2] - walker.pos[2]);
        r.ring.scale.setScalar(0.8 + 0.2 * Math.min(1, left));
        (r.ring.material as THREE.MeshBasicMaterial).opacity = Math.min(0.8, left * 0.7);
      }
      const top = ROOM_INFO[r.asset.id];
      if (top.over !== null && u.uWater.value > -900) {
        // Level with the sea, whatever the floor is doing.
        r.water.visible = true;
        r.water.position.set(cam.position.x, u.uWater.value, cam.position.z);
      }
      const hide = r.asset.data.hide ?? [];
      U.uHideN.value = Math.min(hide.length, U.uHideMin.value.length);
      hide.slice(0, U.uHideMin.value.length).forEach((b, i) => {
        U.uHideMin.value[i].set(Math.min(...b[0]), Math.min(...b[1]), Math.min(...b[2]));
        U.uHideMax.value[i].set(Math.max(...b[0]), Math.max(...b[1]), Math.max(...b[2]));
      });
      markers(r.asset, r.root, cam, size.width, size.height);
    }
  }, -2);

  // A tap on the picture walks there.
  useEffect(() => {
    cameraShared.roomTap = (x, y) => {
      const asset = walker.asset;
      const room = asset && rooms[asset.id];
      if (!asset || !room) return;
      ray.setFromCamera(new THREE.Vector2((x / size.width) * 2 - 1, 1 - (y / size.height) * 2), camera);
      ray.far = 60;
      ray.firstHitOnly = true;
      const hit = ray.intersectObjects(asset.solid, false)[0];
      const p = hit ? hit.point : ray.ray.at(6, v);
      room.root.worldToLocal(p);
      // From a wall or a table, down to the floor at its foot.
      const to = asset.walk.nearest([p.x, p.y, p.z], walker.dry ?? undefined);
      if (to && walkTo(to, null, usePrefs.getState().reducedMotion)) useRooms.setState({ thing: null });
    };
    return () => {
      cameraShared.roomTap = null;
    };
  }, [rooms, camera, size]);

  return (
    <>
      {Object.values(rooms).map((r) => (
        <group key={r.asset.id}>
          <primitive object={r.root} />
          <primitive object={r.water} />
        </group>
      ))}
    </>
  );
}

function build(asset: RoomAsset, scale: { value: number }): Live {
  const root = new THREE.Group();
  root.add(asset.model);
  const halo = halos(asset, scale);
  root.add(halo);
  root.traverse((o) => (o.frustumCulled = false));
  const water = new THREE.Mesh(new THREE.PlaneGeometry(90, 90).rotateX(-Math.PI / 2), createWaterMaterial(asset.uniforms));
  water.frustumCulled = false;
  water.renderOrder = 4;
  water.visible = false;
  root.visible = false;
  const ring = new THREE.Mesh(
    new THREE.RingGeometry(0.17, 0.2, 48).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: 0xc9a96f, transparent: true, depthWrite: false, side: THREE.DoubleSide }),
  );
  ring.visible = false;
  root.add(ring);
  return { ring, asset, root, parts: findParts(asset), key: asset.model.getObjectByName('key_arm') ?? null, spark: asset.model.getObjectByName('spark') ?? null, water, halo };
}

/** Stores the room's reflections, compiles its shaders and builds its search trees, all before it is shown. */
async function warm(gl: THREE.WebGLRenderer, camera: THREE.Camera, scene: THREE.Scene, room: Live) {
  const { asset, root, water } = room;
  const u = asset.uniforms;
  const pmrem = new THREE.PMREMGenerator(gl);
  const studio = new THREE.Scene();
  const mats = new Set<THREE.MeshStandardMaterial>([water.material as THREE.MeshStandardMaterial]);
  root.traverse((o) => {
    if (o instanceof THREE.Mesh && o.material instanceof THREE.MeshStandardMaterial) mats.add(o.material);
  });
  // A black stand-in first, so every shader is built once, with reflections in it.
  const black = pmrem.fromScene(studio, 0, 0.1, 10, { size: usePrefs.getState().resolvedQuality === 'high' ? 512 : 256 });
  for (const m of mats) m.envMap = black.texture;
  // Seen from the middle of the room with every lamp burning; the shader scales it from there.
  const info = ROOM_INFO[asset.id];
  u.uMain.value.copy(BALANCE).multiplyScalar(info.gain);
  u.uGlow.value.setScalar(1);
  const both = asset.id !== 'wireless';
  u.uSecond.value.setScalar(both ? info.second : 0);
  u.uGlowB.value.setScalar(both ? 1 : 0);
  if (!info.enclosed) studio.background = hue.copy(STARLIGHT).multiplyScalar(0.3).clone();
  u.uFill.value.setScalar(0.004);
  u.uShine.value.setScalar(0);
  root.position.set(0, 0, 0);
  root.rotation.set(0, 0, 0);
  root.visible = true;
  studio.add(root);
  studio.updateMatrixWorld(true);
  const { start, eye: height } = asset.data;
  const from = info.enclosed ? new THREE.Vector3(...middle(asset)) : new THREE.Vector3(start.x - 1.2, start.y + height, start.z);
  const was = gl.getRenderTarget();
  const env = pmrem.fromScene(studio, 0, 0.03, 80, { size: usePrefs.getState().resolvedQuality === 'high' ? 512 : 256, position: from });
  gl.setRenderTarget(was);
  for (const m of mats) m.envMap = env.texture;
  studio.remove(root);
  black.dispose();
  pmrem.dispose();

  // Built for the target the picture is really drawn into.
  const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType });
  const all = new THREE.Group();
  all.add(root, water);
  water.visible = true;
  gl.setRenderTarget(target);
  await gl.compileAsync(all, camera, scene);
  gl.setRenderTarget(was);
  target.dispose();
  water.visible = false;
  root.visible = false;
  all.remove(root, water);
  for (const m of asset.solid) {
    indexSolid([m]);
    await new Promise((done) => setTimeout(done));
  }
}

const middle = (asset: RoomAsset): [number, number, number] => {
  const { start, eye: h } = asset.data;
  const b = asset.data.bounds[0];
  const c = (r: [number, number]) => (r[0] + r[1]) / 2;
  const p = asset.walk.nearest([c(b[0]), start.y, c(b[2])]) ?? [start.x, start.y, start.z];
  return [p[0], p[1] + h, p[2]];
};

let turn = 0;
const hidden = new Map<string, boolean>();
/** The part of the picture between the bars at top and bottom, pixels. Measured now and then: it only changes with the window. */
const clear = { top: 0, bottom: Infinity, wait: 0 };
function measureBars() {
  if (clear.wait-- > 0) return;
  clear.wait = 30;
  clear.top = document.querySelector('.top')?.getBoundingClientRect().bottom ?? 0;
  clear.bottom = document.querySelector('.dock__row')?.getBoundingClientRect().top ?? Infinity;
}

/** Width of each marker's name, pixels. */
const widths = new WeakMap<Element, number>();
interface Named {
  el: HTMLElement;
  x: number;
  y: number;
  far: number;
}
const named: Named[] = [];
const taken: [x0: number, x1: number, y: number][] = [];

/** Writes the names of what is near beside its ring: on the side with room, and nearest first where two would overlap. */
function names(w: number) {
  taken.length = 0;
  named.sort((a, b) => a.far - b.far);
  for (const { el, x, y } of named) {
    let wide = widths.get(el);
    if (!wide || clear.wait === 30) widths.set(el, (wide = (el.lastElementChild as HTMLElement).offsetWidth));
    const fits = (left: boolean) => {
      const x0 = left ? x - 14 - wide : x + 14;
      const ok = x0 > 4 && x0 + wide < w - 4 && !taken.some((b) => x0 < b[1] + 4 && x0 + wide > b[0] - 4 && Math.abs(y - b[2]) < 30);
      if (ok) taken.push([x0, x0 + wide, y]);
      return ok;
    };
    const was = el.hasAttribute('data-left');
    const side = fits(was) ? was : fits(!was) ? !was : null;
    el.toggleAttribute('data-near', side !== null);
    // With no room on either side the name waits for the pointer, on the side that shows more of it.
    el.toggleAttribute('data-left', side ?? x > w / 2);
  }
}

/** Moves the markers in the page to where their things are in the picture, and hides those behind walls. */
function markers(asset: RoomAsset, root: THREE.Object3D, cam: THREE.PerspectiveCamera, w: number, h: number) {
  const box = cameraShared.markers;
  if (!box) return;
  const list = [...box.children] as HTMLElement[];
  measureBars();
  named.length = 0;
  eye.copy(cam.position);
  turn = (turn + 1) % Math.max(1, list.length);
  list.forEach((el, i) => {
    const id = el.dataset.id!;
    const thing = asset.data.things.find((x) => x.id === id) ?? asset.data.exits?.find((x) => x.id === id);
    if (!thing) return;
    v.set(thing.at[0], thing.at[1], thing.at[2]).applyMatrix4(root.matrixWorld);
    const far = v.distanceTo(eye);
    if (i === turn) {
      dir.copy(v).sub(eye).normalize();
      ray.set(eye, dir);
      ray.far = Math.max(0.1, far - thing.r - 0.12);
      ray.firstHitOnly = true;
      hidden.set(asset.id + id, ray.intersectObjects(asset.solid, false).length > 0);
    }
    v.project(cam);
    const x = ((v.x + 1) / 2) * w;
    const y = ((1 - v.y) / 2) * h;
    const seen = v.z < 1 && x > 4 && x < w - 4 && y > clear.top && y < clear.bottom - 8 && far < 16 && !hidden.get(asset.id + id);
    el.style.visibility = seen ? 'visible' : 'hidden';
    if (!seen) return;
    // The picture may be slid aside for a panel; project() already knows.
    el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    if (far < 3.4) named.push({ el, x, y, far });
    else el.removeAttribute('data-near');
  });
  names(w);
}
