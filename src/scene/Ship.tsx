import { useFrame } from '@react-three/fiber';
import { useEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { BREAK_X } from '../data/motion';
import type { SectionPose } from '../simulation/types';
import { usePrefs } from '../state/store';
import { LAYER_REFLECT } from './layers';
import { live } from './live';
import { useAssets } from './assets';
import {
  createSectionUniforms,
  createShipMaterial,
  createWindowMaterial,
  type SectionUniforms,
} from './shipMaterials';
import { U } from './uniforms';

/** Matches the transform order used by toWorld() in simulation/attitude.ts. */
export function applyPose(o: THREE.Object3D, p: SectionPose) {
  o.rotation.set(p.roll, p.yaw, p.pitch, 'YXZ');
  o.position.set(-p.pivot[0], -p.pivot[1], -p.pivot[2]).applyEuler(o.rotation);
  o.position.x += p.position[0];
  o.position.y += p.position[1];
  o.position.z += p.position[2];
}

/** Copies the model for one section and gives it that section's materials. */
function buildSection(source: THREE.Object3D, core: THREE.Object3D | null, sec: SectionUniforms): THREE.Group {
  const mats = new Map<string, THREE.Material>();
  const windows = createWindowMaterial(sec);
  const root = new THREE.Group();
  const copy = source.clone(true);
  copy.traverse((o) => {
    o.layers.enable(LAYER_REFLECT);
    if (!(o instanceof THREE.Mesh)) return;
    let name = (o.material as THREE.Material).name;
    // The masts and derrick share the funnels' material in the model; they were a darker brown.
    if (name === 'funnel_buff' && isIn(o, 'fittings')) name = 'mast_brown';
    if (isIn(o, 'windows')) o.material = windows;
    else {
      const baked = o.geometry.hasAttribute('uv1');
      const key = `${name}:${baked}`;
      let m = mats.get(key);
      if (!m) mats.set(key, (m = createShipMaterial(name, sec, baked)));
      o.material = m;
    }
    o.frustumCulled = false;
  });
  root.add(copy);
  // Decks and plating at the torn end. The same jagged clip gives each half its own side.
  if (core) {
    const torn = core.clone(true);
    torn.name = 'break_core';
    torn.visible = false;
    torn.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const name = (o.material as THREE.Material).name;
      const key = `${name}:false`;
      let m = mats.get(key);
      if (!m) mats.set(key, (m = createShipMaterial(name, sec, false)));
      o.material = m;
      o.frustumCulled = false;
    });
    root.add(torn);
  }
  root.matrixAutoUpdate = true;
  return root;
}

function isIn(o: THREE.Object3D, node: string): boolean {
  for (let p: THREE.Object3D | null = o; p; p = p.parent) if (p.name === node) return true;
  return false;
}

const warm = new THREE.Color(1, 0.62, 0.32);
const ember = new THREE.Color(0.55, 0.13, 0.03);

/**
 * The ship. Drawn once while whole. From the breakup it is drawn twice, each
 * copy clipped along the same torn edge and following its own path.
 */
export function Ship() {
  const { ship, interior } = useAssets();
  const core = useMemo(() => interior?.getObjectByName('break_core') ?? null, [interior]);
  const quality = usePrefs((s) => s.resolvedQuality);
  const bowRef = useRef<THREE.Group>(null);
  const sternRef = useRef<THREE.Group>(null);

  const secBow = useMemo(() => createSectionUniforms(BREAK_X), []);
  const secStern = useMemo(() => createSectionUniforms(BREAK_X), []);
  const bow = useMemo(() => buildSection(ship, core, secBow), [ship, core, secBow]);
  const stern = useMemo(() => buildSection(ship, core, secStern), [ship, core, secStern]);

  const funnels = useMemo(
    () => [bow, stern].map((g) => [1, 2, 3, 4].map((n) => g.getObjectByName(`funnel_${n}`) ?? null)),
    [bow, stern],
  );
  const stays = useMemo(
    () => [bow, stern].map((g) => [1, 2, 3, 4].map((n) => g.getObjectByName(`stays_${n}`) ?? null)),
    [bow, stern],
  );
  const torn = useMemo(() => [bow, stern].map((g) => g.getObjectByName('break_core') ?? null), [bow, stern]);
  const rest = useMemo(
    () => funnels.map((list) => list.map((f) => (f ? { p: f.position.clone(), q: f.quaternion.clone() } : null))),
    [funnels],
  );

  useEffect(() => {
    for (const g of [bow, stern]) {
      const rig = g.getObjectByName('rigging');
      if (rig) rig.visible = quality !== 'low';
      for (const n of ['boat_30', 'boat_cutter', 'boat_collapsible']) {
        const o = g.getObjectByName(n);
        if (o) o.visible = false;
      }
    }
  }, [bow, stern, quality]);

  useFrame(() => {
    const s = live.state;
    const b = bowRef.current;
    const a = sternRef.current;
    if (!b || !a) return;
    applyPose(b, s.bow);
    applyPose(a, s.stern);
    b.updateMatrixWorld(true);
    a.updateMatrixWorld(true);
    a.visible = s.broken;
    for (const o of torn) if (o) o.visible = s.broken;
    // Nothing of the bow is worth drawing once it is lost in the dark below.
    b.visible = !s.broken || s.bow.position[1] > -260;
    secBow.uSecInv.value.copy(b.matrixWorld).invert();
    secStern.uSecInv.value.copy(a.matrixWorld).invert();
    U.uShipInv.value.copy(secBow.uSecInv.value);
    secBow.uBreakSide.value = s.broken ? 1 : 0;
    secStern.uBreakSide.value = -1;

    for (const [sec, level] of [[secBow, s.lights.bow], [secStern, s.lights.stern]] as const) {
      sec.uLight.value.copy(warm).lerp(ember, s.lights.redness * 0.85).multiplyScalar(level);
      sec.uFlash.value.copy(U.uFlash.value);
    }

    // Funnels go forward and over once their stays part (ESTIMATED order).
    for (let k = 0; k < 2; k++)
      for (let i = 0; i < 4; i++) {
        const f = funnels[k][i];
        const r = rest[k][i];
        if (!f || !r) continue;
        const u = s.funnelFall[i];
        const mine = k === 0 ? i < 2 || !s.broken : i >= 2;
        f.visible = mine && u < 0.999;
        // The stays part first; that is what lets a funnel go.
        const guy = stays[k][i];
        if (guy) guy.visible = mine && u === 0 && quality !== 'low';
        if (u > 0) {
          q.setFromAxisAngle(axis.set(-0.35, 0, -1).normalize(), u * 1.75);
          f.quaternion.copy(q).multiply(r.q);
          f.position.copy(r.p);
          f.position.y -= Math.max(0, u - 0.55) * 26;
        } else {
          f.quaternion.copy(r.q);
          f.position.copy(r.p);
        }
        f.updateMatrixWorld(true);
      }
  }, -3);

  return (
    <>
      <group ref={bowRef}>
        <primitive object={bow} />
      </group>
      <group ref={sternRef} visible={false}>
        <primitive object={stern} />
      </group>
    </>
  );
}

const q = new THREE.Quaternion();
const axis = new THREE.Vector3();
