import { DRAUGHT } from '../data/ship';
import type { SectionPose, Vec3 } from './types';

const DEG = Math.PI / 180;

/** Applies R = Ry(yaw) · Rx(roll) · Rz(pitch), then the translation. */
export function toWorld(pose: SectionPose, p: Vec3): [number, number, number] {
  const x0 = p[0] - pose.pivot[0];
  const y0 = p[1] - pose.pivot[1];
  const z0 = p[2] - pose.pivot[2];
  const cp = Math.cos(pose.pitch);
  const sp = Math.sin(pose.pitch);
  const x1 = x0 * cp - y0 * sp;
  const y1 = x0 * sp + y0 * cp;
  const cr = Math.cos(pose.roll);
  const sr = Math.sin(pose.roll);
  const y2 = y1 * cr - z0 * sr;
  const z2 = y1 * sr + z0 * cr;
  const cy = Math.cos(pose.yaw);
  const sy = Math.sin(pose.yaw);
  return [
    x1 * cy + z2 * sy + pose.position[0],
    y2 + pose.position[1],
    -x1 * sy + z2 * cy + pose.position[2],
  ];
}

/** Inverse of toWorld. */
export function toShip(pose: SectionPose, w: Vec3): [number, number, number] {
  const x = w[0] - pose.position[0];
  const y = w[1] - pose.position[1];
  const z = w[2] - pose.position[2];
  const cy = Math.cos(pose.yaw);
  const sy = Math.sin(pose.yaw);
  const x1 = x * cy - z * sy;
  const z2 = x * sy + z * cy;
  const cr = Math.cos(pose.roll);
  const sr = Math.sin(pose.roll);
  const y1 = y * cr + z2 * sr;
  const z0 = -y * sr + z2 * cr;
  const cp = Math.cos(pose.pitch);
  const sp = Math.sin(pose.pitch);
  return [
    x1 * cp + y1 * sp + pose.pivot[0],
    -x1 * sp + y1 * cp + pose.pivot[1],
    z0 + pose.pivot[2],
  ];
}

/** The floating, unbroken hull: trimmed and listed about the load waterline. */
export function intactPose(trimDeg: number, listDeg: number, sinkage: number): SectionPose {
  return {
    pivot: [0, DRAUGHT, 0],
    position: [0, -sinkage, 0],
    pitch: -trimDeg * DEG,
    roll: listDeg * DEG,
    yaw: 0,
  };
}

/** The same attitude, described about a different point of the ship. */
export function repivot(pose: SectionPose, pivot: Vec3): SectionPose {
  return { ...pose, pivot, position: toWorld(pose, pivot) };
}
