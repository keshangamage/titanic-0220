import type { Vec3 } from '../simulation/types';
import type { RoomData } from './types';

/**
 * Where a visitor can stand in a room, and how to get from one spot to another.
 * Pure geometry in the ship frame; it knows nothing of time, water or the camera.
 */

/** Half the width of the visitor, metres. */
export const RADIUS = 0.28;
const CELL = 0.125;
/** The most one can step up or down between neighbouring spots. */
const STEP = 0.34;
/** Only what lies between the ankle and the head is in the way. */
const ANKLE = 0.25;
const HEAD = 1.75;

interface Plane {
  poly: [number, number][];
  /** y = a·x + b·z + c */
  a: number;
  b: number;
  c: number;
}

export interface Walk {
  /** The height of the floor under a spot, on the level nearest to `y`. Null where there is none. */
  floor(x: number, z: number, y: number): number | null;
  canStand(x: number, z: number, y: number): boolean;
  /** Takes a step, sliding along whatever is in the way. Returns the new spot. */
  move(from: Vec3, dx: number, dz: number, ok?: (p: Vec3) => boolean): Vec3;
  /** The nearest spot one can stand on. */
  nearest(p: Vec3, ok?: (p: Vec3) => boolean): Vec3 | null;
  /** Corners of the way from one spot to another, the start left out. Null when there is none. */
  route(from: Vec3, to: Vec3, ok?: (p: Vec3) => boolean): Vec3[] | null;
}

const inside = (poly: [number, number][], x: number, z: number, slack = 1e-6): boolean => {
  let sign = 0;
  for (let i = 0; i < poly.length; i++) {
    const [ax, az] = poly[i];
    const [bx, bz] = poly[(i + 1) % poly.length];
    const c = ((bx - ax) * (z - az) - (bz - az) * (x - ax)) / Math.hypot(bx - ax, bz - az);
    if (Math.abs(c) <= slack) continue;
    if (sign && Math.sign(c) !== sign) return false;
    sign = Math.sign(c);
  }
  return true;
};

/** Distance from a point to a convex outline, 0 inside it. */
function away(poly: [number, number][], x: number, z: number): number {
  if (inside(poly, x, z)) return 0;
  let best = Infinity;
  for (let i = 0; i < poly.length; i++) {
    const [ax, az] = poly[i];
    const [bx, bz] = poly[(i + 1) % poly.length];
    const dx = bx - ax;
    const dz = bz - az;
    const u = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
    best = Math.min(best, Math.hypot(x - ax - u * dx, z - az - u * dz));
  }
  return best;
}

/** The plane through a floor's corners, by least squares so small rounding does not matter. */
function plane(poly: [number, number][], y: number[]): Plane {
  const n = poly.length;
  const mx = poly.reduce((s, p) => s + p[0], 0) / n;
  const mz = poly.reduce((s, p) => s + p[1], 0) / n;
  const my = y.reduce((s, v) => s + v, 0) / n;
  let xx = 0, zz = 0, xz = 0, xy = 0, zy = 0;
  poly.forEach(([px, pz], i) => {
    const dx = px - mx, dz = pz - mz, dy = y[i] - my;
    xx += dx * dx; zz += dz * dz; xz += dx * dz; xy += dx * dy; zy += dz * dy;
  });
  const det = xx * zz - xz * xz || 1;
  const a = (xy * zz - zy * xz) / det;
  const b = (zy * xx - xy * xz) / det;
  return { poly, a, b, c: my - a * mx - b * mz };
}

export function createWalk(room: Pick<RoomData, 'floors' | 'blocks'>): Walk {
  const planes = room.floors.map((f) => plane(f.poly, f.y));
  const at = (p: Plane, x: number, z: number) => p.a * x + p.b * z + p.c;

  const floor = (x: number, z: number, y: number): number | null => {
    let best: number | null = null;
    for (const p of planes) {
      if (!inside(p.poly, x, z, 0.02)) continue;
      const h = at(p, x, z);
      if (Math.abs(h - y) < 0.6 && (best === null || Math.abs(h - y) < Math.abs(best - y))) best = h;
    }
    return best;
  };

  // A fine grid, with one node for each level of floor over a cell.
  const xs = room.floors.flatMap((f) => f.poly.map((p) => p[0]));
  const zs = room.floors.flatMap((f) => f.poly.map((p) => p[1]));
  const x0 = Math.min(...xs), z0 = Math.min(...zs);
  const nx = Math.ceil((Math.max(...xs) - x0) / CELL) + 1;
  const nz = Math.ceil((Math.max(...zs) - z0) / CELL) + 1;
  const cells: number[][] = Array.from({ length: nx * nz }, () => []);
  const node: { i: number; j: number; y: number; open: boolean }[] = [];
  const px = (i: number) => x0 + i * CELL;
  const pz = (j: number) => z0 + j * CELL;
  for (let j = 0; j < nz; j++)
    for (let i = 0; i < nx; i++) {
      const x = px(i), z = pz(j);
      const list = cells[j * nx + i];
      for (const p of planes) {
        if (!inside(p.poly, x, z)) continue;
        const y = at(p, x, z);
        if (list.some((k) => Math.abs(node[k].y - y) < 0.3)) continue;
        list.push(node.length);
        node.push({ i, j, y, open: true });
      }
    }
  const level = (i: number, j: number, y: number, tol: number): number => {
    if (i < 0 || j < 0 || i >= nx || j >= nz) return -1;
    let best = -1;
    for (const k of cells[j * nx + i])
      if (Math.abs(node[k].y - y) <= tol && (best < 0 || Math.abs(node[k].y - y) < Math.abs(node[best].y - y))) best = k;
    return best;
  };
  // Not within a body's width of an edge...
  const reach = Math.ceil(RADIUS / CELL);
  const ring: [number, number, number][] = [];
  for (let b = -reach; b <= reach; b++)
    for (let a = -reach; a <= reach; a++) {
      const d = Math.hypot(a, b) * CELL;
      if (d > 0 && d <= RADIUS) ring.push([a, b, d]);
    }
  const shut = node.map((n) => ring.some(([a, b, d]) => level(n.i + a, n.j + b, n.y, 0.12 + d) < 0));
  // ...nor of anything solid.
  for (const k of room.blocks) {
    const bx = k.poly.map((p) => p[0]), bz = k.poly.map((p) => p[1]);
    const i0 = Math.max(0, Math.floor((Math.min(...bx) - RADIUS - x0) / CELL)), i1 = Math.min(nx - 1, Math.ceil((Math.max(...bx) + RADIUS - x0) / CELL));
    const j0 = Math.max(0, Math.floor((Math.min(...bz) - RADIUS - z0) / CELL)), j1 = Math.min(nz - 1, Math.ceil((Math.max(...bz) + RADIUS - z0) / CELL));
    for (let j = j0; j <= j1; j++)
      for (let i = i0; i <= i1; i++)
        for (const n of cells[j * nx + i])
          if (!shut[n] && k.y1 > node[n].y + ANKLE && k.y0 < node[n].y + HEAD && away(k.poly, px(i), pz(j)) < RADIUS) shut[n] = true;
  }
  node.forEach((n, k) => (n.open = !shut[k]));

  const find = (x: number, z: number, y: number): number => level(Math.round((x - x0) / CELL), Math.round((z - z0) / CELL), y, 0.5);
  const canStand = (x: number, z: number, y: number): boolean => {
    const k = find(x, z, y);
    return k >= 0 && node[k].open;
  };
  const spot = (x: number, z: number, y: number): Vec3 | null => {
    if (!canStand(x, z, y)) return null;
    const f = floor(x, z, y);
    return f === null ? null : [x, f, z];
  };

  const move: Walk['move'] = (from, dx, dz, ok) => {
    const far = Math.hypot(dx, dz);
    if (far < 1e-6) return from;
    const n = Math.ceil(far / 0.06);
    let p = from;
    for (let s = 0; s < n; s++) {
      let next: Vec3 | null = null;
      for (const turn of [0, 0.3, -0.3, 0.6, -0.6, 0.9, -0.9, 1.2, -1.2, 1.4, -1.4]) {
        const c = Math.cos(turn), q = Math.sin(turn);
        const k = c / n; // a glancing step is a shorter one
        const w = spot(p[0] + (dx * c - dz * q) * k, p[2] + (dx * q + dz * c) * k, p[1]);
        if (w && (!ok || ok(w))) {
          next = w;
          break;
        }
      }
      if (!next) break;
      p = next;
    }
    return p;
  };

  const nearest: Walk['nearest'] = (p, ok) => {
    let best: Vec3 | null = null;
    let bd = Infinity;
    for (const n of node) {
      if (!n.open) continue;
      const x = px(n.i), z = pz(n.j);
      // A little prefers the floor the point rests on to the one overhead.
      const dy = n.y - p[1];
      const d = Math.hypot(x - p[0], z - p[2]) + Math.abs(dy) * (dy > 0.3 ? 3 : 0.8);
      if (d < bd && (!ok || ok([x, n.y, z]))) {
        bd = d;
        best = [x, n.y, z];
      }
    }
    return best;
  };

  /** Whether one can walk straight from a to b. */
  const straight = (a: Vec3, b: Vec3): boolean => {
    const d = Math.hypot(b[0] - a[0], b[2] - a[2]);
    const n = Math.max(1, Math.ceil(d / 0.04));
    let y = a[1];
    for (let i = 1; i <= n; i++) {
      const x = a[0] + ((b[0] - a[0]) * i) / n, z = a[2] + ((b[2] - a[2]) * i) / n;
      const w = spot(x, z, y);
      if (!w || Math.abs(w[1] - y) > STEP) return false;
      y = w[1];
    }
    return Math.abs(y - b[1]) < 0.3;
  };

  const route: Walk['route'] = (from, to, ok) => {
    const start = nearest(from), goal = nearest(to, ok);
    if (!start || !goal) return null;
    const a = find(start[0], start[2], start[1]), b = find(goal[0], goal[2], goal[1]);
    const cost = new Float64Array(node.length).fill(Infinity);
    const back = new Int32Array(node.length).fill(-1);
    const heap: [number, number][] = [];
    const push = (f: number, k: number) => {
      let i = heap.push([f, k]) - 1;
      while (i > 0) {
        const q = (i - 1) >> 1;
        if (heap[q][0] <= f) break;
        heap[i] = heap[q];
        i = q;
      }
      heap[i] = [f, k];
    };
    const pop = (): number => {
      const top = heap[0][1];
      const last = heap.pop()!;
      if (heap.length) {
        let i = 0;
        for (;;) {
          let c = 2 * i + 1;
          if (c >= heap.length) break;
          if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++;
          if (heap[c][0] >= last[0]) break;
          heap[i] = heap[c];
          i = c;
        }
        heap[i] = last;
      }
      return top;
    };
    const guess = (k: number) => Math.hypot(node[k].i - node[b].i, node[k].j - node[b].j) * CELL + Math.abs(node[k].y - node[b].y) * 0.5;
    const done = new Uint8Array(node.length);
    cost[a] = 0;
    push(guess(a), a);
    while (heap.length) {
      const k = pop();
      if (done[k]) continue;
      done[k] = 1;
      if (k === b) break;
      const n = node[k];
      for (let dj = -1; dj <= 1; dj++)
        for (let di = -1; di <= 1; di++) {
          if (!di && !dj) continue;
          const m = level(n.i + di, n.j + dj, n.y, STEP);
          if (m < 0 || !node[m].open || done[m]) continue;
          if (ok && !ok([px(node[m].i), node[m].y, pz(node[m].j)])) continue;
          const c = cost[k] + Math.hypot(di, dj, (node[m].y - n.y) / CELL) * CELL;
          if (c < cost[m]) {
            cost[m] = c;
            back[m] = k;
            push(c + guess(m), m);
          }
        }
    }
    if (a !== b && back[b] < 0) return null;
    const raw: Vec3[] = [];
    for (let k = b; k >= 0; k = back[k]) raw.push([px(node[k].i), node[k].y, pz(node[k].j)]);
    raw.reverse();
    // End exactly where asked, when one can stand there.
    const end = spot(to[0], to[2], to[1]);
    if (end && (!ok || ok(end))) raw.push(end);
    raw[0] = from;
    const out: Vec3[] = [];
    let i = 0;
    while (i < raw.length - 1) {
      let j = i + 1;
      // Look ahead in doubling strides, then settle on the furthest spot in plain reach.
      for (let step = 2; i + step < raw.length + step; step *= 2) {
        const q = Math.min(raw.length - 1, i + step);
        if (!straight(raw[i], raw[q])) break;
        j = q;
        if (q === raw.length - 1) break;
      }
      while (j + 1 < raw.length && straight(raw[i], raw[j + 1])) j++;
      out.push(raw[j]);
      i = j;
    }
    return out;
  };

  return { floor, canStand, move, nearest, route };
}
