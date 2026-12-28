import type { Vec3 } from '../simulation/types';

/** A point that is being worked on. */
export type V3 = [number, number, number];
const each = (f: (a: number) => number): V3 => [f(0), f(1), f(2)];

/** Header of a `<id>-wreck.bin`. */
interface Head {
  cell: number;
  min: Vec3;
  size: Vec3;
  lines: number;
  from: Vec3;
  to: Vec3;
}

/** The outline of the room in 1912, in lines. Each end is a fraction between two corners, and how much the line says. */
export interface Outline {
  lines: number;
  from: Vec3;
  to: Vec3;
  data: Uint16Array;
}

/** Points strewn evenly along the lines, in no order, so that any first part of them is a thinner whole. */
export function strew({ lines, from, to, data }: Outline, count: number): Uint16Array {
  const span = each((a) => (to[a] - from[a]) / 65535);
  const upTo = new Float32Array(lines);
  let all = 0;
  for (let i = 0; i < lines; i++) {
    const k = i * 8;
    all += Math.hypot((data[k + 4] - data[k]) * span[0], (data[k + 5] - data[k + 1]) * span[1], (data[k + 6] - data[k + 2]) * span[2]);
    upTo[i] = all;
  }
  const out = new Uint16Array(count * 4);
  for (let i = 0; i < count; i++) {
    // The golden ratio spreads them, whatever their number.
    const at = ((i * 0.6180339887498949) % 1) * all;
    let a = 0;
    let b = lines - 1;
    while (a < b) {
      const m = (a + b) >> 1;
      if (upTo[m] < at) a = m + 1;
      else b = m;
    }
    const start = a ? upTo[a - 1] : 0;
    const f = (at - start) / Math.max(1e-6, upTo[a] - start);
    for (let c = 0; c < 4; c++) out[i * 4 + c] = data[a * 8 + c] + (data[a * 8 + 4 + c] - data[a * 8 + c]) * f;
  }
  return out;
}

export function unpack(buffer: ArrayBuffer): { field: Field; outline: Outline } {
  const n = new DataView(buffer).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, n))) as Head;
  const cells = head.size[0] * head.size[1] * head.size[2];
  const field = new Field(head.cell, head.min, head.size, new Uint8Array(buffer, 4 + n, cells));
  const at = 4 + n + Math.ceil(cells / 8) * 8;
  return { field, outline: { lines: head.lines, from: head.from, to: head.to, data: new Uint16Array(buffer, at, head.lines * 8) } };
}

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

/**
 * How far each point of the water is from the nearest solid thing. It keeps the
 * visitor out of the wreck, finds the way round it, and tells what a tap has hit.
 */
export class Field {
  readonly max: Vec3;
  constructor(
    readonly cell: number,
    readonly min: Vec3,
    readonly size: Vec3,
    /** Centimetres, x slowest and z fastest. 255 is anything beyond two and a half metres. */
    readonly data: Uint8Array,
  ) {
    this.max = each((i) => min[i] + (size[i] - 1) * cell);
  }

  private index(i: number, j: number, k: number) {
    return (i * this.size[1] + j) * this.size[2] + k;
  }

  /** Metres of clear water round a point. */
  at(p: Vec3): number {
    const { cell, min, size, data } = this;
    const g = [0, 1, 2].map((a) => clamp((p[a] - min[a]) / cell, 0, size[a] - 1.0001));
    const [i, j, k] = g.map(Math.floor);
    const [u, v, w] = [g[0] - i, g[1] - j, g[2] - k];
    let out = 0;
    for (let a = 0; a < 2; a++)
      for (let b = 0; b < 2; b++)
        for (let c = 0; c < 2; c++) out += (a ? u : 1 - u) * (b ? v : 1 - v) * (c ? w : 1 - w) * data[this.index(i + a, j + b, k + c)];
    return out / 100;
  }

  /** Moves a point out of whatever it has come too near to, and keeps it within the water there is. */
  keepOff(p: Vec3, r: number): V3 {
    let q = this.within(p);
    const e = this.cell * 0.6;
    for (let n = 0; n < 6; n++) {
      const d = this.at(q);
      if (d >= r) break;
      const g = [0, 1, 2].map((a) => {
        const hi: V3 = [...q];
        const lo: V3 = [...q];
        hi[a] += e;
        lo[a] -= e;
        return this.at(hi) - this.at(lo);
      });
      const len = Math.hypot(g[0], g[1], g[2]);
      if (len < 1e-5) break;
      const push = Math.min(r - d + 0.005, 0.12);
      q = this.within([q[0] + (g[0] / len) * push, q[1] + (g[1] / len) * push, q[2] + (g[2] / len) * push]);
    }
    return q;
  }

  within(p: Vec3): V3 {
    return each((a) => clamp(p[a], this.min[a], this.max[a]));
  }

  /** How far one can go from a point in a direction before something is nearer than `r`. */
  reach(from: Vec3, dir: Vec3, far: number, r: number): number {
    let t = 0;
    while (t < far) {
      const p: Vec3 = [from[0] + dir[0] * t, from[1] + dir[1] * t, from[2] + dir[2] * t];
      if (p.some((v, a) => v < this.min[a] || v > this.max[a])) return t;
      const d = this.at(p);
      if (d < r) return t;
      t += Math.max(0.05, (d - r) * 0.85);
    }
    return far;
  }

  clear(a: Vec3, b: Vec3, r: number): boolean {
    const d = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    if (d < 1e-6) return true;
    return this.reach(a, [(b[0] - a[0]) / d, (b[1] - a[1]) / d, (b[2] - a[2]) / d], d, r) >= d - 1e-6;
  }

  /** The nearest place with room for the visitor. */
  open(p: Vec3, r: number): V3 | null {
    const q = this.keepOff(p, r);
    if (this.at(q) >= r * 0.92) return q;
    const n = this.node(p);
    let best: V3 | null = null;
    let near = Infinity;
    const R = 7;
    for (let i = -R; i <= R; i++)
      for (let j = -R; j <= R; j++)
        for (let k = -R; k <= R; k++) {
          const m: V3 = [n[0] + i, n[1] + j, n[2] + k];
          if (m.some((v, a) => v < 0 || v >= this.size[a]) || this.data[this.index(...m)] < r * 100) continue;
          const at = this.place(m);
          const d = Math.hypot(at[0] - p[0], at[1] - p[1], at[2] - p[2]);
          if (d < near) [near, best] = [d, at];
        }
    return best;
  }

  private node(p: Vec3): V3 {
    return each((a) => clamp(Math.round((p[a] - this.min[a]) / this.cell), 0, this.size[a] - 1));
  }
  private place(n: Vec3): V3 {
    return each((a) => this.min[a] + n[a] * this.cell);
  }

  /** A way through the water from one place to another, straightened, or null where there is none. */
  route(from: Vec3, to: Vec3, r: number): Vec3[] | null {
    const end = this.open(to, r);
    if (!end) return null;
    if (this.clear(from, end, r * 0.8)) return [end];
    const [nx, ny, nz] = this.size;
    const a = this.node(this.open(from, r) ?? from);
    const b = this.node(end);
    const goal = this.index(...b);
    const start = this.index(...a);
    const need = r * 100;
    const cost = new Float32Array(nx * ny * nz).fill(Infinity);
    const back = new Int32Array(nx * ny * nz).fill(-1);
    const heap = new Heap();
    const guess = (i: number, j: number, k: number) => Math.hypot(i - b[0], j - b[1], k - b[2]);
    cost[start] = 0;
    heap.push(start, guess(...a));
    while (heap.length) {
      const n = heap.pop();
      if (n === goal) break;
      const k = n % nz;
      const j = ((n - k) / nz) % ny;
      const i = ((n - k) / nz - j) / ny;
      for (let di = -1; di <= 1; di++)
        for (let dj = -1; dj <= 1; dj++)
          for (let dk = -1; dk <= 1; dk++) {
            if (!di && !dj && !dk) continue;
            const [x, y, z] = [i + di, j + dj, k + dk];
            if (x < 0 || y < 0 || z < 0 || x >= nx || y >= ny || z >= nz) continue;
            const m = this.index(x, y, z);
            if (this.data[m] < need && m !== goal) continue;
            // A little more for narrow places, so that the way keeps to open water.
            const c = cost[n] + Math.hypot(di, dj, dk) * (1 + Math.max(0, 90 - this.data[m]) / 90);
            if (c >= cost[m]) continue;
            cost[m] = c;
            back[m] = n;
            heap.push(m, c + guess(x, y, z));
          }
    }
    if (goal !== start && back[goal] < 0) return null;
    const way: Vec3[] = [end];
    for (let n = back[goal]; n >= 0 && n !== start; n = back[n]) {
      const k = n % nz;
      const j = ((n - k) / nz) % ny;
      way.unshift(this.place([((n - k) / nz - j) / ny, j, k]));
    }
    // From each corner, straight on to the furthest one in sight.
    const out: Vec3[] = [];
    let here = from;
    for (let i = 0; i < way.length; ) {
      let far = i;
      for (let m = way.length - 1; m > i; m--)
        if (this.clear(here, way[m], r * 0.8)) {
          far = m;
          break;
        }
      out.push((here = way[far]));
      i = far + 1;
    }
    return out;
  }
}

/** A small binary heap: the cheapest first. */
class Heap {
  private ids: number[] = [];
  private keys: number[] = [];
  get length() {
    return this.ids.length;
  }
  push(id: number, key: number) {
    const { ids, keys } = this;
    let i = ids.length;
    while (i > 0) {
      const up = (i - 1) >> 1;
      if (keys[up] <= key) break;
      ids[i] = ids[up];
      keys[i] = keys[up];
      i = up;
    }
    ids[i] = id;
    keys[i] = key;
  }
  pop(): number {
    const { ids, keys } = this;
    const top = ids[0];
    const id = ids.pop()!;
    const key = keys.pop()!;
    const n = ids.length;
    if (n) {
      let i = 0;
      for (;;) {
        let c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && keys[c + 1] < keys[c]) c++;
        if (keys[c] >= key) break;
        ids[i] = ids[c];
        keys[i] = keys[c];
        i = c;
      }
      ids[i] = id;
      keys[i] = key;
    }
    return top;
  }
}
