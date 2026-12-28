import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { COMPARTMENTS } from '../data/compartments';
import { toShip, toWorld } from '../simulation/attitude';
import { clamp, lerp, smoothstep } from '../simulation/keyframes';
import { getSceneState } from '../simulation/sceneState';
import type { SceneState, SectionPose, Vec3 } from '../simulation/types';
import { live } from '../scene/live';
import { U } from '../scene/uniforms';
import { swellHeight } from '../scene/waveTexture';
import { ROOM_INFO, isRoom, roomDry, roomWater } from '../rooms/info';
import { loadRoom, roomAsset } from '../rooms/loader';
import { useRooms } from '../rooms/store';
import type { RoomId } from '../rooms/types';
import { enterRoom, forgetRooms, leaveRoom, placeWalker, updateWalker, walker, walkTo } from '../rooms/walker';
import { enterWreck, glideTo, placeDiver, updateDiver } from '../wreck/diver';
import { loadWreck, wreckAsset } from '../wreck/loader';
import { fadeAt, HALF, passage, poseAt, step } from '../wreck/passage';
import { useClock, usePrefs, useView, type CameraId } from '../state/store';
import { shotAt } from './cinematic';
import { attachInput, createInput } from './input';
import { copyPose, easeInOut, fovFor, lookAt, makePose, type Pose } from './pose';
import { availability, BRIDGE_EYE, cutawayAvailability, LIFEBOAT_ID, NEST_EYE, viewName } from './views';
import { cameraShared } from './shared';

type Mode = CameraId | 'cutaway';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const DEG = Math.PI / 180;
const eul = new THREE.Euler();
const qa = new THREE.Quaternion();
const tmp = V();
const tgt = V();

interface OrbitState {
  az: number;
  el: number;
  dist: number;
  tx: number;
  ty: number;
}

/** Portrait screens pull back and centre on the forward half of the ship. */
const orbitHome = (aspect: number): OrbitState =>
  aspect < 0.8
    ? { az: 34 * DEG, el: 4.4 * DEG, dist: 235, tx: 58, ty: -18 }
    : { az: 33 * DEG, el: 2.8 * DEG, dist: 240, tx: 24, ty: 11 };

function sectionQuat(p: SectionPose, out: THREE.Quaternion): THREE.Quaternion {
  return out.setFromEuler(eul.set(p.roll, p.yaw, p.pitch, 'YXZ'));
}

/**
 * Owns the camera. Every view computes a pose from the shared scene state and
 * the visitor's input; the rig blends between them. It never touches the clock.
 */
export function CameraRig() {
  const { gl, camera, size } = useThree();
  const input = useMemo(createInput, []);
  const aspect = size.width / size.height;

  const st = useRef({
    mode: null as Mode | null,
    shot: -1,
    /** Blend from `from` to the live pose. */
    u: 1,
    dur: 1.8,
    from: makePose(),
    arc: 0,
    pose: makePose(),
    orbit: orbitHome(1.6),
    orbitGoal: orbitHome(1.6),
    orbitTouched: false,
    look: { yaw: 0, pitch: 0, zoom: 1 },
    lookGoal: { yaw: 0, pitch: 0, zoom: 1 },
    cut: { cx: 8, cy: 14, zoom: 1 },
    cutGoal: { cx: 8, cy: 14, zoom: 1 },
    /** The aspect the goal above was set for. */
    shape: NaN,
    sub: { az: 0, dist: 1, el: 0 },
    aside: { x: 0, y: 0 },
    /** How dark the picture is, 0–1, while it changes to or from a room. */
    dark: 0,
    /** Seconds since the visitor was last moved out of the water. */
    rescued: 0,
    /** What is left to make up of the step between where one stood and where one floats. World metres. */
    slip: new THREE.Vector3(),
  });

  useEffect(() => attachInput(gl.domElement, input), [gl, input]);

  useEffect(() => {
    cameraShared.reset = () => {
      const s = st.current;
      Object.assign(s.orbitGoal, orbitHome(aspect));
      s.orbitTouched = false;
      s.lookGoal = { yaw: 0, pitch: 0, zoom: 1 };
      s.cutGoal = cutHome(aspect);
      s.sub = { az: 0, dist: 1, el: 0 };
      if (walker.wreck) {
        enterWreck(walker.wreck, null);
        useRooms.setState({ thing: null });
      } else if (walker.asset) {
        forgetRooms();
        enterRoom(walker.asset, true);
        useRooms.setState({ thing: null });
      }
    };
    cameraShared.orbit = (o) => {
      const g = st.current.orbitGoal;
      if (o.az !== undefined) g.az = o.az * DEG;
      if (o.el !== undefined) g.el = o.el * DEG;
      if (o.dist !== undefined) g.dist = o.dist;
      if (o.tx !== undefined) g.tx = o.tx;
      if (o.ty !== undefined) g.ty = o.ty;
      st.current.orbitTouched = true;
    };
    cameraShared.look = () => facing();
    cameraShared.turnTo = (look) => turnTo(look);
    cameraShared.zoom = (f) => {
      st.current.lookGoal.zoom = f;
    };
    cameraShared.section = (o) => {
      const g = st.current.cutGoal;
      if (o.cx !== undefined) g.cx = o.cx;
      if (o.cy !== undefined) g.cy = o.cy;
      if (o.zoom !== undefined) g.zoom = o.zoom;
    };
    if (!st.current.orbitTouched) {
      Object.assign(st.current.orbitGoal, orbitHome(aspect));
      if (st.current.mode === null) Object.assign(st.current.orbit, orbitHome(aspect));
    }
    // A new shape of window, or of photograph, keeps the part of the hull in view that was chosen.
    const s = st.current;
    const [was, now] = [cutHome(s.shape), cutHome(aspect)];
    const g = s.cutGoal;
    s.cutGoal = Number.isNaN(s.shape) || (g.cx === was.cx && g.cy === was.cy && g.zoom === was.zoom) ? now : { cx: g.cx, cy: g.cy, zoom: g.zoom };
    s.shape = aspect;
  }, [aspect]);

  // If a mount is lost to the sea, explain and move somewhere that still exists.
  // Behind the map nobody is looking, so that waits until the map closes.
  useEffect(() => {
    const check = () => {
      const t = useClock.getState().elapsed;
      if (useView.getState().over === 'map' || useView.getState().today) return;
      // This runs before the next frame, so the drawn state may still be the old one.
      const s = live.state?.t === t ? live.state : getSceneState(t);
      const v = useView.getState();
      if (v.cutaway) {
        const a = cutawayAvailability(s);
        if (!a.ok) {
          v.setCutaway(false);
          const back = useView.getState().camera;
          if (!availability(back, s).ok) v.setCamera('orbit');
          v.notify(a.reason);
        }
        return;
      }
      const a = availability(v.camera, s);
      if (!a.ok) {
        const from = viewName(v.camera);
        v.setCamera('cinematic');
        v.notify(`${a.reason} Moved from ${from} to Cinematic.`);
      }
    };
    const off = [useClock.subscribe((c) => c.elapsed, check), useView.subscribe((v) => v.over, check), useView.subscribe((v) => v.today, check)];
    return () => off.forEach((f) => f());
  }, []);

  useFrame(() => {
    const s = live.state;
    if (!s || live.covered) return;
    const r = st.current;
    const view = useView.getState();
    const { reducedMotion } = usePrefs.getState();
    const dt = Math.min(live.dt, 0.1);
    const mode = throughTheDark(view.cutaway ? 'cutaway' : view.camera, dt, reducedMotion);
    const room = onFoot(mode);
    const k = 1 - Math.exp(-dt * 9);

    const shot = mode === 'cinematic' ? shotAt(s.t).index : -1;
    if (mode !== r.mode || (mode === 'cinematic' && shot !== r.shot)) {
      const first = r.mode === null;
      const cutBetweenShots = mode === r.mode;
      copyPose(r.from, r.pose);
      r.dur = cutBetweenShots ? 3.2 : mode === 'cutaway' || r.mode === 'cutaway' ? 2 : 1.9;
      // Walls lie between a room and everywhere else, so there is no flight to or from one.
      r.u = first || reducedMotion || isRoom(mode) || isRoom(r.mode) ? 1 : 0;
      changeRoom(room);
      if (mode !== r.mode) r.lookGoal = { yaw: 0, pitch: 0, zoom: 1 };
      if (mode === 'orbit' && r.mode === null) Object.assign(r.orbit, r.orbitGoal);
      r.mode = mode;
      r.shot = shot;
      const { arriving } = cameraShared;
      if (arriving?.mode === mode) face(mode, arriving.look);
      // While a linked room loads, the ship is shown from outside. What the link asked for waits.
      if (arriving?.mode !== (view.cutaway ? 'cutaway' : view.camera) || arriving?.mode === mode) cameraShared.arriving = null;
      cameraShared.transitions++;
    }

    readInput(mode);
    if (room) throughTime(room, view.today, s, dt, reducedMotion);
    U.uFade.value *= room ? fadeAt(passage.s) : 1;
    if (live.today) updateDiver(dt, reducedMotion);
    else if (room) walk(room, s, dt, reducedMotion);
    r.look.yaw = lerp(r.look.yaw, r.lookGoal.yaw, k);
    r.look.pitch = lerp(r.look.pitch, r.lookGoal.pitch, k);
    r.look.zoom = lerp(r.look.zoom, r.lookGoal.zoom, k);

    const goal = r.pose;
    compute(mode, s, goal, k, reducedMotion);

    const cam = camera as THREE.PerspectiveCamera;
    if (r.u < 1) {
      r.u = Math.min(1, r.u + dt / r.dur);
      const e = easeInOut(r.u);
      cam.position.lerpVectors(r.from.pos, goal.pos, e);
      // Never fly through the ship: rise over it when the line would cross.
      const crosses = hullCrossing(r.from.pos, goal.pos);
      cam.position.y += Math.sin(Math.PI * e) * crosses;
      cam.quaternion.slerpQuaternions(r.from.quat, goal.quat, e);
      cam.fov = lerp(r.from.fov, goal.fov, e);
      // Interrupted moves continue from what is on screen now.
      if (r.u < 1) {
        r.pose = makePose();
        r.pose.pos.copy(cam.position);
        r.pose.quat.copy(cam.quaternion);
        r.pose.fov = cam.fov;
      }
    } else {
      cam.position.copy(goal.pos);
      cam.quaternion.copy(goal.quat);
      cam.fov = goal.fov;
    }
    if (mode !== 'underwater' && !room && r.u >= 1) cam.position.y = Math.max(cam.position.y, 0.7 + swellHeight(cam.position.x + s.travel, cam.position.z, live.wall));

    // Window panes lie centimetres off the walls. The nearest visible thing sets
    // how finely depth is told apart, so keep it as far off as each view allows.
    if (room) cam.near = 0.05;
    else if (mode === 'bridge' || mode === 'crowsnest') cam.near = 0.25;
    else if (mode === 'lifeboat') cam.near = 0.6;
    else cam.near = clamp(Math.min(cameraShared.distance * 0.02, Math.abs(cam.position.y) * 0.7), 1, 12);
    // Nothing lies between the eye and the open hull, about a kilometre off.
    if (mode === 'cutaway' && r.u >= 1 && live.cut > 0.9) cam.near = Math.max(1, (cam.position.z - 20) * 0.6);
    cam.far = live.enclosed ? 200 : 60000;
    cam.aspect = aspect;
    aside(cam, mode, dt, reducedMotion);
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld(true);
    U.uCam.value.copy(cam.position);
    U.uUnder.value = !live.enclosed && cam.position.y < swellHeight(cam.position.x, cam.position.z, live.wall) ? 1 : 0;

    // How far, and on which side, the ship lies. Used by the sound mix.
    const dx = Math.max(0, Math.abs(cam.position.x) - 134);
    const dy = Math.max(0, cam.position.y - 30);
    const dz = Math.max(0, Math.abs(cam.position.z) - 14);
    cameraShared.distance = Math.hypot(dx, dy, dz);
    tmp.set(clamp(cam.position.x, -130, 130), 5, 0).applyMatrix4(cam.matrixWorldInverse);
    cameraShared.pan = clamp(tmp.x / (Math.abs(tmp.z) + 40), -1, 1);
    if (input.tap) {
      (live.today ? cameraShared.wreckTap : room ? cameraShared.roomTap : cameraShared.tap)?.(input.tap.x, input.tap.y);
      input.tap = null;
    }
  }, -5);

  /**
   * The view to draw now. A change to or from a room waits until the room has
   * loaded, then goes through a short dark; everything else changes at once.
   */
  function throughTheDark(want: Mode, dt: number, still: boolean): Mode {
    const r = st.current;
    let mode = want;
    let to = 0;
    const waiting = isRoom(want) && useView.getState().today && wreckStands(want) === 'loading';
    if (r.mode === null && isRoom(want) && (useRooms.getState().status[want] !== 'ready' || waiting)) {
      // A link led straight to a room. Show the ship from outside until it has loaded.
      return 'cinematic';
    }
    if (r.mode !== null && want !== r.mode && (isRoom(want) || isRoom(r.mode))) {
      const status = isRoom(want) ? useRooms.getState().status[want] : 'ready';
      if (isRoom(want) && status === 'idle') void loadRoom(want).catch(() => {});
      // Without its model the bridge falls back to the outside of the ship, as seen from there.
      const lost = status === 'failed';
      if (lost && want !== 'bridge') {
        useView.getState().setCamera(r.mode === 'cutaway' ? 'orbit' : r.mode);
        useView.getState().notify('This room didn’t load. Check your connection and try again.');
        return r.mode;
      }
      const ready = (status === 'ready' && !waiting) || lost;
      to = ready ? 1 : 0;
      mode = ready && (still || r.dark >= 1) ? want : r.mode;
      if (mode === want) to = 0;
    }
    r.dark = still ? 0 : clamp(r.dark + Math.sign(to - r.dark) * (dt / (to ? 0.32 : 0.55)), 0, 1);
    U.uFade.value = 1 - r.dark * r.dark * (3 - 2 * r.dark);
    return mode;
  }

  /** The room being walked in, if this view is one and its model is there. */
  function onFoot(mode: Mode): RoomId | null {
    return isRoom(mode) && useRooms.getState().status[mode] === 'ready' && roomAsset(mode) ? mode : null;
  }

  /** Whether the wreck of a room can be drawn. Asking for it starts the download. */
  function wreckStands(room: RoomId): 'ready' | 'loading' | 'failed' {
    const status = useRooms.getState().wreck[room];
    if (status === 'idle') void loadWreck(room).catch(() => {});
    return status === 'ready' && wreckAsset(room) ? 'ready' : status === 'failed' ? 'failed' : 'loading';
  }

  /**
   * Between a room of 1912 and the same room in the wreck. The visitor stays
   * where they are; in the dark half way the one is exchanged for the other.
   */
  function throughTime(room: RoomId, want: boolean, s: SceneState, dt: number, still: boolean) {
    const r = st.current;
    r.slip.multiplyScalar(still ? 0 : Math.exp(-dt * 3.2));
    let to = want;
    if (want && !live.today) {
      const wreck = wreckStands(room);
      if (wreck === 'failed') {
        useView.getState().setToday(false);
        useView.getState().notify('The wreck didn’t load. Check your connection and try again.');
      }
      to = wreck === 'ready';
    }
    const now = step(to ? 1 : 0, dt, still) > HALF;
    if (now === live.today) return;
    const { start } = walker.asset!.data;
    // Whoever has not moved yet is shown the best of what is left. Anyone else stays where they were.
    const unmoved = Math.hypot(walker.pos[0] - start.x, walker.pos[2] - start.z) < 0.3 && Math.abs(walker.yaw - start.yaw * DEG) < 0.12;
    const pose = poseAt(passage.s, s.bow);
    const eye = toShip(pose, r.pose.pos.toArray());
    if (now) {
      live.today = true;
      enterWreck(wreckAsset(room)!, eye);
      slipFrom(pose, eye, walker.eye);
      const { start: best } = walker.wreck!.data;
      if (unmoved) glideTo([best.x, best.y, best.z], best, still);
    } else {
      live.today = false;
      walker.wreck = null;
      const h = walker.asset!.data.eye;
      const to = walker.asset!.walk.nearest([eye[0], eye[1] - h, eye[2]], walker.dry ?? undefined) ?? walker.pos;
      placeWalker(to, walker.yawTo / DEG, walker.pitchTo / DEG);
      slipFrom(pose, eye, [walker.pos[0], walker.pos[1] + h, walker.pos[2]]);
    }
    live.enclosed = live.today || ROOM_INFO[room].enclosed;
    useRooms.setState({ today: live.today, thing: null });
  }

  /** Remembers how far the eye has just been moved, so that the picture can make up for it. */
  function slipFrom(pose: SectionPose, was: Vec3, now: Vec3) {
    const [a, b] = [toWorld(pose, was), toWorld(pose, now)];
    st.current.slip.set(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
  }

  function changeRoom(room: RoomId | null) {
    leaveRoom();
    walker.dry = room ? dryIn(room) : null;
    if (room) enterRoom(roomAsset(room)!);
    const wreck = room && useView.getState().today ? wreckAsset(room) : undefined;
    live.today = Boolean(wreck) && wreckStands(room!) === 'ready';
    passage.s = live.today ? 1 : 0;
    st.current.slip.set(0, 0, 0);
    if (live.today) enterWreck(wreck!, null);
    live.enclosed = room !== null && (live.today || ROOM_INFO[room].enclosed);
    useRooms.setState({ shown: room, today: live.today, thing: null });
    st.current.look.zoom = st.current.lookGoal.zoom = 1;
  }

  /** Whether a spot in a room is still shallow enough to stand in, at the moment being drawn. */
  function dryIn(room: RoomId) {
    return (p: Vec3) => roomWater(room, live.state) < toWorld(live.state.bow, p)[1] + WADE;
  }

  function walk(room: RoomId, s: SceneState, dt: number, still: boolean) {
    const r = st.current;
    updateWalker(dt, still);
    r.rescued += dt;
    walker.wading = roomWater(room, s) > toWorld(s.bow, walker.pos)[1] + 0.02;
    if (walker.dry && !walker.dry(walker.pos) && r.rescued > 1.2 && roomDry(room, s)) {
      // The water has come up to the chest: back to the nearest place that is still dry. On foot while
      // the head is above it; at once when the clock has jumped to a time when it would not be.
      r.rescued = 0;
      const under = roomWater(room, s) > toWorld(s.bow, walker.pos)[1] + 1.5;
      const to = walker.asset!.walk.nearest(walker.pos, (p) => roomWater(room, s) < toWorld(s.bow, p)[1] + 0.1) ?? walker.asset!.walk.nearest(walker.pos, walker.dry);
      if (!to) return;
      const wet = walker.dry;
      walker.dry = null;
      const found = walkTo(to, null, still || under);
      walker.dry = wet;
      if (!found) walker.pos = to;
      useRooms.setState({ thing: null });
      useView.getState().notify('The water has reached this spot. Moved to where it is still dry.');
    }
  }

  /** Slides the picture out from behind an open panel. */
  function aside(cam: THREE.PerspectiveCamera, mode: Mode, dt: number, still: boolean) {
    const r = st.current;
    const { sheet, over } = useView.getState();
    let x = 0;
    // On foot, eye level belongs in the open part of the picture, above the bar at the bottom.
    let y = isRoom(mode) && over !== 'photo' ? size.height * 0.1 : 0;
    if (sheet && size.width <= 760) y = size.height * (mode === 'cutaway' ? 0.27 : 0.2);
    else if (sheet) {
      const covered = Math.min(430, size.width * 0.4);
      x = covered / 2;
      if (mode === 'cutaway') {
        const c = sheet.kind === 'compartment' ? COMPARTMENTS.find((q) => q.id === sheet.id) : undefined;
        const edge = c ? size.width / 2 + (c.x1 - r.cut.cx) / metresPerPixel(r.cut.zoom) + 30 : 0;
        x = clamp(edge - (size.width - covered), 0, covered);
      }
    }
    const k = still ? 1 : 1 - Math.exp(-dt * 5);
    r.aside.x = lerp(r.aside.x, x, k);
    r.aside.y = lerp(r.aside.y, y, k);
    if (Math.abs(r.aside.x) + Math.abs(r.aside.y) < 0.4) cam.clearViewOffset();
    else cam.setViewOffset(size.width, size.height, r.aside.x, r.aside.y, size.width, size.height);
  }

  /** Where the visitor is looking, for a link. Degrees and metres; null where the view is as it opens. */
  function facing(): number[] | null {
    const r = st.current;
    const { cutaway, camera: want } = useView.getState();
    const mode = cutaway ? 'cutaway' : want;
    if (r.mode !== mode) return null;
    const room = onFoot(mode);
    let now: number[];
    let home: number[];
    if (room && live.today !== useView.getState().today) return null;
    if (room && walker.wreck) {
      const { eye, yawTo, pitchTo, wreck } = walker;
      const { start } = wreck.data;
      now = [eye[0], eye[2], eye[1], turn(yawTo), pitchTo / DEG, r.lookGoal.zoom];
      home = [start.x, start.z, start.y, turn(start.yaw * DEG), start.pitch, 1];
    } else if (room) {
      const { pos, yawTo, pitchTo, asset } = walker;
      const { start } = asset!.data;
      now = [pos[0], pos[2], pos[1], turn(yawTo), pitchTo / DEG, r.lookGoal.zoom];
      home = [start.x, start.z, start.y, turn(start.yaw * DEG), start.pitch, 1];
    } else if (mode === 'orbit') {
      const flat = (o: OrbitState) => [turn(o.az), o.el / DEG, o.dist, o.tx, o.ty];
      now = flat(r.orbitGoal);
      home = flat(orbitHome(aspect));
    } else if (mode === 'cutaway') {
      const h = cutHome(aspect);
      now = [r.cutGoal.cx, r.cutGoal.cy, r.cutGoal.zoom];
      home = [h.cx, h.cy, h.zoom];
    } else if (mode === 'underwater') {
      now = [r.sub.az / DEG, r.sub.el, r.sub.dist];
      home = [0, 0, 1];
    } else {
      now = [r.lookGoal.yaw / DEG, r.lookGoal.pitch / DEG, r.lookGoal.zoom];
      home = [0, 0, 1];
    }
    return now.every((n, i) => Math.abs(n - home[i]) < 0.15) ? null : now;
  }

  /** Goes to face something from within the same view: on foot in a room, and in one slow move elsewhere. */
  function turnTo(n: number[]) {
    const r = st.current;
    const still = usePrefs.getState().reducedMotion;
    if (r.mode === null) return;
    if (onFoot(r.mode)) {
      const [x, z, y, yaw, pitch] = n;
      if (walker.wreck) {
        if (!glideTo([x, y, z], { x, y, z, yaw, pitch }, still)) face(r.mode, n);
        return;
      }
      const to = walker.asset!.walk.nearest([x, y, z], walker.dry ?? undefined);
      if (!to || !walkTo(to, { x, y, z, yaw, pitch }, still)) face(r.mode, n);
      return;
    }
    copyPose(r.from, r.pose);
    face(r.mode, n);
    r.u = still ? 1 : 0;
    r.dur = 1.9;
  }

  /** Takes up what a link describes, within the limits of the view. Anything else in it is ignored. */
  function face(mode: Mode, n: number[]) {
    const r = st.current;
    if (onFoot(mode)) {
      if (n.length !== 6) return;
      if (walker.wreck) {
        placeDiver([n[0], n[2], n[1]], n[3], clamp(n[4], -71, 74));
        r.look.zoom = r.lookGoal.zoom = clamp(n[5], 0.35, 1.2);
        return;
      }
      const to = walker.asset!.walk.nearest([n[0], n[2], n[1]], walker.dry ?? undefined);
      if (!to) return;
      placeWalker(to, n[3], clamp(n[4], -71, 74));
      r.look.zoom = r.lookGoal.zoom = clamp(n[5], 0.35, 1.2);
    } else if (mode === 'orbit') {
      if (n.length !== 5) return;
      const o = { az: n[0] * DEG, el: clamp(n[1], 0.2, 84) * DEG, dist: clamp(n[2], 24, 1400), tx: clamp(n[3], -138, 138), ty: clamp(n[4], -30, 60) };
      Object.assign(r.orbit, o);
      Object.assign(r.orbitGoal, o);
      r.orbitTouched = true;
    } else if (n.length !== 3) return;
    else if (mode === 'cutaway') {
      const c = { cx: clamp(n[0], -140, 140), cy: clamp(n[1], -30, 60), zoom: clamp(n[2], 0.7, 9) };
      Object.assign(r.cut, c);
      Object.assign(r.cutGoal, c);
    } else if (mode === 'underwater') r.sub = { az: clamp(n[0] * DEG, -1.5, 1.2), el: clamp(n[1], -12, 14), dist: clamp(n[2], 0.55, 2.4) };
    else {
      const lim = LOOK[mode as keyof typeof LOOK] ?? LOOK.bridge;
      r.lookGoal = { yaw: clamp(n[0] * DEG, -lim.yaw, lim.yaw), pitch: clamp(n[1] * DEG, -lim.down, lim.up), zoom: clamp(n[2], 0.45, 1.25) };
      r.look = { ...r.lookGoal };
    }
  }

  function readInput(mode: Mode) {
    const r = st.current;
    const { dx, dy, panX, panY, zoom } = input;
    input.dx = input.dy = input.panX = input.panY = 0;
    input.zoom = 1;
    if (!dx && !dy && !panX && !panY && zoom === 1) return;
    const per = 1 / size.height;
    if (onFoot(mode)) {
      const f = r.look.zoom;
      walker.yawTo += (dx + panX) * per * 1.6 * f;
      walker.pitchTo = clamp(walker.pitchTo + (dy + panY) * per * 1.3 * f, -1.25, 1.3);
      if (dx || dy) walker.end = null;
      r.lookGoal.zoom = clamp(r.lookGoal.zoom * zoom, 0.35, 1.2);
    } else if (mode === 'orbit') {
      const o = r.orbitGoal;
      r.orbitTouched = true;
      o.az -= dx * per * 3.1;
      o.el = clamp(o.el + dy * per * 2.2, 0.2 * DEG, 84 * DEG);
      o.dist = clamp(o.dist * zoom, 24, 1400);
      const w = o.dist * per * 0.8;
      // Pan slides along the length of the ship and up its side.
      o.tx = clamp(o.tx - (panX * Math.cos(o.az - Math.PI / 2) * -1) * w, -138, 138);
      o.ty = clamp(o.ty + panY * w, -30, 60);
    } else if (mode === 'cutaway') {
      const c = r.cutGoal;
      c.zoom = clamp(c.zoom / zoom, 0.7, 9);
      const m = metresPerPixel(c.zoom);
      c.cx = clamp(c.cx - (dx + panX) * m, -140, 140);
      c.cy = clamp(c.cy + (dy + panY) * m, -30, 60);
    } else if (mode === 'underwater') {
      r.sub.az = clamp(r.sub.az - dx * per * 2.2, -1.5, 1.2);
      r.sub.el = clamp(r.sub.el + dy * per * 30, -12, 14);
      r.sub.dist = clamp(r.sub.dist * zoom, 0.55, 2.4);
    } else {
      const lim = LOOK[mode as keyof typeof LOOK] ?? LOOK.bridge;
      r.lookGoal.yaw = clamp(r.lookGoal.yaw + dx * per * 1.5, -lim.yaw, lim.yaw);
      r.lookGoal.pitch = clamp(r.lookGoal.pitch + dy * per * 1.2, -lim.down, lim.up);
      r.lookGoal.zoom = clamp(r.lookGoal.zoom * zoom, 0.45, 1.25);
    }
  }

  function metresPerPixel(zoom: number): number {
    return cutSpan(aspect) / zoom / size.width;
  }

  function compute(mode: Mode, s: SceneState, out: Pose, k: number, still: boolean) {
    const r = st.current;
    const wall = still ? 0 : live.wall;
    const room = onFoot(mode);
    if (room) return live.today ? float(out, s, still) : stand(out, s, room, still);
    switch (mode) {
      case 'orbit': {
        const o = r.orbit;
        const g = r.orbitGoal;
        o.az = lerp(o.az, g.az, k);
        o.el = lerp(o.el, g.el, k);
        o.dist = lerp(o.dist, g.dist, k);
        o.tx = lerp(o.tx, g.tx, k);
        o.ty = lerp(o.ty, g.ty, k);
        tgt.set(o.tx, o.ty, 0);
        out.pos.set(
          o.tx + Math.cos(o.az) * Math.cos(o.el) * o.dist,
          Math.max(1.1, Math.max(0, o.ty) * 0.35 + Math.sin(o.el) * o.dist),
          Math.sin(o.az) * Math.cos(o.el) * o.dist,
        );
        out.fov = fovFor(aspect < 0.8 ? 40 : 46, aspect, 62);
        lookAt(out, tgt);
        return;
      }
      case 'cinematic': {
        const { shot: q, u } = shotAt(s.t);
        const e = u * u * (3 - 2 * u);
        out.pos.set(lerp(q.a.p[0], q.b.p[0], e), lerp(q.a.p[1], q.b.p[1], e), lerp(q.a.p[2], q.b.p[2], e));
        tgt.set(lerp(q.a.l[0], q.b.l[0], e), lerp(q.a.l[1], q.b.l[1], e), lerp(q.a.l[2], q.b.l[2], e));
        // A slow breath, so a paused frame still feels alive.
        out.pos.x += Math.sin(wall * 0.11) * 1.6;
        out.pos.y += Math.sin(wall * 0.17) * 0.35;
        const h = lerp(q.a.h, q.b.h, e);
        out.fov = fovFor(aspect < 0.8 ? h * 0.92 : h, aspect, 74);
        // Aim below the subject, so the instruments don't cover it.
        tgt.y -= out.pos.distanceTo(tgt) * (aspect < 0.8 ? 0.17 : 0.04);
        lookAt(out, tgt);
        applyLook(out);
        return;
      }
      case 'bridge':
        mount(out, s.bow, BRIDGE_EYE, -4.5 * DEG, 62);
        return;
      case 'crowsnest':
        mount(out, s.bow, NEST_EYE, -7 * DEG, 64);
        return;
      case 'lifeboat': {
        const b = s.boats.find((x) => x.id === LIFEBOAT_ID);
        const [bx, , bz] = b ? b.position : [40, 0, 180];
        const y = 1.75 + swellHeight(bx, bz, wall) * 1.4;
        out.pos.set(bx, y, bz);
        tgt.set(lerp(-6, stFocus(s), 0.9), 15, 0);
        out.fov = fovFor(66, aspect, 66);
        tgt.y -= out.pos.distanceTo(tgt) * (aspect < 0.8 ? 0.17 : 0.05);
        lookAt(out, tgt);
        qa.setFromEuler(eul.set(Math.sin(wall * 0.52) * 0.006, 0, Math.sin(wall * 0.41 + 1) * 0.012, 'YXZ'));
        out.quat.multiply(qa);
        applyLook(out);
        return;
      }
      case 'underwater': {
        // Off the starboard bow, beneath the surface, looking along the damage.
        const bow = toWorld(s.bow, [78, 5, 0]);
        const cx = s.broken ? 20 : bow[0];
        const cy = s.broken ? -34 : bow[1];
        const az = 58 * DEG + r.sub.az;
        const d = 78 * r.sub.dist * (aspect < 0.8 ? 1.25 : 1);
        out.pos.set(cx + Math.cos(az) * d, Math.min(-2.2, cy - 13 + r.sub.el), Math.sin(az) * d);
        tgt.set(cx - 14, cy + (aspect < 0.8 ? -14 : 0), 0);
        out.fov = fovFor(66, aspect, 66);
        lookAt(out, tgt);
        return;
      }
      case 'cutaway': {
        const c = r.cut;
        const g = r.cutGoal;
        c.cx = lerp(c.cx, g.cx, k);
        c.cy = lerp(c.cy, g.cy, k);
        c.zoom = lerp(c.zoom, g.zoom, k);
        const h = 13;
        const spanX = cutSpan(aspect) / c.zoom;
        const dist = spanX / 2 / Math.tan((h * DEG) / 2);
        // The section follows the hull down so it stays in frame.
        const drop = toWorld(s.bow, [c.cx, 10.5, 0])[1] * (aspect < 0.8 ? 1.6 : 1);
        out.pos.set(c.cx, c.cy + drop * 0.55 - 10 + dist * 0.012, dist);
        tgt.set(c.cx, c.cy + drop * 0.55 - 10, 0);
        out.fov = fovFor(h, aspect, 60);
        lookAt(out, tgt);
        return;
      }
    }
  }

  function applyLook(out: Pose) {
    const { yaw, pitch, zoom } = st.current.look;
    qa.setFromEuler(eul.set(0, yaw, 0, 'YXZ'));
    out.quat.premultiply(qa);
    qa.setFromEuler(eul.set(pitch, 0, 0, 'YXZ'));
    out.quat.multiply(qa);
    out.fov *= zoom;
  }

  /**
   * A person standing on a sloping deck. The feet are on the ship and the body
   * stays plumb, so it is the room that leans. On the bridge the eye goes part of
   * the way with the ship, so the horizon answers to her too.
   */
  function stand(out: Pose, s: SceneState, room: RoomId, still: boolean) {
    const { pos, yaw, pitch, stride, asset } = walker;
    const { lean } = ROOM_INFO[room];
    const pose = poseAt(passage.s, s.bow);
    const foot = toWorld(pose, pos);
    // Up, leaning with the deck by as much as this room asks.
    const up = tmp.set(0, 1, 0).applyQuaternion(sectionQuat(pose, qa));
    up.lerp(tgt.set(0, 1, 0), 1 - lean).normalize();
    const bob = still ? 0 : Math.sin(stride * 4.3) * 0.012;
    const h = asset!.data.eye + bob;
    out.pos.set(foot[0] + up.x * h, foot[1] + up.y * h, foot[2] + up.z * h).add(st.current.slip);
    eul.set(pose.roll * lean, pose.yaw, pose.pitch * lean, 'YXZ');
    out.quat.setFromEuler(eul);
    out.quat.multiply(qa.setFromEuler(eul.set(pitch, -Math.PI / 2 + yaw, 0, 'YXZ')));
    out.fov = fovFor(74, aspect, 74) * st.current.look.zoom;
  }

  /** Hanging in the water inside the wreck. The visitor is level; it is the wreck that leans. */
  function float(out: Pose, s: SceneState, still: boolean) {
    const { eye, yaw, pitch } = walker;
    const t = still ? 0 : live.wall;
    const at = toWorld(poseAt(passage.s, s.bow), eye);
    out.pos.set(at[0], at[1] + Math.sin(t * 0.52) * 0.018, at[2] + Math.sin(t * 0.37) * 0.012).add(st.current.slip);
    out.quat.setFromEuler(eul.set(pitch + Math.sin(t * 0.43) * 0.004, -Math.PI / 2 + yaw + Math.sin(t * 0.29) * 0.007, Math.sin(t * 0.34) * 0.006, 'YXZ'));
    out.fov = fovFor(74, aspect, 74) * st.current.look.zoom;
  }

  /** Fixed to the ship: pitches and rolls with it, so the horizon moves. */
  function mount(out: Pose, section: SectionPose, eye: Vec3, tilt: number, h: number) {
    const w = toWorld(section, eye);
    out.pos.set(w[0], w[1], w[2]);
    const { yaw, pitch, zoom } = st.current.look;
    sectionQuat(section, out.quat);
    // Camera looks down −z; turn it to face the bow.
    qa.setFromEuler(eul.set(tilt + pitch, -Math.PI / 2 + yaw, 0, 'YXZ'));
    out.quat.multiply(qa);
    out.fov = fovFor(h, aspect, 68) * zoom;
  }

  return null;
}

/** An angle in degrees, between −180 and 180. */
const turn = (a: number): number => Math.round(Math.atan2(Math.sin(a), Math.cos(a)) / DEG * 100) / 100;

/** The deepest water one can stand in, metres. */
const WADE = 0.95;

const stFocus = (s: SceneState): number => (s.broken ? s.stern.position[0] : 0);

const LOOK: Record<'cinematic' | 'bridge' | 'crowsnest' | 'lifeboat', { yaw: number; up: number; down: number }> = {
  cinematic: { yaw: 0.6, up: 0.4, down: 0.25 },
  bridge: { yaw: 1.9, up: 0.7, down: 0.55 },
  crowsnest: { yaw: 3, up: 0.8, down: 0.9 },
  lifeboat: { yaw: 3.14, up: 0.9, down: 0.4 },
};

/** Metres of ship across the frame when the cutaway opens. */
const cutSpan = (aspect: number): number => (aspect < 0.8 ? 150 : clamp(292 * Math.max(1, 1.55 / aspect), 292, 420));
const cutHome = (aspect: number) => (aspect < 0.8 ? { cx: 62, cy: -20, zoom: 1 } : { cx: -4, cy: 13 - 7 * Math.max(1, 1.55 / aspect), zoom: 1 });

/** Extra height needed mid-move so the path clears the superstructure. */
function hullCrossing(a: THREE.Vector3, b: THREE.Vector3): number {
  if (a.z * b.z > 0 && Math.min(Math.abs(a.z), Math.abs(b.z)) > 16) return 0;
  const n = 12;
  let need = 0;
  for (let i = 1; i < n; i++) {
    const u = i / n;
    const x = lerp(a.x, b.x, u);
    const y = lerp(a.y, b.y, u);
    const z = lerp(a.z, b.z, u);
    if (Math.abs(x) < 145 && Math.abs(z) < 18 && y < 58)
      need = Math.max(need, (58 - y) / Math.max(0.35, Math.sin(Math.PI * u)));
  }
  return need * smoothstep(0, 10, need);
}
