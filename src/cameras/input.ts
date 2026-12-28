import { clamp } from '../simulation/keyframes';

/**
 * Pointer input for the 3D canvas. It only accumulates intent; the rig decides
 * what a drag means in each view (orbiting, looking around, or panning).
 */
export interface CameraInput {
  dx: number;
  dy: number;
  panX: number;
  panY: number;
  /** Multiplicative zoom since the last frame. 1 is no change. */
  zoom: number;
  /** Where on the picture that zoom was asked for: under the wheel, or between two fingers. */
  zoomAt: { x: number; y: number } | null;
  active: boolean;
  /** Set on pointer-up when the pointer barely moved. Canvas pixels. */
  tap: { x: number; y: number } | null;
  lastActive: number;
}

export function createInput(): CameraInput {
  return { dx: 0, dy: 0, panX: 0, panY: 0, zoom: 1, zoomAt: null, active: false, tap: null, lastActive: -1e9 };
}

/** `labels` marks the names that float over this picture. */
export function attachInput(el: HTMLElement, input: CameraInput, labels = '[data-through]'): () => void {
  const pointers = new Map<number, { x: number; y: number }>();
  let travelled = 0;
  let downAt = 0;
  let pinch = 0;
  let mid = { x: 0, y: 0 };
  let multi = false;

  const measure = () => {
    const [a, b] = [...pointers.values()];
    return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  };

  const within = (x: number, y: number) => {
    const r = el.getBoundingClientRect();
    return { x: x - r.left, y: y - r.top };
  };
  const down = (e: PointerEvent, from = { x: e.clientX, y: e.clientY }) => {
    if (e.pointerType === 'mouse' && e.button === 1) return;
    el.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, from);
    input.active = true;
    if (pointers.size === 1) {
      travelled = 0;
      downAt = performance.now();
      multi = false;
    } else if (pointers.size === 2) {
      multi = true;
      const p = measure();
      pinch = p.d;
      mid = p;
    }
  };
  const move = (e: PointerEvent) => {
    const p = pointers.get(e.pointerId);
    if (!p) return;
    const dx = e.clientX - p.x;
    const dy = e.clientY - p.y;
    p.x = e.clientX;
    p.y = e.clientY;
    travelled += Math.abs(dx) + Math.abs(dy);
    input.lastActive = performance.now();
    if (pointers.size === 1) {
      const pan = (e.buttons & 2) !== 0 || e.shiftKey;
      if (pan) {
        input.panX += dx;
        input.panY += dy;
      } else {
        input.dx += dx;
        input.dy += dy;
      }
    } else if (pointers.size === 2) {
      const q = measure();
      if (pinch > 0 && q.d > 0) input.zoom *= clamp(pinch / q.d, 0.5, 2);
      input.zoomAt = within(q.x, q.y);
      input.panX += q.x - mid.x;
      input.panY += q.y - mid.y;
      pinch = q.d;
      mid = q;
    }
  };
  const up = (e: PointerEvent) => {
    if (!pointers.delete(e.pointerId)) return;
    if (pointers.size === 0) {
      input.active = false;
      if (e.type === 'pointerup' && !multi && travelled < 8 && performance.now() - downAt < 500) {
        input.tap = within(e.clientX, e.clientY);
      }
    } else if (pointers.size === 1) pinch = 0;
  };
  const wheel = (e: WheelEvent) => {
    e.preventDefault();
    const unit = e.deltaMode === 1 ? 16 : 1;
    input.zoom *= Math.exp(clamp(e.deltaY * unit, -120, 120) * 0.0014);
    input.zoomAt = within(e.clientX, e.clientY);
    input.lastActive = performance.now();
  };
  const menu = (e: Event) => e.preventDefault();

  // Labels float over the picture. A press on one is a click, but a drag or a
  // turn of the wheel that begins on one is meant for what lies behind it.
  let held: { id: number; x: number; y: number } | null = null;
  const through = (e: Event) => e.target instanceof Element && e.target.closest(labels) !== null;
  const heldDown = (e: PointerEvent) => {
    if (!through(e)) return;
    if (pointers.size) down(e);
    else held = { id: e.pointerId, x: e.clientX, y: e.clientY };
  };
  const heldMove = (e: PointerEvent) => {
    if (held?.id !== e.pointerId || Math.hypot(e.clientX - held.x, e.clientY - held.y) < 7) return;
    const { x, y } = held;
    held = null;
    down(e, { x, y });
    move(e);
  };
  const heldUp = (e: PointerEvent) => {
    if (held?.id === e.pointerId) held = null;
  };
  const heldWheel = (e: WheelEvent) => through(e) && wheel(e);

  const press = (e: PointerEvent) => {
    // A second finger on the picture turns a press on a label into a pinch.
    if (held && e.pointerId !== held.id) {
      const { id, x, y } = held;
      held = null;
      el.setPointerCapture(id);
      pointers.set(id, { x, y });
      input.active = true;
    }
    down(e);
  };
  document.addEventListener('pointerdown', heldDown);
  document.addEventListener('pointermove', heldMove);
  document.addEventListener('pointerup', heldUp);
  document.addEventListener('pointercancel', heldUp);
  document.addEventListener('wheel', heldWheel, { passive: false });
  el.addEventListener('pointerdown', press);
  el.addEventListener('pointermove', move);
  el.addEventListener('pointerup', up);
  el.addEventListener('pointercancel', up);
  el.addEventListener('wheel', wheel, { passive: false });
  el.addEventListener('contextmenu', menu);
  return () => {
    document.removeEventListener('pointerdown', heldDown);
    document.removeEventListener('pointermove', heldMove);
    document.removeEventListener('pointerup', heldUp);
    document.removeEventListener('pointercancel', heldUp);
    document.removeEventListener('wheel', heldWheel);
    el.removeEventListener('pointerdown', press);
    el.removeEventListener('pointermove', move);
    el.removeEventListener('pointerup', up);
    el.removeEventListener('pointercancel', up);
    el.removeEventListener('wheel', wheel);
    el.removeEventListener('contextmenu', menu);
  };
}
