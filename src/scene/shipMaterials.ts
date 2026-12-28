import * as THREE from 'three';
import { DAMAGE } from '../data/compartments';
import { COLLISION_T } from '../simulation/constants';
import { NOISE, WATER_FOG } from './glsl';
import { U } from './uniforms';

/**
 * One physical section of the ship: the whole hull before the breakup, then the
 * bow and the stern. Each has its own transform, lighting level and clip side.
 */
export interface SectionUniforms {
  uSecInv: { value: THREE.Matrix4 };
  /** 0 whole, +1 keep the bow side of the break, −1 keep the stern side. */
  uBreakSide: { value: number };
  uBreakX: { value: number };
  /** Electric light reaching this section, and its colour as voltage falls. */
  uLight: { value: THREE.Color };
  /** Cool light of the sky, plus rockets. */
  uFlash: { value: THREE.Color };
}

export const createSectionUniforms = (breakX: number): SectionUniforms => ({
  uSecInv: { value: new THREE.Matrix4() },
  uBreakSide: { value: 0 },
  uBreakX: { value: breakX },
  uLight: { value: new THREE.Color(1, 1, 1) },
  uFlash: { value: new THREE.Color(0, 0, 0) },
});

const lightMap = { value: null as THREE.Texture | null };
const hasLightMap = { value: 0 };
export function setShipLightMap(tex: THREE.Texture | null) {
  lightMap.value = tex;
  hasLightMap.value = tex ? 1 : 0;
}

const VERT_PARS = /* glsl */ `
  uniform mat4 uSecInv;
  varying vec3 vWorldP; varying vec3 vShipP;
  #ifdef SHIP_UV1
    varying vec2 vBakeUv;
  #endif
`;
const VERT_MAIN = /* glsl */ `
  #include <project_vertex>
  {
    vec4 wp_ = vec4(transformed, 1.);
    #ifdef USE_INSTANCING
      wp_ = instanceMatrix * wp_;
    #endif
    wp_ = modelMatrix * wp_;
    vWorldP = wp_.xyz; vShipP = (uSecInv * wp_).xyz;
    #ifdef SHIP_UV1
      vBakeUv = uv1;
    #endif
  }
`;

/** Shared discard logic: the sliding cutaway plane and the torn break. */
export const CLIP = /* glsl */ `
uniform float uCutZ; uniform float uCutaway; uniform float uBreakSide; uniform float uBreakX;
uniform int uHideN; uniform vec3 uHideMin[8]; uniform vec3 uHideMax[8];
void shipClip(vec3 p){
  for (int i = 0; i < uHideN; i++) if (all(greaterThan(p, uHideMin[i])) && all(lessThan(p, uHideMax[i]))) discard;
  if (uCutaway > .001 && p.z > uCutZ) discard;
  if (uBreakSide != 0.) {
    float j = (vnoise(vec3(p.y*.55, p.z*.35, 3.)) - .5) * 9. + (vnoise(vec3(p.y*2.1, p.z*1.7, 8.)) - .5) * 3.;
    // The decks part a little further aft than the keel.
    float edge = uBreakX + (p.y - 12.) * -.22 + j;
    if ((p.x - edge) * uBreakSide < 0.) discard;
  }
}
`;

/**
 * The openings on the starboard side (ILLUSTRATIVE place and shape, drawn wider
 * than the reports so they can be seen). Each appears as the ice reaches it.
 */
const DAMAGE_GLSL = /* glsl */ `
  uniform float uSim; uniform float uWall;
  // x: the opening, y: scraped and buckled plating round it, z: water drawn in.
  vec3 hullDamage(vec3 p){
    if (p.z < 2. || p.x < 50. || p.x > 123. || p.y > 9.) return vec3(0.);
    float reached = smoothstep(0., .6, uSim - ${COLLISION_T.toFixed(1)} - (120. - p.x) / 11.4);
    if (reached <= 0.) return vec3(0.);
    float o = 0., s = 0., f = 0.;
    vec3 seg[${DAMAGE.length}];
    ${DAMAGE.map((d, i) => `seg[${i}] = vec3(${d.x0.toFixed(1)}, ${d.x1.toFixed(1)}, ${d.y.toFixed(2)});`).join(' ')}
    float line = 0.;
    for (int i = 0; i < ${DAMAGE.length}; i++) {
      float mid = (seg[i].x + seg[i].y) * .5, half_ = (seg[i].y - seg[i].x) * .5;
      float u = (p.x - mid) / half_;
      float y = p.y - seg[i].z - (vnoise(vec3(p.x * .7, 4., 0.)) - .5) * .5;
      float open = (.10 + .13 * vnoise(vec3(p.x * 2.3, 1., 5.))) * sqrt(max(0., 1. - u * u));
      float aa = fwidth(p.y) * .7 + .015;
      o = max(o, 1. - smoothstep(open - aa, open + aa, abs(y)));
      float near = smoothstep(1.35, .8, abs(u));
      s = max(s, near * smoothstep(1.5, .1, abs(y)));
      float flow = vnoise(vec3(p.x * 1.5, abs(y) * 1.2 + uWall * 1.1, 2.)) * vnoise(vec3(p.x * 2.3, abs(y) * .8 + uWall * 1.6, 9.));
      f = max(f, smoothstep(1.08, .12, length(vec2(u * .95, y / 1.5))) * (.18 + flow));
    }
    return vec3(o, s, f) * reached;
  }
`;

/** Lamplight on a surface, with a soft shoulder so lit walls stay below the windows and lamps. */
const LAMPLIGHT = /* glsl */ `
  float lamplight(float root){ float b = root * root; return b * 1.3 / (1. + b * .85); }
`;

const FRAG_PARS = /* glsl */ `
  ${NOISE}${WATER_FOG}${CLIP}${LAMPLIGHT}
  #ifdef HULL_DAMAGE
    ${DAMAGE_GLSL}
  #endif
  uniform vec3 uLight; uniform vec3 uFlash; uniform float uAssist;
  uniform sampler2D uBake; uniform float uHasBake;
  varying vec3 vWorldP; varying vec3 vShipP;
  #ifdef SHIP_UV1
    varying vec2 vBakeUv;
  #endif
  // Anti-aliased line every \`period\` metres, \`w\` metres wide.
  float seam(float x, float period, float w){
    float f = abs(fract(x / period + .5) - .5) * period;
    float aa = fwidth(x) * .8 + 1e-4;
    float fade = 1. - smoothstep(period * .15, period * .45, aa);
    return (1. - smoothstep(w, w + aa, f)) * fade;
  }
`;

interface Recipe {
  color: number;
  roughness: number;
  metalness?: number;
  /** GLSL that may edit \`diffuseColor\` and \`rough_\`. */
  detail?: string;
  side?: THREE.Side;
}

const PLATES = (dark: number) => /* glsl */ `
  float strake = seam(vShipP.y - vShipP.x*vShipP.x*.00018, 1.85, .022);
  float row = floor((vShipP.y - vShipP.x*vShipP.x*.00018) / 1.85 + .5);
  float butt = seam(vShipP.x + row * 4.3, 9.14, .018);
  float tone = hash12(vec2(floor((vShipP.x + row*4.3) / 9.14 + .5), row));
  diffuseColor.rgb *= 1. + (tone - .5) * ${dark.toFixed(2)};
  diffuseColor.rgb *= 1. - .35 * max(strake, butt);
  rough_ += (tone - .5) * .16 + .1 * max(strake, butt);
`;

export const RECIPES: Record<string, Recipe> = {
  hull_black: { color: 0x15171a, roughness: 0.46, detail: PLATES(0.35) },
  hull_red: { color: 0x6b2119, roughness: 0.72, detail: PLATES(0.22) },
  hull_gold: { color: 0xc99a3a, roughness: 0.45 },
  white: {
    color: 0xe9e4d8,
    roughness: 0.55,
    detail: /* glsl */ `
      float pn = max(seam(vShipP.x, 2.74, .012), seam(vShipP.y, 2.6, .01));
      diffuseColor.rgb *= 1. - .10 * pn - .05 * vnoise(vShipP * vec3(.5,2.,.5));
    `,
  },
  deck_wood: {
    color: 0xa58a63,
    roughness: 0.78,
    detail: /* glsl */ `
      float plank = floor(vShipP.z / .13);
      float run = hash12(vec2(plank, 7.));
      float tone = hash12(vec2(plank, floor(vShipP.x / 7.3 + run)));
      float far = 1. - smoothstep(.02, .12, fwidth(vShipP.z));
      diffuseColor.rgb *= 1. + (tone - .5) * .3 * far;
      diffuseColor.rgb *= 1. - .5 * seam(vShipP.z, .13, .006) * far - .4 * seam(vShipP.x + run*7.3, 7.3, .008) * far;
    `,
  },
  deck_steel: { color: 0x4a4038, roughness: 0.8, detail: PLATES(0.2) },
  funnel_buff: {
    color: 0xc9935a,
    roughness: 0.6,
    side: THREE.DoubleSide,
    detail: /* glsl */ `
      float band = seam(vShipP.y, 2.1, .02);
      diffuseColor.rgb *= 1. - .22 * band;
      diffuseColor.rgb *= .93 + .12 * vnoise(vec3(vShipP.xz * 1.4, vShipP.y * .25));
    `,
  },
  funnel_black: { color: 0x101112, roughness: 0.7, side: THREE.DoubleSide },
  mast_brown: { color: 0x9a5a32, roughness: 0.65 },
  wood: { color: 0x6d4527, roughness: 0.6 },
  metal_dark: { color: 0x23262a, roughness: 0.5, metalness: 0.4 },
  metal_grey: { color: 0x7b7d7c, roughness: 0.5, metalness: 0.3 },
  brass: { color: 0xc9a96f, roughness: 0.35, metalness: 0.8 },
  bronze: { color: 0xa8763e, roughness: 0.38, metalness: 0.85 },
  rope: { color: 0x4d463b, roughness: 0.95 },
  canvas: { color: 0xc9c0ab, roughness: 0.95 },
  // Inside the torn ends, seen only after the breakup.
  torn: { color: 0x3b3430, roughness: 0.85, metalness: 0.2 },
  int_deck: { color: 0x5a4c3c, roughness: 0.85 },
  int_wall: { color: 0x7d776b, roughness: 0.85 },
  int_white: { color: 0xb4aea0, roughness: 0.8 },
  int_wood: { color: 0x553823, roughness: 0.75 },
  bulkhead: { color: 0x47423d, roughness: 0.85 },
  cut: { color: 0x3b3430, roughness: 0.85 },
  boiler: { color: 0x24211f, roughness: 0.7, metalness: 0.3 },
  engine: { color: 0x3a3a3a, roughness: 0.6, metalness: 0.4 },
  pipe: { color: 0x4d453c, roughness: 0.7 },
  glass: { color: 0x0b1116, roughness: 0.12, metalness: 0.1 },
};

/** `baked` says the geometry carries light-map coordinates (`uv1`); boats, railings and rigging do not. */
export function createShipMaterial(name: string, sec: SectionUniforms, baked: boolean): THREE.MeshStandardMaterial {
  const r = RECIPES[name] ?? RECIPES.metal_grey;
  const mat = new THREE.MeshStandardMaterial({
    name,
    color: r.color,
    roughness: r.roughness,
    metalness: r.metalness ?? 0,
    side: r.side ?? THREE.DoubleSide,
    vertexColors: false,
  });
  if (baked) mat.defines = { ...mat.defines, SHIP_UV1: '' };
  if (name === 'hull_red') mat.defines = { ...mat.defines, HULL_DAMAGE: '' };
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, sec, {
      uCam: U.uCam, uUnder: U.uUnder, uDeep: U.uDeep, uExtinction: U.uExtinction, uDry: U.uDry,
      uCutZ: U.uCutZ, uCutaway: U.uCutaway, uAssist: U.uAssist, uSim: U.uSim, uWall: U.uWall,
      uHideN: U.uHideN, uHideMin: U.uHideMin, uHideMax: U.uHideMax,
      uBake: lightMap, uHasBake: hasLightMap,
    });
    // Three only declares uv1 when a stock map uses it.
    const uv1 = baked ? '#if !defined( USE_UV1 )\nattribute vec2 uv1;\n#endif\n' : '';
    sh.vertexShader = uv1 + VERT_PARS + sh.vertexShader.replace('#include <project_vertex>', VERT_MAIN);
    sh.fragmentShader =
      FRAG_PARS +
      sh.fragmentShader
        .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n shipClip(vShipP);')
        .replace(
          '#include <roughnessmap_fragment>',
          `float rough_ = 0.;
           { ${r.detail ?? ''} }
           #ifdef HULL_DAMAGE
             vec3 dmg_ = hullDamage(vShipP);
             float graze = seam(vShipP.y + vnoise(vShipP * vec3(.3, 2., 0.)) * .5, .23, .03);
             diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.30, .31, .31) * (.45 + graze), dmg_.y * .7);
             diffuseColor.rgb *= 1. - dmg_.x;
           #endif
           #include <roughnessmap_fragment>
           roughnessFactor = clamp(roughnessFactor + rough_, .05, 1.);`,
        )
        .replace(
          '#include <emissivemap_fragment>',
          /* glsl */ `#include <emissivemap_fragment>
          float ao_ = 1.;
          #ifdef SHIP_UV1
            if (uHasBake > .5) {
              vec3 bk = texture2D(uBake, vBakeUv).rgb;
              ao_ = bk.g;
              totalEmissiveRadiance += diffuseColor.rgb * uLight * lamplight(bk.r);
            }
          #else
            totalEmissiveRadiance += diffuseColor.rgb * uLight * ${(r.metalness ? 0.006 : 0.03).toFixed(3)};
          #endif
          #ifdef HULL_DAMAGE
            if (uUnder > .5) totalEmissiveRadiance += vec3(.23, .61, .72) * (dmg_.z * .5 * (1. - dmg_.x) + dmg_.y * (1. - dmg_.x) * .035);
          #endif
          if (uUnder > .5) {
            vec3 gn = normalize(cross(dFdx(vWorldP), dFdy(vWorldP)));
            float caust = vnoise(vec3(vWorldP.xz * .35, vWorldP.y * .1));
            totalEmissiveRadiance += (diffuseColor.rgb * 1.35 / (1. + 3. * dot(diffuseColor.rgb, vec3(.3, .6, .1))) + .010) * vec3(1.25,.84,.90) * (.30 + .55 * max(gn.y, 0.) + .55 * max(gn.z, 0.)) * (.55 + .9 * caust) * exp(min(vWorldP.y, 0.) * .02);
          }
          totalEmissiveRadiance += diffuseColor.rgb * uFlash * ao_ * (.55 + .45 * normalize(cross(dFdx(vWorldP), dFdy(vWorldP))).y);
          `,
        )
        .replace(
          '#include <aomap_fragment>',
          '#include <aomap_fragment>\n reflectedLight.indirectDiffuse *= ao_; reflectedLight.directDiffuse *= mix(1., ao_, .6);',
        )
        .replace(
          '#include <opaque_fragment>',
          '#include <opaque_fragment>\n gl_FragColor.rgb = waterFog(gl_FragColor.rgb, vWorldP);',
        );
  };
  mat.customProgramCacheKey = () => `ship-${name}-${baked ? 1 : 0}`;
  return mat;
}

/** Every lit opening on the ship, shaded as glass with a warm room behind it. */
export function createWindowMaterial(sec: SectionUniforms): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    name: 'windows',
    side: THREE.DoubleSide,
    // Panes sit a centimetre or two off the plating; from far off that is too fine to tell apart.
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8,
    vertexColors: true,
    uniforms: {
      ...sec,
      uCam: U.uCam, uUnder: U.uUnder, uDeep: U.uDeep, uExtinction: U.uExtinction, uDry: U.uDry,
      uCutZ: U.uCutZ, uCutaway: U.uCutaway, uSim: U.uSim,
      uHideN: U.uHideN, uHideMin: U.uHideMin, uHideMax: U.uHideMax,
    },
    vertexShader: /* glsl */ `
      uniform mat4 uSecInv; varying vec3 vWorldP; varying vec3 vShipP; varying vec2 vUv; varying vec3 vInfo;
      void main(){
        vec4 w = modelMatrix * vec4(position, 1.);
        vWorldP = w.xyz; vShipP = (uSecInv * w).xyz; vUv = uv; vInfo = color.rgb;
        gl_Position = projectionMatrix * viewMatrix * w;
      }`,
    fragmentShader: /* glsl */ `
      ${NOISE}${WATER_FOG}${CLIP}
      uniform vec3 uLight; uniform vec3 uFlash; uniform float uSim;
      varying vec3 vWorldP; varying vec3 vShipP; varying vec2 vUv; varying vec3 vInfo;
      void main(){
        shipClip(vShipP);
        float seed = vInfo.r, deck = vInfo.g * 10., kind = vInfo.b;
        vec2 p = vUv * 2. - 1.;
        float shape = kind < .25 ? length(p) : max(abs(p.x), abs(p.y));
        float aa = fwidth(shape) + 1e-3;
        float pane = 1. - smoothstep(.80 - aa, .80 + aa, shape);
        float rim = 1. - smoothstep(1. - aa, 1. + aa * .2, shape);
        if (rim < .02) discard;
        // Which rooms are lit. More cabins wake as word spreads (illustrative).
        float woken = smoothstep(1200., 3600., uSim);
        float share = deck < 4.5 ? mix(.50, .66, woken)
                    : deck < 6.5 ? mix(.56, .80, woken)
                    : deck < 8.5 ? .86 : (deck < 9.5 ? .10 : .85);
        float on = step(seed, share);
        float level = .55 + .75 * fract(seed * 57.31);
        vec3 warm = mix(vec3(1., .54, .22), vec3(1., .74, .44), fract(seed * 23.7));
        float glow = mix(.65, 1.1, smoothstep(-1., .9, p.y));
        if (kind > .75) glow *= 1. - .5 * max(1. - smoothstep(.0,.07,abs(p.x)), 1. - smoothstep(.0,.05,abs(p.y - .35)));
        else if (kind > .25) glow *= 1. - .4 * (1. - smoothstep(.0,.08,abs(p.x)));
        float dim = kind < .25 ? 2.7 : 1.9;
        vec3 room = warm * uLight * on * level * glow * dim + uFlash * .02 + vec3(.0012,.0022,.0032);
        vec3 frame = vec3(.02) * (uFlash + .1) + warm * uLight * .03;
        vec3 c = mix(frame, room, pane);
        gl_FragColor = vec4(waterFog(c, vWorldP), 1.);
      }`,
  });
}
