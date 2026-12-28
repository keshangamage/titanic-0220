import * as THREE from 'three';
import { NOISE } from './glsl';
import { compartmentUniforms, COMPARTMENT_GLSL } from './Cutaway';
import { U } from './uniforms';

/** Colours for the opened hull. ILLUSTRATIVE: chosen to be read, not matched. */
const COLORS: Record<string, [number, number]> = {
  // sRGB colour, how much warm light it returns
  cut: [0xd9cdb4, 1],
  bulkhead: [0xf1e2bd, 1.15],
  int_deck: [0x7c6a52, 1],
  int_wall: [0x8d8272, 1],
  int_white: [0xcfc6b4, 1],
  int_wood: [0x7a4f2f, 1],
  boiler: [0x5e5a55, 1.5],
  engine: [0x7f847f, 1.5],
  pipe: [0x866d51, 1.3],
  cargo: [0x7a6040, 0.9],
  coal: [0x2a2b2f, 1],
  brass: [0xc9a96f, 1.3],
  torn: [0x3b3a39, 0.8],
};

/**
 * One light for the whole section: soft lamplight from above and in front, less
 * where the model is enclosed. Below its compartment's water line a surface
 * takes on the colour of the water it lies in.
 */
export function createInteriorMaterial(name: string): THREE.ShaderMaterial {
  const [hex, gain] = COLORS[name] ?? COLORS.int_wall;
  return new THREE.ShaderMaterial({
    name,
    side: THREE.DoubleSide,
    vertexColors: true,
    uniforms: {
      ...compartmentUniforms, uSim: U.uSim, uWall: U.uWall, uLampOn: U.uLampOn,
      uColor: { value: new THREE.Color(hex) }, uGain: { value: gain }, uCut: { value: name === 'cut' || name === 'bulkhead' ? 1 : 0 },
      uBoiler: { value: name === 'boiler' ? 1 : 0 },
    },
    vertexShader: /* glsl */ `
      varying vec3 vW; varying vec3 vL; varying vec3 vN; varying vec2 vLit;
      void main(){
        vL = position; vN = normalize(normal);
        #ifdef USE_COLOR_ALPHA
          vLit = vec2(color.r, color.a * color.a);
        #elif defined( USE_COLOR )
          vLit = vec2(color.r, .5);
        #else
          vLit = vec2(1., .5);
        #endif
        vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */ `
      ${NOISE}${COMPARTMENT_GLSL}
      uniform vec3 uColor; uniform float uGain; uniform float uCut; uniform float uBoiler; uniform float uSim; uniform float uWall; uniform float uLampOn;
      varying vec3 vW; varying vec3 vL; varying vec3 vN; varying vec2 vLit;
      void main(){
        vec3 n = normalize(gl_FrontFacing ? vN : -vN);
        if (n.z < 0.) n.z *= -.4;
        float key = max(dot(n, normalize(vec3(.35, .75, .55))), 0.);
        float fill = .5 + .5 * n.z;
        // Deeper into the far side of the hull it grows darker.
        float into = exp(vL.z * .055);
        // Baked lamplight, plus a little even light so dark corners stay readable.
        vec3 c = uColor * uGain * vec3(1., .70, .40) * uLampOn * vLit.y * .30;
        c += uColor * uGain * mix(vec3(.55, .75, 1.), vec3(1., .82, .62), uLampOn) * (.050 + .125 * key + .055 * fill) * vLit.x * into;
        c = mix(c, uColor * mix(vec3(.10,.13,.16), vec3(.36,.30,.22), uLampOn), uCut);
        int k = compartmentAt(vL.x);
        float lv = levelAt(k);
        float wet = smoothstep(-.05, .05, lv - vW.y) * step(vL.y, 19.8);
        c = mix(c, c * vec3(.30, .62, .72) + vec3(.004, .018, .024), wet * (uCut > .5 ? .55 : .9));
        gl_FragColor = vec4(c, 1.);
      }`,
  });
}
