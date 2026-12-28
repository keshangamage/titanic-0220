import { useFrame } from '@react-three/fiber';
import { useMemo, useRef } from 'react';
import * as THREE from 'three';
import layout from '../data/ship-layout.json';
import { hash1, mulberry32, smoothstep } from '../simulation/keyframes';
import { NOISE, WATER_FOG } from './glsl';
import { LAYER_REFLECT } from './layers';
import { live } from './live';
import { applyPose } from './Ship';
import { U } from './uniforms';

/** Repeatable value noise on the CPU, for shaping the ice. */
function noise3(x: number, y: number, z: number): number {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z);
  const f = (a: number) => a * a * (3 - 2 * a);
  const u = f(x - i), v = f(y - j), w = f(z - k);
  const h = (a: number, b: number, c: number) => hash1((i + a) * 1.7 + (j + b) * 57.31 + (k + c) * 113.7);
  const mix = (a: number, b: number, t: number) => a + (b - a) * t;
  return mix(
    mix(mix(h(0, 0, 0), h(1, 0, 0), u), mix(h(0, 1, 0), h(1, 1, 0), u), v),
    mix(mix(h(0, 0, 1), h(1, 0, 1), u), mix(h(0, 1, 1), h(1, 1, 1), u), v), w);
}
const ridge = (x: number, y: number, z: number) => 1 - Math.abs(noise3(x, y, z) * 2 - 1);

/** A convex block of ice: the space inside a handful of random fracture planes. */
interface Block { c: [number, number, number]; planes: [number, number, number, number][] }
function block(seed: number, n: number, c: Block['c'], size: [number, number, number]): Block {
  const r = mulberry32(seed);
  const planes: Block['planes'] = [];
  for (let i = 0; i < n; i++) {
    const u = 1 - (2 * (i + 0.5)) / n;
    const a = i * 2.39996 + r() * 1.1;
    const q = Math.sqrt(1 - u * u);
    const [nx, ny, nz] = [q * Math.cos(a), u + (r() - 0.5) * 0.35, q * Math.sin(a)];
    const l = Math.hypot(nx, ny, nz);
    planes.push([nx / l, ny / l, nz / l, 0.74 + r() * 0.34]);
  }
  // Stretching the block stretches its planes.
  return { c, planes: planes.map(([x, y, z, d]) => [x / size[0], y / size[1], z / size[2], d]) };
}
/** Distance from the origin to the far side of a block, along a direction. */
function reach(k: Block, d: THREE.Vector3): number {
  let near = 0;
  let far = Infinity;
  for (const [x, y, z, w] of k.planes) {
    const along = x * d.x + y * d.y + z * d.z;
    const room = w - (x * -k.c[0] + y * -k.c[1] + z * -k.c[2]);
    if (along > 1e-6) far = Math.min(far, room / along);
    else if (room < 0) near = Math.max(near, room / along);
  }
  return far > near ? far : 0;
}

/**
 * Height about 27 m, dark, with a paler crest: a leaning peak, a lower shoulder
 * and a broad foot, broken along flat faces. ESTIMATED: witnesses disagreed, and
 * no photograph is known to show this iceberg for certain.
 */
function buildBerg(): THREE.BufferGeometry {
  const blocks = [
    block(3, 15, [-9, 5, 1], [14, 23, 13]),
    block(11, 13, [13, 1, 0], [17, 14, 14]),
    block(23, 13, [-22, -2, 2], [14, 13, 12]),
    block(31, 16, [0, -27, 4], [33, 29, 20]),
  ];
  const g = new THREE.IcosahedronGeometry(1, 72);
  const p = g.attributes.position as THREE.BufferAttribute;
  const d = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    d.fromBufferAttribute(p, i).normalize();
    let r = 0;
    for (const k of blocks) r = Math.max(r, reach(k, d));
    let [x, y, z] = [d.x * r, d.y * r, d.z * r];
    // Weathering: runnels down the faces, chips along the edges.
    const run = ridge(x * 0.21 + 3, y * 0.05, z * 0.21);
    const chip = ridge(x * 0.62, y * 0.62 + 7, z * 0.62);
    const w = 1 - 0.07 * run * run - 0.05 * chip * chip + 0.03 * noise3(x * 1.7, y * 1.7, z * 1.7);
    x *= w; y *= w; z *= w;
    // The swell has cut a shallow notch at the water line.
    const notch = Math.exp(-(((y - 0.4) / 1.1) ** 2)) * 0.05;
    x *= 1 - notch; z *= 1 - notch;
    // Nothing above water reaches the ship's side; the ice that struck was below.
    if (y > -1) z = Math.max(z, -14.6 - Math.min(0, y + 1));
    p.setXYZ(i, x, y, z);
  }
  g.computeBoundingSphere();
  return g;
}

export function Iceberg() {
  const mesh = useRef<THREE.Mesh>(null);
  const geo = useMemo(buildBerg, []);
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        uniforms: {
          uHorizon: U.uHorizon, uZenith: U.uZenith, uAssist: U.uAssist, uFlash: U.uFlash,
          uCam: U.uCam, uUnder: U.uUnder, uDeep: U.uDeep, uExtinction: U.uExtinction, uDry: U.uDry,
          uLamp: { value: 1 },
        },
        vertexShader: /* glsl */ `
          varying vec3 vW; varying vec3 vL;
          void main(){ vL = position; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
        fragmentShader: /* glsl */ `
          ${NOISE}${WATER_FOG}
          uniform vec3 uHorizon; uniform vec3 uZenith; uniform vec3 uFlash; uniform float uAssist; uniform float uLamp;
          varying vec3 vW; varying vec3 vL;
          void main(){
            vec3 n = normalize(cross(dFdx(vW), dFdy(vW)));
            vec3 V = normalize(uCam - vW);
            if (dot(n, V) < 0.) n = -n;
            // Fine relief the mesh is too coarse to carry.
            float e = .12; vec3 q = vL * vec3(1.3, .7, 1.3);
            float f0 = fbm3(q); vec3 g = vec3(fbm3(q + vec3(e,0.,0.)), fbm3(q + vec3(0.,e,0.)), fbm3(q + vec3(0.,0.,e))) - f0;
            n = normalize(n - g / e * .16 * (1. - smoothstep(120., 420., length(uCam - vW))));
            float crest = smoothstep(7., 25., vL.y + 7. * (vnoise(vL * .22) - .3));
            vec3 alb = mix(vec3(.13,.155,.175), vec3(.70,.72,.72), crest * .8 + .07);
            // Clear, dark bands where meltwater froze again, and rime in the hollows.
            float band = vnoise(vec3(dot(vL, vec3(.10,.42,.06)) * 1.4, 2., 5.));
            alb *= mix(.62, 1.08, smoothstep(.22, .5, band)) * (.8 + .4 * f0);
            float up = .5 + .5 * n.y;
            vec3 c = alb * (uZenith * 1.9 + uHorizon * 1.5 * up * up + uHorizon * .35 * max(dot(n, normalize(vec3(-.4, .5, .7))), 0.)) * (1. + uAssist);
            c += pow(1. - max(dot(n, V), 0.), 3.) * uHorizon * .3;
            // Window light from the passing side of the ship.
            vec3 s = vec3(clamp(vW.x, -90., 62.), 17., 13.);
            vec3 L = s - vW; float d = length(L);
            c += alb * vec3(1.,.62,.32) * uLamp * max(dot(n, L / d) * .8 + .2, 0.) * 9. / (90. + d * d * .22);
            c += alb * uFlash * (.4 + .6 * up);
            // On a night this dark it was not seen until it was close.
            float seen = 1. - smoothstep(520., 1050., length(uCam - vW)) * (1. - uAssist * .6);
            if (seen < .004) discard;
            gl_FragColor = vec4(waterFog(c, vW), seen);
          }`,
      }),
    [],
  );
  useFrame(() => {
    const m = mesh.current;
    if (!m) return;
    const { iceberg: b, lights } = live.state;
    m.visible = b.visible && Math.abs(b.x) < 5200 && live.cut < 0.02;
    m.position.set(b.x, 0, b.z);
    m.rotation.y = b.yaw;
    mat.uniforms.uLamp.value = lights.main;
  }, -3);
  return <mesh ref={mesh} geometry={geo} material={mat} frustumCulled={false} renderOrder={20} onUpdate={(m) => m.layers.enable(LAYER_REFLECT)} />;
}

const CHUNKS = 90;
/** Ice that fell on the starboard side of the forward well deck. */
export function DeckIce() {
  const group = useRef<THREE.Group>(null);
  const inst = useRef<THREE.InstancedMesh>(null);
  const seeds = useMemo(() => {
    const r = mulberry32(41);
    const { x0, x1, y, halfWidth } = layout.wellDeck;
    return Array.from({ length: CHUNKS }, () => {
      const edge = r() ** 1.7;
      return {
        x: x0 + 1.5 + r() * (x1 - x0 - 3), y, z: halfWidth - 0.9 - edge * 5,
        s: 0.12 + r() ** 3 * 0.62, t: r() * 2.6, h: 5 + r() * 7,
        q: new THREE.Quaternion().setFromEuler(new THREE.Euler(r() * 6, r() * 6, r() * 6)),
      };
    });
  }, []);
  const m4 = useMemo(() => new THREE.Matrix4(), []);
  const pos = useMemo(() => new THREE.Vector3(), []);
  const scl = useMemo(() => new THREE.Vector3(), []);
  const last = useRef(-1);
  useFrame(() => {
    const s = live.state;
    const g = group.current;
    const im = inst.current;
    if (!g || !im) return;
    const on = s.t >= 300 && s.t < 9000 && live.cut < 0.5;
    g.visible = on;
    if (!on) return;
    applyPose(g, s.bow);
    const key = Math.min(s.t, 306);
    if (key === last.current) return;
    last.current = key;
    seeds.forEach((c, i) => {
      const u = Math.max(0, Math.min(1, (s.t - 300 - c.t) / 1.3));
      pos.set(c.x, c.y + c.s * 0.35 + (1 - u * u) * c.h, c.z + (1 - u) * 1.4);
      scl.setScalar(c.s * smoothstep(0, 0.02, u));
      im.setMatrixAt(i, m4.compose(pos, c.q, scl));
    });
    im.instanceMatrix.needsUpdate = true;
  }, -2);
  return (
    <group ref={group} visible={false}>
      <instancedMesh ref={inst} args={[undefined, undefined, CHUNKS]} frustumCulled={false}>
        <dodecahedronGeometry args={[1, 0]} />
        <meshStandardMaterial color="#a9c3cf" roughness={0.35} emissive="#7d91a0" emissiveIntensity={0.03} flatShading />
      </instancedMesh>
    </group>
  );
}
