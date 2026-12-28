// Cuts the coast for the rescue map out of Natural Earth's land polygons (public domain).
// Usage: node tools/coast.mjs <ne_50m_land.geojson>      writes src/map/coast.json
// https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-land/
import { readFileSync, writeFileSync } from 'node:fs';

const [W, S, E, N] = [-98, 20, -11, 63];
// Degrees a point may stray: little where the map opens, more where one has to go looking.
const near = ([x, y]) => x > -67 && x < -48 && y > 42 && y < 52.5;
const fine = (p) => (p.some(near) ? 0.012 : 0.06);

const land = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const rings = land.features.flatMap(({ geometry: g }) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates)).map((p) => p[0]);

/** Keeps what lies on the near side of one edge of the box. */
const cut = (ring, inside, cross) =>
  ring.flatMap((b, i) => {
    const a = ring[(i || ring.length) - 1];
    const [ia, ib] = [inside(a), inside(b)];
    return ib ? (ia ? [b] : [cross(a, b), b]) : ia ? [cross(a, b)] : [];
  });
const atX = (x) => (a, b) => [x, a[1] + ((b[1] - a[1]) * (x - a[0])) / (b[0] - a[0])];
const atY = (y) => (a, b) => [a[0] + ((b[0] - a[0]) * (y - a[1])) / (b[1] - a[1]), y];

function thin(p) {
  if (p.length < 3) return p;
  const [a, b] = [p[0], p.at(-1)];
  const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1e-9;
  let [far, k] = [0, 0];
  p.forEach((q, i) => {
    const d = len < 1e-6 ? Math.hypot(q[0] - a[0], q[1] - a[1]) : Math.abs((b[0] - a[0]) * (a[1] - q[1]) - (a[0] - q[0]) * (b[1] - a[1])) / len;
    if (d > far) [far, k] = [d, i];
  });
  return far > fine(p) ? [...thin(p.slice(0, k + 1)).slice(0, -1), ...thin(p.slice(k))] : [a, b];
}

const out = [];
for (let r of rings) {
  r = r.slice(0, -1);
  r = cut(r, (p) => p[0] >= W, atX(W));
  r = cut(r, (p) => p[0] <= E, atX(E));
  r = cut(r, (p) => p[1] >= S, atY(S));
  r = cut(r, (p) => p[1] <= N, atY(N));
  if (r.length < 4) continue;
  const span = (i) => Math.max(...r.map((p) => p[i])) - Math.min(...r.map((p) => p[i]));
  if (!r.some(near) && span(0) + span(1) < 0.8) continue;
  const half = r.length >> 1;
  const t = [...thin(r.slice(0, half + 1)).slice(0, -1), ...thin([...r.slice(half), r[0]]).slice(0, -1)];
  if (t.length > 3) out.push(t.flatMap(([x, y]) => [Number(x.toFixed(2)), Number(y.toFixed(2))]));
}
writeFileSync('src/map/coast.json', JSON.stringify(out));
console.log(`${out.length} coasts, ${out.reduce((n, r) => n + r.length / 2, 0)} points`);
