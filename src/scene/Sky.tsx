import { useFrame } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import sky from '../data/sky.json';
import { NOISE, SKY } from './glsl';
import { U } from './uniforms';

/**
 * The real sky. Star positions come from the Yale Bright Star Catalogue carried
 * to April 1912 and turned with the hours; planets come from a JPL ephemeris.
 */
export function Sky() {
  const group = useRef<THREE.Group>(null);
  const stars = useRef<THREE.Points>(null);
  const [starGeo, setStarGeo] = useState<THREE.BufferGeometry | null>(null);

  const domeMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        depthTest: false,
        uniforms: {
          uZenith: U.uZenith, uHorizon: U.uHorizon, uSkyRot: U.uSkyRot,
          uAssist: U.uAssist, uDeep: U.uDeep, uUnder: U.uUnder, uCam: U.uCam,
        },
        vertexShader: /* glsl */ `
          varying vec3 vDir;
          void main(){ vDir = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; }`,
        fragmentShader: /* glsl */ `
          ${NOISE}${SKY}
          uniform vec3 uDeep; uniform float uUnder; uniform vec3 uCam;
          varying vec3 vDir;
          void main(){
            vec3 d = normalize(vDir);
            vec3 c;
            if (uUnder > .5) c = uDeep * (2.4 + 3.2 * smoothstep(-.6, .5, d.y));
            else if (d.y < -sqrt(2. * max(uCam.y, 1.) / 6371000.) * 1.05) c = uDeep;   // below the sea's own horizon
            else c = skyBase(max(d, vec3(-1.,0.,-1.))) + milkyWay(d) * (1. + uAssist);
            gl_FragColor = vec4(c, 1.);
          }`,
      }),
    [],
  );

  const starMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: { uWall: U.uWall, uUnder: U.uUnder, uAssist: U.uAssist, uSkyRot: U.uSkyRot, uPx: { value: 1 } },
        vertexShader: /* glsl */ `
          attribute vec2 aMag;
          uniform mat3 uSkyRot; uniform float uWall; uniform float uPx; uniform float uUnder; uniform float uAssist;
          varying vec3 vCol; varying float vCore;
          vec3 tint(float bv){
            vec3 hot = vec3(.70,.80,1.), mid = vec3(1.,.97,.92), cool = vec3(1.,.76,.52);
            return bv < .4 ? mix(hot, mid, clamp((bv+.3)/.7,0.,1.)) : mix(mid, cool, clamp((bv-.4)/1.3,0.,1.));
          }
          void main(){
            vec3 d = transpose(uSkyRot) * position;
            float h = d.y;
            float airmass = 1. / max(h + .025, .025);
            float mag = aMag.x + .11 * min(airmass, 16.);
            float flux = pow(10., -.4 * (mag - 1.));
            float tw = sin(uWall * (3. + fract(position.x*91.)*4.) + position.y*400.) * sin(uWall*2.3 + position.z*700.);
            flux *= 1. + tw * .28 * min(airmass / 8., 1.);
            float size = clamp(2.1 + sqrt(flux) * 1.9, 2.2, 7.) * uPx;
            vCore = clamp(pow(flux, .46) * 1.9, .03, 4.2) * (1. + uAssist * .5);
            vCol = tint(aMag.y);
            vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(d, 1.);
            gl_Position = (h < -.002 || uUnder > .5) ? vec4(2.,2.,2.,1.) : vec4(p.xy, p.w * .99999, p.w);
            gl_PointSize = size;
          }`,
        fragmentShader: /* glsl */ `
          varying vec3 vCol; varying float vCore;
          void main(){
            float r = length(gl_PointCoord - .5) * 2.;
            float a = exp(-r*r*3.4) * smoothstep(1., .75, r);
            gl_FragColor = vec4(vCol * vCore * a * .62, 1.);
          }`,
      }),
    [],
  );

  useEffect(() => {
    let cancelled = false;
    fetch(`${import.meta.env.BASE_URL}assets/stars.bin`)
      .then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(`stars.bin: ${r.status}`))))
      .then((buf) => {
        if (cancelled) return;
        const src = new Int16Array(buf);
        const planets = (['Jupiter', 'Mars', 'Saturn'] as const).map((k) => ({
          dir: sky.bodies[k].dir,
          mag: { Jupiter: -2.4, Mars: 1.4, Saturn: 0.6 }[k],
          bv: { Jupiter: 0.8, Mars: 1.4, Saturn: 0.9 }[k],
        }));
        const n = src.length / 5 + planets.length;
        const pos = new Float32Array(n * 3);
        const mag = new Float32Array(n * 2);
        for (let i = 0; i < src.length / 5; i++) {
          for (let k = 0; k < 3; k++) pos[i * 3 + k] = src[i * 5 + k] / 32767;
          mag[i * 2] = src[i * 5 + 3] / 1000;
          mag[i * 2 + 1] = src[i * 5 + 4] / 1000;
        }
        planets.forEach((p, j) => {
          const i = src.length / 5 + j;
          pos.set(p.dir, i * 3);
          mag.set([p.mag, p.bv], i * 2);
        });
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
        g.setAttribute('aMag', new THREE.BufferAttribute(mag, 2));
        setStarGeo(g);
      })
      .catch((e: unknown) => console.warn('Star field unavailable; showing a plain sky.', e));
    return () => {
      cancelled = true;
    };
  }, []);

  useFrame(({ gl }) => {
    starMat.uniforms.uPx.value = gl.getPixelRatio();
  });

  return (
    <group ref={group}>
      <mesh renderOrder={-100} frustumCulled={false} material={domeMat}>
        <sphereGeometry args={[1, 48, 32]} />
      </mesh>
      {starGeo && (
        <points ref={stars} renderOrder={-99} frustumCulled={false} geometry={starGeo} material={starMat} />
      )}
    </group>
  );
}

/**
 * World axes: +x is the bow, +y up, +z starboard. `heading` is the true course
 * in degrees. Returns the rotation from world directions to the equatorial frame.
 */
export function skyRotation(elapsed: number, heading: number, out: THREE.Matrix3): THREE.Matrix3 {
  const lst =
    ((sky.gastHoursAtStart * 15 + sky.longitude + (elapsed / 3600) * 15.0410686) * Math.PI) / 180;
  const lat = (sky.latitude * Math.PI) / 180;
  const h = (heading * Math.PI) / 180;
  // Zenith, north and east expressed in the equatorial frame.
  const zen = [Math.cos(lat) * Math.cos(lst), Math.cos(lat) * Math.sin(lst), Math.sin(lat)];
  const north = [-Math.sin(lat) * Math.cos(lst), -Math.sin(lat) * Math.sin(lst), Math.cos(lat)];
  const east = [-Math.sin(lst), Math.cos(lst), 0];
  const col = (n: number, e: number) => [0, 1, 2].map((k) => n * north[k] + e * east[k]);
  const x = col(Math.cos(h), Math.sin(h)); // bow
  const z = col(-Math.sin(h), Math.cos(h)); // starboard, 90° clockwise of the bow
  // Matrix3.set is row-major; columns are the images of the world axes.
  return out.set(x[0], zen[0], z[0], x[1], zen[1], z[1], x[2], zen[2], z[2]);
}
