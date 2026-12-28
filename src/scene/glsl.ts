/** GLSL shared between the sky, the sea and every patched ship material. */

export const NOISE = /* glsl */ `
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float hash13(vec3 p3){ p3 = fract(p3 * .1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
float vnoise(vec3 x){
  vec3 i = floor(x), f = fract(x); f = f*f*(3.-2.*f);
  return mix(mix(mix(hash13(i),hash13(i+vec3(1,0,0)),f.x), mix(hash13(i+vec3(0,1,0)),hash13(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash13(i+vec3(0,0,1)),hash13(i+vec3(1,0,1)),f.x), mix(hash13(i+vec3(0,1,1)),hash13(i+vec3(1,1,1)),f.x),f.y),f.z);
}
float fbm3(vec3 p){ float a=.5, s=0.; for(int i=0;i<4;i++){ s+=a*vnoise(p); p=p*2.03+17.1; a*=.5; } return s; }
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
`;

/** Clear, moonless sky: a dark zenith and a slightly paler band at the sea line. */
export const SKY = /* glsl */ `
uniform vec3 uZenith; uniform vec3 uHorizon; uniform mat3 uSkyRot; uniform float uAssist;
vec3 skyBase(vec3 d){
  float h = clamp(d.y, 0., 1.);
  float low = exp(-h * 5.2);
  float mid = exp(-h * 1.7);
  vec3 c = mix(uZenith, uHorizon, low * .82 + mid * .18);
  return c * (1. + uAssist * 1.6);
}
vec3 milkyWay(vec3 d){
  vec3 e = uSkyRot * d;
  // North galactic pole and centre, equatorial frame of date (approx.).
  vec3 pole = vec3(-.8677, -.1981, .4560);
  vec3 centre = vec3(-.0669, -.8727, -.4835);
  float b = dot(e, pole);
  float band = exp(-b*b*22.);
  float toCentre = .5 + .5 * dot(e, centre);
  float n = fbm3(e * 7.) * .65 + fbm3(e * 19. + 4.) * .35;
  float dust = smoothstep(.42, .72, fbm3(e * 11. + 9.)) * exp(-b*b*90.);
  float v = band * (.25 + 1.1*toCentre*toCentre) * smoothstep(.25,.85,n) * (1. - .75*dust);
  return vec3(.0052,.0066,.0092) * v * smoothstep(0., .22, d.y);
}
`;

/**
 * Water between the eye and a surface point. Above the surface only the part of
 * the ray below y = 0 counts, so drowned lights fade to green before they go.
 */
export const WATER_FOG = /* glsl */ `
uniform vec3 uCam; uniform float uUnder; uniform vec3 uDeep; uniform vec3 uExtinction; uniform float uDry;
vec3 waterFog(vec3 col, vec3 wp){
  vec3 v = wp - uCam; float d = length(v);
  if (uUnder > .5) {
    // Illustrative underwater visibility: far clearer than a real night sea.
    vec3 t = exp(-uExtinction * d * .17);
    float lift = clamp(1. + wp.y / 60., .15, 1.);
    return col * t + uDeep * (2.4 + 3.2 * lift) * (1. - t);
  }
  if (wp.y < 0.) {
    // The cutaway takes away the sea in front of the hull.
    float path = (1. - uDry) * d * clamp(-wp.y / max(uCam.y - wp.y, 1e-3), 0., 1.);
    vec3 t = exp(-uExtinction * path * 1.15);
    return col * t + uDeep * (1. - t);
  }
  return col;
}
`;
