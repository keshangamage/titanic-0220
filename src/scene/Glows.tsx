import { useFrame } from '@react-three/fiber';
import { useMemo } from 'react';
import * as THREE from 'three';
import layout from '../data/ship-layout.json';
import { BREAK_X } from '../data/motion';
import { LAYER_REFLECT } from './layers';
import { live } from './live';
import { applyPose } from './Ship';
import { U } from './uniforms';

interface Lamp { x: number; y: number; z: number; color?: string; name?: string; arcDeg?: number }

/** Middle of the arc each navigation light shows over, as a direction in the ship's frame. */
function arcOf(l: Lamp): [number, number, number] {
  if (!l.arcDeg) return [1, 0, -2];
  const half = THREE.MathUtils.degToRad(l.arcDeg / 2);
  const mid = l.name === 'port' ? -half : l.name === 'starboard' ? half : l.name === 'stern' ? Math.PI : 0;
  return [Math.cos(mid), Math.sin(mid), Math.cos(half)];
}

/** Halos for lamps too small to model: deck lamps, masthead light, sidelights. */
export function Glows() {
  const geo = useMemo(() => {
    const pos: number[] = [];
    const col: number[] = [];
    const arc: number[] = [];
    const c = new THREE.Color();
    const add = (l: Lamp, hex: string, size: number) => {
      pos.push(l.x, l.y, l.z);
      c.set(hex);
      col.push(c.r, c.g, c.b, size);
      arc.push(...arcOf(l));
    };
    for (const l of layout.deckLamps as unknown as Lamp[]) add(l, '#ffb469', 0.55);
    for (const l of layout.navLights as unknown as Lamp[]) {
      const hex = l.color === 'red' ? '#ff2a14' : l.color === 'green' ? '#19e08a' : '#ffe2b0';
      add(l, hex, l.name === 'masthead' ? 1.5 : 1);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('aCol', new THREE.Float32BufferAttribute(col, 4));
    g.setAttribute('aArc', new THREE.Float32BufferAttribute(arc, 3));
    return g;
  }, []);
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        uniforms: {
          uBow: { value: new THREE.Matrix4() }, uStern: { value: new THREE.Matrix4() }, uBroken: { value: 0 },
          uBowL: { value: 1 }, uSternL: { value: 1 }, uPx: { value: 1 }, uUnder: U.uUnder, uCutaway: U.uCutaway,
        },
        vertexShader: /* glsl */ `
          attribute vec4 aCol; attribute vec3 aArc; uniform mat4 uBow; uniform mat4 uStern; uniform float uBroken; uniform float uBowL; uniform float uSternL;
          uniform float uPx; uniform float uUnder; uniform float uCutaway; varying vec3 vC;
          void main(){
            bool aft = position.x < ${BREAK_X.toFixed(1)};
            mat4 m = aft && uBroken > .5 ? uStern : uBow;
            vec4 w = m * vec4(position, 1.);
            // Screens keep each navigation light to its own arc.
            vec3 eye = transpose(mat3(m)) * (cameraPosition - w.xyz);
            float inArc = smoothstep(aArc.z - .03, aArc.z + .03, dot(normalize(eye.xz + 1e-4), aArc.xy));
            // Clear of the lamp's own housing.
            w.xyz += normalize(cameraPosition - w.xyz) * .7;
            vec4 v = viewMatrix * w; float d = -v.z;
            float drown = exp(min(w.y, 0.) * .5) * (1. - uUnder * .8);
            float level = (aft ? uSternL : uBowL) * drown * (1. - .85 * uCutaway * step(0., position.z));
            level *= inArc;
            vC = aCol.rgb * level * mix(1., .35, smoothstep(200., 900., d)) * smoothstep(1.5, 5., d);
            gl_Position = level < .003 ? vec4(2., 2., 2., 1.) : projectionMatrix * v;
            gl_PointSize = clamp(aCol.a * 1700. / d, 5., 80.) * uPx;
          }`,
        fragmentShader: /* glsl */ `varying vec3 vC; void main(){
          float r = length(gl_PointCoord - .5) * 2.; if (r > 1.) discard;
          float a = exp(-r * r * 22.) * 2.2 + exp(-r * r * 4.) * .16 * (1. - r);
          gl_FragColor = vec4(vC * a, 1.); }`,
      }),
    [],
  );
  const o = useMemo(() => new THREE.Object3D(), []);
  useFrame(({ gl }) => {
    const s = live.state;
    const u = mat.uniforms;
    applyPose(o, s.bow);
    o.updateMatrix();
    (u.uBow.value as THREE.Matrix4).copy(o.matrix);
    applyPose(o, s.stern);
    o.updateMatrix();
    (u.uStern.value as THREE.Matrix4).copy(o.matrix);
    u.uBroken.value = s.broken ? 1 : 0;
    u.uBowL.value = s.lights.bow;
    u.uSternL.value = s.lights.stern;
    u.uPx.value = gl.getPixelRatio();
  }, -2);
  return <points geometry={geo} material={mat} frustumCulled={false} renderOrder={62} onUpdate={(p) => p.layers.enable(LAYER_REFLECT)} />;
}
