import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { cameraShared } from '../cameras/shared';
import { BULKHEADS, COMPARTMENTS, DAMAGE } from '../data/compartments';
import { HULL_TABLE } from '../data/ship';
import { toWorld } from '../simulation/attitude';
import { useView } from '../state/store';
import interiorLayout from '../data/interior-layout.json';
import { useAssets } from './assets';
import { NOISE } from './glsl';
import { createInteriorMaterial } from './interiorMaterials';
import { live } from './live';
import { applyPose } from './Ship';
import { U } from './uniforms';

/** Shared by every surface that needs to know which compartment it is in. */
export const COMPARTMENT_GLSL = /* glsl */ `
uniform sampler2D uHullTex; uniform float uLevels[16]; uniform float uBulk[15];
int compartmentAt(float x){ int n = 0; for (int i = 0; i < 15; i++) if (uBulk[i] > x) n++; return n; }
float levelAt(int k){ for (int i = 0; i < 16; i++) if (i == k) return uLevels[i]; return -1000.; }
float hullHalfAt(vec2 p){
  vec2 uv = vec2((p.x - ${HULL_TABLE.x0.toFixed(2)}) / ${(HULL_TABLE.x1 - HULL_TABLE.x0).toFixed(2)}, (p.y - ${HULL_TABLE.y0.toFixed(2)}) / ${(HULL_TABLE.y1 - HULL_TABLE.y0).toFixed(2)});
  if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1.) return 0.;
  return texture2D(uHullTex, uv).r;
}`;
export const compartmentUniforms = {
  uHullTex: U.uHullTex,
  uLevels: U.uLevels,
  uBulk: { value: new Float32Array(BULKHEADS.map((b) => b.x)) },
};

const POSITION_VERT = /* glsl */ `
  varying vec3 vW; varying vec3 vL;
  void main(){ vL = position; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;

/** The top of the watertight space, a little above the highest bulkhead. */
const LID = 19.8;

/**
 * What the opened hull shows: the modelled interior, a flat section through the
 * sea around it, and water in each compartment. Every water surface lies level
 * in the world, however far the ship has tilted.
 */
export function Cutaway() {
  const { interior } = useAssets();
  const { camera, size } = useThree();
  const group = useRef<THREE.Group>(null);
  const tops = useRef<THREE.InstancedMesh>(null);

  const rooms = useMemo(() => {
    if (!interior) return null;
    const mats = new Map<string, THREE.Material>();
    const g = interior.clone(true);
    g.traverse((o) => {
      if (o.name === 'break_core') o.visible = false;
      if (!(o instanceof THREE.Mesh)) return;
      const name = (o.material as THREE.Material).name;
      let m = mats.get(name);
      if (!m) mats.set(name, (m = createInteriorMaterial(name)));
      o.material = m;
      o.frustumCulled = false;
    });
    return g;
  }, [interior]);

  const face = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, side: THREE.DoubleSide,
        uniforms: {
          ...compartmentUniforms, uWall: U.uWall, uCutaway: U.uCutaway, uHoverC: U.uHoverC,
          uTop: { value: new Float32Array(BULKHEADS.map((b) => b.top)) },
        },
        vertexShader: POSITION_VERT,
        fragmentShader: /* glsl */ `
          ${NOISE}${COMPARTMENT_GLSL}
          uniform float uWall; uniform float uCutaway; uniform float uHoverC; uniform float uTop[15];
          varying vec3 vW; varying vec3 vL;
          void main(){
            if (hullHalfAt(vL.xy) < .06) discard;
            int k = compartmentAt(vL.x);
            float lv = levelAt(k);
            float px = fwidth(vW.y);
            float wob = (sin(vW.x * 1.3 + uWall * 1.1) + sin(vW.x * .53 - uWall * .7)) * .035;
            float depth = lv + wob - vW.y;
            float wet = smoothstep(-px, px, depth) * step(vL.y, ${LID.toFixed(1)} + 0.);
            float line = 1. - smoothstep(px * .9, px * 2.2, abs(depth - px));
            float drift = vnoise(vec3(vW.x * .22 + uWall * .05, vW.y * .5 - uWall * .04, uWall * .06));
            vec3 body = mix(vec3(.060, .185, .222), vec3(.014, .062, .088), smoothstep(0., 13., depth));
            body *= .86 + .28 * drift;
            float a = wet * mix(.62, .80, smoothstep(0., 10., depth));
            vec3 c = body;
            c = mix(c, vec3(.34, .70, .78), line * wet * .9); a = max(a, line * wet * .95);
            // Where the sea stands higher than a bulkhead, it pours into the next space.
            for (int i = 0; i < 15; i++) {
              float aft = uBulk[i] - vL.x;
              if (aft < 0. || aft > 1.6) continue;
              float lip = vW.y + uTop[i] - vL.y;
              float over = smoothstep(lip + .05, lip + .9, uLevels[i]);
              float fall = over * step(lv, vW.y) * smoothstep(lip + .5, lip + .1, vW.y) * step(vL.y, uTop[i] + .5);
              float reach_ = .5 + .5 * smoothstep(0., 5., lip - vW.y);
              float sheet = smoothstep(1.5 * reach_, .2, aft) * (.45 + .55 * vnoise(vec3(aft * 5., vW.y * .9 + uWall * 5., float(i))));
              c = mix(c, vec3(.36, .70, .78), fall * sheet); a = max(a, fall * sheet * .85);
            }
            float hot = 1. - step(.5, abs(float(k) - uHoverC));
            c = mix(c, vec3(.22, .52, .60), hot * .30); a = max(a, hot * .24 * step(vL.y, ${LID.toFixed(1)}));
            gl_FragColor = vec4(c, a * smoothstep(.45, 1., uCutaway));
          }`,
      }),
    [],
  );

  const top = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, side: THREE.DoubleSide,
        uniforms: { ...compartmentUniforms, uShipInv: U.uShipInv, uCutaway: U.uCutaway, uWall: U.uWall },
        vertexShader: /* glsl */ `
          uniform mat4 uShipInv; varying vec3 vL; varying vec3 vW; varying float vK;
          void main(){ vec4 w = instanceMatrix * vec4(position, 1.); vK = float(gl_InstanceID); vW = w.xyz; vL = (uShipInv * w).xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
        fragmentShader: /* glsl */ `
          ${NOISE}${COMPARTMENT_GLSL}
          uniform float uCutaway; uniform float uWall; varying vec3 vL; varying vec3 vW; varying float vK;
          void main(){
            if (vL.z > 0. || vL.y > ${LID.toFixed(1)} || compartmentAt(vL.x) != int(vK + .5) || -vL.z > hullHalfAt(vL.xy)) discard;
            float n = vnoise(vec3(vW.xz * 1.1, uWall * .5));
            gl_FragColor = vec4(mix(vec3(.10,.30,.35), vec3(.30,.60,.66), n * n), .72 * smoothstep(.45, 1., uCutaway));
          }`,
      }),
    [],
  );

  const sea = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, side: THREE.DoubleSide,
        uniforms: { ...compartmentUniforms, uShipInv: U.uShipInv, uCutaway: U.uCutaway, uWall: U.uWall },
        vertexShader: POSITION_VERT,
        fragmentShader: /* glsl */ `
          ${NOISE}${COMPARTMENT_GLSL}
          uniform float uCutaway; uniform float uWall;
          varying vec3 vW; varying vec3 vL;
          void main(){
            float px = fwidth(vW.y);
            float depth = (sin(vW.x * .21 + uWall * .8) + sin(vW.x * .09 - uWall * .5)) * .06 - vW.y;
            if (depth < -px || hullHalfAt(vL.xy) > .05 && vL.y < 27.) discard;
            float far = smoothstep(0., 70., depth);
            vec3 c = mix(vec3(.0125, .0400, .0600), vec3(.0018, .0062, .0110), far);
            c *= .92 + .16 * vnoise(vec3(vW.xy * .03, uWall * .03));
            // Decks above the hull stay readable through the water that covers them.
            float house = step(26., vL.y) * step(vL.y, 58.) * step(-96., vL.x) * step(vL.x, 100.);
            float a = mix(1., .52, house);
            float line = 1. - smoothstep(px * .8, px * 2., abs(depth - px * .6));
            c = mix(c, vec3(.11, .23, .28), line);
            gl_FragColor = vec4(c, a * smoothstep(-px, px, depth) * smoothstep(.25, .9, uCutaway));
          }`,
      }),
    [],
  );

  const wound = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, depthTest: false,
        uniforms: { uWall: U.uWall, uSim: U.uSim, uCutaway: U.uCutaway },
        vertexShader: POSITION_VERT,
        fragmentShader: /* glsl */ `
          ${NOISE}
          uniform float uWall; uniform float uSim; uniform float uCutaway; varying vec3 vW; varying vec3 vL;
          void main(){
            float n = vnoise(vec3(vL.x * 1.6, 3., uWall * 1.6));
            float rush = 1. - smoothstep(300., 4200., uSim) * .65;
            float a = smoothstep(299., 301., uSim) * smoothstep(.6, 1., uCutaway) * (.45 + .55 * n * rush);
            gl_FragColor = vec4(vec3(.62, .95, 1.) * (.5 + .4 * rush), a);
          }`,
      }),
    [],
  );
  const wounds = useMemo(() => {
    const pos: number[] = [];
    for (const d of DAMAGE) {
      const [a, b, y, h] = [d.x0, d.x1, d.y, 0.13];
      pos.push(a, y - h, 0, b, y - h, 0, b, y + h, 0, a, y - h, 0, b, y + h, 0, a, y + h, 0);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    return g;
  }, []);

  const fires = useMemo(() => {
    const list = interiorLayout.furnaces;
    const pos: number[] = [];
    const room: number[] = [];
    for (const f of list) {
      pos.push(f.x, f.y, f.z);
      const i = COMPARTMENTS.findIndex((c) => c.id === f.room);
      // Rooms 2 and 3 kept steam up longest; the others drew their fires.
      room.push(i, f.room === 'br2' || f.room === 'br3' ? 1 : 0);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('aRoom', new THREE.Float32BufferAttribute(room, 2));
    return g;
  }, []);
  const fire = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        uniforms: { ...compartmentUniforms, uSim: U.uSim, uWall: U.uWall, uCutaway: U.uCutaway, uPx: { value: 1 } },
        vertexShader: /* glsl */ `
          attribute vec2 aRoom; uniform float uLevels[16]; uniform float uSim; uniform float uWall; uniform float uCutaway; uniform float uPx; varying float vA;
          void main(){
            vec4 w = modelMatrix * vec4(position, 1.);
            float lv = -1000.; for (int i = 0; i < 16; i++) if (i == int(aRoom.x + .5)) lv = uLevels[i];
            float lit = mix(1. - smoothstep(900., 3600., uSim), 1. - smoothstep(6600., 9300., uSim), aRoom.y);
            vA = lit * step(lv, w.y - .3) * uCutaway * (.8 + .2 * sin(uWall * 7. + position.x * 5.) * sin(uWall * 4.3 + position.x));
            vec4 v = viewMatrix * w; gl_Position = vA < .01 ? vec4(2., 2., 2., 1.) : projectionMatrix * v;
            gl_PointSize = clamp(projectionMatrix[1][1] * 700. * 2.1 / -v.z, 2., 60.) * uPx;
          }`,
        fragmentShader: /* glsl */ `varying float vA; void main(){ float r = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vec3(1., .33, .07) * (exp(-r * r * 9.) * .9 + exp(-r * r * 2.6) * .16 * (1. - r)) * vA, 1.); }`,
      }),
    [],
  );

  // Choose a compartment by touching it.
  useEffect(() => {
    const ray = new THREE.Raycaster();
    const inv = new THREE.Matrix4();
    cameraShared.tap = (px, py) => {
      const g = group.current;
      if (!g || !useView.getState().cutaway) return;
      ray.setFromCamera(new THREE.Vector2((px / size.width) * 2 - 1, 1 - (py / size.height) * 2), camera);
      ray.ray.applyMatrix4(inv.copy(g.matrixWorld).invert());
      const u = -ray.ray.origin.z / ray.ray.direction.z;
      const x = ray.ray.origin.x + u * ray.ray.direction.x;
      const y = ray.ray.origin.y + u * ray.ray.direction.y;
      const c = y > -2 && y < 21 ? COMPARTMENTS.find((k) => x >= k.x0 && x < k.x1) : undefined;
      const v = useView.getState();
      if (c) v.openSheet({ kind: 'compartment', id: c.id });
      else if (v.sheet?.kind === 'compartment') v.openSheet(null);
    };
    return () => {
      cameraShared.tap = null;
    };
  }, [camera, size]);

  const floor = useRef({ age: 0, split: 0, left: 0, right: 0 });
  const m4 = useMemo(() => new THREE.Matrix4(), []);
  const v3 = useMemo(() => new THREE.Vector3(), []);

  useFrame(({ gl }) => {
    fire.uniforms.uPx.value = gl.getPixelRatio();
    const g = group.current;
    const s = live.state;
    if (!g) return;
    const on = live.cut > 0.004 && !s.broken;
    g.visible = on;
    if (tops.current) tops.current.visible = on;
    if (!on) return;
    applyPose(g, s.bow);
    g.updateMatrixWorld(true);
    const v = useView.getState();
    const open = v.sheet?.kind === 'compartment' ? v.sheet.id : null;
    U.uHoverC.value = COMPARTMENTS.findIndex((c) => c.id === (v.hoverCompartment ?? open));

    const im = tops.current;
    if (im) {
      s.compartments.forEach((c, i) => {
        const k = COMPARTMENTS[i];
        const mid = toWorld(s.bow, [(k.x0 + k.x1) / 2, 10, 0])[0];
        const len = (k.x1 - k.x0) * 1.5 + 6;
        m4.makeScale(c.surfaceY === null ? 0 : len, 1, 32);
        m4.setPosition(mid, c.surfaceY ?? -1000, 0);
        im.setMatrixAt(i, m4);
      });
      im.instanceMatrix.needsUpdate = true;
    }
  }, -2);

  // After the camera has settled for this frame, hang the names under the keel.
  useFrame(() => {
    const box = cameraShared.labels;
    if (!box) return;
    const s = live.state;
    const show = live.cut > 0.9;
    // Names stop short of the clock on the left and the view buttons on the right.
    const f = floor.current;
    if (f.age-- <= 0) {
      f.age = 30;
      const clock = document.querySelector('.clock')?.getBoundingClientRect();
      const views = document.querySelector('.views')?.getBoundingClientRect();
      f.split = (clock?.right ?? 0) + 8;
      f.left = (clock?.top ?? size.height) - 6;
      f.right = Math.min(views?.top ?? size.height, size.width <= 760 ? f.left : size.height) - 6;
    }
    const place = (x: number) => {
      const w = toWorld(s.bow, [x, -0.8, 0]);
      v3.set(w[0], w[1], w[2]).project(camera);
      return [(v3.x * 0.5 + 0.5) * size.width, (0.5 - v3.y * 0.5) * size.height] as const;
    };
    for (let i = 0; i < COMPARTMENTS.length; i++) {
      const el = box.children[i] as HTMLElement | undefined;
      if (!el) continue;
      const c = COMPARTMENTS[i];
      const a = place(c.x0);
      const b = place(c.x1);
      const w = b[0] - a[0];
      const hidden = !show || b[0] < 0 || a[0] > size.width;
      el.style.visibility = hidden ? 'hidden' : 'visible';
      if (hidden) continue;
      const narrow = w < 47;
      const limit = (a[0] < f.split ? f.left : f.right) - (narrow ? 112 : 46);
      const under = (a[1] + b[1]) / 2 + 5;
      const over = under > limit + 12;
      const y = over ? limit - 24 : Math.min(under, limit);
      el.style.width = `${w.toFixed(1)}px`;
      el.style.transform = `translate(${a[0].toFixed(1)}px, ${y.toFixed(1)}px)`;
      el.toggleAttribute('data-narrow', narrow);
      el.toggleAttribute('data-over', over && !narrow);
    }
  });

  return (
    <>
      <group ref={group} visible={false}>
        {rooms && <primitive object={rooms} />}
        <points geometry={fires} material={fire} renderOrder={54} frustumCulled={false} />
        <mesh material={sea} position-z={-0.04} renderOrder={55} frustumCulled={false}>
          <planeGeometry args={[9000, 900]} />
        </mesh>
        <mesh material={face} position-z={0.02} renderOrder={57} frustumCulled={false}>
          <planeGeometry args={[284, 60]} />
        </mesh>
        <mesh material={wound} geometry={wounds} position-z={0.06} renderOrder={58} frustumCulled={false} />
      </group>
      <instancedMesh ref={tops} args={[undefined, top, 16]} renderOrder={56} frustumCulled={false} visible={false}>
        <planeGeometry args={[1, 1]} onUpdate={(p) => p.rotateX(-Math.PI / 2)} />
      </instancedMesh>
    </>
  );
}
