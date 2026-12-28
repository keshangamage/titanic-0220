import { useFrame, useThree } from '@react-three/fiber';
import { useEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { KNOT } from '../simulation/constants';
import { travelAt } from '../simulation/sceneState';
import { usePrefs } from '../state/store';
import { NOISE, SKY, WATER_FOG } from './glsl';
import { LAYER_REFLECT } from './layers';
import { live } from './live';
import { U } from './uniforms';
import { createWaveTexture, SWELL } from './waveTexture';

const f = (n: number) => n.toFixed(4);
const SWELL_GLSL = `float swell(vec2 p){ return ${SWELL.map(
  (s) => `${f(s.a)}*sin(${f(s.ax)}*p.x + ${f(s.az)}*p.y + ${f(s.w)}*uWall)`,
).join(' + ')}; }`;

/** Rings that grow with distance: dense at the eye, one mesh to the horizon. */
function polarGrid(rings: number, segs: number, rMin: number, rMax: number): THREE.BufferGeometry {
  const pos = new Float32Array((rings * segs + 1) * 3);
  const idx: number[] = [];
  for (let i = 0; i < rings; i++) {
    const r = rMin * Math.pow(rMax / rMin, i / (rings - 1));
    for (let j = 0; j < segs; j++) {
      const a = ((j + (i % 2) * 0.5) / segs) * Math.PI * 2;
      pos.set([Math.cos(a) * r, 0, Math.sin(a) * r], (1 + i * segs + j) * 3);
    }
  }
  for (let j = 0; j < segs; j++) idx.push(0, 1 + ((j + 1) % segs), 1 + j);
  for (let i = 0; i < rings - 1; i++)
    for (let j = 0; j < segs; j++) {
      const a = 1 + i * segs + j;
      const b = 1 + i * segs + ((j + 1) % segs);
      const c = a + segs;
      const d = b + segs;
      idx.push(a, b, c, b, d, c);
    }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(idx);
  return g;
}

/** Lookup from metres run to the second they were run, for the age of the wake. */
function passTimeTexture(): { tex: THREE.DataTexture; max: number } {
  const n = 512;
  const max = travelAt(9900);
  const data = new Float32Array(n);
  let t = 0;
  for (let i = 0; i < n; i++) {
    const target = (i / (n - 1)) * max;
    while (t < 9900 && travelAt(t) < target) t += 0.5;
    data[i] = t;
  }
  const tex = new THREE.DataTexture(data, n, 1, THREE.RedFormat, THREE.FloatType);
  tex.magFilter = tex.minFilter = THREE.NearestFilter;
  tex.needsUpdate = true;
  return { tex, max };
}

const VERT = /* glsl */ `
  uniform vec3 uCam; uniform float uWall; uniform float uTravel;
  varying vec3 vW;
  ${SWELL_GLSL}
  void main(){
    vec3 w = vec3(position.x + uCam.x, 0., position.z + uCam.z);
    float r = length(position.xz);
    w.y = swell(w.xz) * (1. - smoothstep(300., 1400., r)) - r * r / 14866000.;
    vW = w;
    gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.);
  }`;

const FRAG = /* glsl */ `
  precision highp float;
  ${NOISE}${SKY}${WATER_FOG}
  uniform sampler2D uWaves; uniform sampler2D uRefl; uniform sampler2D uReflDepth;
  uniform mat4 uReflVP; uniform mat4 uReflInvVP; uniform float uHasRefl;
  uniform float uWall; uniform float uSim; uniform float uTravel; uniform float uShipSpeed; uniform float uAppSpeed;
  uniform sampler2D uPass; uniform float uPassMax;
  uniform sampler2D uHullTex; uniform mat4 uShipInv; uniform float uBroken; uniform float uCutZ; uniform float uCutaway;
  uniform vec4 uChurn[4];
  uniform vec3 uGlow; uniform vec3 uFlash; uniform int uTaps;
  varying vec3 vW;

  // Hull half-breadth in metres. x: -140..132 along the ship, y: 0..28 above the keel.
  float hullHalf(vec3 p){
    vec2 uv = vec2((p.x + 140.) / 272., p.y / 28.);
    if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1.) return -1.;
    return texture2D(uHullTex, uv).r;
  }
  vec3 waveSlope(vec2 p, float dist, out float var){
    // Three octaves at unrelated scales and headings hide the tile.
    float still = 1. / (1. + uAppSpeed / 70.);
    vec2 a = p / 9.7, b = mat2(.82,.57,-.57,.82) * p / 38., c = mat2(.31,-.95,.95,.31) * p / 173.;
    vec4 A = texture2D(uWaves, a + vec2(.021,.013) * uWall);
    vec4 B = texture2D(uWaves, b - vec2(.0085,-.006) * uWall);
    vec4 C = texture2D(uWaves, c + vec2(.0021,.0032) * uWall);
    float wa = .0165 * still, wb = .0135 * mix(1., still, .6), wc = .0085;
    // Patches of slightly livelier and glassier water.
    float patchy = .72 + .56 * smoothstep(.3, .7, texture2D(uWaves, p / 1450.).z);
    wa *= patchy; wb *= patchy;
    vec2 bs = mat2(.82,-.57,.57,.82) * B.xy, cs = mat2(.31,.95,-.95,.31) * C.xy;
    vec2 s = A.xy * wa + bs * wb + cs * wc;
    vec3 v = vec3(A.z - dot(A.xy, A.xy)*.5, B.z - dot(B.xy, B.xy)*.5, C.z - dot(C.xy, C.xy)*.5);
    var = max(0., v.x)*wa*wa + max(0., v.y)*wb*wb + max(0., v.z)*wc*wc + 6e-6;
    return vec3(s, 0.);
  }
  float rnd2(vec2 p){ return texture2D(uWaves, p).x; }

  // White water. Every term is a function of ship time and distance run.
  float wake(vec3 w){
    float X = w.x + uTravel;              // position in the water, not the ship
    float aft = -128. - w.x;              // metres astern of the propellers
    float foam = 0.;
    float z = abs(w.z);
    vec2 q = vec2(X, w.z);
    // Broken water is drawn out along the flow, never across it.
    vec2 fl = q * vec2(.34, 1.);
    float tex = .5 + .20 * texture2D(uWaves, fl/19.).y + .18 * texture2D(uWaves, fl/7.3 + .3).y + .13 * texture2D(uWaves, fl/2.9 + .7).y + .10 * rnd2(q/5.1 + .2);
    if (aft > -6.) {
      float passX = (X + 128.) / uPassMax;
      float age = passX < 0. ? 40. + (-(X + 128.)) / 11.5 + uSim : uSim - texture2D(uPass, vec2(clamp(passX,0.,1.), .5)).r;
      age = max(age, 0.);
      float half_ = 9. + 5.5 * sqrt(min(age, 400.) * .55);
      float body = smoothstep(half_ * 1.08, half_ * .2, z);
      float life = exp(-age / 24.) * .62 + exp(-age / 150.) * .2;
      float edge = smoothstep(half_*1.15, half_*.92, z) * smoothstep(half_*.62, half_*.9, z) * exp(-age/90.);
      foam += (body * life + edge * .55) * smoothstep(-6., 4., aft);
    }
    float run = clamp(uShipSpeed / 11.4, 0., 1.);
    if (run > .02) {
      // The thin bow sheet and the line of broken water along the side.
      vec3 lp = (uShipInv * vec4(w, 1.)).xyz;
      float hb = max(hullHalf(lp), 0.);
      float off = z - hb;
      float along = 129. - w.x;
      if (along > -3. && w.x > -134.) {
        float sheetW = .7 + along * .052;
        float bow = smoothstep(sheetW + 1.2, sheetW * .4, off) * exp(-along / 46.) * 1.25;
        float side = smoothstep(2.6 + along*.006, .2, off) * (.32 + .1*sin(along*.11));
        float arm = exp(-pow((off - along * .19) / (.8 + along * .022), 2.)) * exp(-along / 90.) * .75;
        foam += (bow + side + arm) * run * smoothstep(-3., 1.5, along);
      } else if (w.x <= -128.) {
        float ang = z - 10. - (129. - w.x) * .19;
        foam += exp(-pow(ang / (5. + (129.-w.x)*.018), 2.)) * exp(-(129.-w.x) / 420.) * .22 * run;
      }
    }
    for (int i = 0; i < 4; i++) {
      vec4 c = uChurn[i];
      if (c.w > .001) {
        float d = length(w.xz - c.xy);
        foam += c.w * smoothstep(c.z, c.z * .25, d) * (.6 + .4 * rnd2(w.xz/11. + uSim*.013));
      }
    }
    return clamp(foam * smoothstep(.36, 1.08, tex + foam * .34), 0., 1.);
  }

  vec3 fetchRefl(vec3 P, out float hit){
    vec4 c = uReflVP * vec4(P, 1.);
    vec2 uv = c.xy / c.w * .5 + .5;
    vec2 inside = step(vec2(0.), uv) * step(uv, vec2(1.));
    vec4 s = texture2D(uRefl, uv) * inside.x * inside.y * step(0., c.w);
    hit = s.a;
    return s.rgb;
  }

  void main(){
    vec3 toCam = uCam - vW; float dist = length(toCam); vec3 V = toCam / dist;
    vec3 lp = (uShipInv * vec4(vW, 1.)).xyz;
    // The cutaway removes the sea between the eye and the section plane.
    if (uCutaway > .001 && lp.z > uCutZ && abs(lp.x) < 4000.) discard;
    float hb = hullHalf(lp);
    if (uBroken < .5 && hb > 0. && abs(lp.z) < hb - .12) discard;

    float var; vec2 sl = waveSlope(vW.xz + vec2(uTravel, 0.), dist, var).xy;
    // Ripples too fine to see at this range become glitter width instead.
    vec3 N = normalize(vec3(-sl.x, 1., -sl.y));
    float foam = wake(vW);

    if (uUnder > .5) {
      vec3 I = -V; vec3 n = vec3(N.x*2.5, -1., N.z*2.5); n = normalize(n);
      vec3 T = refract(I, n, 1.333);
      vec3 col;
      if (dot(T,T) < .01) col = uDeep * 3.4;
      else col = skyBase(normalize(vec3(T.x, abs(T.y), T.z))) * .8 + uGlow * .02 + uDeep * 3.;
      col += foam * vec3(.02,.035,.04);
      // Lost in the water long before the curve of the Earth would show it from below.
      if (dist > 900.) discard;
      vec3 veil = uDeep * (2.4 + 3.2 * smoothstep(-.6, .5, -V.y));
      gl_FragColor = vec4(mix(waterFog(col, vW - vec3(0.,.01,0.)), veil, smoothstep(180., 800., dist)), 1.);
      return;
    }

    float nv = clamp(dot(N, V), 0.004, 1.);
    float rough = sqrt(var);
    float F = .02 + .98 * pow(1. - nv, 5.) / (1. + 14. * rough);
    vec3 R = reflect(-V, N); R.y = abs(R.y) + rough * .6;
    vec3 sky = skyBase(normalize(R));

    vec3 refl = sky;
    if (uHasRefl > .5) {
      // Where would a perfect mirror look? Use that depth to place the image,
      // then spread it by the slopes the eye cannot resolve.
      vec3 R0 = reflect(-V, vec3(0.,1.,0.));
      vec4 c0 = uReflVP * vec4(vW, 1.);
      vec2 uv0 = c0.xy / c0.w * .5 + .5;
      float L = max(length(vW.xz) * .8, 30.);
      vec2 inn = step(vec2(0.), uv0) * step(uv0, vec2(1.));
      if (inn.x * inn.y > 0.) {
        float z0 = texture2D(uReflDepth, uv0).r;
        if (z0 < .99999) {
          vec4 h = uReflInvVP * vec4(uv0*2.-1., z0*2.-1., 1.);
          L = max(length(h.xyz / h.w - vW), .5);
        }
      }
      vec3 acc = vec3(0.); float cov = 0.;
      float j = ign(gl_FragCoord.xy);
      vec2 vh = normalize(V.xz + 1e-5);
      vec2 vp = vec2(-vh.y, vh.x);
      float sig = rough + .0045;
      for (int i = 0; i < 16; i++) {
        if (i >= uTaps) break;
        float u = (float(i) + j) / float(uTaps);
        // Rational approximation of a Gaussian quantile.
        float q = (u - .5) * 2.; float g = q * (1.02 + .9 * q*q*q*q);
        float k = fract(float(i) * .618 + j * 1.7) - .5;
        vec2 s = sl + vh * g * sig * 1.55 + vp * k * sig * 1.3;
        vec3 Ri = reflect(-V, normalize(vec3(-s.x, 1., -s.y)));
        Ri.y = max(Ri.y, .0008);
        float a; vec3 r = fetchRefl(vW + Ri * L, a);
        acc += r; cov += a;
      }
      acc /= float(uTaps); cov /= float(uTaps);
      // Broken into many small facets, lamplight loses some of its colour.
      acc = mix(acc, vec3(dot(acc, vec3(.4, .45, .15))), .22) * 1.12;
      refl = sky * (1. - cov) + acc;
    }

    float nearShip = exp(-pow(max(length(vec2(max(abs(vW.x) - 105., 0.), max(abs(vW.z) - 14., 0.))), 0.) / 34., 1.3));
    vec3 foamCol = (uHorizon * 1.7 + uZenith * 2.) * (1. + uAssist) + uGlow * nearShip * .10 + uFlash * .25;
    float alpha = clamp(F + smoothstep(900., 5000., dist), 0., 1.);
    vec3 col = refl * F + uDeep * max(alpha - F, 0.);
    // Low light lies along the wake; far off it thins to a faint road.
    float fa = foam * mix(.8, .22, smoothstep(140., 900., dist));
    col = mix(col, foamCol, fa); alpha = mix(alpha, 1., fa);

    // Dissolve the last kilometres into the sky so there is no hard edge.
    float haze = 1. - exp(-pow(dist / 9000., 1.5));
    col = mix(col, skyBase(vec3(0.,.004,0.)) , haze * .8); alpha = max(alpha, haze);
    gl_FragColor = vec4(col, alpha);
  }`;

export function Ocean() {
  const { gl, size, scene } = useThree();
  const dpr = useThree((s) => s.viewport.dpr);
  const quality = usePrefs((s) => s.resolvedQuality);
  const mesh = useRef<THREE.Mesh>(null);

  const geo = useMemo(
    () => (quality === 'low' ? polarGrid(90, 128, 1, 70000) : polarGrid(150, 220, 0.8, 70000)),
    [quality],
  );

  const mat = useMemo(() => {
    const pass = passTimeTexture();
    return new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: FRAG,
      transparent: true,
      depthWrite: true,
      side: THREE.DoubleSide,
      blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
      blendSrcAlpha: THREE.OneFactor,
      blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
      uniforms: {
        uZenith: U.uZenith, uHorizon: U.uHorizon, uSkyRot: U.uSkyRot, uAssist: U.uAssist,
        uCam: U.uCam, uUnder: U.uUnder, uDeep: U.uDeep, uExtinction: U.uExtinction, uDry: U.uDry, uFlash: U.uFlash,
        uWall: U.uWall, uSim: U.uSim, uTravel: U.uTravel, uShipSpeed: U.uShipSpeed,
        uHullTex: U.uHullTex, uShipInv: U.uShipInv, uCutZ: U.uCutZ, uCutaway: U.uCutaway,
        uBroken: { value: 0 },
        uAppSpeed: { value: 0 },
        uWaves: { value: createWaveTexture() },
        uPass: { value: pass.tex }, uPassMax: { value: pass.max },
        uRefl: { value: null as THREE.Texture | null },
        uReflDepth: { value: null as THREE.Texture | null },
        uReflVP: { value: new THREE.Matrix4() }, uReflInvVP: { value: new THREE.Matrix4() },
        uHasRefl: { value: 0 },
        uChurn: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) },
        uGlow: { value: new THREE.Color(1, 0.62, 0.3) },
        uTaps: { value: 12 },
      },
    });
  }, []);

  const target = useMemo(() => {
    const t = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType, samples: 0 });
    t.depthTexture = new THREE.DepthTexture(16, 16, THREE.UnsignedIntType);
    return t;
  }, []);
  const vcam = useMemo(() => {
    const c = new THREE.PerspectiveCamera();
    c.layers.set(LAYER_REFLECT);
    return c;
  }, []);

  useEffect(() => {
    const scale = { low: 0.3, medium: 0.45, high: 0.6 }[quality];
    const pr = gl.getPixelRatio();
    target.setSize(
      Math.max(16, Math.round(size.width * pr * scale)),
      Math.max(16, Math.round(size.height * pr * scale)),
    );
    mat.uniforms.uTaps.value = { low: 6, medium: 9, high: 14 }[quality];
  }, [quality, size, dpr, gl, target, mat]);

  useEffect(
    () => () => {
      target.dispose();
    },
    [target],
  );

  // Runs after cameras and ship transforms (priority order), before the composer.
  useFrame(({ camera }) => {
    const cam = camera as THREE.PerspectiveCamera;
    const u = mat.uniforms;
    const s = live.state;
    if (!s || live.covered) return;
    u.uAppSpeed.value = live.apparentSpeed;
    u.uBroken.value = s.broken ? 1 : 0;
    s.churn.forEach((c, i) => (u.uChurn.value as THREE.Vector4[])[i].set(c.x, c.z, c.radius, c.amount));
    (u.uGlow.value as THREE.Color).setRGB(1, 0.62, 0.3).multiplyScalar(s.lights.main);

    const above = U.uUnder.value < 0.5;
    u.uHasRefl.value = above ? 1 : 0;
    if (!above) return;

    vcam.fov = cam.fov;
    vcam.aspect = cam.aspect;
    vcam.near = cam.near;
    vcam.far = cam.far;
    // An open panel may have slid the picture sideways or up; the mirror follows.
    if (cam.view?.enabled) vcam.setViewOffset(cam.view.fullWidth, cam.view.fullHeight, cam.view.offsetX, -cam.view.offsetY, cam.view.width, cam.view.height);
    else vcam.clearViewOffset();
    vcam.updateProjectionMatrix();
    vcam.position.copy(cam.position);
    vcam.position.y *= -1;
    // Mirror the orientation through the sea plane, keeping handedness.
    const q = cam.quaternion;
    vcam.quaternion.set(-q.x, q.y, -q.z, q.w);
    vcam.updateMatrixWorld(true);
    // Widen slightly so ripples near the frame edge still find an image.
    vcam.projectionMatrix.elements[0] *= 0.94;
    vcam.projectionMatrix.elements[5] *= 0.94;
    obliqueNear(vcam);

    (u.uReflVP.value as THREE.Matrix4).multiplyMatrices(vcam.projectionMatrix, vcam.matrixWorldInverse);
    (u.uReflInvVP.value as THREE.Matrix4).copy(u.uReflVP.value).invert();

    const prev = gl.getRenderTarget();
    const bg = scene.background;
    scene.background = null;
    u.uRefl.value = null;
    u.uReflDepth.value = null;
    const oldAlpha = gl.getClearAlpha();
    gl.getClearColor(tmpColor);
    gl.setRenderTarget(target);
    gl.setClearColor(0x000000, 0);
    gl.clear(true, true, false);
    U.uUnder.value = 0;
    U.uCam.value.copy(vcam.position);
    gl.render(scene, vcam);
    U.uCam.value.copy(cam.position);
    gl.setRenderTarget(prev);
    gl.setClearColor(tmpColor, oldAlpha);
    scene.background = bg;
    u.uRefl.value = target.texture;
    u.uReflDepth.value = target.depthTexture;
  }, -1);

  return <mesh ref={mesh} geometry={geo} material={mat} frustumCulled={false} renderOrder={50} />;
}

const tmpColor = new THREE.Color();
const plane = new THREE.Plane();
const clip = new THREE.Vector4();
const q4 = new THREE.Vector4();

/** Clips the mirrored view at the sea surface (Lengyel's oblique near plane). */
function obliqueNear(cam: THREE.PerspectiveCamera) {
  plane.setComponents(0, 1, 0, 0.05).applyMatrix4(cam.matrixWorldInverse);
  clip.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant);
  const p = cam.projectionMatrix;
  q4.set(
    (Math.sign(clip.x) + p.elements[8]) / p.elements[0],
    (Math.sign(clip.y) + p.elements[9]) / p.elements[5],
    -1,
    (1 + p.elements[10]) / p.elements[14],
  );
  clip.multiplyScalar(2 / clip.dot(q4));
  p.elements[2] = clip.x;
  p.elements[6] = clip.y;
  p.elements[10] = clip.z + 1;
  p.elements[14] = clip.w;
  cam.projectionMatrixInverse.copy(p).invert();
}

export const FULL_AHEAD = 22.5 * KNOT;
