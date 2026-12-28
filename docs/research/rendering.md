# Rendering a calm night ocean and a lit ship in the browser

Research for `titanic-0220`. Written 25 December 2026 against `three` 0.187 (the version this project pins) and 0.188, `@react-three/fiber@9.8.2`, `@react-three/drei@10.7.9`, `postprocessing@6.39.6`, React 19, WebGL2.

**How far to trust this.** Every GLSL and TypeScript block marked *tested* was run in a prototype in Chromium 161 (ANGLE Metal, Apple M4 Pro) and checked by screenshot or by number. It was built on 0.188; the main view was then re-run on 0.187 and matched to within 2/255 per pixel. The prototype used a crude box ship. **Nothing was tested on a phone, in Safari or in Firefox**, so phone figures are estimates and are marked as such. The brief (`TITANIC-0220-BRIEF.md`) was not on disk when this was written, so nothing here has been checked against it.

---

## 1. Do this

1. **Renderer: `WebGLRenderer`.** The three.js manual says it is still maintained and is the recommended choice for pure WebGL 2 apps. `ShaderMaterial` and `onBeforeCompile` do not work in `WebGPURenderer`.
2. **Stay on `three@^0.187.0`, as `package.json` has it.** `postprocessing@6.39.6` declares `three >=0.168 <0.188`, so a plain install with 0.188 fails with ERESOLVE. Everything here works on both. If you need 0.188, see section 9.
3. **Ocean: four sine swells plus one seeded, tiled slope texture sampled at three scales.** No FFT and no Gerstner.
4. **Curve the sea instead of hiding its edge.** Use a camera-centred polar grid that drops by `r²/2R`. It passes behind its own horizon, so no edge can show.
5. **Keep the horizon sharp. Do not add haze.** A survivor described the line as "clear and definite as the edge of a knife".
6. **Ship reflection: half-resolution planar pass, blurred in slope space** along the plane of incidence. This gives the long vertical light columns. Use 8 taps on desktop, 4 on phones.
7. **Lanterns, mast lights, rockets, Jupiter and bright stars: analytic glints** in the same ocean shader. 32 lights cost about 0.2 ms more than 2 at 1080p on the M4 Pro.
8. **Windows: one instanced quad mesh per hull section**, with a minimum on-screen size and constant emitted energy. No real lights for windows; use 3 to 6 point lights for deck spill.
9. **Post chain:** half-float composer, 4x MSAA, mipmap bloom (threshold 1, radius 0.62, 7 levels, intensity 0.55), AgX, then **dithering on the last pass**. Without dithering the sky bands visibly.
10. **Stars: the real Yale catalogue**, rotated by sidereal time (constants in section 4.5). Jupiter was the brightest object, low in the south-east at the collision.
11. **Flooding: the CPU solves one world-space water height per compartment; the shader clips to it.** No stencil.
12. **Everything is a pure function of time.** Smoke, foam and wake are computed in shaders from `simTime`. With smoke running, scrubbing away and back gave a bit-identical frame.
13. **Use two clocks.** `simTime` drives state. `waveTime` drives ripples and puff motion, and is capped when the timeline runs fast; otherwise the sea boils at 60x.
14. **`frameloop="demand"` while paused.** Scrub through a vanilla store that calls `invalidate()`. Tested: 0 idle frames, 0 React re-renders.
15. **Wrap `<Canvas>` in an error boundary.** Its `fallback` prop does *not* appear when WebGL creation fails; the page stays blank.
16. **Test with `chromium.launch({ channel: 'chromium' })`.** Playwright's default headless shell renders WebGL on the CPU.

### Values that looked right

| Quantity | Value |
|---|---|
| Swell (wavelength m / amplitude m) | 95/0.09, 61/0.06, 43/0.035, 27/0.015 |
| Resolved ripple slope, rms (`uDetail`) | 0.014 (0.012 to 0.025) |
| Unresolved slope variance per axis (`uBaseVar`) | 0.0016 (0.0025 gives longer streaks) |
| Sky, linear: zenith / horizon | (.0030,.0040,.0068) / (.0095,.0125,.0185) |
| Water body colour, linear | (.0012,.0024,.0034) |
| Window radiance | 5, about 5x the bloom threshold |
| Bloom | intensity .55, radius .62, threshold 1, smoothing .2, 7 levels |
| Star gain (`uGain`) | 5 |
| Glint strength in `uLC` | boat lantern (22,14,7); mast light (30,27,22); Jupiter (1.2e-4, 1.1e-4, 0.9e-4) as a direction |
| `uEarthR` / `uWakeX` / `uWakeAmp` / `uReflBlurX` | 6371000 x 7/6 / bow x (130) / 2.2 / 1 |

**Axes used by all snippets:** metres, y up, sea level at y = 0, +x = bow, +z = starboard, ship at the origin.

The slopes add up to a mean square slope near 0.0036. Cox and Munk's measured fit for clean water is `0.003 + 0.00512 U` (U in m/s, ±0.004), so this is a wind of roughly 0 to 0.5 m/s. That suits a "flat calm".

---

## 2. The ocean

### 2.1 Why not FFT, and why not Gerstner

| | Sines + slope tile (**use**) | Gerstner | FFT |
|---|---|---|---|
| Suits a flat calm | Yes: a few long swells hold nearly all the height | Same picture | Built for a full wind sea |
| WebGL2 cost | 0 extra passes | 0 extra passes | Many passes per cascade, no compute shaders |
| Same height on CPU, for lifeboats | One line | Needs iteration to invert | Needs GPU readback |
| Reversible in time | Yes | Yes | Yes, but the spectrum is recomputed |

Gerstner waves differ from sines by a horizontal shift no larger than the amplitude, here at most 9 cm. Steepness `a·k` is about 0.006, so crests look the same.

### 2.2 Grid and horizon

- 256 segments x 170 rings, exponential ring spacing, centred on the camera. One draw call, 87k triangles. No clipmap seams.
- Drop each vertex by `r²/(2R)` with `R = 6371 km x 7/6` (allows for refraction). Extend the grid 8% past the horizon distance `sqrt(2Rh)`: about 5.5 km at 2 m, 67 km at 300 m.
- Clamp clip-space `z` so the far rings survive a short far plane. The prototype used `near 0.5, far 9000`.
- Take normals per pixel from the slope functions, not from vertices. Vertices then never "swim".

```glsl
// SWELL block — tested
#define SWELL_N 4
uniform vec4 uSwell[SWELL_N];      // xy = wavevector k (rad/m), z = amplitude (m), w = phase at P=0 (CPU, double, mod 2pi)
float swellHeight(vec2 p){ float h=0.0; for(int i=0;i<SWELL_N;i++) h += uSwell[i].z*sin(dot(uSwell[i].xy,p)+uSwell[i].w); return h; }
vec2 swellSlope(vec2 p){ vec2 s=vec2(0.0); for(int i=0;i<SWELL_N;i++) s += uSwell[i].xy*uSwell[i].z*cos(dot(uSwell[i].xy,p)+uSwell[i].w); return s; }
```

```glsl
// ocean vertex shader — tested
#include <common>
// + SWELL block

uniform float uEarthR; uniform vec3 uCam;
varying vec3 vP;        // camera-relative-curved world position
void main(){
  // position = unit polar grid: x = angle(rad), y = 0..1 ring parameter
  float rMax = max(3000.0, 1.08*sqrt(2.0*uEarthR*max(abs(uCam.y),0.5)));
  float r = 1.2*(exp(position.y*log(rMax/1.2+1.0))-1.0);
  vec2 xz = uCam.xz + r*vec2(cos(position.x), sin(position.x));
  float ring = r*0.045+0.1;                         // approx ring spacing
  float fade = 1.0 - smoothstep(300.0, 1500.0, r);
  float y = swellHeight(xz)*fade - r*r/(2.0*uEarthR);
  vP = vec3(xz.x, y, xz.y);
  gl_Position = projectionMatrix * viewMatrix * vec4(vP,1.0);
  gl_Position.z = min(gl_Position.z, gl_Position.w*0.999999); // horizon survives a short far plane
}
```

CPU mirror for floating objects: `y = Σ a·sin(k·p + φ)` with the same uniforms. Compute the phase in double precision, `φ = (k·shipTrack − ωt) mod 2π` with `ω = sqrt(9.81|k|)`. Do the same for `uScroll` (wrap it) so nothing loses precision after hours of sim time or kilometres of travel.

### 2.3 Slope tile: detail without tiling or sparkle

Generate one 256² RGBA16F tile at start-up from a seeded sum of 72 sinusoids **with integer wavenumbers**, so it tiles exactly (65 ms on the M4 Pro). Store `(sx, sy, sx², sy²)` and build the mips on the CPU by plain averaging.

Mips do two jobs. They average slopes to zero with distance, and `mean(s²) − mean(s)²` recovers the variance that was averaged away. Feed that variance back as roughness. Ripples near the camera then become smooth, longer streaks far away, with no shimmer. This is a reduced form of LEAN mapping (Olano and Baker 2010).

To hide repetition: sample at 32, 53 and 211 m with two different rotations and drifts, then scale the result by the same tile read at 1470 m ("cat's paws").

```ts
// slope tile, core of it — tested. rnd = any seeded 32-bit PRNG
for (let i = 0; i < 72; i++) {
  const f = 1.5 * 2 ** (rnd() * 5), th = rnd() * 2 * Math.PI;
  const kx = Math.round(f * Math.cos(th)), ky = Math.round(f * Math.sin(th));
  if (kx || ky) waves.push([kx, ky, Math.hypot(kx, ky) ** -0.35, rnd() * 2 * Math.PI]);
}
// texel: s += amp * cos(2π(kx·x + ky·y)/n + phase) * (kx, ky)/|k|
// normalise so mean(sx² + sy²) = 1, then write (sx, sy, sx², sy²)
// DataTexture: RGBAFormat, HalfFloatType, Uint16Array via DataUtils.toHalfFloat,
// texture.mipmaps = [...], RepeatWrapping, LinearMipmapLinearFilter, anisotropy 8
```

### 2.4 Fresnel, glints and sky

- `meanFresnel` is equation 26 of Bruneton, Neyret and Holzschuch (2010). Plain Schlick makes a rough sea too bright at grazing angles, which would erase the horizon line.
- `glint` is their equation 15 without the masking terms: slope probability x Fresnel / `(4 h_y⁴ cosθ_v)`. Subtracting the resolved slope breaks up near reflections; the leftover variance stretches far ones.
- The sea reads as darker than the sky at the horizon because its mean Fresnel is below 1 and it reflects higher, darker sky. That contrast is what draws the knife edge.

```glsl
// SKY block — tested
uniform vec3 uSkyZenith; uniform vec3 uSkyHorizon;
vec3 skyRadiance(vec3 d){ float y = max(d.y,0.0); return mix(uSkyHorizon, uSkyZenith, 1.0-exp(-y*4.5)); }

// OPT block — tested
float meanFresnel(float cosV, float sigmaV){          // Bruneton et al. 2010, eq. 26, R0 for n=1.34
  const float R0 = 0.0211;
  return R0 + (1.0-R0)*pow(1.0-cosV, 5.0*exp(-2.69*sigmaV))/(1.0+22.7*pow(sigmaV,1.5));
}
// radiance reflected towards V from a small light: E = irradiance-like term (I/d^2 or star E)
vec3 glint(vec3 V, vec3 L, vec3 E, vec2 meanSlope, float sigma2){
  vec3 H = normalize(V+L); if(H.y<0.05) return vec3(0.0);
  vec2 z = -H.xz/H.y - meanSlope;                      // slope a facet needs, relative to resolved slope
  float p = exp(-dot(z,z)/(2.0*sigma2))/(6.2831853*sigma2);
  float F = 0.0211+0.9789*pow(1.0-max(dot(V,H),0.0),5.0);
  return E*F*p/(4.0*pow(H.y,4.0)*max(V.y,0.02));
}
```

---

## 3. Reflecting the ship

| | Planar + slope blur (**use**) | Analytic glints (**use too**) | SSR |
|---|---|---|---|
| Good at | 1500 windows, hull silhouette, funnels | A few small, very bright lights; stars | Nothing needed here |
| Cost, 1080p, M4 Pro | 0.9 ms incl. the extra ship draw | 0.07 ms from 2 to 16 lights | Not measured |
| Fails when | A light is outside the mirrored view | There are hundreds of lights | The source is off-screen or hidden, which is common at a low camera |

`SSRPass` and `ReflectorForSSRPass` still exist in r187 but were removed in r188, so SSR would also be a dead end.

### 3.1 The reflection pass

1. Mirror the camera in `y = 0`: negate the y of position, forward and up, then `lookAt`. This is a rigid camera, so triangle winding does not flip.
2. Widen it (`projection[0]` and `[5]` divided by 1.15) so streaks near the screen edge find data.
3. **Save `reflVP = projection x view` now**, before the next step.
4. Replace the near plane with the water plane (Lengyel's oblique clipping, as in `Reflector.js`). Parts of the hull below the sea vanish at any pitch.
5. Clear to `(0,0,0,0)` and draw **only** the ship, boats and smoke. Alpha then composites over the analytic sky.
6. Target: half resolution, `HalfFloatType`, `generateMipmaps: true`, `LinearMipmapLinearFilter`, `anisotropy: 8`.

Run it in `useFrame` with priority 0. R3F renders the main scene after those callbacks, and this also works in demand mode.

### 3.2 Why the streaks look right

Offsetting UVs by a normal map gives wobbly blobs. Instead, for each of N slope samples, tilt a facet **only in the vertical plane containing the view ray**, reflect the ray, intersect it with the ship's centre plane, and project that point with `reflVP`. Near grazing, tilts in that plane move the reflection a long way and sideways tilts barely move it, which is why real streaks are vertical.

Three details matter. Each was a visible bug in the prototype first:

- **Sample only visible slopes.** Start at the slope where the reflected ray clears the water (`q0`). Otherwise taps drop out and grazing water turns to noise.
- **Blur with `textureGrad` along the streak**, not with a plain mip level. A plain mip merges neighbouring columns.
- **Reject rays heading away from the ship plane** (`t <= 0`). Otherwise false window glints appear on the water behind the hull.

```glsl
// ocean fragment shader — tested. defines: TAPS (0, 4, 8, 12), NL (light count)
precision highp float;
#include <common>
#include <dithering_pars_fragment>
// + SKY block
// + SWELL block
// + OPT block

varying vec3 vP;
uniform vec3 uCam; uniform float uWave; uniform sampler2D uSlope; uniform vec2 uScroll; // uScroll: ship-track offset, wrapped to tile
uniform sampler2D uRefl; uniform mat4 uReflVP; uniform vec4 uShipPlane; uniform float uReflBlurX; uniform vec2 uReflSize; uniform float uReflOn;
uniform vec4 uL[NL]; uniform vec3 uLC[NL];   // xyz pos (w=1) or dir (w=0)
uniform float uBaseVar; uniform float uDetail;
uniform vec3 uDeep;
// slope tile: rg = mean slope, ba = second moments. mips give antialiasing AND variance
void layer(vec2 p, float scale, vec2 vel, float amp, inout vec2 m, inout float v){
  vec4 t = texture2D(uSlope, (p+vel*uWave)/scale);
  m += amp*t.xy; v += amp*amp*max(0.0, dot(t.zw - t.xy*t.xy, vec2(0.5)));
}
uniform float uWakeU, uWakeAmp, uWakeX;
// Kelvin wake by stationary phase. q = (metres astern of the bow, metres abeam)
vec2 kelvinSlope(vec2 q, float U){
  if(U<0.5 || q.x<4.0) return vec2(0.0); float ta = abs(q.y)/q.x; float disc = 1.0-8.0*ta*ta; if(disc<0.0) return vec2(0.0);
  float k0 = 9.81/(U*U), r = length(q), sd = sqrt(disc), sy = q.y<0.0?-1.0:1.0; vec2 s = vec2(0.0); ta=max(ta,1e-4);
  for(int i=0;i<2;i++){ float tt = (1.0+(i==0?-sd:sd))/(4.0*ta);      // tan(theta): transverse, then diverging root
    float sec2 = 1.0+tt*tt, sec = sqrt(sec2), k = k0*sec2; vec2 d = vec2(1.0,-tt)/sec;
    float ph = k*(q.x*d.x+abs(q.y)*d.y); float a = inversesqrt(max(k0*r,1.0))*exp(-0.012*k*k/(k0*k0))/pow(max(disc,0.02),0.25)*smoothstep(0.0,0.12,disc);
    a *= 1.0-smoothstep(0.35,1.2,fwidth(ph));                          // fade before it aliases
    s += a*k*vec2(d.x,d.y*sy)*cos(ph+(i==0?0.785:-0.785)); }
  return s*uWakeAmp*(1.0-smoothstep(600.0,2500.0,r));
}
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(0.06711056,0.00583715)))); }
// where does the view ray, mirrored by a facet of slope s, meet the ship's centre plane, and where is that in the RT?
bool reflUv(vec3 V, vec2 s, out vec2 uv){
  vec3 Ni = normalize(vec3(-s.x,1.0,-s.y)); vec3 Ri = reflect(-V,Ni); uv = vec2(0.0);
  if(dot(Ni,V)<=0.0 || Ri.y<=0.0) return false;
  float dn = dot(Ri,uShipPlane.xyz); if(abs(dn)<1e-4) return false;
  float t = -(dot(vP,uShipPlane.xyz)+uShipPlane.w)/dn; if(t<=0.0 || t>6000.0) return false; // heading away from ship: sky only
  vec4 c = uReflVP*vec4(vP+Ri*t,1.0); if(c.w<=0.0) return false;
  uv = c.xy/c.w*0.5+0.5; return true;
}
void main(){
  vec3 V = normalize(uCam - vP); float dist = distance(uCam,vP);
  if(uCam.y<0.0){                                                       // seen from below (illustrative)
    vec2 mm=vec2(0.0); float vv=uBaseVar; layer(vP.xz+uScroll,32.0,vec2(0.31,0.12),uDetail,mm,vv); layer((vP.xz+uScroll)*0.6,53.0,vec2(-0.22,0.35),uDetail,mm,vv);
    vec3 Nd = normalize(vec3(mm.x,-1.0,mm.y)); vec3 T = refract(-V,Nd,1.34); float c = max(dot(Nd,V),0.0); vec3 ext = exp(-vec3(0.30,0.075,0.05)*dist);
    vec3 up = uDeep*0.6;                                                 // outside Snell's window: total internal reflection of dark water
    if(dot(T,T)>0.5){ float ct = max(-dot(Nd,T),0.0); float F2 = 0.0211+0.9789*pow(1.0-ct,5.0); up = mix(skyRadiance(T)*1.8, up, F2); }
    gl_FragColor = vec4(up*ext + uDeep*(1.0-ext),1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    return; }
  vec2 p = vP.xz + uScroll; vec2 m = vec2(0.0); float var = uBaseVar;
  mat2 r1 = mat2(0.8,0.6,-0.6,0.8), r2 = mat2(0.28,-0.96,0.96,0.28);
  layer(p,       32.0, vec2( 0.31, 0.12), 1.00*uDetail, m, var);
  vec2 m1=vec2(0.0); layer(r1*p, 53.0, vec2(-0.22, 0.35), 0.85*uDetail, m1, var); m += m1*r1;
  vec2 m2=vec2(0.0); layer(r2*p, 211.0, vec2( 0.55,-0.40), 0.60*uDetail, m2, var); m += m2*r2;
  // very low frequency patchiness ("cat's paws") breaks residual tiling at altitude
  float k = clamp(0.95+0.45*texture2D(uSlope, p/1470.0).x, 0.45, 1.5);
  m *= k; var = uBaseVar + (var-uBaseVar)*k*k;
  m += swellSlope(vP.xz)*(1.0-smoothstep(300.0,1500.0,dist));
  { vec2 ks = kelvinSlope(vec2(uWakeX-vP.x, vP.z), uWakeU); m += vec2(-ks.x, ks.y); }
  vec3 N = normalize(vec3(-m.x,1.0,-m.y));
  float cosV = max(dot(N,V), 0.004); float sigma = sqrt(var);
  float F = meanFresnel(cosV, sigma);
  vec3 R = reflect(-V,N); R.y = abs(R.y)+0.35*sigma;   // rough water reflects higher sky
  vec3 refl = skyRadiance(normalize(R));
  #if TAPS > 0
  if(uReflOn>0.5){
    vec2 inc = normalize(V.xz+1e-6); float j = ign(gl_FragCoord.xy)-0.5; vec4 acc = vec4(0.0); float wsum = 1e-5;
    float el = V.y/max(length(V.xz),0.02);                // tan(elevation of the eye)
    float mi = dot(m,inc);                                // resolved slope along the plane of incidence
    float q0 = max(-1.9, (mi-0.49*el)/sigma);             // facets below this reflect into the water: never visible
    float q1 = max( 1.9, q0+1.6);                         // truncated Gaussian: no dropped taps, no noise
    float dq = (q1-q0)/float(TAPS);
    vec2 ua, ub; vec2 gv = vec2(0.0);
    if(reflUv(V, m-inc*(q1-0.5*dq)*sigma, ub) && reflUv(V, m-inc*(q1-1.5*dq)*sigma, ua)) gv = ub-ua; // tap spacing
    gv.y += sign(gv.y+1e-9)*0.5/uReflSize.y; vec2 gh = vec2(uReflBlurX/uReflSize.x,0.0);             // keep columns narrow
    for(int i=0;i<TAPS;i++){
      float q = q0+(float(i)+0.5+j*0.6)*dq;
      float w = exp(-0.5*q*q)*max(el+q*sigma-mi,1e-4);    // slope pdf x projected facet area
      wsum += w; vec2 uv; if(!reflUv(V, m-inc*q*sigma, uv)) continue;
      vec2 e = smoothstep(vec2(0.0),vec2(0.03),uv)*smoothstep(vec2(0.0),vec2(0.03),1.0-uv);
      acc += w*e.x*e.y*textureGrad(uRefl, uv, gh, gv);
    }
    acc /= wsum; refl = refl*(1.0-acc.a) + acc.rgb;                 // premultiplied: RT cleared to 0,0,0,0
  }
  #endif
  vec3 col = F*refl + (1.0-F)*uDeep;
  for(int i=0;i<NL;i++){
    vec3 D = uL[i].xyz - vP*uL[i].w; float d2 = uL[i].w>0.5 ? dot(D,D) : 1.0; vec3 Ld = normalize(D);
    if(uLC[i].r+uLC[i].g+uLC[i].b>0.0 && Ld.y>0.0) col += glint(V,Ld,uLC[i]/d2,m,max(var,2e-5));
  }
  gl_FragColor = vec4(min(col, vec3(24.0)),1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <dithering_fragment>
}
```

`uShipPlane` is the ship's vertical centre plane `(n, d)` in world space. `kelvinSlope` is explained in section 7.

### 3.3 Pitfalls

| Situation | What to do |
|---|---|
| Ship pitches and goes under | Nothing special: the oblique plane handles it. Tested at 14° bow-down. |
| Cutaway clipping plane active | `material.clippingPlanes` are world-space and are re-projected for each camera, so they also work in the mirrored pass. Tested. A `ShaderMaterial` needs `clipping: true` plus the four `clipping_planes_*` chunks. |
| Two hull sections after the break-up | The pass draws whatever is in it. Both halves share one `uShipPlane` until the stern swings; then use the stern's plane. Reasoned, not tested. |
| Iceberg and distant boats | They reflect at the wrong depth because the shader assumes the ship plane. Leave the berg out, or give it its own plane while it is close. |
| Camera at or below the surface | Skip the pass when `camera.y <= 0.05`. |
| Swell | The mirror plane is flat. With swell under 0.2 m the gap at the hull is not noticeable. |
| Using layers to choose objects | three filters **lights** by camera layer too. If the lights are not on the mirror layer, lighting differs and materials may recompile. Enable the layer on the lights or toggle `visible`. |
| `reversedDepthBuffer` | `Reflector.js` has no reversed-depth branch (r187 and r188). Leave it off. |

---

## 4. Night lighting

### 4.1 Windows

Instanced quads beat an emissive hull texture here. Each window can switch off on its own time, edges stay crisp at 5 m, and the minimum-size trick stops distant windows flickering.

- Attributes per window: position, half-size, seed, side. Add a lights-out time or circuit id if lighting fails in stages.
- When a window would be under 1.5 px wide, draw it at 1.5 px and dim it by the area ratio. Emitted energy stays constant.
- Set `uViewH` in `onBeforeRender` from the active render target. The mirror pass has a different height.
- Use one mesh per hull section, parented to that section, so the break-up needs no special case.

```glsl
// windows vertex shader — tested (1500 instances, 1 draw call)
attribute vec3 iPos; attribute vec4 iA;   // iA: halfW, halfH, seed, outward sign (+1 starboard / -1 port)
uniform float uViewH; uniform float uOut; uniform float uTime;
varying vec2 vUv; varying float vE; varying float vSeed; varying float vShape;
void main(){
  vec4 c = modelViewMatrix*vec4(iPos,1.0);
  vec3 wN = normalize(mat3(modelMatrix)*vec3(0.0,0.0,iA.w)); vec3 wP=(modelMatrix*vec4(iPos,1.0)).xyz;
  float facing = dot(wN, normalize(cameraPosition-wP));
  // pixels per metre at this depth
  float ppm = projectionMatrix[1][1]*uViewH*0.5/max(-c.z,0.01);
  vec2 half_ = iA.xy; vec2 px = half_*ppm; vec2 grown = max(px, vec2(0.75)); // never thinner than 1.5 px
  float energy = (px.x*px.y)/(grown.x*grown.y);                              // keep emitted energy constant
  vec3 lp = iPos + vec3(position.xy*grown/ppm, 0.0);
  float depth = max(0.0,-wP.y);
  vE = uOut*energy*exp(-0.35*depth)*step(0.0,facing); vSeed=iA.z; vUv=position.xy; vShape = step(iA.x,iA.y+0.001);
  gl_Position = projectionMatrix*modelViewMatrix*vec4(lp,1.0);
  if(vE<1e-4) gl_Position = vec4(2.0,2.0,2.0,1.0);
}
```

```glsl
// windows fragment shader — tested
precision highp float; varying vec2 vUv; varying float vE; varying float vSeed; varying float vShape;
#include <common>
void main(){
  float r = length(vUv); float a = vShape>0.5 && vE>0.0 ? 1.0-smoothstep(0.85,1.0+fwidth(r),r) : 1.0;
  vec3 warm = mix(vec3(1.0,0.52,0.20), vec3(1.0,0.70,0.38), vSeed);
  gl_FragColor = vec4(warm*vE*mix(0.55,1.25,fract(vSeed*7.13))*a, a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
```

### 4.2 Real lights

- One very dim `HemisphereLight` (0.35 in the prototype), no shadows.
- 3 to 6 `PointLight`s for warm spill on decks and funnels, with a finite `distance` (70 m). Rockets need one animated light.
- Keep the light count constant and fade intensity to 0. Changing the count recompiles materials.
- **If you move to r188:** ambient and hemisphere lights start adding specular to standard materials, so hulls get brighter at grazing angles. Re-tune intensity then.

### 4.3 Bloom that does not smear

- Threshold 1.0 with windows near 5 keeps bloom off the hull, sky and foam.
- `mipmapBlur` with radius 0.62 gives a tight halo. The default 0.85 with 8 levels fogs the funnels.
- Clamp the ocean's output (24 in the shader above) so one glint cannot flood the frame.
- three's own path (`outputBufferType: HalfFloatType` + `renderer.setEffects([new UnrealBloomPass()])`) also works in r187 and r188 without the `postprocessing` package. It gave a wider, foggier halo and took 3.4 ms against 2.5 ms at 1080p. Keep it as the fallback.

### 4.4 Banding

A dark sky spans about 20 codes of 8-bit blue. Measured on the prototype sky: without dithering, flat runs up to 57 px tall (median 24); with it, the median run is 1 px.

- `HalfFloatType` buffers are necessary but not sufficient. Dither **after** the sRGB conversion.
- `material.dithering` on a scene material does nothing useful when it renders to a half-float buffer.
- `<EffectComposer>` has no dithering prop. Set it on the pass from the frame loop, because the passes are rebuilt when effects change:

```tsx
// tested with @react-three/postprocessing 3.2 on three 0.187 and 0.188; composer = ref on <EffectComposer>
useFrame(() => {
  for (const p of composer.current?.passes ?? [])
    if (p instanceof EffectPass && !p.dithering) p.dithering = true;   // recompiles once, then a no-op
});
```

**Do not do this in `useEffect`.** I tried: the passes do not exist yet, and dithering silently stays off.

Video compression will still band dark gradients. For social clips, add grain of about 1.5 codes in the export only.

### 4.5 The real sky

Computed with `astronomy-engine` for 41.7625°N 49.9469°W; Jupiter and the Moon were checked against JPL Horizons and agree to within atmospheric refraction. Ship's time is New York time + 2 h 2 min in `timeline.md`, which is UTC − 2 h 58 min: 23:40 is 02:38 UTC and 02:20 is 05:18 UTC. With that file's zero point (t = 0 at 23:35), `utcMs = Date.UTC(1912, 3, 15, 2, 33) + t * 1000`.

**No Moon until 07:55 UTC** (5% crescent). Venus rose at 07:59. Astronomical dawn began at 07:00 and the Sun rose at 08:40.

| Looking | 02:38 UTC (collision) | 05:18 UTC (foundering) |
|---|---|---|
| N | Polaris 41° up. Perseus low (Mirfak 7°, NNW). | Polaris 41°. Capella on the horizon (1°, NNW), Mirfak 2°. |
| NE | Vega 27° (ENE), Deneb 13° | Deneb 36° (ENE) |
| E | Rasalhague 23° | Vega 55°, Altair 25° |
| SE | **Jupiter 5° (azimuth 125°, mag −2.4)**, Antares 6° beside it | Nunki 8°; Sagittarius rising |
| S | Spica 37° | **Jupiter 23° (azimuth 158°)**, Antares 21°; Scorpius and Ophiuchus |
| SW | Regulus 44° (WSW), Alphard 21° | Arcturus 62°, Spica 30° |
| W | Procyon 12°, Pollux 27°, Mars 12° (WNW, mag 1.3) | Regulus 14° |
| NW | Capella 15°, Menkalinan 20° | Big Dipper high (Alioth 61°), Castor and Pollux setting at 1 to 2° |
| Overhead | Big Dipper near the zenith, Arcturus 62° | Alphecca 74°, Alkaid 70°, Bootes and Corona Borealis |

- **Milky Way:** low around the northern horizon at the collision (at most about 14° up). By 05:18 UTC it arches from the south-south-east (galactic centre 13° up), through the east (36°), to the north.
- **Relative to the ship.** `timeline.md` documents a course of 266° true before the collision. At 02:38 UTC, Procyon (azimuth 267°, 12° up) was then almost dead ahead, Mars (293°) was 27° off the starboard bow, and Jupiter (125°) was on the port quarter.
- Orion had already set. Do not show it.
- About 4000 stars brighter than mag 6.5 were above the horizon. Catalogue stars to mag 6.0 (5023 in all) are plenty.

**Use real data, not a seeded sky.** The file is small, people will check the constellations, and no licence-heavy texture is needed. Convert the Yale Bright Star Catalogue once at build time to `x, y, z, V, B−V`. I found no explicit licence on the Harvard copy, so credit it.

```ts
// J2000 unit vector -> scene (x = east, y = up, z = south). Tested: within 0.0015° of astronomy-engine
const P = [[0.9997707, 0.0196374, 0.0085372], [-0.0196371, 0.9998072, -0.0001275], [-0.0085380, -0.0000402, 0.9999635]]; // J2000 -> April 1912
const lat = 41.7625 * Math.PI / 180;
const days = utcMs / 86400000 + 2440587.5 - 2451545.0;
const lst = (280.46061837 + 360.98564736629 * days - 49.9469) * Math.PI / 180;
const [a, b, c] = P.map((r) => r[0] * v[0] + r[1] * v[1] + r[2] * v[2]);
const X = Math.cos(lst) * a + Math.sin(lst) * b;
const Y = -Math.sin(lst) * a + Math.cos(lst) * b;
const scene = [Y, X * Math.cos(lat) + c * Math.sin(lat), X * Math.sin(lat) - c * Math.cos(lat)];
```

Build this as a `mat3` uniform and update it with `simTime`; stars then rise and set correctly when scrubbing. If the scene is ship-fixed (+x = bow, +z = starboard, heading ψ), rotate the result: `x' = east·sinψ + north·cosψ`, `z' = east·cosψ − north·sinψ`, with `north = −z`.

```glsl
// stars vertex shader — tested. uPix = 1/drawing-buffer size, additive blending, depthWrite off
attribute vec4 iStar;                 // xyz = J2000 equatorial unit vector, w = V magnitude
attribute float iBV; uniform mat3 uEqToScene; uniform vec2 uPix; uniform float uTw; uniform float uGain;
varying vec3 vC; varying vec2 vQ;
void main(){
  vec3 d = uEqToScene*iStar.xyz;
  vec4 c = projectionMatrix*mat4(mat3(viewMatrix))*vec4(d,1.0);
  float flux = pow(10.0,-0.4*iStar.w);                       // 1.0 at V=0
  float airmass = 1.0/max(d.y+0.025*exp(-11.0*max(d.y,0.0)),0.03);
  float ext = pow(10.0,-0.4*0.16*(min(airmass,30.0)-1.0));   // 0.16 mag/airmass, very clear air
  float sc = 1.0+0.35*clamp(airmass/12.0,0.0,1.0)*sin(uTw*(9.0+fract(iBV*91.7)*7.0)+iStar.x*997.0);
  float s = 1.1 + 1.5*sqrt(flux);                            // half-size in px
  float t = clamp(iBV,-0.3,1.8);
  vec3 col = t<0.6 ? mix(vec3(0.70,0.80,1.0),vec3(1.0,0.98,0.95),(t+0.3)/0.9) : mix(vec3(1.0,0.98,0.95),vec3(1.0,0.72,0.48),(t-0.6)/1.2);
  vC = col*uGain*pow(flux,0.62)*ext*sc/(s*s); vQ = position.xy;
  c.xy += position.xy*s*uPix*c.w; c.z = c.w;                  // exactly far: LEQUAL, drawn before ocean/ship
  gl_Position = d.y<-0.012 ? vec4(2.0,2.0,2.0,1.0) : c;
}
```

```glsl
// stars fragment shader — tested
precision highp float; varying vec3 vC; varying vec2 vQ;
void main(){ float g = exp(-3.0*dot(vQ,vQ)); gl_FragColor = vec4(vC*g*2.2,1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
```

Put `rgb = colour, w = 0` directions for Jupiter and the 10 to 15 brightest low stars in `uL`. Beesley described a star at the horizon "throwing a long beam of light along the sea to us", so star streaks are documented, not decoration. Do not reflect faint stars; they only alias.

Twinkle uses `uTw`. Drive it from `waveTime`, and switch it off for `prefers-reduced-motion`.

---

## 5. Water inside the hull

| Method | Verdict |
|---|---|
| **Per-compartment clip in the shader, level from the CPU** | **Use.** Two draw calls. Always horizontal under any trim or list. |
| Polygon intersection on the CPU, rebuilding geometry | Works, but rebuilds buffers every frame. Keep only the area maths. |
| Stencil capping | Avoid. Needs watertight solids and several passes per compartment, and the composer has no stencil buffer by default. |

**Front face.** One static mesh in the cut plane, with a compartment id per vertex. The fragment shader compares world `y` with `uLevel[id]`.

```glsl
// fragment, GLSL3 — tested. vW = world position, vC = flat compartment id
float d = uLevel[vC] - vW.y;
if (d < 0.0) discard;
float edge = 1.0 - smoothstep(0.0, 2.5 * fwidth(vW.y), d);   // bright waterline
```

**Top surface.** One instanced quad per compartment, placed at `y = uLevel[i]` and centred on the compartment. Half-length is half the compartment's section diagonal, which covers the slice at any pitch. In the fragment shader, transform world position by the inverse ship matrix and discard outside `[x0,x1]`, `[y0,y1]` and the half-beam. Replace the constant half-beam with a lookup from the hull loft.

**Level from fill fraction.** With trim θ (positive bow-down) and heave `h₀`, a section point `(x, y)` has world height

`Y = h₀ − x·sinθ + y·cosθ`

Clip the compartment polygon against `Y ≤ L`, take the shoelace area `A(L)`, and bisect for `A(L) = fill x A_total`. `A` only ever increases with `L`, so bisection is safe.

```ts
// tested: worst fill error 1.4e-8; checked against brute-force sampling; 33 µs per frame for 18 compartments
export type P = readonly [number, number];              // ship-local section point: x forward, y up (m)
/** world height of a ship-local section point; trim > 0 = bow down, heave = world y of ship origin */
export const worldY = (p: P, trim: number, heave: number) => heave - p[0] * Math.sin(trim) + p[1] * Math.cos(trim);
/** area of polygon below world height h (Sutherland-Hodgman against one half-plane + shoelace) */
export function areaBelow(poly: readonly P[], trim: number, heave: number, h: number): number {
  let a = 0, fx = 0, fy = 0, px = 0, py = 0, n = 0;
  const emit = (x: number, y: number) => { if (n++ === 0) { fx = x; fy = y; } else a += px * y - x * py; px = x; py = y; };
  for (let i = 0; i < poly.length; i++) {
    const A = poly[i]!, B = poly[(i + 1) % poly.length]!;
    const da = h - worldY(A, trim, heave), db = h - worldY(B, trim, heave);
    if (da >= 0) emit(A[0], A[1]);
    if (da >= 0 !== db >= 0) { const t = da / (da - db); emit(A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t); }
  }
  return n < 3 ? 0 : Math.abs(a + px * fy - fx * py) / 2;
}
/** world water level that leaves `fill` (0..1) of the compartment section wet */
export function levelFor(poly: readonly P[], trim: number, heave: number, fill: number): number {
  let lo = Infinity, hi = -Infinity;
  for (const p of poly) { const y = worldY(p, trim, heave); if (y < lo) lo = y; if (y > hi) hi = y; }
  if (fill <= 0) return lo - 1; if (fill >= 1) return hi + 1;
  const target = fill * areaBelow(poly, trim, heave, hi + 1);
  for (let i = 0; i < 26; i++) { const m = (lo + hi) / 2; areaBelow(poly, trim, heave, m) < target ? (lo = m) : (hi = m); }
  return (lo + hi) / 2;
}
```

- If a compartment is open to the sea, use `L = min(L, 0)` once it has equalised. Water inside cannot stand above sea level unless it is trapped.
- After the break-up, keep one `uLevel` array and one matrix per section.
- Ship drawings use a cut plane at the centreline. Offset the water face by 1 to 2 cm to avoid z-fighting with bulkhead edges.
- Label levels as estimated.

---

## 6. Underwater view (label it illustrative)

The real scene would have been almost black. Say so in the UI: "Illustrative: visibility enhanced".

- Draw the same ocean mesh from below. `refract(-V, N, 1.34)` returns zero outside Snell's window, a cone about 96.5° wide. Inside it, show the dim sky; outside, dark water. This is in the ocean shader above.
- Haze: `FogExp2` with density about 0.011 and the water colour. **Keep fog attached all the time and change its density.** Adding or removing `scene.fog` recompiles every material.
- Swap the sky dome for the water colour below the horizon, matched to the fog. A mismatch shows as a hard line.
- Use a lifted water colour such as linear (.004,.013,.019). The absorption numbers in the shader are chosen by eye, not measured.
- No caustics and no light shafts; there was no Sun or Moon.
- Submerged windows fade with depth (`exp(-0.35·depth)` in the window shader). Tie the final cut to the lights-out time.

---

## 7. Smoke, wake and iceberg

### 7.1 Smoke and steam

240 instanced quads per plume, no simulation state. A puff's age is `fract(waveTime/life + id/count)·life`. Its birth time looks up a 256 x 1 half-float texture holding funnel position and emission over sim time. Plumes therefore start, stop and trail a moving ship correctly in both directions.

Use integer hashes. The usual `fract(sin(x)*43758.5)` differs between GPUs. Use premultiplied alpha at low density, so unsorted puffs look fine.

```glsl
// smoke vertex shader (glslVersion: GLSL3) — tested, scrub is bit-identical
precision highp float; precision highp int;
in float iId; uniform float uSim, uWave, uCount, uLife, uSimT0, uSimT1; uniform sampler2D uPose; uniform vec3 uWind;
out vec2 vQ; out float vA; out float vAge;
uint mixu(uint h){ h^=h>>16u; h*=0x7feb352du; h^=h>>15u; h*=0x846ca68bu; h^=h>>16u; return h; } // public-domain integer mixer
vec3 rnd3(uint a, uint b){ uint h=mixu(a*0x9E3779B9u+mixu(b+1912u)); uint i=mixu(h+1u), j=mixu(h+2u); return vec3(h>>8u,i>>8u,j>>8u)/16777216.0; } // integer hash: same on every GPU
void main(){
  float s = uWave/uLife + iId/uCount; float gen = floor(s); float age = (s-gen)*uLife;   // stateless: depends only on time
  vec3 r = rnd3(uint(iId), uint(int(gen)+100000));
  float tb = uSim-age;                                                             // when this puff left the funnel
  vec4 pose = texture(uPose, vec2(clamp((tb-uSimT0)/(uSimT1-uSimT0),0.0,1.0),0.5)); // rgb funnel mouth, a emission 0..1
  float k = age/uLife; float rad = 2.2+9.0*pow(k,0.75);
  vec3 p = pose.xyz + uWind*age;
  p.y += 34.0*(1.0-exp(-age/14.0));                                                // buoyant rise that levels off
  p += (r-0.5)*vec3(5.0,3.0,5.0)*(1.0+4.0*k);
  p.xz += 2.5*k*vec2(sin(0.21*age+r.x*6.28),cos(0.17*age+r.y*6.28));
  vA = pose.a*smoothstep(0.0,0.06,k)*pow(1.0-k,1.5)*(0.5+0.5*r.z); vAge = k; vQ = position.xy;
  float a = r.x*6.28+0.25*(r.y-0.5)*age; mat2 R = mat2(cos(a),sin(a),-sin(a),cos(a));
  vec4 c = viewMatrix*vec4(p,1.0); c.xy += R*position.xy*rad;
  gl_Position = vA<0.002 ? vec4(2.0,2.0,2.0,1.0) : projectionMatrix*c;
}
```

```glsl
// smoke fragment shader — tested. CustomBlending, OneFactor / OneMinusSrcAlphaFactor, premultipliedAlpha
precision highp float; in vec2 vQ; in float vA; in float vAge; uniform vec3 uLit; uniform vec3 uSky; uniform float uDensity;
out vec4 o;
void main(){ float r=dot(vQ,vQ); if(r>1.0) discard; float a=(1.0-r)*(1.0-r)*vA*uDensity;
  o = vec4(mix(uLit,uSky,smoothstep(0.0,0.25,vAge))*a, a); }
```

### 7.2 Foam trail

One ribbon mesh laid along the whole precomputed track, **fixed to the water**. Each vertex stores the time the ship passed (`aT`), its speed then, and the track direction. The shader hides vertices with `uSim < aT` and fades by age. It follows turns, stops when the ship stops, and runs backwards.

```glsl
// foam vertex shader (GLSL3) — tested
precision highp float; in float aT, aS, aSpeed; in vec2 aDir; uniform float uSim; uniform vec2 uShipXZ; uniform float uHalfBeam;
out float vAge, vS, vSp; out vec2 vWp;
void main(){ float age=uSim-aT; vAge=age; vS=aS; vSp=aSpeed;
  float w=uHalfBeam*(0.55+0.55*(1.0-exp(-age/40.0))+0.004*age*0.5);                // spreads quickly, then slowly
  vec2 p=position.xz+vec2(-aDir.y,aDir.x)*aS*w; vWp=p;                              // world, fixed to the water
  vec3 P=vec3(p.x-uShipXZ.x,0.06,p.y-uShipXZ.y);                                    // ship-fixed frame
  gl_Position = age<0.0 ? vec4(2.0,2.0,2.0,1.0) : projectionMatrix*viewMatrix*vec4(P,1.0); gl_Position.z-=2e-5*gl_Position.w; }
```

```glsl
// foam fragment shader (GLSL3) — tested
precision highp float; precision highp int; in float vAge,vS,vSp; in vec2 vWp; uniform vec3 uFoam; out vec4 o;
uint mixu(uint h){ h^=h>>16u; h*=0x7feb352du; h^=h>>15u; h*=0x846ca68bu; h^=h>>16u; return h; }
float h(ivec2 p){ return float(mixu(uint(p.x)*0x9E3779B9u+mixu(uint(p.y)))>>8u)/16777216.0; }
float vn(vec2 p){ ivec2 i=ivec2(floor(p)); vec2 f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(h(i),h(i+ivec2(1,0)),f.x),mix(h(i+ivec2(0,1)),h(i+ivec2(1,1)),f.x),f.y); }
void main(){ if(vAge<0.0) discard; float n=0.55*vn(vWp*0.35)+0.3*vn(vWp*1.1)+0.15*vn(vWp*3.1);
  float edge=1.0-smoothstep(0.55,1.0,abs(vS)); float life=exp(-vAge/75.0); float power=pow(clamp(vSp/11.3,0.0,1.2),2.0);
  float a=edge*power*smoothstep(1.0-life*0.95,1.15-life*0.6,n+0.25*life); o=vec4(uFoam*a,a*0.9); }
```

### 7.3 Kelvin wake

`kelvinSlope` in the ocean shader solves the stationary-phase condition directly and returns transverse and diverging waves inside the 19.47° wedge. Checked numerically: the result satisfies the ship-wave dispersion relation to four decimals. At 22 knots (11.32 m/s) the transverse wavelength is `2πU²/g` = 82 m.

The solution assumes steady speed, so during the stop scale `uWakeAmp` by `(U/11.32)²` with a lag of a minute or so. Amplitude 2.2 looked right and is an artistic value. At night the wake shows mostly as bent window reflections, which looks excellent.

### 7.4 Frame of reference and the iceberg

- Keep the ship at the scene origin and move the world. Pass the track offset to `uScroll`, the swell phases, the foam's `uShipXZ` and the berg.
- The berg's position is `bergWorld − track(simTime)`. It slides past and astern with no animation state.
- The berg had no light of its own. Light it with the ship's spill and a faint sky term, and let it show mainly as a shape that hides stars.

### 7.5 Two clocks

```ts
// simTime: seconds on the historical timeline. waveTime: cosmetic.
waveTime += dt * Math.sign(rate) * Math.min(Math.abs(rate), 2);
```

For repeatable screenshots, let a URL parameter set both.

---

## 8. Performance

### 8.1 Measured cost

Prototype on 0.188 (0.187 gave 2.6 ms for the first row): 107k triangles, 39 draw calls including reflection and post. Apple M4 Pro, 150 frames back to back with a final GPU sync. CPU time was under 0.11 ms per frame.

| Variant | 1920x1080 | 3840x2160 |
|---|---|---|
| Full: 8 taps, 16 lights, MSAA 4x, bloom | 2.5 ms | 9.2 ms |
| 4 taps, 8 lights | 2.0 | 7.2 |
| No planar reflection | 1.6 | 5.9 |
| MSAA off | 1.8 | 6.5 |
| Bloom off | 2.2 | 7.8 |
| Mirror pass at full / quarter resolution | 2.7 / 2.4 | 9.9 / 8.9 |
| No ocean | 1.3 | 4.9 |

Pixels dominate. **DPR is the main control**, then MSAA, then reflection taps. Mirror resolution hardly matters, so half resolution is fine.

### 8.2 Quality tiers (phone rows are estimates; measure before promising 30 fps)

| | High | Medium | Phone |
|---|---|---|---|
| DPR cap | 2 | 1.5 | 1 to 1.25 |
| MSAA | 4 | 4 | 0 to 2 |
| Taps / lights | 8 / 16 | 6 / 12 | 4 / 6 |
| Mirror pass | 0.5 | 0.5 | 0.4, every second frame |
| Bloom levels | 7 | 6 | 5 |
| Smoke quads per funnel | 240 | 160 | 80 |
| Stars to mag | 6.0 | 5.5 | 5.0 |
| Ship triangles | 600k | 350k | 150k |

If the mirror pass skips frames, keep the `reflVP` it was drawn with.

### 8.3 Rules

- **Draw calls:** R3F's guide says 1000 at the very most and ideally a few hundred. Aim for 150 on desktop and 80 on phones. **The mirror pass draws the ship twice.**
- **Merge by material and hull section.** Instance repeated parts: windows, lifeboats, davits, vents, benches, railing posts.
- **Skip `BatchedMesh`.** Its value is per-object culling and visibility, but the ship is nearly always wholly in view.
- **LOD:** two levels are enough. Drop rigging, railings and deck fittings beyond about 600 m and in the mirror pass.
- **Shadows: none.** Use baked vertex AO and point-light falloff.
- **No setState in `useFrame`.** Read with `store.getState()` and mutate refs and uniforms. Throttle the clock readout in the UI to about 10 Hz.
- **`PerformanceMonitor` misreads demand mode.** It counts `useFrame` calls per second, so occasional frames look like a slow device and trigger `onDecline`. Mount it only while playing.
- **Hidden tab:** animation frames stop. On return, clamp `delta` (0.1 s), and suspend audio on `visibilitychange`.
- Use `highp` for floats, ints and float samplers. MDN warns that iOS otherwise gives low-precision float-texture samples.

### 8.4 Demand rendering

```tsx
// tested: 1 frame per store change, 0 idle frames, 0 React re-renders over 30 scrub steps
const sim = createStore(() => ({ t: 0 }));               // zustand/vanilla
useEffect(() => sim.subscribe(() => invalidate()), []);
<Canvas frameloop={playing ? 'always' : 'demand'} dpr={[1, 1.5]} gl={{ antialias: false, stencil: false }} />
```

The global `invalidate` takes `(state, frames)`. `invalidate(3)` throws; use `useThree().invalidate(3)` for several frames.

### 8.5 Failure and context loss

- **Creation failure (tested with WebGL disabled):** three throws, `<Canvas fallback>` does not appear, and the page is blank. Use an error boundary, plus a check before mounting:

```ts
export function webglStatus(): 'ok' | 'software' | 'none' {
  const gl = document.createElement('canvas').getContext('webgl2');
  if (!gl) return 'none';
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  const name = info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : '';
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  return /swiftshader|llvmpipe|software|basic render/i.test(name) ? 'software' : 'ok';
}
```

- `failIfMajorPerformanceCaveat` did **not** reject SwiftShader in my test (it was forced on by a launch flag), so check the name.
- **Context loss (tested):** three restores itself. The composer, mirror target, mipmaps and data textures all came back with an identical image. In demand mode, call `invalidate()` on `webglcontextrestored`, or the canvas stays blank.
- Anything baked **on the GPU**, such as a PMREM or a rendered lookup, must be regenerated. That is another reason to bake the slope tile on the CPU.
- R3F forces a context loss on unmount. Do not show a "graphics lost" message for that one.

---

## 9. Version notes, r180 to r188

| Release | Change that matters here |
|---|---|
| **188** (21 Dec 2026, **not installed here**) | Ambient and hemisphere lights add specular. Multi-bounce AO weakens baked `aoMap`s. `LightProbe` no longer lights anything. Removed from the WebGL add-ons: `SSRPass`, `SSAOPass`, `GTAOPass`, `SAOPass`, `TAARenderPass`, `Refractor`, `Water2`, `GammaCorrectionShader`. `Reflector` and `Water` remain. |
| **187** | PMREMs are cube render targets; `CubeUVReflectionMapping` is gone. `setViewport`/`setScissor` ignore pixel ratio when a render target is bound. |
| **186** | `Object3D.dispose()` exists: call `super.dispose()` in subclasses. |
| **185** | `inverseTransformDirection()` deprecated in shaders. If you set `matrix` by hand, also set `matrixWorldNeedsUpdate = true`. |
| **183** | `Clock` deprecated in favour of `Timer`. R3F 9.8 still creates a `Clock`, so one console warning is expected and harmless. |
| **182** | `PCFSoftShadowMap` deprecated for WebGL, and `PCFShadowMap` is now soft. R3F's plain `shadows` prop still selects the old type. |
| **181** | Rough PBR materials are slightly brighter. |
| **180** | `USE_LOGDEPTHBUF` became `USE_LOGARITHMIC_DEPTH_BUFFER`. |
| **179** | The option is now `reversedDepthBuffer`. The R3F v9 guide still shows the old `reverseDepthBuffer`. |

**The `postprocessing` clash.** 6.39.6 (1 Nov 2026) is older than three 0.188 (21 Dec 2026) and excludes it. The project's `^0.187.0` range cannot drift to 0.188, so no action is needed now. To move up before a newer `postprocessing` allows it:

```json
"overrides": { "postprocessing": { "three": "$three" } }
```

Tested: with this block, npm installs a single deduplicated `three@0.188.0`.

**Colour rules.** `new Color('#hex')` converts sRGB to linear; shader constants are linear. End every `ShaderMaterial` with `<tonemapping_fragment>` and `<colorspace_fragment>`. Both do nothing when drawing into the composer and are correct without it. Do not also set `gl.toneMapping`; the R3F composer switches it off and `<ToneMapping>` must be last.

---

## 10. Headless testing

Playwright 1.66.1 (Chromium 161) on macOS, Apple Silicon. Renderer string for each launch:

| Launch | Renderer |
|---|---|
| Default headless shell, no flags | **SwiftShader (CPU)** |
| Headless shell + `--use-angle=metal` or `--enable-gpu` | Metal, M4 Pro |
| `channel: 'chromium'`, no flags | Metal, M4 Pro |

```ts
const browser = await chromium.launch({ channel: 'chromium' });   // new headless mode, real GPU
const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
page.on('console', (m) => logs.push(m.text()));                    // shader errors only appear here
await page.goto('http://localhost:5173/?t=9480&wave=100&paused=1');
await page.waitForFunction(() => (window as any).__ready === true);
await page.screenshot({ path: 'shot.png' });
```

- Set `__ready` after the first real frame, when assets are loaded and shaders compiled. Do not use fixed sleeps.
- Fix `simTime`, `waveTime`, DPR and camera from the URL. Screenshots are then comparable.
- `page.screenshot()` captured WebGL correctly without `preserveDrawingBuffer`. Canvas `toDataURL()` and `readPixels` need that flag, or must run in the same task as the render.
- Assert the renderer string at the start of a visual run. SwiftShader images look plausible, but timings are meaningless.
- Browsers must match the Playwright version. This machine has cached builds 1234 and 1243 (Playwright 1.62 and 1.63); 1.66.1 needs 1260, so run `npx playwright install chromium`.
- To check reversibility: render `t = A`, then `B`, then `A`, and compare hashes of `readPixels`.

---

## 11. Not verified

- Frame rate on any phone, and anything in Safari or Firefox.
- The ocean shader inside R3F. The prototype was plain three.js; the R3F tests covered the loop, composer, dithering and context loss.
- Two hull sections in the mirror pass.
- The ship's heading after stopping. It decides which stars sit behind her in each view.
- Water clarity and wake amplitude, which are artistic values.

## 12. Sources

**Libraries**
- three.js Migration Guide: https://github.com/mrdoob/three.js/wiki/Migration-Guide
- three.js manual, WebGPURenderer: https://threejs.org/manual/pages/webgpurenderer.html
- three.js r187 and r188 source, read from the npm packages (`WebGLRenderer`, `WebGLOutput`, `WebGLClipping`, `Reflector`, `UnrealBloomPass`, shader chunks): https://github.com/mrdoob/three.js
- React Three Fiber, Scaling performance: https://r3f.docs.pmnd.rs/advanced/scaling-performance
- React Three Fiber, Performance pitfalls: https://r3f.docs.pmnd.rs/advanced/pitfalls
- React Three Fiber, Canvas: https://r3f.docs.pmnd.rs/api/canvas
- React Three Fiber, v9 migration guide: https://r3f.docs.pmnd.rs/tutorials/v9-migration-guide
- postprocessing, README and 6.39.6 source: https://github.com/pmndrs/postprocessing
- drei 10.7.9 source (`PerformanceMonitor`): https://github.com/pmndrs/drei

**Browser and testing**
- MDN, WebGL best practices: https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices
- Playwright, Browsers: https://playwright.dev/docs/browsers
- Chromium, Using Chromium with SwiftShader: https://chromium.googlesource.com/chromium/src/+/main/docs/gpu/swiftshader.md

**Ocean and wakes**
- Bruneton, Neyret, Holzschuch 2010, Real-time Realistic Ocean Lighting using Seamless Transitions from Geometry to BRDF (eqs. 15 and 26 read in the paper): https://inria.hal.science/inria-00443630v3
- Ocean Optics Web Book, Cox-Munk Sea Surface Slope Statistics: https://oceanopticsbook.info/view/surfaces/cox-munk-sea-surface-slope-statistics
- Olano and Baker 2010, LEAN Mapping (project page; found by search, summary only): https://userpages.cs.umbc.edu/olano/papers/lean/
- Lengyel, Oblique View Frustum clipping (cited in `Reflector.js`; not read separately): http://www.terathon.com/lengyel/Lengyel-Oblique.pdf
- Rabaud and Moisy 2013, Ship wakes: Kelvin or Mach angle? (search summary only): https://arxiv.org/abs/1304.2653

**Night and sky**
- Lawrence Beesley, The Loss of the S.S. Titanic (1912): https://www.gutenberg.org/ebooks/6675
- Yale Bright Star Catalogue, 5th edition: http://tdc-www.harvard.edu/catalogs/bsc5.html
- JPL Horizons: https://ssd.jpl.nasa.gov/horizons/
- astronomy-engine 2.1.19: https://github.com/cosinekitty/astronomy
