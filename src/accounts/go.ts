import { cameraShared } from '../cameras/shared';
import type { Account } from '../data/accounts';
import { BREAK_X } from '../data/motion';
import { seekTo } from '../map/time';
import { toWorld } from '../simulation/attitude';
import { clamp } from '../simulation/keyframes';
import { getSceneState } from '../simulation/sceneState';
import type { SceneState } from '../simulation/types';
import { useView, type CameraId } from '../state/store';

/** Where the speaker was, in the world, at the moment being drawn. */
export function whereIs(a: Account, s: SceneState): [number, number, number] | null {
  const { spot } = a;
  if (!spot) return null;
  if ('boat' in spot) {
    const b = s.boats.find((x) => x.id === spot.boat);
    if (!b) return null;
    // Head height above the keel of the boat.
    const p: [number, number, number] = [b.position[0], b.position[1] + 1.6, b.position[2]];
    return b.frame === 'world' ? p : toWorld(s.bow, p);
  }
  return toWorld(s.broken && spot[0] < BREAK_X ? s.stern : s.bow, spot);
}

/** Eye height in the rooms, metres. */
const EYE = 1.65;
const deg = (a: number) => (a * 180) / Math.PI;

const tall = () => typeof innerWidth === 'number' && innerWidth / innerHeight < 0.8;

/** Where to look from: as written down for a room, worked out from the place for the outside and the open hull. */
export function lookFor(a: Account): number[] | null {
  if (a.look && !tall()) return a.look;
  if (!a.look && a.view !== 'orbit' && a.view !== 'hull') return null;
  const s = getSceneState(a.t);
  const w = whereIs(a, s);
  if (!w) return a.look ?? null;
  const [x, y, z] = w;
  if (a.look) {
    // An upright screen is narrow, and a panel covers the lower half: put the place itself in the middle of what is left.
    if (a.view === 'orbit') return outside(w, Math.abs(a.look[0]), a.look[1], a.look[2] * 1.15);
    const [px, pz, py] = a.look;
    const [sx, sy, sz] = a.spot && 'boat' in a.spot ? w : (a.spot ?? w);
    const flat = Math.hypot(sx - px, sz - pz);
    return [px, pz, py, deg(Math.atan2(pz - sz, sx - px)), clamp(deg(Math.atan2(sy - py - EYE, flat)) - 3, -40, 30), 1];
  }
  if (a.view === 'hull') {
    const drop = toWorld(s.bow, [x, 10.5, 0])[1] * (tall() ? 1.6 : 1);
    return [x + (tall() ? 0 : 6), y + 10 - drop * 0.55 + 2, tall() ? 2 : 3];
  }
  // From off the bow for the forward half, from off the quarter for the rest, and from above the deck.
  return outside([x, y, z], x > -30 ? 52 : 126, y > 24 ? 20 : 8, tall() ? 96 : 66);
}

/**
 * The outside view turns about the middle line of the ship. This finds the turn
 * that puts a place at her side in the middle of the picture, `az` degrees round
 * from the bow and `el` degrees up. Works for either side.
 */
export function outside([x, y, z]: readonly number[], az: number, el: number, dist: number): number[] {
  const a = (az * Math.PI) / 180;
  const e = (el * Math.PI) / 180;
  const out = Math.abs(z);
  const near = out / Math.sin(a) / (dist * Math.cos(e));
  // The camera itself stands higher when it looks at something high up.
  const rest = y - near * dist * Math.sin(e);
  const up = rest / (1 - near * (rest > 0 ? 0.65 : 1));
  return [(z < 0 ? -1 : 1) * az, el, dist, clamp(x - out / Math.tan(a), -138, 138), clamp(up, -30, 60)];
}

/** Goes to the time and the place of an account. Playing stays playing, and paused stays paused. */
export function goToAccount(a: Account): void {
  const v = useView.getState();
  if (a.view === 'map') {
    v.setOver('map');
    seekTo(a.t);
    return;
  }
  const mode = a.view === 'hull' ? 'cutaway' : a.view;
  const look = lookFor(a);
  const already = v.over !== 'map' && (v.cutaway ? 'cutaway' : v.camera) === mode;
  const show = () => (a.view === 'hull' ? v.setCutaway(true) : v.setCamera(a.view as CameraId));
  // The view and the time each check the other, so that nobody stands under water.
  // Over the map that check waits, and there the time has to move first.
  if (v.over === 'map') {
    seekTo(a.t);
    show();
  } else {
    show();
    seekTo(a.t);
    v.setToday(false);
  }
  if (!look) return;
  if (already) cameraShared.turnTo(look);
  else cameraShared.arriving = { mode, look };
}
