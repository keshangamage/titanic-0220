import { useFrame, useThree } from '@react-three/fiber';
import { useMemo } from 'react';
import * as THREE from 'three';
import { whereIs } from '../accounts/go';
import { cameraShared } from '../cameras/shared';
import { accountById } from '../data/accounts';
import { live } from './live';

/** Holds the mark where a speaker stood over that place in the picture, also as she sinks. */
export function AccountPin() {
  const { camera, size } = useThree();
  const v = useMemo(() => new THREE.Vector3(), []);
  useFrame(() => {
    const el = cameraShared.pin;
    if (!el) return;
    const a = accountById(el.dataset.id ?? '');
    const w = a && !live.covered ? whereIs(a, live.state) : null;
    let seen = false;
    if (w) {
      v.set(w[0], w[1], w[2]);
      // Nothing to point at from the place itself.
      const far = v.distanceTo(camera.position);
      v.project(camera);
      const x = ((v.x + 1) / 2) * size.width;
      const y = ((1 - v.y) / 2) * size.height;
      seen = v.z < 1 && far > 1.6 && x > 14 && x < size.width - 14 && y > 96 && y < size.height - 40;
      if (seen) {
        el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
        el.toggleAttribute('data-left', x > size.width - 230);
      }
    }
    el.style.visibility = seen ? 'visible' : 'hidden';
  });
  return null;
}
