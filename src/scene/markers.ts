import * as THREE from 'three';
import { cameraShared } from '../cameras/shared';
import { passage } from '../wreck/passage';

const eye = new THREE.Vector3();
const v = new THREE.Vector3();
let turn = 0;
const hidden = new Map<string, boolean>();
/** The part of the picture between the bars at top and bottom, pixels. Measured now and then: it only changes with the window. */
const clear = { top: 0, bottom: Infinity, wait: 0, right: Infinity, label: null as DOMRect | null };
function measureBars() {
  if (clear.wait-- > 0) return;
  clear.wait = 30;
  clear.top = document.querySelector('.top')?.getBoundingClientRect().bottom ?? 0;
  // A panel at the side covers what is under it; on a phone it lies below instead.
  const side = document.querySelector('.sheet')?.getBoundingClientRect();
  clear.right = side && side.left > 80 ? side.left : Infinity;
  clear.label = document.querySelector('.room')?.getBoundingClientRect() ?? null;
  clear.bottom = document.querySelector('.dock__row')?.getBoundingClientRect().top ?? Infinity;
}

/** Whether something this wide would lie under the words at the top. */
const under = (x0: number, x1: number, y: number) => !!clear.label && y - 14 < clear.label.bottom && x1 > clear.label.left && x0 < clear.label.right;

/** Width of each marker's name, pixels. */
const widths = new WeakMap<Element, number>();
interface Named {
  el: HTMLElement;
  x: number;
  y: number;
  far: number;
}
const named: Named[] = [];
const taken: [x0: number, x1: number, y: number][] = [];

/** Writes the names of what is near beside its ring: on the side with room, and nearest first where two would overlap. */
function names(w: number) {
  taken.length = 0;
  named.sort((a, b) => a.far - b.far);
  for (const { el, x, y } of named) {
    let wide = widths.get(el);
    if (!wide || clear.wait === 30) widths.set(el, (wide = (el.lastElementChild as HTMLElement).offsetWidth));
    const fits = (left: boolean) => {
      const x0 = left ? x - 14 - wide : x + 14;
      const ok = x0 > 4 && x0 + wide < Math.min(w, clear.right) - 4 && !under(x0, x0 + wide, y) && !taken.some((b) => x0 < b[1] + 4 && x0 + wide > b[0] - 4 && Math.abs(y - b[2]) < 30);
      if (ok) taken.push([x0, x0 + wide, y]);
      return ok;
    };
    const was = el.hasAttribute('data-left');
    const side = fits(was) ? was : fits(!was) ? !was : null;
    el.toggleAttribute('data-near', side !== null);
    // With no room on either side the name waits for the pointer, on the side that shows more of it.
    el.toggleAttribute('data-left', side ?? x > w / 2);
  }
}

/** A place in the picture that has a name. */
interface Marked {
  id: string;
  at: readonly [number, number, number] | readonly number[];
  r: number;
}

/**
 * Moves the markers in the page to where their things are in the picture, and
 * hides those with something in front of them. `blocked` is asked about one of
 * them each frame, with the eye and the thing in the world.
 */
export function markers(place: string, things: readonly Marked[], root: THREE.Object3D, cam: THREE.PerspectiveCamera, w: number, h: number, blocked: (eye: THREE.Vector3, at: THREE.Vector3, r: number) => boolean, reach = 16) {
  const box = cameraShared.markers;
  if (!box) return;
  const list = [...box.children] as HTMLElement[];
  measureBars();
  named.length = 0;
  eye.copy(cam.position);
  // Nothing is named on the way between then and now.
  const settled = passage.s < 0.06 || passage.s > 0.94;
  turn = (turn + 1) % Math.max(1, list.length);
  list.forEach((el, i) => {
    const id = el.dataset.id!;
    const thing = things.find((x) => x.id === id);
    if (!thing) return;
    v.set(thing.at[0], thing.at[1], thing.at[2]).applyMatrix4(root.matrixWorld);
    const far = v.distanceTo(eye);
    if (i === turn) hidden.set(place + id, blocked(eye, v, thing.r));
    v.project(cam);
    const x = ((v.x + 1) / 2) * w;
    const y = ((1 - v.y) / 2) * h;
    const seen = settled && v.z < 1 && x > 4 && x < w - 4 && y > clear.top && y < clear.bottom - 8 && !under(x - 6, x + 6, y + 6) && far < reach && !hidden.get(place + id);
    el.style.visibility = seen ? 'visible' : 'hidden';
    if (!seen) return;
    // The picture may be slid aside for a panel; project() already knows.
    el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    if (far < 3.4) named.push({ el, x, y, far });
    else el.removeAttribute('data-near');
  });
  names(w);
}
