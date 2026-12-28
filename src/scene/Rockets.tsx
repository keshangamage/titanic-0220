import { useFrame } from '@react-three/fiber';
import { useMemo, useRef } from 'react';
import * as THREE from 'three';
import { mulberry32 } from '../simulation/keyframes';
import { LAYER_REFLECT } from './layers';
import { live } from './live';

const STARS = 70;
const TAIL = 46;

/** White distress rockets: a climbing light with a tail, then falling stars. */
export function Rockets() {
  const pts = useRef<THREE.Points>(null);
  const geo = useMemo(() => {
    const r = mulberry32(8);
    const n = STARS + TAIL;
    const seed = new Float32Array(n * 4);
    for (let i = 0; i < n; i++) {
      const u = r() * 2 - 1;
      const a = r() * Math.PI * 2;
      const q = Math.sqrt(1 - u * u);
      seed.set([q * Math.cos(a), u * 0.8 + 0.1, q * Math.sin(a), i < STARS ? r() : 2 + (i - STARS) / TAIL], i * 4);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 4));
    return g;
  }, []);
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        uniforms: { uP: { value: new THREE.Vector3() }, uAge: { value: 0 }, uBurst: { value: 0 }, uPx: { value: 1 } },
        vertexShader: /* glsl */ `
          attribute vec4 aSeed; uniform vec3 uP; uniform float uAge; uniform float uBurst; uniform float uPx; varying float vA;
          void main(){
            vec3 p = uP; float size = 3.;
            if (aSeed.w >= 2.) {
              float k = aSeed.w - 2.;
              p.y -= k * 26. + k * k * 20.; p.xz += aSeed.xz * k * 1.4;
              vA = uBurst > 0. ? 0. : (1. - k) * 1.1 * smoothstep(0., .5, uAge); size = mix(7., 2.4, k);
            } else {
              float b = uBurst;
              float spread = (1. - exp(-b * 5.)) * (17. + aSeed.w * 15.);
              p += aSeed.xyz * spread; p.y -= b * b * 34.;
              float life = 1. - smoothstep(.45 + aSeed.w * .4, .7 + aSeed.w * .3, b);
              vA = b > 0. ? life * (1.5 + 3.5 * exp(-b * 16.)) : 0.; size = 4.6;
            }
            vec4 v = viewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * v;
            gl_PointSize = clamp(size * 260. / -v.z, 2., 22.) * uPx;
          }`,
        fragmentShader: /* glsl */ `varying float vA; void main(){ float r = length(gl_PointCoord-.5)*2.; gl_FragColor = vec4(vec3(1.,.97,.9)*exp(-r*r*4.5)*vA*3., 1.); }`,
      }),
    [],
  );
  useFrame(({ gl }) => {
    const p = pts.current;
    if (!p) return;
    const r = live.state.rockets[0];
    p.visible = Boolean(r) && live.cut < 0.5;
    if (!r) return;
    mat.uniforms.uP.value.set(r.position[0], r.position[1], r.position[2]);
    mat.uniforms.uAge.value = r.age;
    mat.uniforms.uBurst.value = r.burst;
    mat.uniforms.uPx.value = gl.getPixelRatio();
  }, -2);
  return <points ref={pts} geometry={geo} material={mat} frustumCulled={false} visible={false} onUpdate={(o) => o.layers.enable(LAYER_REFLECT)} />;
}
