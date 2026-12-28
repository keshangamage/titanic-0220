import { useFrame } from '@react-three/fiber';
import { useMemo, useRef } from 'react';
import * as THREE from 'three';
import { mulberry32 } from '../simulation/keyframes';
import { live } from './live';
import { U } from './uniforms';

const COUNT = 700;
const BOX = 70;

/** Fine particles in the water. ILLUSTRATIVE: they give the empty sea a scale. */
export function Drift() {
  const ref = useRef<THREE.Points>(null);
  const geo = useMemo(() => {
    const r = mulberry32(5);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(Array.from({ length: COUNT * 3 }, () => r() * BOX), 3));
    return g;
  }, []);
  const mat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        uniforms: { uCam: U.uCam, uWall: U.uWall, uTravel: U.uTravel, uPx: { value: 1 } },
        vertexShader: /* glsl */ `
          uniform vec3 uCam; uniform float uWall; uniform float uTravel; uniform float uPx; varying float vA;
          void main(){
            vec3 p = position + vec3(-uTravel, -uWall * .06, sin(uWall * .1 + position.x) * .4);
            p = mod(p - uCam, ${BOX.toFixed(1)}) - ${(BOX / 2).toFixed(1)} + uCam;
            vec4 v = viewMatrix * vec4(p, 1.); float d = -v.z;
            vA = smoothstep(.5, 4., d) * (1. - smoothstep(16., 34., d)) * step(p.y, -.3);
            gl_Position = projectionMatrix * v; gl_PointSize = clamp(26. / d, 1., 5.) * uPx;
          }`,
        fragmentShader: /* glsl */ `varying float vA; void main(){ float r = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vec3(.05,.11,.13) * exp(-r * r * 3.) * vA, 1.); }`,
      }),
    [],
  );
  useFrame(({ gl }) => {
    if (!ref.current) return;
    ref.current.visible = U.uUnder.value > 0.5 && live.cut < 0.5;
    mat.uniforms.uPx.value = gl.getPixelRatio();
  }, -2);
  return <points ref={ref} geometry={geo} material={mat} frustumCulled={false} renderOrder={70} visible={false} />;
}
