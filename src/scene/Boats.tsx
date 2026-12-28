import { useFrame } from '@react-three/fiber';
import { useMemo, useRef } from 'react';
import * as THREE from 'three';
import { BOATS, type BoatKind } from '../data/boats';
import layout from '../data/ship-layout.json';
import { toWorld } from '../simulation/attitude';
import { LIFEBOAT_ID } from '../cameras/views';
import { useView } from '../state/store';
import { useAssets } from './assets';
import { LAYER_REFLECT } from './layers';
import { live } from './live';
import { createSectionUniforms, createShipMaterial } from './shipMaterials';
import { applyPose } from './Ship';
import { U } from './uniforms';
import { swellHeight } from './waveTexture';

const KINDS: BoatKind[] = ['boat_30', 'boat_cutter', 'boat_collapsible'];
interface LayoutBoat { id: string; davits?: number[][] }
const davits = new Map((layout.boats as unknown as LayoutBoat[]).map((b) => [b.id, b.davits ?? []]));

/** All twenty boats, stowed, lowering or afloat, plus their falls and lanterns. */
export function Boats() {
  const { ship } = useAssets();
  const sec = useMemo(() => createSectionUniforms(0), []);
  const sets = useMemo(
    () =>
      KINDS.map((kind) => {
        const boats = BOATS.map((b, i) => ({ b, i })).filter((x) => x.b.kind === kind);
        const src = ship.getObjectByName(kind);
        const meshes: { im: THREE.InstancedMesh; local: THREE.Matrix4 }[] = [];
        const build = (geometry: THREE.BufferGeometry, name: string, local: THREE.Matrix4) => {
          const mat = createShipMaterial(name, sec, false);
          const im = new THREE.InstancedMesh(geometry, mat, boats.length);
          im.frustumCulled = false;
          im.layers.enable(LAYER_REFLECT);
          meshes.push({ im, local });
        };
        if (src) {
          src.updateWorldMatrix(true, true);
          const inv = new THREE.Matrix4();
          src.traverse((o) => {
            if (o instanceof THREE.Mesh) build(o.geometry, (o.material as THREE.Material).name, inv.clone().multiply(o.matrixWorld));
          });
        } else build(standInBoat(kind), 'canvas', new THREE.Matrix4());
        return { boats, meshes };
      }),
    [ship, sec],
  );

  const lines = useMemo(() => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(BOATS.length * 4 * 3), 3).setUsage(THREE.DynamicDrawUsage));
    return g;
  }, []);
  const lineMat = useMemo(() => new THREE.LineBasicMaterial({ color: '#3a3833', transparent: true, opacity: 0.8 }), []);
  const lamps = useMemo(() => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(BOATS.length * 3), 3).setUsage(THREE.DynamicDrawUsage));
    return g;
  }, []);
  const lampMat = useMemo(
    () =>
      new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        uniforms: { uPx: { value: 1 }, uUnder: U.uUnder },
        vertexShader: /* glsl */ `uniform float uPx; uniform float uUnder; varying float vA;
          void main(){ vec4 p = modelViewMatrix * vec4(position,1.); gl_Position = projectionMatrix * p;
            float d = -p.z; vA = position.y < -50. || uUnder > .5 ? 0. : clamp(60. / d, .25, 1.4);
            gl_PointSize = clamp(420. / d, 2.4, 26.) * uPx; }`,
        fragmentShader: /* glsl */ `varying float vA; void main(){ float r = length(gl_PointCoord-.5)*2.; float a = exp(-r*r*5.); gl_FragColor = vec4(vec3(1.,.62,.28)*a*vA*2.2, 1.); }`,
      }),
    [],
  );

  const root = useRef<THREE.Group>(null);
  const tmp = useMemo(
    () => ({ hull: new THREE.Object3D(), local: new THREE.Matrix4(), world: new THREE.Matrix4(), q: new THREE.Quaternion(), e: new THREE.Euler(), p: new THREE.Vector3(), one: new THREE.Vector3(1, 1, 1), zero: new THREE.Vector3(1e-6, 1e-6, 1e-6) }),
    [],
  );

  useFrame(({ gl }) => {
    const s = live.state;
    applyPose(tmp.hull, s.bow);
    tmp.hull.updateMatrix();
    sec.uLight.value.setRGB(1, 0.62, 0.32).multiplyScalar(s.lights.main * 0.8);
    sec.uFlash.value.copy(U.uFlash.value);
    lampMat.uniforms.uPx.value = gl.getPixelRatio();
    const aboard = useView.getState().camera === 'lifeboat' && !useView.getState().cutaway ? LIFEBOAT_ID : null;
    const lp = lines.attributes.position as THREE.BufferAttribute;
    const lm = lamps.attributes.position as THREE.BufferAttribute;
    for (const { boats, meshes } of sets) {
      boats.forEach(({ i, b }, k) => {
        const st = s.boats[i];
        const afloat = st.frame === 'world';
        let y = st.position[1];
        let rx = 0;
        let rz = 0;
        if (afloat) {
          const [x, , z] = st.position;
          y = swellHeight(x, z, live.wall) - (b.kind === 'boat_collapsible' ? 0.35 : 0.55);
          rx = (swellHeight(x, z + 2, live.wall) - swellHeight(x, z - 2, live.wall)) * 0.35;
          rz = Math.sin(live.wall * 0.6 + i) * 0.008;
        }
        tmp.e.set(rx + (st.inverted ? Math.PI : 0), st.yaw, rz, 'YXZ');
        tmp.q.setFromEuler(tmp.e);
        tmp.p.set(st.position[0], st.inverted ? y + 1 : y, st.position[2]);
        tmp.local.compose(tmp.p, tmp.q, tmp.one);
        if (afloat) tmp.world.copy(tmp.local);
        else tmp.world.multiplyMatrices(tmp.hull.matrix, tmp.local);
        for (const m of meshes) {
          tmp.local.multiplyMatrices(tmp.world, m.local);
          m.im.setMatrixAt(k, tmp.local);
          m.im.instanceMatrix.needsUpdate = true;
        }
        // Falls run from the davit heads to each end of the boat.
        const rigged = st.status === 'swung-out' || st.status === 'lowering';
        const d = davits.get(b.id) ?? [];
        for (let e = 0; e < 2; e++) {
          const n = (i * 2 + e) * 2;
          if (rigged && d[e]) {
            const a = toWorld(s.bow, [d[e][0], d[e][1], d[e][2]]);
            const c = toWorld(s.bow, [st.position[0] + (d[e][0] - b.x) * 0.92, st.position[1] + 1.1, st.position[2]]);
            lp.setXYZ(n, a[0], a[1], a[2]);
            lp.setXYZ(n + 1, c[0], c[1], c[2]);
          } else {
            lp.setXYZ(n, 0, -900, 0);
            lp.setXYZ(n + 1, 0, -900, 0);
          }
        }
        const lit = afloat && !st.inverted && b.id !== aboard && live.cut < 0.02 && b.id !== 'A';
        lm.setXYZ(i, st.position[0], lit ? y + 1.7 : -900, st.position[2]);
      });
    }
    lp.needsUpdate = true;
    lm.needsUpdate = true;
  }, -2);

  return (
    <group ref={root}>
      {sets.flatMap((s, i) => s.meshes.map((m, j) => <primitive key={`${i}-${j}`} object={m.im} />))}
      <lineSegments geometry={lines} material={lineMat} frustumCulled={false} />
      <points geometry={lamps} material={lampMat} frustumCulled={false} onUpdate={(o) => o.layers.enable(LAYER_REFLECT)} />
    </group>
  );
}

/** A plain double-ended hull, used only if the modelled boats are missing. */
function standInBoat(kind: BoatKind): THREE.BufferGeometry {
  const L = kind === 'boat_30' ? 9.14 : kind === 'boat_cutter' ? 7.7 : 8.3;
  const g = new THREE.SphereGeometry(1, 20, 10, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2);
  g.scale(L / 2, kind === 'boat_collapsible' ? 0.7 : 1.2, 1.35);
  g.translate(0, kind === 'boat_collapsible' ? 0.7 : 1.2, 0);
  return g;
}
