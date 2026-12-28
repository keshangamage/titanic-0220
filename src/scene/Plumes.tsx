import { useFrame } from '@react-three/fiber';
import { useMemo, useRef } from 'react';
import * as THREE from 'three';
import layout from '../data/ship-layout.json';
import { mulberry32 } from '../simulation/keyframes';
import { usePrefs } from '../state/store';
import { NOISE } from './glsl';
import { LAYER_REFLECT } from './layers';
import { live } from './live';
import { applyPose } from './Ship';
import { U } from './uniforms';

/**
 * Smoke from the first three funnels and steam from the pipes beside them. How
 * much there is follows ship time. Its drift is ambient, so it looks right at
 * any playback speed and while paused. The fourth funnel only breathes a trace:
 * it carried ventilation and galley fumes, not boiler smoke.
 */
export function Plumes() {
  const quality = usePrefs((s) => s.resolvedQuality);
  const per = quality === 'low' ? 26 : 54;
  const group = useRef<THREE.Group>(null);
  const geo = useMemo(() => {
    const r = mulberry32(77);
    const list: number[] = [];
    const src: number[] = [];
    const f = layout.funnels;
    const pipes = layout.steamPipes;
    f.forEach((q, i) => {
      for (let k = 0; k < per; k++) {
        list.push(q.topX + (r() - 0.5) * q.length * 0.6, q.topY, (r() - 0.5) * q.width * 0.6);
        src.push(k / per + r() * 0.01, r(), i === 3 ? 0.12 : 1, 0);
      }
    });
    pipes.forEach((q) => {
      for (let k = 0; k < per; k++) {
        list.push(q.x, q.y, q.z);
        src.push(k / per + r() * 0.01, r(), 1, 1);
      }
    });
    const base = new THREE.PlaneGeometry(1, 1);
    const g = new THREE.InstancedBufferGeometry();
    g.index = base.index;
    g.setAttribute('position', base.attributes.position);
    g.setAttribute('uv', base.attributes.uv);
    g.setAttribute('aO', new THREE.InstancedBufferAttribute(new Float32Array(list), 3));
    g.setAttribute('aS', new THREE.InstancedBufferAttribute(new Float32Array(src), 4));
    g.instanceCount = src.length / 4;
    return g;
  }, [per]);
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, side: THREE.DoubleSide,
        blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
        uniforms: {
          uWall: U.uWall, uHorizon: U.uHorizon, uZenith: U.uZenith, uFlash: U.uFlash, uAssist: U.uAssist,
          uSmoke: { value: 0 }, uSteam: { value: 0 }, uWind: { value: 0 }, uGlow: { value: 1 },
        },
        vertexShader: /* glsl */ `
          attribute vec3 aO; attribute vec4 aS; uniform float uWall; uniform float uSmoke; uniform float uSteam; uniform float uWind;
          varying vec2 vUv; varying float vA; varying float vK; varying float vSeed; varying float vAge;
          void main(){
            float steam = aS.w; float life = mix(17., 7.5, steam);
            float k = fract(aS.x + uWall / life);
            float rise = mix(8. * (1. - exp(-k*2.2)) + 5. * k, 46. * (1. - exp(-k * 3.)), steam);
            // In still air smoke climbs instead of lying down behind the funnels.
            rise *= mix(mix(3.6, .62, smoothstep(0., 8., uWind)), 1., steam);
            vec3 p = aO; p.y += rise;
            p.x -= uWind * k * life * .82;
            float sw = k * mix(7., 11., steam);
            p.x += sin(aS.y * 40. + k * 3.) * sw * .45; p.z += cos(aS.y * 71. + k * 2.4) * sw * .45;
            float size = mix(3.4 + k * 15., 1.6 + k * 17., steam);
            vec4 w = modelMatrix * vec4(p, 1.);
            vec3 right = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
            vec3 up = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
            float a = aS.y * 6.28 + k * (aS.y - .5) * 3.; mat2 R = mat2(cos(a), sin(a), -sin(a), cos(a));
            vec2 q = R * position.xy * size;
            w.xyz += right * q.x + up * q.y;
            vUv = uv; vK = steam; vSeed = aS.y; vAge = k;
            float amt = mix(uSmoke, uSteam, steam) * aS.z;
            vA = amt * smoothstep(0., .06, k) * pow(1. - k, 1.35) * mix(.32, .5, steam);
            gl_Position = vA < .002 ? vec4(2.,2.,2.,1.) : projectionMatrix * viewMatrix * w;
          }`,
        fragmentShader: /* glsl */ `
          ${NOISE}
          uniform vec3 uHorizon; uniform vec3 uZenith; uniform vec3 uFlash; uniform float uGlow; uniform float uAssist;
          varying vec2 vUv; varying float vA; varying float vK; varying float vSeed; varying float vAge;
          void main(){
            vec2 p = vUv * 2. - 1.; float r = length(p);
            float n = fbm3(vec3(p * 1.7 + vSeed * 30., vSeed * 9. + vAge * 1.6));
            float a = smoothstep(1., .15, r + (n - .5) * .9) * vA;
            if (a < .003) discard;
            vec3 alb = mix(vec3(.10,.095,.09), vec3(.85,.88,.9), vK);
            vec3 c = alb * ((uHorizon * .9 + uZenith * 1.5) * (1. + uAssist) + uFlash * 1.4);
            // Lit from below by the ship while it is still close to the funnel.
            c += alb * vec3(1.,.6,.3) * uGlow * mix(.05, .085, vK) * exp(-vAge * 5.) * (.7 - p.y * .4);
            gl_FragColor = vec4(c * a, a);
          }`,
      }),
    [],
  );
  useFrame(() => {
    const s = live.state;
    const g = group.current;
    if (!g) return;
    applyPose(g, s.bow);
    g.visible = !s.broken && U.uUnder.value < 0.5 && (s.smoke > 0.01 || s.steam > 0.01);
    mat.uniforms.uSmoke.value = s.smoke;
    mat.uniforms.uSteam.value = s.steam * (1 - 0.8 * live.cut);
    mat.uniforms.uWind.value = s.speed;
    mat.uniforms.uGlow.value = s.lights.main;
  }, -2);
  return (
    <group ref={group}>
      <mesh geometry={geo} material={mat} frustumCulled={false} renderOrder={60} onUpdate={(o) => o.layers.enable(LAYER_REFLECT)} />
    </group>
  );
}
