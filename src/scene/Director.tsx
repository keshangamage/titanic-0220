import { useFrame, useThree } from '@react-three/fiber';
import { useEffect } from 'react';
import * as THREE from 'three';
import { getSceneState } from '../simulation/sceneState';
import { clamp01, lerp } from '../simulation/keyframes';
import { usePhoto } from '../photo/store';
import { useBoot } from '../state/boot';
import { useClock, usePrefs, useView } from '../state/store';
import { debugApi } from '../debug';
import { live } from './live';
import { skyRotation } from './Sky';
import { U } from './uniforms';

// Something must exist before the first frame, for components that read early.
live.state = getSceneState(0);

/**
 * Runs first every frame. Advances the one clock, derives the scene from it and
 * publishes both. Nothing else in the project is allowed to move time.
 */
export function Director() {
  const { gl } = useThree();

  useEffect(() => {
    const onHide = () => {
      hidden = true;
    };
    document.addEventListener('visibilitychange', onHide);
    return () => document.removeEventListener('visibilitychange', onHide);
  }, []);

  useFrame((_, delta) => {
    // The first frame after a hidden tab counts for nothing: history waits.
    // Nor do the frames in which a picture is taken.
    const dt = hidden || usePhoto.getState().job ? 0 : Math.min(delta, 0.25);
    hidden = false;
    live.dt = dt;
    live.covered = useView.getState().over === 'map';
    const prefs = usePrefs.getState();
    if (!prefs.reducedMotion) live.wall += dt;

    const c = useClock.getState();
    // The night waits while one looks at the wreck.
    const waits = useView.getState().today;
    if (c.playing && !waits) c.tick(dt);
    const { elapsed, playing, speed } = useClock.getState();
    if (live.state.t !== elapsed) live.state = getSceneState(elapsed);
    const s = live.state;
    live.apparentSpeed = playing && !waits ? s.speed * speed : 0;

    const open = useView.getState().cutaway ? 1 : 0;
    live.cut = prefs.reducedMotion ? open : clamp01(live.cut + Math.sign(open - live.cut) * (dt / 1.7));
    const e = live.cut * live.cut * (3 - 2 * live.cut);

    U.uWall.value = live.wall;
    U.uSim.value = s.t;
    U.uTravel.value = s.travel;
    U.uShipSpeed.value = s.speed;
    U.uCutaway.value = live.cut;
    U.uDry.value = e;
    U.uLampOn.value = s.lights.main;
    s.compartments.forEach((c, i) => (U.uLevels.value[i] = c.surfaceY ?? -1000));
    const flash = s.rockets.reduce((m, r) => Math.max(m, r.light), 0);
    U.uFlash.value.setRGB(0.55, 0.62, 0.72).multiplyScalar(flash * 0.22);
    // The section plane slides in from outside the starboard side.
    U.uCutZ.value = lerp(17, 0, e);
    U.uAssist.value += ((prefs.visibilityAssist ? 1 : 0) - U.uAssist.value) * (1 - Math.exp(-dt * 6));
    skyRotation(s.t, s.heading, U.uSkyRot.value as THREE.Matrix3);
    frames++;
    if (frames === 8) {
      const api = debugApi();
      if (api) Object.assign(api, { ready: true, gl });
      useBoot.setState({ ready: true });
    }
    if (delta > 0) fps += (1 / delta - fps) * 0.05;
    const api = debugApi();
    if (api) api.fps = Math.round(fps);
  }, -10);

  return null;
}

let hidden = false;
let frames = 0;
let fps = 60;
