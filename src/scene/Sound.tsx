import { useFrame } from '@react-three/fiber';
import { useEffect, useMemo } from 'react';
import { AudioEngine } from '../audio/engine';
import { stepCall } from '../audio/keying';
import type { AudioFrame } from '../audio/types';
import { cameraShared } from '../cameras/shared';
import { useBoot } from '../state/boot';
import { useClock, usePrefs, useView } from '../state/store';
import { walker } from '../rooms/walker';
import { passage } from '../wreck/passage';
import { live } from './live';
import { U } from './uniforms';

let lastFoot = 0;

/** Tells the sound engine what is on screen. It decides what should be heard. */
export function Sound() {
  const engine = useMemo(() => new AudioEngine(), []);

  useEffect(() => {
    const off = [
      engine.onCaption((caption) => useBoot.setState({ caption })),
      usePrefs.subscribe((s) => s.volume, (v) => engine.setVolume(v), { fireImmediately: true }),
      // Zustand calls this inside the click or key press, as browsers require.
      usePrefs.subscribe((s) => s.soundOn, (on) => {
        if (!on) return engine.disable();
        void engine.enable().then(() => {
          if (engine.enabled || !usePrefs.getState().soundOn) return;
          usePrefs.getState().set({ soundOn: false });
          useView.getState().notify('This browser couldn’t start sound.');
        });
      }),
    ];
    return () => {
      off.forEach((f) => f());
      engine.dispose();
    };
  }, [engine]);

  const frame = useMemo(() => ({}) as AudioFrame, []);
  useFrame(() => {
    const c = useClock.getState();
    const v = useView.getState();
    frame.state = live.state;
    // Over the map one listens in the wireless room: the spark, the sea far off.
    frame.camera = live.covered ? 'wireless' : v.camera;
    frame.cutaway = v.cutaway && !live.covered;
    frame.underwater = U.uUnder.value > 0.5 && !live.covered;
    frame.playing = c.playing;
    frame.speed = c.speed;
    frame.seekEpoch = c.seekEpoch;
    frame.distance = cameraShared.distance;
    frame.pan = cameraShared.pan;
    frame.passage = passage.s;
    // One foot, then the other, about every three quarters of a metre.
    const foot = Math.floor(walker.stride / 0.74);
    frame.step = walker.asset && !live.today && foot !== lastFoot ? (walker.wading ? 'wet' : 'dry') : null;
    lastFoot = foot;
    engine.update(frame, live.dt);
    stepCall(live.dt, c.playing);
  });
  return null;
}
