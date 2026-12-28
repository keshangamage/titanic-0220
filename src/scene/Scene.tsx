import { useMemo, useRef } from 'react';
import * as THREE from 'three';
import { Preload } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import { CameraRig } from '../cameras/CameraRig';
import { AccountPin } from './AccountPin';
import { Boats } from './Boats';
import { Cutaway } from './Cutaway';
import { Director } from './Director';
import { Drift } from './Drift';
import { Effects } from './Effects';
import { Glows } from './Glows';
import { DeckIce, Iceberg } from './Iceberg';
import { LAYER_REFLECT } from './layers';
import { Ocean } from './Ocean';
import { Plumes } from './Plumes';
import { QualityManager } from './QualityManager';
import { Rockets } from './Rockets';
import { Rooms } from './Rooms';
import { Ship } from './Ship';
import { Shutter } from './Shutter';
import { Sky } from './Sky';
import { Sound } from './Sound';
import { Wrecks } from './Wrecks';
import { live } from './live';
import { U } from './uniforms';

const NIGHT = new THREE.Color(0x8fb4d8);
const RIM = new THREE.Color(0x9cc0e2);
const KEY = new THREE.Color(0x86aacb);
const CLEAR = new THREE.Color(0xd8d4cc);

/** Starlight only: a faint cool dome, and a rim so the ship keeps its edge. */
function NightLight() {
  const hemi = useMemo(() => new THREE.HemisphereLight(NIGHT, 0x0a1a28, 0.05), []);
  const rim = useMemo(() => {
    const d = new THREE.DirectionalLight(RIM, 0.05);
    d.position.set(-0.55, 0.62, -0.6);
    return d;
  }, []);
  const key = useMemo(() => {
    const d = new THREE.DirectionalLight(KEY, 0.03);
    d.position.set(0.5, 0.45, 0.8);
    return d;
  }, []);
  useMemo(() => [hemi, rim, key].forEach((l) => l.layers.enable(LAYER_REFLECT)), [hemi, rim, key]);
  useFrame(() => {
    const a = U.uAssist.value;
    // Assist light is nearer white, so paint keeps its own colour.
    hemi.color.copy(NIGHT).lerp(CLEAR, a);
    rim.color.copy(RIM).lerp(CLEAR, a);
    key.color.copy(KEY).lerp(CLEAR, a);
    hemi.intensity = 0.1 + a * 0.22;
    rim.intensity = 0.07 + a * 0.14;
    key.intensity = 0.05 + a * 0.12;
  }, -4);
  return (
    <>
      <primitive object={hemi} />
      <primitive object={rim} />
      <primitive object={key} />
    </>
  );
}

/** Everything outside a room's walls. Left out while there is no way to see it. */
function Outside() {
  const group = useRef<THREE.Group>(null);
  useFrame(() => {
    if (group.current) group.current.visible = !live.enclosed;
  }, -4);
  return (
    <group ref={group}>
      <Sky />
      <Ship />
      <Boats />
      <Iceberg />
      <DeckIce />
      <Glows />
      <Plumes />
      <Rockets />
      <Cutaway />
      <Drift />
      <Ocean />
    </group>
  );
}

export function Scene() {
  return (
    <>
      <Director />
      <CameraRig />
      <AccountPin />
      <NightLight />
      <Outside />
      <Rooms />
      <Wrecks />
      <Effects />
      <Shutter />
      <QualityManager />
      <Sound />
      {/* Compile everything behind the loading screen, so nothing stutters on first use. */}
      <Preload all />
    </>
  );
}
