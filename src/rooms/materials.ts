import * as THREE from 'three';
import { MeshBVH, acceleratedRaycast } from 'three-mesh-bvh';
import { NOISE } from '../scene/glsl';
import { U } from '../scene/uniforms';
import type { RoomData } from './types';

/**
 * Room surfaces. All light is baked: the maps (or the vertices) say how much of
 * each source reaches a point, and these uniforms say how strongly each burns
 * now. Fine grain is drawn by the shader from the material's kind, so a wall
 * holds up at arm's length without large pictures.
 */
export interface RoomUniforms {
  uLightMap: { value: THREE.Texture };
  uMaskMap: { value: THREE.Texture };
  /** Main electric light, second light, night sky, and a little light so nothing is lost altogether. */
  uMain: { value: THREE.Color };
  uSecond: { value: THREE.Color };
  uSky: { value: THREE.Color };
  uFill: { value: THREE.Color };
  /** Strength of the stored reflections. */
  uShine: { value: THREE.Color };
  /** Glow of lamp glass on each source. */
  uGlow: { value: THREE.Color };
  uGlowB: { value: THREE.Color };
  /** World height of the water in the room. */
  uWater: { value: number };
  uRoomInv: { value: THREE.Matrix4 };
  uBoxMin: { value: THREE.Vector3[] };
  uBoxMax: { value: THREE.Vector3[] };
}

const BOXES = 8;

export function createRoomUniforms(data: RoomData, light: THREE.Texture, mask: THREE.Texture): RoomUniforms {
  const far = 1e4;
  const boxes = data.bounds.slice(0, BOXES);
  const col = () => ({ value: new THREE.Color(0, 0, 0) });
  return {
    uLightMap: { value: light },
    uMaskMap: { value: mask },
    uMain: col(), uSecond: col(), uSky: col(), uFill: col(), uShine: col(), uGlow: col(), uGlowB: col(),
    uWater: { value: -1000 },
    uRoomInv: { value: new THREE.Matrix4() },
    uBoxMin: { value: Array.from({ length: BOXES }, (_, i) => (boxes[i] ? new THREE.Vector3(...boxes[i].map((r) => Math.min(...r))) : new THREE.Vector3(far, far, far))) },
    uBoxMax: { value: Array.from({ length: BOXES }, (_, i) => (boxes[i] ? new THREE.Vector3(...boxes[i].map((r) => Math.max(...r))) : new THREE.Vector3(far, far, far))) },
  };
}

type Kind =
  | 'wood' | 'paint' | 'metal' | 'lino' | 'cloth' | 'leather' | 'paper' | 'rubber' | 'cable' | 'grating'
  | 'glass' | 'pane' | 'glow' | 'glowb' | 'dial';

/**
 * Grain for each kind. May change `diffuseColor`, `rough_` and `bump_` (height in
 * metres). `g` is metres on the surface, x along the grain; `fine(w)` fades a
 * pattern of width w metres before it turns to shimmer.
 */
const GRAIN: Partial<Record<Kind, string>> = {
  wood: /* glsl */ `
    float wob = vnoise(vec3(g.x * 1.1, g.y * 5., 1.)) * 1.6;
    float ring = vnoise(vec3(g.x * .8, g.y * 26. + wob * 3., 2.));
    float vein = vnoise(vec3(g.x * 5., g.y * 170. + wob * 9., 7.));
    float pore = smoothstep(.62, .9, vnoise(vec3(g.x * 38., g.y * 900., 5.)));
    float a = fine(.03), b = fine(.006), c = fine(.0016);
    diffuseColor.rgb *= 1. + (ring - .5) * .28 * a + (vein - .5) * .2 * b;
    diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.62, .5, .42), pore * .5 * c);
    rough_ += (ring - .5) * .1 * a + pore * .12 * c;
    bump_ = -pore * .00005 * c;`,
  grating: /* glsl */ `
    float wob = vnoise(vec3(g.x * 2., g.y * 9., 1.));
    float ring = vnoise(vec3(g.x * 1.6, g.y * 60. + wob * 5., 2.));
    float worn = vnoise(vec3(vShipR * 1.7));
    float b = fine(.012);
    diffuseColor.rgb *= .92 + (ring - .5) * .4 * b + (worn - .5) * .26;
    rough_ += (worn - .5) * .12;
    bump_ = ring * .0002 * b;`,
  paint: /* glsl */ `
    float brush = vnoise(vec3(g.x * 9., g.y * 260., 3.));
    float cloud = vnoise(vShipR * 2.1) * .6 + vnoise(vShipR * 7.3) * .4;
    float b = fine(.004);
    diffuseColor.rgb *= 1. + (cloud - .5) * .07;
    // Old enamel darkens where hands and dust collect.
    diffuseColor.rgb *= mix(vec3(.80, .74, .64), vec3(1.), smoothstep(.0, .55, open_));
    rough_ += (cloud - .5) * .14 + (brush - .5) * .08 * b;
    bump_ = brush * .00002 * b;`,
  metal: /* glsl */ `
    float smear = vnoise(vShipR * 23.) * .5 + vnoise(vShipR * 71.) * .5;
    float scratch = vnoise(vec3(g.x * 60., g.y * 1900., 3.));
    float b = fine(.0012);
    diffuseColor.rgb *= mix(vec3(.46, .38, .30), vec3(1.), smoothstep(.05, .7, open_));
    diffuseColor.rgb *= .9 + .2 * smear;
    rough_ += (smear - .45) * .22 + (scratch - .5) * .1 * b;`,
  lino: /* glsl */ `
    float cloud = vnoise(vShipR * vec3(5., 1., 5.));
    float fleck = vnoise(vShipR * vec3(180., 20., 180.));
    float wear = vnoise(vShipR * vec3(.9, .2, .9) + 4.);
    float b = fine(.008);
    diffuseColor.rgb *= 1. + (cloud - .5) * .14 + (fleck - .5) * .2 * b;
    rough_ += (wear - .5) * .22 + (fleck - .5) * .08 * b;
    bump_ = fleck * .00004 * b;`,
  cloth: /* glsl */ `
    float b = fine(.0032);
    vec2 w = g / .0032;
    float over = step(.5, fract((floor(w.x) + floor(w.y)) * .5));
    float yarn = mix(abs(sin(w.x * 3.1416)), abs(sin(w.y * 3.1416)), over);
    float nap = vnoise(vShipR * 34.) * .6 + vnoise(vShipR * 9.) * .4;
    diffuseColor.rgb *= (.82 + .36 * nap) * mix(.86, .62 + .5 * yarn, b);
    bump_ = yarn * .0003 * b;`,
  leather: /* glsl */ `
    float b = fine(.004);
    float cells = vnoise(vShipR * 310.) * .6 + vnoise(vShipR * 720.) * .4;
    float crease = vnoise(vShipR * 21.);
    diffuseColor.rgb *= .84 + .3 * crease - .16 * smoothstep(.5, .2, cells) * b;
    rough_ += (crease - .5) * .2;
    bump_ = cells * .00022 * b;`,
  paper: /* glsl */ `
    float fibre = vnoise(vec3(g * 420., 2.));
    diffuseColor.rgb *= .95 + .08 * vnoise(vShipR * 14.) + (fibre - .5) * .07 * fine(.003);`,
  rubber: /* glsl */ `
    float dust = vnoise(vShipR * 46.);
    diffuseColor.rgb *= .9 + .25 * dust;
    rough_ += (dust - .5) * .16;`,
  cable: /* glsl */ `
    float b = fine(.0016);
    float plait = abs(sin((g.x + g.y) / .0016 * 1.57)) * abs(sin((g.x - g.y) / .0016 * 1.57));
    diffuseColor.rgb *= mix(.8, .55 + .6 * plait, b);
    bump_ = plait * .00012 * b;`,
};

const VERT_PARS = /* glsl */ `
  uniform mat4 uRoomInv;
  varying vec3 vWorldR; varying vec3 vShipR; varying vec2 vGrain;
  #ifdef ROOM_MAPPED
    centroid varying vec2 vBake;
  #else
    centroid varying vec4 vBakeA; centroid varying vec2 vBakeB;
  #endif
`;
const VERT_MAIN = /* glsl */ `
  #include <project_vertex>
  {
    vec4 wr_ = modelMatrix * vec4(transformed, 1.);
    vWorldR = wr_.xyz; vShipR = (uRoomInv * wr_).xyz; vGrain = uv;
    #ifdef ROOM_MAPPED
      vBake = uv1;
    #else
      vBakeA = color; vBakeB = color_1.rg;
    #endif
  }
`;

/** What water does to a surface under it or just above it. Shared by every room material. */
const WET = /* glsl */ `
  uniform float uWater; uniform float uWall;
  float waterAt(vec2 p){ return uWater + (vnoise(vec3(p * 1.6, uWall * .7)) - .5) * .028 + (vnoise(vec3(p * 6., uWall * 1.3)) - .5) * .008; }
  vec3 drowned(vec3 c, vec3 wp){
    float d = waterAt(wp.xz) - wp.y;
    if (d < -.16) return c;
    // A dark damp edge above the surface, a bright thread along it, green depths below.
    float damp = smoothstep(-.16, -.02, d + (vnoise(wp * 5.) - .5) * .08);
    c *= 1. - .45 * damp;
    if (d > 0.) {
      float path = d * 1.6 + .15;
      float light = dot(c, vec3(.3, .6, .1));
      c = c * exp(-path * vec3(1.5, .62, .56)) + vec3(.016, .046, .046) * (.25 + light) * (1. - exp(-path * 1.1));
    }
    float aa = fwidth(d) + .002;
    return c * (1. + 1.6 * (1. - smoothstep(aa, aa * 2.2, abs(d - .004))));
  }
`;

const FRAG_PARS = /* glsl */ `
  ${NOISE}${WET}
  uniform vec3 uMain; uniform vec3 uSecond; uniform vec3 uSky; uniform vec3 uFill; uniform vec3 uShine; uniform vec3 uGlow; uniform vec3 uGlowB;
  uniform sampler2D uLightMap; uniform sampler2D uMaskMap;
  varying vec3 vWorldR; varying vec3 vShipR; varying vec2 vGrain;
  #ifdef ROOM_MAPPED
    centroid varying vec2 vBake;
  #else
    centroid varying vec4 vBakeA; centroid varying vec2 vBakeB;
  #endif
  float fine(float w){ return 1. - smoothstep(w * .3, w * 1.1, max(length(dFdx(vGrain)), length(dFdy(vGrain)))); }
  vec3 bumped(vec3 n, vec3 p, float h){
    vec3 sx = dFdx(p), sy = dFdy(p);
    vec3 r1 = cross(sy, n), r2 = cross(n, sx);
    float det = dot(sx, r1);
    vec3 grad = sign(det) * (dFdx(h) * r1 + dFdy(h) * r2);
    return normalize(abs(det) * n - grad);
  }
`;

function dress(source: THREE.MeshStandardMaterial, mapped: boolean, u: RoomUniforms): THREE.MeshStandardMaterial {
  const kind = (source.name.split('_')[0] as Kind) || 'paint';
  const clear = kind === 'glass';
  const glow = kind === 'glow' || kind === 'glowb';
  const mat = new THREE.MeshStandardMaterial({
    name: source.name,
    color: source.color,
    map: source.map,
    roughness: source.roughness,
    metalness: source.metalness,
    emissive: glow ? source.emissive : new THREE.Color(0),
    emissiveIntensity: glow ? source.emissiveIntensity : 0,
    transparent: clear,
    depthWrite: !clear,
    side: THREE.DoubleSide,
  });
  if (kind === 'pane') {
    mat.color.setRGB(0.004, 0.006, 0.009);
    mat.roughness = 0.04;
    mat.metalness = 0;
  }
  // The stored attributes are light, not paint, so three's own vertex colours stay off.
  mat.defines = { ...mat.defines, ...(mapped ? { ROOM_MAPPED: '' } : {}) };
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u, { uWall: U.uWall });
    const pars = mapped
      ? '#if !defined( USE_UV1 )\nattribute vec2 uv1;\n#endif\n'
      : '#if !defined( USE_COLOR_ALPHA )\nattribute vec4 color;\n#endif\nattribute vec4 color_1;\n';
    sh.vertexShader = pars + VERT_PARS + sh.vertexShader.replace('#include <project_vertex>', VERT_MAIN);
    sh.fragmentShader =
      FRAG_PARS +
      sh.fragmentShader
        .replace(
          '#include <map_fragment>',
          /* glsl */ `#include <map_fragment>
          #ifdef ROOM_MAPPED
            vec3 main_ = texture2D(uLightMap, vBake).rgb; vec3 mask_ = texture2D(uMaskMap, vBake).rgb;
          #else
            vec3 main_ = vBakeA.rgb; vec3 mask_ = vec3(vBakeA.a, vBakeB);
          #endif
          main_ *= main_; mask_ *= mask_;
          float open_ = mask_.r, rough_ = 0., bump_ = 0.;
          { vec2 g = vGrain; ${GRAIN[kind] ?? ''} }`,
        )
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = clamp(roughnessFactor + rough_, .04, 1.);')
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n ${kind in GRAIN ? 'normal = bumped(normal, -vViewPosition, bump_);' : ''}`)
        .replace(
          '#include <lights_fragment_end>',
          /* glsl */ `
          {
            // Only the baked light counts in here; the lights of the scene outside are dropped.
            vec3 lit_ = main_ * uMain + mask_.g * uSecond + mask_.b * uSky + open_ * uFill;
            reflectedLight.directDiffuse = vec3(0.); reflectedLight.directSpecular = vec3(0.);
            #if defined( RE_IndirectDiffuse )
              irradiance = lit_ * PI;
            #endif
            #if defined( RE_IndirectSpecular )
              // Reflections were stored at one spot. Dim corners get less of them.
              float here_ = dot(main_, vec3(.3, .6, .1)) + mask_.g;
              radiance *= uShine * mix(.16, 1., smoothstep(.0, .07, here_)) * mix(.35, 1., open_);
              radiance += mask_.b * uSky * .5;
              iblIrradiance = lit_ * PI;
            #endif
          }
          #include <lights_fragment_end>`,
        )
        .replace(
          '#include <emissivemap_fragment>',
          glow
            ? /* glsl */ `#include <emissivemap_fragment>
              // Glass round a lamp: brightest where one looks straight through it.
              float face_ = abs(dot(normalize(vNormal), normalize(vViewPosition)));
              totalEmissiveRadiance *= ${kind === 'glow' ? 'uGlow' : 'uGlowB'} * mix(.45, 1.15, face_ * face_);`
            : '#include <emissivemap_fragment>',
        )
        .replace(
          '#include <opaque_fragment>',
          /* glsl */ `
          ${clear ? 'diffuseColor.a = clamp(.035 + .5 * pow(1. - abs(dot(normal, normalize(vViewPosition))), 4.) + dot(totalSpecular, vec3(.6)), 0., .9); outgoingLight = totalSpecular / max(diffuseColor.a, .05) + totalDiffuse * .2;' : ''}
          #include <opaque_fragment>
          gl_FragColor.rgb = drowned(gl_FragColor.rgb, vWorldR);`,
        );
  };
  mat.customProgramCacheKey = () => `room-${kind}-${mapped ? 1 : 0}`;
  return mat;
}

/** Gives every mesh of a room its material. Returns the solid, fixed ones, ready for quick ray casts. */
export function dressRoom(model: THREE.Object3D, u: RoomUniforms): THREE.Mesh[] {
  const mats = new Map<string, THREE.MeshStandardMaterial>();
  const solid: THREE.Mesh[] = [];
  model.traverse((o) => {
    if (!(o instanceof THREE.Mesh)) return;
    const src = o.material as THREE.MeshStandardMaterial;
    const mapped = o.geometry.hasAttribute('uv1');
    const key = `${src.name}:${mapped}`;
    let m = mats.get(key);
    if (!m) mats.set(key, (m = dress(src, mapped, u)));
    o.material = m;
    const kind = src.name.split('_')[0];
    if (kind === 'glass') o.renderOrder = 3;
    let fixed = !kind.startsWith('gl');
    for (let p: THREE.Object3D | null = o; p && p !== model; p = p.parent) if (/^(clock|telegraph|wheel|compass|turn)_|^(key_arm|spark)/.test(p.name)) fixed = false;
    if (fixed) solid.push(o);
  });
  return solid;
}

/** Builds the search trees a tap and the markers need. A few tens of milliseconds a room. */
export function indexSolid(solid: THREE.Mesh[]) {
  for (const m of solid) {
    if (m.geometry.boundsTree) continue;
    m.geometry.boundsTree = new MeshBVH(m.geometry, { maxLeafTris: 8 });
    m.raycast = acceleratedRaycast;
  }
}

/** The surface of the water inside a room: level with the horizon while the room leans, and only within its walls. */
export function createWaterMaterial(u: RoomUniforms): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ name: 'room-water', color: 0x0c2422, roughness: 0.12, metalness: 0, transparent: true, side: THREE.DoubleSide });
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u, { uWall: U.uWall });
    sh.vertexShader =
      'uniform mat4 uRoomInv; varying vec3 vWorldR; varying vec3 vShipR;\n' +
      sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vWorldR = (modelMatrix * vec4(transformed, 1.)).xyz; vShipR = (uRoomInv * vec4(vWorldR, 1.)).xyz;');
    sh.fragmentShader =
      `${NOISE}
      uniform float uWall; uniform vec3 uShine; uniform vec3 uMain; uniform vec3 uFill; uniform vec3 uBoxMin[${BOXES}]; uniform vec3 uBoxMax[${BOXES}];
      varying vec3 vWorldR; varying vec3 vShipR;
      float swell_(vec2 p){ return vnoise(vec3(p * 1.6, uWall * .7)) * .030 + vnoise(vec3(p * 6., uWall * 1.3)) * .009 + vnoise(vec3(p * 17., uWall * 2.1)) * .0022; }
      ` +
      sh.fragmentShader
        .replace(
          '#include <clipping_planes_fragment>',
          `#include <clipping_planes_fragment>
          bool in_ = false;
          for (int i = 0; i < ${BOXES}; i++) if (all(greaterThan(vShipR, uBoxMin[i])) && all(lessThan(vShipR, uBoxMax[i]))) in_ = true;
          if (!in_) discard;`,
        )
        .replace(
          '#include <normal_fragment_maps>',
          `#include <normal_fragment_maps>
          { float e = .012, h = swell_(vWorldR.xz);
            vec3 nw = normalize(vec3(h - swell_(vWorldR.xz + vec2(e, 0.)), e, h - swell_(vWorldR.xz + vec2(0., e))));
            normal = normalize((viewMatrix * vec4(nw, 0.)).xyz); if (dot(normal, normalize(vViewPosition)) < 0.) normal = -normal; }`,
        )
        .replace(
          '#include <lights_fragment_end>',
          `{ reflectedLight.directDiffuse = vec3(0.); reflectedLight.directSpecular = vec3(0.);
            #if defined( RE_IndirectDiffuse )
              irradiance = (uMain * vec3(.30, .24, .18) + uFill) * PI;
            #endif
            #if defined( RE_IndirectSpecular )
              radiance *= uShine; iblIrradiance = vec3(0.);
            #endif
          }
          #include <lights_fragment_end>`,
        )
        .replace(
          '#include <opaque_fragment>',
          `float graze_ = pow(1. - abs(dot(normal, normalize(vViewPosition))), 4.);
          diffuseColor.a = clamp(.42 + .5 * graze_ + dot(totalSpecular, vec3(.4)), 0., .97);
          #include <opaque_fragment>`,
        );
  };
  mat.customProgramCacheKey = () => 'room-water';
  return mat;
}
