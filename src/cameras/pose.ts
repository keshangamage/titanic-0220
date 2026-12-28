import * as THREE from 'three';

/** A camera pose in world space. +x bow, +y up, +z starboard, metres. */
export interface Pose {
  pos: THREE.Vector3;
  quat: THREE.Quaternion;
  /** Vertical field of view, degrees. */
  fov: number;
}

export const makePose = (): Pose => ({
  pos: new THREE.Vector3(),
  quat: new THREE.Quaternion(),
  fov: 40,
});

export function copyPose(to: Pose, from: Pose): Pose {
  to.pos.copy(from.pos);
  to.quat.copy(from.quat);
  to.fov = from.fov;
  return to;
}

const m = new THREE.Matrix4();
const UP = new THREE.Vector3(0, 1, 0);

export function lookAt(pose: Pose, target: THREE.Vector3): Pose {
  m.lookAt(pose.pos, target, UP);
  pose.quat.setFromRotationMatrix(m);
  return pose;
}

/** Vertical FOV that keeps a given horizontal FOV on narrow screens. */
export function fovFor(horizontalDeg: number, aspect: number, maxVertical = 70): number {
  const h = Math.tan((horizontalDeg * Math.PI) / 360) / aspect;
  return Math.min(maxVertical, (Math.atan(h) * 360) / Math.PI);
}

export const easeInOut = (u: number): number =>
  u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
