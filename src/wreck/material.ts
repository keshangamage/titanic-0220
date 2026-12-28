import * as THREE from 'three';
import type { ResolvedQuality } from '../state/store';
import type { WreckData } from './types';

/**
 * Light in black water. Two lamps are all there is: one the visitor carries and
 * one that hovers over the wreck. Water takes the red out of light within a few
 * metres, so rust is orange beside the lamp and blue-green beyond it.
 */

export interface WreckUniforms extends Record<string, THREE.IUniform> {
  uInv: THREE.IUniform<THREE.Matrix4>;
  uLocal: THREE.IUniform<THREE.Matrix4>;
  uEye: THREE.IUniform<THREE.Vector3>;
  uLamp: THREE.IUniform<THREE.Vector3>;
  uLampDir: THREE.IUniform<THREE.Vector3>;
  uLampOn: THREE.IUniform<number>;
  uLampVP: THREE.IUniform<THREE.Matrix4>;
  uLampMap: THREE.IUniform<THREE.Texture | null>;
  uHigh: THREE.IUniform<THREE.Vector3>;
  uHighDir: THREE.IUniform<THREE.Vector3>;
  uHighOn: THREE.IUniform<number>;
  uHighPower: THREE.IUniform<number>;
  uHighCos: THREE.IUniform<THREE.Vector2>;
  uHighVP: THREE.IUniform<THREE.Matrix4>;
  uHighMap: THREE.IUniform<THREE.Texture | null>;
  uGrit: THREE.IUniform<THREE.Texture | null>;
  uAssist: THREE.IUniform<number>;
  uTime: THREE.IUniform<number>;
}

export function createWreckUniforms(data: WreckData, grit: THREE.Texture, assist: THREE.IUniform<number>): WreckUniforms {
  const at = new THREE.Vector3(...data.above.at);
  const dir = new THREE.Vector3(...data.above.to).sub(at).normalize();
  const half = (data.above.angle / 2) * (Math.PI / 180);
  return {
    uInv: { value: new THREE.Matrix4() },
    uLocal: { value: new THREE.Matrix4() },
    uEye: { value: new THREE.Vector3() },
    uLamp: { value: new THREE.Vector3() },
    uLampDir: { value: new THREE.Vector3(1, 0, 0) },
    uLampOn: { value: 1 },
    uLampVP: { value: new THREE.Matrix4() },
    uLampMap: { value: null },
    uHigh: { value: at },
    uHighDir: { value: dir },
    uHighOn: { value: 1 },
    // As bright on what it is aimed at, however high it hangs.
    uHighPower: { value: at.distanceToSquared(new THREE.Vector3(...data.above.to)) },
    uHighCos: { value: new THREE.Vector2(Math.cos(half), Math.cos(half * 0.62)) },
    uHighVP: { value: new THREE.Matrix4() },
    uHighMap: { value: null },
    uGrit: { value: grit },
    uAssist: assist,
    uTime: { value: 0 },
  };
}

/** Steps along each line of sight in which light thrown back by the water is added up. */
const STEPS: Record<ResolvedQuality, number> = { high: 22, medium: 14, low: 8 };

const LIGHT = /* glsl */ `
  uniform vec3 uEye, uLamp, uLampDir, uHigh, uHighDir;
  uniform float uLampOn, uHighOn, uHighPower, uAssist;
  uniform vec2 uHighCos;
  uniform mat4 uLampVP, uHighVP;
  uniform highp sampler2DShadow uLampMap;
  uniform highp sampler2DShadow uHighMap;
  // What a metre of this water takes from red, green and blue.
  const vec3 SIGMA = vec3(.150, .058, .052);
  const vec3 WARM = vec3(1., .93, .80);
  const vec3 COLD = vec3(.97, 1., .90);

  float lampCone(vec3 d){ return smoothstep(.40, .93, dot(d, uLampDir)); }
  float highCone(vec3 d){ return smoothstep(uHighCos.x, uHighCos.y, dot(d, uHighDir)); }

  float tap(highp sampler2DShadow map, mat4 vp, vec3 p, float bias){
    vec4 q = vp * vec4(p, 1.);
    vec3 s = q.xyz / q.w * .5 + .5;
    if (q.w <= 0. || s.x <= 0. || s.y <= 0. || s.x >= 1. || s.y >= 1. || s.z >= 1.) return 1.;
    return texture(map, vec3(s.xy, s.z - bias));
  }
  float soft(highp sampler2DShadow map, mat4 vp, vec3 p, float bias, float r, float turn){
    vec4 q = vp * vec4(p, 1.);
    vec3 s = q.xyz / q.w * .5 + .5;
    if (q.w <= 0. || s.x <= 0. || s.y <= 0. || s.x >= 1. || s.y >= 1. || s.z >= 1.) return 1.;
    float c = cos(turn), n = sin(turn), sum = 0.;
    mat2 m = mat2(c, n, -n, c) * r;
    for (int i = 0; i < TAPS; i++) {
      float a = (float(i) + .5) / float(TAPS);
      float t = float(i) * 2.39996;
      sum += texture(map, vec3(s.xy + m * vec2(cos(t), sin(t)) * sqrt(a), s.z - bias));
    }
    return sum / float(TAPS);
  }

  float dither(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }

  /** Light thrown back to the eye by the water on the way to a point. */
  vec3 haze(vec3 dir, float far, float j){
    vec3 sum = vec3(0.);
    float T = min(far, 24.);
    float was = 0.;
    float cosH = dot(dir, uHighDir);
    float phase = .62 + .38 * cosH * cosH;
    for (int i = 0; i < STEPS; i++) {
      float u = (float(i) + j) / float(STEPS);
      float t = T * pow(u, 1.45);
      float next = T * pow((float(i) + 1.) / float(STEPS), 1.45);
      float dt = next - was;
      was = next;
      vec3 p = uEye + dir * t;
      vec3 a = p - uHigh;
      float d = length(a);
      float c = highCone(a / d);
      if (c > .001) sum += COLD * (c * uHighOn * uHighPower * 2.1 / (d * d) * phase * dt * tap(uHighMap, uHighVP, p, .0006)) * exp(-SIGMA * (d * .62 + t));
      vec3 b = p - uLamp;
      float e = dot(b, b) + .4;
      float l = sqrt(e);
      sum += WARM * (lampCone(b / l) * uLampOn * 9. / e * dt * .20) * exp(-SIGMA * (l + t));
    }
    // The black beyond has the faintest trace of blue in it.
    vec3 deep = vec3(.00012, .0008, .0011) * (1. + uAssist * 3.) * (1. - exp(-far * .16));
    return sum * .0027 + deep;
  }
`;

const VERT = /* glsl */ `
  attribute vec4 color;
  uniform mat4 uLocal;
  varying vec3 vP; varying vec3 vN; varying vec3 vBake; flat varying int vKind;
  invariant gl_Position;
  void main(){
    vec4 p = uLocal * vec4(position, 1.);
    vP = p.xyz; vN = mat3(uLocal) * normal; vN = dot(vN, vN) > 1e-6 ? normalize(vN) : vec3(0., 1., 0.);
    vBake = vec3(color.rg * color.rg, color.a);
    vKind = int(color.b * 255. / 16.);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
  }`;

const FRAG = /* glsl */ `
  ${LIGHT}
  uniform sampler2D uGrit; uniform float uTime;
  varying vec3 vP; varying vec3 vN; varying vec3 vBake; flat varying int vKind;

  // STEEL 0, RUST 1, WOOD 2, BRONZE 3, BRASS 4, SILT 5, CHINA 6, CABLE 7, CORAL 8, PAINT 9, GLASS 10
  void main(){
    vec3 N = (dot(vN, vN) > 1e-6 ? normalize(vN) : vec3(0., 1., 0.)) * (gl_FrontFacing ? 1. : -1.);
    vec3 toEye = uEye - vP; float far = length(toEye); vec3 V = toEye / far;
    float j = dither(gl_FragCoord.xy);

    // The crust: one tile of bumps laid on from three sides, drawn out downwards where the face is upright.
    vec3 w = pow(abs(N), vec3(4.)); w /= w.x + w.y + w.z;
    bool cloth = vKind == 5;
    float s1 = cloth ? .62 : vKind == 2 ? 2.7 : 1.15;
    vec2 tall = vec2(s1, s1 * (vKind == 2 ? .13 : .62));
    vec4 gx = texture2D(uGrit, vP.zy * tall), gy = texture2D(uGrit, vP.xz * s1), gz = texture2D(uGrit, vP.xy * tall);
    vec4 g = gx * w.x + gy * w.y + gz * w.z;
    float near = 1. - smoothstep(3., 11., far);
    vec4 fx = texture2D(uGrit, vP.zy * tall * 4.3 + .37), fy = texture2D(uGrit, vP.xz * s1 * 4.3 + .37), fz = texture2D(uGrit, vP.xy * tall * 4.3 + .37);
    vec4 f = fx * w.x + fy * w.y + fz * w.z;
    vec2 big = vP.xz * .17 + vP.y * vec2(.11, .07);
    float blotch = texture2D(uGrit, big).a * .65 + texture2D(uGrit, big.yx * 2.3 + .2).a * .35;
    float bump = vKind == 5 ? .30 : vKind == 2 ? .34 : vKind == 6 || vKind == 10 ? .12 : vKind == 4 || vKind == 3 ? .30 : vKind == 8 ? .4 : vKind == 9 ? .5 : 1.05;
    vec2 a = (gx.rg - .5) + (fx.rg - .5) * .8 * near, b = (gy.rg - .5) + (fy.rg - .5) * .8 * near, d = (gz.rg - .5) + (fz.rg - .5) * .8 * near;
    vec3 n = normalize(N - bump * (w.x * vec3(0., a.y, a.x) + w.y * vec3(b.x, 0., b.y) + w.z * vec3(d.x, d.y, 0.)) * 1.7);
    float h = g.b * .62 + f.b * .38;                       // height of the crust, 0 in the pits
    float pit = smoothstep(.22, .62, h);

    vec3 dark = vec3(.062, .023, .012), red = vec3(.27, .066, .018), orange = vec3(.56, .165, .030), ochre = vec3(.60, .29, .075);
    vec3 rust = mix(dark, red, pit);
    rust = mix(rust, orange, smoothstep(.42, .72, h * .6 + blotch * .5));
    rust = mix(rust, ochre, smoothstep(.60, .86, h * .45 + (1. - blotch) * .62) * .75);
    vec3 col = rust; float gloss = 0., shine = 20.;
    if (vKind == 0) col = mix(rust * .80, vec3(.092, .070, .052), smoothstep(.56, .78, blotch) * .5);
    else if (vKind == 1) { col = mix(rust, mix(red * 1.25, orange, blotch), smoothstep(.1, 1., vBake.z) * .7) * (.70 + .5 * pit); }
    else if (vKind == 2) { col = mix(vec3(.050, .023, .011), vec3(.215, .100, .038), pit * (.5 + .5 * f.b)); col = mix(col, vec3(.235, .165, .095), smoothstep(.62, .90, blotch) * .5); col = mix(col, red, smoothstep(.45, .25, blotch) * .35); }
    else if (vKind == 3) { col = mix(vec3(.105, .048, .018), vec3(.34, .165, .058), pit); col = mix(col, vec3(.33, .29, .20), smoothstep(.60, .80, f.b * .7 + blotch * .3) * .4); col = mix(col, orange * .8, smoothstep(.62, .40, blotch) * .6); gloss = .12; shine = 34.; }
    else if (vKind == 4) { col = mix(vec3(.12, .062, .022), vec3(.44, .27, .085), pit); col = mix(col, vec3(.17, .21, .15), smoothstep(.60, .82, blotch * .6 + f.b * .4) * .55); gloss = .26; shine = 60.; }
    else if (vKind == 5) { col = mix(vec3(.085, .054, .029), vec3(.27, .185, .100), smoothstep(.2, .8, h * .45 + blotch * .3 + f.b * .3)); col = mix(col, orange * .8, smoothstep(.60, .74, f.b) * .55 * smoothstep(.3, .7, blotch)); }
    else if (vKind == 6) { col = mix(vec3(.74, .73, .68), rust, smoothstep(.50, .78, blotch) * .7); gloss = .3; shine = 90.; }
    else if (vKind == 7) { col = mix(vec3(.030, .026, .023), rust, smoothstep(.45, .75, h) * .7); gloss = .05; }
    else if (vKind == 8) col = mix(vec3(.30, .145, .095), vec3(.42, .30, .23), h);
    else if (vKind == 9) col = mix(mix(vec3(.20, .175, .135), vec3(.36, .33, .265), h), rust * .9, smoothstep(.56, .76, blotch * .7 + h * .3));
    else if (vKind == 10) { col = vec3(.10, .12, .115); gloss = .9; shine = 140.; }

    // What has sunk from above lies on everything that faces up.
    float lie = smoothstep(.50, .90, N.y * .75 + n.y * .25) * smoothstep(.25, .7, h * .5 + blotch * .6) * (vKind == 5 || vKind == 8 ? 0. : vKind == 1 || vKind == 3 ? .35 : vKind == 2 ? .5 : .85);
    col = mix(col, mix(vec3(.27, .19, .105), orange * .7, smoothstep(.58, .74, f.b) * .5) * (.7 + .5 * f.b), lie); gloss *= 1. - lie;

    float ao = vBake.x * mix(.55, 1., pit);
    float turn = j * 6.2831;
    vec3 sum = vec3(0.);

    vec3 L = uLamp - vP; float dl = length(L); L /= dl;
    float nl = max(dot(n, L), 0.) * smoothstep(-.12, .18, dot(N, L));
    float on = lampCone(-L) * uLampOn;
    if (on * nl > .0005) {
      float sh = soft(uLampMap, uLampVP, vP + N * (.010 + .006 * dl), .0016, .0035, turn);
      vec3 e = WARM * (on * 13. / (dl * dl + 2.4)) * exp(-SIGMA * dl) * sh;
      sum += e * nl * col;
      if (gloss > 0.) sum += e * gloss * pow(max(dot(n, normalize(L + V)), 0.), shine) * nl * 3.;
    }
    // A little of the lamp comes back from everything round about.
    sum += col * ao * WARM * vec3(1., .62, .36) * uLampOn * .10 / (1. + dl * dl * .3) * exp(-SIGMA * dl * 1.2);

    vec3 H = uHigh - vP; float dh = length(H); H /= dh;
    float nh = max(dot(n, H), 0.) * smoothstep(-.10, .15, dot(N, H));
    float hc = highCone(-H) * uHighOn;
    vec3 fall = COLD * exp(-SIGMA * dh * .32);
    if (hc * nh > .0005) {
      float sh = soft(uHighMap, uHighVP, vP + N * .035, .0007, .0022, turn);
      vec3 e = fall * (hc * uHighPower * 1.2 / (dh * dh)) * sh;
      sum += e * nh * col;
      if (gloss > 0.) sum += e * gloss * pow(max(dot(n, normalize(H + V)), 0.), shine) * nh * 3.;
    }
    sum += col * vBake.y * uHighOn * vec3(.06, .14, .13) * .34;
    sum += col * ao * vec3(.0030, .0090, .0105) * (1. + uAssist * 8.);

    gl_FragColor = vec4(sum * exp(-SIGMA * far) + haze(-V, far, j), 1.);
  }`;

const BACK_VERT = /* glsl */ `
  uniform mat4 uInv; varying vec3 vP;
  void main(){ vec4 q = modelMatrix * vec4(position, 1.); vP = (uInv * q).xyz; gl_Position = projectionMatrix * viewMatrix * q; }`;
const BACK_FRAG = /* glsl */ `
  ${LIGHT}
  varying vec3 vP;
  void main(){ gl_FragColor = vec4(haze(normalize(vP - uEye), 24., dither(gl_FragCoord.xy)), 1.); }`;

const SNOW_VERT = /* glsl */ `
  ${LIGHT}
  attribute vec4 aSeed; uniform float uTime, uScale; varying vec3 vLit; varying float vSoft;
  const vec3 BOX = vec3(9., 7., 9.);
  void main(){
    vec3 drift = vec3(.030, -.020, .018) * uTime * (.5 + aSeed.w);
    drift += .10 * vec3(sin(uTime * .13 + aSeed.x * 40.), sin(uTime * .10 + aSeed.y * 40.), cos(uTime * .12 + aSeed.z * 40.));
    vec3 p = mod(aSeed.xyz * BOX + drift - uEye, BOX) - BOX * .5 + uEye;
    vec4 q = modelViewMatrix * vec4(p, 1.);
    float z = max(-q.z, .05);
    vec3 b = p - uLamp; float l = length(b);
    vec3 a = p - uHigh; float d = length(a);
    vLit = WARM * lampCone(b / l) * uLampOn * 9. / (l * l + .35) * exp(-SIGMA * (l + z));
    float hc = highCone(a / d);
    if (hc > .01) vLit += COLD * hc * uHighOn * uHighPower * 1.7 / (d * d) * exp(-SIGMA * (d * .62 + z)) * tap(uHighMap, uHighVP, p, .0006) * 1.6;
    vec3 e = abs(p - uEye) / (BOX * .5);
    float size = (.0022 + .0060 * aSeed.w * aSeed.w * aSeed.w) * uScale / z;
    // Too small to draw: drawn fainter instead. Too near: out of focus.
    float px = clamp(size, 1.4, 34.);
    vLit *= min(1., size * size / (px * px) * 1.2 + .12) * (1. - smoothstep(.8, 1., max(e.x, max(e.y, e.z)))) * smoothstep(.12, .5, z) * (.35 + .65 * fract(aSeed.w * 7.));
    vLit = min(vLit, vec3(1.6));
    vSoft = smoothstep(5., 26., px);
    gl_PointSize = px;
    gl_Position = projectionMatrix * q;
  }`;
const SNOW_FRAG = /* glsl */ `
  varying vec3 vLit; varying float vSoft;
  void main(){ float r = length(gl_PointCoord - .5) * 2.; float a = mix(smoothstep(1., .3, r), .22 * smoothstep(1., .7, r), vSoft); gl_FragColor = vec4(vLit * a * .62, 1.); }`;

const DOT_VERT = /* glsl */ `
  attribute vec4 aAt; uniform vec3 uFrom, uTo, uEyeW; uniform float uAmount, uFall, uScale, uTime, uBoost, uDeep; varying float vLit;
  float h(float n){ return fract(sin(n * 12.9898) * 43758.5453); }
  void main(){
    float id = float(gl_VertexID);
    float r = h(id), r2 = h(id + .5), r3 = h(id + .25);
    vec3 p = mix(uFrom, uTo, aAt.xyz);
    // Each point has its own moment to appear and to go.
    float on = smoothstep(r * .7, r * .7 + .3, uAmount);
    float go = uFall * uFall;
    p += go * vec3((r2 - .5) * 1.5, -.5 - 1.7 * r3, (r - .5) * 1.5);
    p += .006 * vec3(sin(uTime * .9 + id), sin(uTime * .7 + id * 1.7), cos(uTime * .8 + id * 2.3));
    vec4 q = modelViewMatrix * vec4(p, 1.);
    float z = max(-q.z, .05);
    float size = (.0055 + .0045 * aAt.w) * uScale / z;
    float px = clamp(size, 1.3, 7.);
    vLit = on * uBoost * (.30 + .70 * aAt.w) * min(1., size * size / (px * px) + .16) * smoothstep(.15, .7, z) * exp(-z * uDeep) * (.75 + .25 * sin(uTime * 1.3 + id));
    gl_PointSize = px;
    gl_Position = projectionMatrix * q;
    if (vLit < .004) gl_Position = vec4(2., 2., 2., 1.);
  }`;
const DOT_FRAG = /* glsl */ `
  varying float vLit;
  void main(){ float r = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(vec3(1., .72, .36) * vLit * smoothstep(1., .25, r), 1.); }`;

// Thin lines, drawn as a pencil would: strongest near by, and never over the eye.
const LINE_VERT = /* glsl */ `
  uniform float uStoodOn; uniform vec4 uStood[STOOD];
  attribute vec4 aAt; uniform vec3 uFrom, uTo; varying float vLit; varying vec3 vAt;
  void main(){
    vec4 q = modelViewMatrix * vec4(mix(uFrom, uTo, aAt.xyz), 1.);
    float z = max(-q.z, .02);
    vLit = (.34 + .66 * aAt.w) * smoothstep(.25, 1.3, z) * exp(-z * .13);
    vAt = mix(uFrom, uTo, aAt.xyz);
    // A little nearer than the face it runs along, or it would sink into it. What one is
    // looking at is drawn over the rust and the silt that have grown since.
    float pull = min(.03 / z, .3);
    for (int i = 0; i < STOOD; i++) if (uStoodOn > .01 && distance(vAt, uStood[i].xyz) < uStood[i].w * 1.3) pull = max(pull, min(.45 / z, .45));
    q.xyz *= 1. - pull;
    gl_Position = projectionMatrix * q;
  }`;
const LINE_FRAG = /* glsl */ `
  uniform float uTime, uDraw, uBoost, uStoodOn; uniform vec4 uStood[STOOD]; varying float vLit; varying vec3 vAt;
  void main(){
    // Round the things that were here, whatever the rest does.
    float near = 0.;
    for (int i = 0; i < STOOD; i++) near = max(near, 1. - smoothstep(uStood[i].w * .7, uStood[i].w * 1.1, distance(vAt, uStood[i].xyz)));
    float w = max(uDraw, near * uStoodOn) * uBoost * (.80 + .20 * sin(dot(vAt, vec3(2.1, 1.3, 1.7)) - uTime * .8));
    if (w < .003) discard;
    gl_FragColor = vec4(vec3(1., .74, .40) * vLit * w, 1.); }`;

const SHADE_VERT = /* glsl */ `uniform mat4 uLocal, uVP; void main(){ gl_Position = uVP * uLocal * vec4(position, 1.); }`;

const defines = (q: ResolvedQuality) => ({ STEPS: STEPS[q], TAPS: q === 'high' ? 8 : 4 });

export function createWreckMaterials(u: WreckUniforms, scale: THREE.IUniform<number>, quality: ResolvedQuality) {
  const solid = new THREE.ShaderMaterial({ name: 'wreck', vertexShader: VERT, fragmentShader: FRAG, uniforms: u, defines: defines(quality), side: THREE.DoubleSide });
  // Drawn first without colour, so that each pixel is lit only once.
  const depth = new THREE.ShaderMaterial({
    name: 'wreck-depth', vertexShader: 'invariant gl_Position; void main(){ gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'void main(){ gl_FragColor = vec4(0.); }',
    colorWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: .5, polygonOffsetUnits: 2,
  });
  const water = new THREE.ShaderMaterial({ name: 'wreck-water', vertexShader: BACK_VERT, fragmentShader: BACK_FRAG, uniforms: u, defines: defines(quality), side: THREE.BackSide, depthWrite: false });
  const snow = new THREE.ShaderMaterial({
    name: 'wreck-snow', vertexShader: SNOW_VERT, fragmentShader: SNOW_FRAG, uniforms: { ...u, uScale: scale }, defines: defines(quality), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
  return { solid, depth, water, snow };
}

/** Draws only how far things are from a lamp. */
export const createShadeMaterial = (local: THREE.IUniform<THREE.Matrix4>) =>
  new THREE.ShaderMaterial({ name: 'wreck-shade', vertexShader: SHADE_VERT, fragmentShader: 'void main(){ gl_FragColor = vec4(1.); }', uniforms: { uLocal: local, uVP: { value: new THREE.Matrix4() } }, side: THREE.DoubleSide, colorWrite: false });

/** The most places one note can point to. */
const STOOD = 5;

export interface DotUniforms extends Record<string, THREE.IUniform> {
  uFrom: THREE.IUniform<THREE.Vector3>;
  uTo: THREE.IUniform<THREE.Vector3>;
  uAmount: THREE.IUniform<number>;
  uFall: THREE.IUniform<number>;
  uBoost: THREE.IUniform<number>;
  uDeep: THREE.IUniform<number>;
  uTime: THREE.IUniform<number>;
  /** How far the lines are drawn in. */
  uDraw: THREE.IUniform<number>;
  /** Where the thing one is looking at stood, and how far that is drawn in. */
  uStood: THREE.IUniform<THREE.Vector4[]>;
  uStoodOn: THREE.IUniform<number>;
}
export function createDotMaterial(from: THREE.Vector3, to: THREE.Vector3, scale: THREE.IUniform<number>) {
  const uniforms: DotUniforms = {
    uFrom: { value: from }, uTo: { value: to }, uAmount: { value: 0 }, uFall: { value: 0 }, uBoost: { value: 1 }, uDeep: { value: 0 }, uTime: { value: 0 }, uDraw: { value: 0 }, uStood: { value: Array.from({ length: STOOD }, () => new THREE.Vector4(0, 0, 0, 0.01)) }, uStoodOn: { value: 0 }, uScale: scale,
  };
  const lines = new THREE.ShaderMaterial({ name: 'wreck-lines', defines: { STOOD }, vertexShader: LINE_VERT, fragmentShader: LINE_FRAG, uniforms, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  const material = new THREE.ShaderMaterial({ name: 'wreck-dots', vertexShader: DOT_VERT, fragmentShader: DOT_FRAG, uniforms, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  return { material, lines, uniforms };
}

const GRIT = /* glsl */ `
  varying vec2 vUv;
  vec2 h2(vec2 p){ vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
  float h1(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float vn(vec2 p, float n){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(h1(mod(i, n)), h1(mod(i + vec2(1, 0), n)), f.x), mix(h1(mod(i + vec2(0, 1), n)), h1(mod(i + vec2(1, 1), n)), f.x), f.y); }
  float fbm(vec2 p, float n){ float s = 0., a = .5; for (int i = 0; i < 5; i++){ s += a * vn(p, n); p *= 2.; n *= 2.; a *= .5; } return s; }
  /** Knobs that crowd one another, as rust builds them. */
  float knobs(vec2 p, float n){ vec2 i = floor(p), f = fract(p); float s = 0.;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++){ vec2 c = vec2(x, y); vec2 o = h2(mod(i + c, n)); float r = .45 + .5 * h1(mod(i + c, n) + 7.); vec2 d = c + o - f; s = max(s, r * sqrt(max(1. - dot(d, d) / (r * r), 0.))); }
    return s; }
  float height(vec2 u){
    vec2 q = u + (vec2(fbm(u * 6., 6.), fbm(u * 6. + 3., 6.)) - .5) * .09;
    return knobs(q * 9., 9.) * .42 + knobs(q * 21., 21.) * .28 + fbm(u * 14., 14.) * .36 + knobs(q * 44., 44.) * .13;
  }
  void main(){
    float e = 1. / SIZE; float c = height(vUv);
    vec2 s = vec2(height(vUv + vec2(e, 0.)) - height(vUv - vec2(e, 0.)), height(vUv + vec2(0., e)) - height(vUv - vec2(0., e))) / (2. * e);
    float b = smoothstep(.22, .72, fbm(vUv * 4. + 1.7, 4.));
    gl_FragColor = vec4(clamp(s * .036 + .5, 0., 1.), clamp(c * .95, 0., 1.), b);
  }`;

/** One tile of crust, drawn once on the graphics card: slope in red and green, height in blue, large patches in alpha. */
export function makeGrit(gl: THREE.WebGLRenderer, size: number): THREE.WebGLRenderTarget {
  const target = new THREE.WebGLRenderTarget(size, size, {
    wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false,
    anisotropy: Math.min(8, gl.capabilities.getMaxAnisotropy()),
  });
  const material = new THREE.ShaderMaterial({ vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: GRIT, defines: { SIZE: `${size}.` }, depthTest: false });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  quad.frustumCulled = false;
  const scene = new THREE.Scene();
  scene.add(quad);
  const was = gl.getRenderTarget();
  gl.setRenderTarget(target);
  gl.render(scene, new THREE.Camera());
  gl.setRenderTarget(was);
  material.dispose();
  quad.geometry.dispose();
  return target;
}
