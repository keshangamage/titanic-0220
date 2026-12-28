import { ROCKET_TIMES } from '../data/rockets';
import { at } from '../simulation/clock';
import { clamp, smoothstep } from '../simulation/keyframes';
import { WIRELESS_WINDOWS } from '../data/wireless';
import coast from './coast.json';
import { fromChart, toChart, type Spot } from './geo';
import { BOATS, CONTACTS, headingOf, HER_ROCKETS, ICE, RESCUE_END, saysAt, SENT, SENT_FIRST, SHIPS, spotAt, WRECK, type ShipRecord } from './ships';

/** The chart point in the middle of the window, and the pixels to a nautical mile. */
export interface MapView {
  x: number;
  y: number;
  k: number;
}
export interface Box {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}
export interface Picture {
  w: number;
  h: number;
  view: MapView;
  t: number;
  /** Real seconds, for the spreading rings. Stands still while time does. */
  wall: number;
  chosen: string | null;
  /** The open part of the window, clear of the clock, the panels and the bar at the top. */
  open: Box;
  /** Where the names of the ships already are. */
  taken: Box[];
}

/** How far the coast has been drawn, in miles on the chart. The window never leaves it. */
export const EDGE: Box = (() => {
  const [x0, y0] = toChart({ lat: 63, lon: -98 });
  const [x1, y1] = toChart({ lat: 20, lon: -11 });
  return { x0, y0, x1, y1 };
})();

export type Point = [x: number, y: number];
export const place = (p: { view: MapView; w: number; h: number }, s: Spot): Point => {
  const [x, y] = toChart(s);
  return [(x - p.view.x) * p.view.k + p.w / 2, (y - p.view.y) * p.view.k + p.h / 2];
};
export const meets = (a: Box, b: Box, gap = 0) => a.x0 - gap < b.x1 && b.x0 - gap < a.x1 && a.y0 - gap < b.y1 && b.y0 - gap < a.y1;

const IVORY = (a: number) => `rgb(241 234 219 / ${a})`;
const BRASS = (a: number) => `rgb(201 169 111 / ${a})`;
const SANS = "'Libre Franklin Variable', system-ui, sans-serif";
const SERIF = "'Libre Caslon Text', Georgia, serif";

const LAND: [number, number][][] = (coast as number[][]).map((line) => {
  const out: [number, number][] = [];
  for (let i = 0; i < line.length; i += 2) out.push(toChart({ lon: line[i], lat: line[i + 1] }));
  return out;
});
const LANDS: [string, Spot][] = [['Newfoundland', { lat: 48.7, lon: -56 }], ['Nova Scotia', { lat: 45.05, lon: -63.4 }]];

/** The same few hundred pieces of ice every time, scattered inside the outline. */
const FLOES: [x: number, y: number, r: number, turn: number][] = (() => {
  const line = ICE.map(toChart);
  const xs = line.map((p) => p[0]);
  const ys = line.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const inside = (x: number, y: number) => {
    let odd = false;
    for (let i = 0, j = line.length - 1; i < line.length; j = i++) {
      const [ax, ay] = line[i];
      const [bx, by] = line[j];
      if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) odd = !odd;
    }
    return odd;
  };
  let seed = 14041912;
  const next = () => ((seed = (seed * 48271) % 2147483647) / 2147483647);
  const out: [number, number, number, number][] = [];
  while (out.length < 640) {
    const x = x0 + next() * (x1 - x0);
    const y = y0 + next() * (y1 - y0);
    if (inside(x, y)) out.push([x, y, 0.1 + next() ** 3 * 0.34, next() * 3]);
  }
  return out;
})();

export const calling = (t: number): boolean => WIRELESS_WINDOWS.some(([a, b]) => t >= a && t <= b);

/** How long a message stays on the map, in the ships’ time. */
const LINGER = 260;
export const lately = (t: number) => CONTACTS.filter(([at0]) => t >= at0 && t < at0 + LINGER);

const DEG = Math.PI / 180;
/** The first of these spacings that leaves enough room between lines. */
const spaced = (steps: number[], unit: number, room: number) => steps.find((s) => s * unit >= room) ?? steps[steps.length - 1];

/** Draws the whole map for one moment. */
export function drawMap(ctx: CanvasRenderingContext2D, p: Picture): void {
  const { w, h, t, view } = p;
  const { k } = view;
  const on = (s: Spot) => place(p, s);
  const spoken: Box[] = [...p.taken];
  /** Writes a few words in the first of several places that is free, or not at all. */
  const note = (text: string, spots: [x: number, y: number, side?: CanvasTextAlign][], usual: CanvasTextAlign, font: string, colour: string) => {
    ctx.font = font;
    const wide = ctx.measureText(text).width;
    const size = 13;
    for (const [x, y, align = usual] of spots) {
      const x0 = align === 'left' ? x : align === 'right' ? x - wide : x - wide / 2;
      const box = { x0, y0: y - size, x1: x0 + wide, y1: y + 4 };
      if (box.x0 < p.open.x0 || box.x1 > p.open.x1 || box.y0 < p.open.y0 || box.y1 > p.open.y1 || spoken.some((b) => meets(b, box, 4))) continue;
      ctx.textAlign = align;
      ctx.lineWidth = 3.5;
      ctx.strokeStyle = 'rgb(9 23 36 / 0.85)';
      ctx.strokeText(text, x, y);
      ctx.fillStyle = colour;
      ctx.fillText(text, x, y);
      spoken.push(box);
      return;
    }
  };
  ctx.lineJoin = ctx.lineCap = 'round';
  ctx.textBaseline = 'alphabetic';

  const her = on(spotAt(SHIPS[0], t));
  const sea = ctx.createRadialGradient(her[0], her[1], 0, her[0], her[1], Math.max(w, h) * 0.85);
  sea.addColorStop(0, '#102a3d');
  sea.addColorStop(0.45, '#0b1d2d');
  sea.addColorStop(1, '#07111c');
  ctx.fillStyle = sea;
  ctx.fillRect(0, 0, w, h);

  // Land.
  ctx.beginPath();
  for (const line of LAND) {
    line.forEach(([x, y], i) => ctx[i ? 'lineTo' : 'moveTo']((x - view.x) * k + w / 2, (y - view.y) * k + h / 2));
    ctx.closePath();
  }
  ctx.fillStyle = '#1b374a';
  ctx.fill();
  ctx.strokeStyle = IVORY(0.42);
  ctx.lineWidth = 1;
  ctx.stroke();

  const numbers = grid(ctx, p);

  // How far from Titanic, in rings.
  const step = spaced([5, 10, 25, 50, 100, 200, 500], k, 84);
  ctx.lineWidth = 1;
  ctx.setLineDash([1.5, 6]);
  for (const n of [1, 2, 3]) {
    ctx.strokeStyle = IVORY(0.3 - n * 0.05);
    ctx.beginPath();
    ctx.arc(her[0], her[1], n * step * k, 0, 7);
    ctx.stroke();
  }
  ctx.setLineDash([]);

  // Ice.
  const small = clamp(k * 0.34, 0.5, 3);
  ctx.fillStyle = IVORY(clamp(0.24 + k * 0.05, 0.3, 0.62));
  const every = k < 1.4 ? 4 : k < 2.6 ? 2 : 1;
  for (let i = 0; i < FLOES.length; i += every) {
    const [fx, fy, r, a] = FLOES[i];
    const x = (fx - view.x) * k + w / 2;
    const y = (fy - view.y) * k + h / 2;
    if (x < -9 || y < -9 || x > w + 9 || y > h + 9) continue;
    const s = Math.max(0.55, r * Math.min(k, 9) * 0.7) + small * 0.12;
    ctx.beginPath();
    for (let j = 0; j < 5; j++) ctx.lineTo(x + Math.cos(a + j * 1.26) * s * (j % 2 ? 0.7 : 1.15), y + Math.sin(a + j * 1.26) * s * 0.8);
    ctx.fill();
  }

  for (const ship of SHIPS) track(ctx, p, ship);

  // The position sent, and how far out it was.
  const [sx, sy] = on(SENT);
  const [wx, wy] = on(WRECK);
  const corrected = t >= at(0, 37);
  if (corrected && k > 1.6) {
    ctx.strokeStyle = IVORY(0.55);
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 4]);
    ctx.beginPath();
    ctx.moveTo(sx, sy);
    ctx.lineTo(wx, wy);
    ctx.stroke();
    ctx.setLineDash([]);
  }
  if (t >= at(0, 27) && t < at(0, 50) && k > 1.6) cross(ctx, on(SENT_FIRST), IVORY(corrected ? 0.4 : 0.9));
  if (corrected && k > 1.6) cross(ctx, [sx, sy], IVORY(0.9));

  // What the British inquiry thought of Californian’s position.
  if (p.chosen === 'californian') {
    ctx.strokeStyle = BRASS(0.8);
    ctx.lineWidth = 1;
    ctx.setLineDash([5, 5]);
    for (const r of [8, 10]) {
      ctx.beginPath();
      ctx.arc(wx, wy, r * k, 0, 7);
      ctx.stroke();
    }
    ctx.setLineDash([]);
  }

  // Messages passing between her and the others.
  for (const [from, id] of lately(t)) {
    const a = 1 - (t - from) / LINGER;
    const to = on(spotAt(SHIPS.find((s) => s.id === id)!, t));
    const line = ctx.createLinearGradient(her[0], her[1], to[0], to[1]);
    line.addColorStop(0, IVORY(0.75 * a));
    line.addColorStop(1, IVORY(0.35 * a));
    ctx.strokeStyle = line;
    ctx.lineWidth = 1.3;
    ctx.beginPath();
    ctx.moveTo(...her);
    ctx.lineTo(...to);
    ctx.stroke();
    ring(ctx, to, 11 + (1 - a) * 16, IVORY(0.7 * a));
  }
  if (calling(t)) for (let i = 0; i < 3; i++) {
    const u = (p.wall * 0.28 + i / 3) % 1;
    wave(ctx, her, 14 + u * Math.min(w, h) * 0.26, 0.34 * (1 - u) ** 1.5 * smoothstep(0, 0.1, u));
  }

  // The boats, and the green flare in one of them.
  if (t >= at(2, 5) && k > 1.6) {
    const [bx, by] = on(BOATS);
    ctx.fillStyle = IVORY(0.85);
    for (let i = 0; i < 9; i++) {
      const a = i * 2.4;
      const r = (0.16 + 0.1 * i) * Math.min(k, 7) + 3;
      ctx.beginPath();
      ctx.ellipse(bx + Math.cos(a) * r, by + Math.sin(a) * r, 1.6, 0.9, a, 0, 7);
      ctx.fill();
    }
    const flare = 1 - Math.abs(t - at(2, 45) - 60) / 90;
    if (flare > 0) glow(ctx, [bx, by], 26, `rgb(126 214 150 / ${0.9 * flare})`);
  }

  const burst = (times: number[], [x, y]: Point) => {
    const a = times.reduce((m, r) => Math.max(m, t >= r ? 1 - (t - r) / 110 : 0), 0);
    if (a <= 0) return;
    glow(ctx, [x, y - 15], 30, IVORY(0.75 * a));
    ctx.fillStyle = IVORY(a);
    for (let i = 0; i < 7; i++) ctx.fillRect(x + Math.cos(i * 0.9) * (4 + 7 * (1 - a)) - 0.7, y - 15 + Math.sin(i * 0.9) * (4 + 7 * (1 - a)) - 0.7, 1.5, 1.5);
  };
  burst(ROCKET_TIMES, her);
  burst(HER_ROCKETS, on(spotAt(SHIPS[1], t)));

  for (const ship of [...SHIPS].reverse()) mark(ctx, p, ship);

  // Words last, where there is room left for them.
  const quiet = `500 11.5px ${SANS}`;
  if (corrected && k > 1.6) note('Position sent', [[sx - 9, sy - 8], [sx - 9, sy + 17], [sx + 9, sy - 9]], 'right', quiet, IVORY(0.8));
  if (corrected && k > 1.6) note('13 miles out', [[(sx + wx) / 2, (sy + wy) / 2 - 6], [(sx + wx) / 2, (sy + wy) / 2 + 16]], 'center', quiet, IVORY(0.8));
  if (t >= at(0, 27) && t < at(0, 50) && k > 1.6) {
    const [fx, fy] = on(SENT_FIRST);
    note(corrected ? 'Sent first, wrong' : 'Position sent first', [[fx - 9, fy + 17], [fx - 9, fy - 8]], 'right', quiet, IVORY(corrected ? 0.55 : 0.8));
  }
  if (p.chosen === 'californian') note('8 to 10 miles: the British finding', [[wx, wy - 10 * k - 7], [wx, wy + 10 * k + 16], [wx - 10 * k - 9, wy + 4, 'right'], [wx - 7 * k - 9, wy + 7 * k + 12, 'right'], [wx + 7 * k + 9, wy + 7 * k + 12, 'left']], 'center', quiet, BRASS(1));
  if (t >= at(2, 5) && k > 4) note('Lifeboats', [[wx - 8, wy + 21], [wx + 12, wy + 20, 'left'], [wx - 10, wy - 9]], 'right', quiet, IVORY(0.8));
  if (k > 0.45) {
    const [ix, iy] = on(ICE[5]);
    const [jx, jy] = on(ICE[0]);
    note(k > 1.6 ? 'Field of ice' : 'Ice', [[ix + 8 + k, iy + 12], [jx + 6, jy - 6]], 'left', `400 13px ${SERIF}`, IVORY(0.72));
  }
  for (const [name, s] of LANDS) note(name, [on(s)], 'center', `400 15px ${SERIF}`, IVORY(0.6));
  const small11 = `500 11px ${SANS}`;
  for (const n of [1, 2, 3]) {
    const r = n * step * k;
    const at0 = (deg: number): Point => [her[0] + Math.cos(deg * DEG) * r, her[1] + Math.sin(deg * DEG) * r + 4];
    note(`${n * step} miles`, [at0(-58), at0(62), at0(20), at0(-18), at0(118), at0(-122), at0(160)], 'center', small11, IVORY(0.62));
  }
  for (const [text, x, y] of numbers) note(text, [[x, y]], 'left', small11, IVORY(0.46));
}

const ring = (ctx: CanvasRenderingContext2D, [x, y]: Point, r: number, colour: string) => {
  ctx.strokeStyle = colour;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, 7);
  ctx.stroke();
};

/** One wave going out: soft behind, sharper in front, so that it is not taken for a measured ring. */
function wave(ctx: CanvasRenderingContext2D, [x, y]: Point, r: number, a: number) {
  const deep = Math.min(r, 26);
  const g = ctx.createRadialGradient(x, y, r - deep, x, y, r);
  g.addColorStop(0, IVORY(0));
  g.addColorStop(0.9, IVORY(a));
  g.addColorStop(1, IVORY(0));
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, 7);
  ctx.fill();
}

function glow(ctx: CanvasRenderingContext2D, [x, y]: Point, r: number, colour: string) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, colour);
  g.addColorStop(0.25, colour.replace(/[\d.]+\)$/, (a) => `${Number.parseFloat(a) * 0.35})`));
  g.addColorStop(1, colour.replace(/[\d.]+\)$/, '0)'));
  ctx.fillStyle = g;
  ctx.fillRect(x - r, y - r, 2 * r, 2 * r);
}

function cross(ctx: CanvasRenderingContext2D, [x, y]: Point, colour: string, r = 4.5) {
  ctx.strokeStyle = colour;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(x - r, y - r);
  ctx.lineTo(x + r, y + r);
  ctx.moveTo(x + r, y - r);
  ctx.lineTo(x - r, y + r);
  ctx.stroke();
}

/** Lines of latitude and longitude. Returns their numbers, for two edges of the open part. */
function grid(ctx: CanvasRenderingContext2D, p: Picture) {
  const { w, h, view, open } = p;
  const step = spaced([10 / 60, 0.5, 1, 2, 5, 10], 44.8 * view.k, 92);
  const nw = fromChart(view.x - w / 2 / view.k, view.y - h / 2 / view.k);
  const se = fromChart(view.x + w / 2 / view.k, view.y + h / 2 / view.k);
  const say = (v: number, side: string) => {
    const m = Math.round(Math.abs(v) * 60);
    return `${Math.floor(m / 60)}°${m % 60 ? ` ${String(m % 60).padStart(2, '0')}′` : ''} ${side}`;
  };
  ctx.lineWidth = 1;
  ctx.strokeStyle = IVORY(0.09);
  ctx.beginPath();
  const words: [string, number, number][] = [];
  for (let i = Math.ceil(nw.lon / step); i * step < se.lon; i++) {
    const [x] = place(p, { lat: 45, lon: i * step });
    ctx.moveTo(Math.round(x) + 0.5, 0);
    ctx.lineTo(Math.round(x) + 0.5, h);
    if (x > open.x0 + 60 && x < open.x1 - 24) words.push([say(i * step, 'W'), x + 5, open.y1 - 5]);
  }
  for (let i = Math.ceil(se.lat / step); i * step < nw.lat; i++) {
    const [, y] = place(p, { lat: i * step, lon: -50 });
    ctx.moveTo(0, Math.round(y) + 0.5);
    ctx.lineTo(w, Math.round(y) + 0.5);
    if (y > open.y0 + 24 && y < open.y1 - 26) words.push([say(i * step, 'N'), open.x0 + 4, y - 5]);
  }
  ctx.stroke();
  return words;
}

/** Where a ship has been that night, and where she is bound once she has turned. */
function track(ctx: CanvasRenderingContext2D, p: Picture, ship: ShipRecord) {
  if (ship.track.length < 2) return;
  const { t } = p;
  const hers = ship.id === 'carpathia';
  const line = (points: Point[], dash: number[], width: number, colour: string) => {
    ctx.setLineDash(dash);
    ctx.lineWidth = width;
    ctx.strokeStyle = colour;
    ctx.beginPath();
    points.forEach((q, i) => ctx[i ? 'lineTo' : 'moveTo'](...q));
    ctx.stroke();
    ctx.setLineDash([]);
  };
  const now = place(p, spotAt(ship, t));
  const coming = ship.turned !== undefined && t >= ship.turned;
  const run = (from: number, to: number) => ship.track.filter(([k]) => k > from && k < to).map(([, s]) => place(p, s));
  const start = ship.turned ?? 0;
  if (coming) {
    line([place(p, spotAt(ship, 0)), ...run(0, start), place(p, spotAt(ship, start))], [], 1, IVORY(0.2));
    line([place(p, spotAt(ship, start)), ...run(start, t), now], [], hers ? 2.4 : 1.4, BRASS(hers ? 1 : 0.6));
    line([now, ...run(t, RESCUE_END), place(p, spotAt(ship, RESCUE_END))], [2, 6], hers ? 1.6 : 1.2, BRASS(hers ? 0.75 : 0.32));
  } else line([place(p, spotAt(ship, 0)), ...run(0, t), now], [], 1, IVORY(0.3));
}

/** A hull seen from above, turned to her course. */
function mark(ctx: CanvasRenderingContext2D, p: Picture, ship: ShipRecord) {
  const { t } = p;
  const [x, y] = place(p, spotAt(ship, t));
  if (x < -40 || y < -40 || x > p.w + 40 || y > p.h + 40) return;
  if (p.chosen === ship.id) ring(ctx, [x, y], 17, BRASS(0.95));
  if (ship.id === 'cape-race') {
    ctx.strokeStyle = ctx.fillStyle = IVORY(0.9);
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(x - 4.5, y + 6);
    ctx.lineTo(x, y - 8);
    ctx.lineTo(x + 4.5, y + 6);
    ctx.moveTo(x - 2.6, y);
    ctx.lineTo(x + 2.6, y);
    ctx.stroke();
    return;
  }
  const hers = ship.id === 'titanic';
  if (hers && t >= at(2, 20)) return cross(ctx, [x, y], IVORY(0.95), 5.5);
  const { stage } = saysAt(ship, t);
  const coming = stage === 'coming' || stage === 'there';
  if (hers) glow(ctx, [x, y], 34, `rgb(255 214 150 / ${0.42 - 0.24 * clamp((t - at(1, 20)) / 3600, 0, 1)})`);
  else if (ship.id === 'carpathia' && coming) glow(ctx, [x, y], 28, BRASS(0.45));
  const l = (hers || ship.id === 'carpathia' ? 17 : 13.5) * clamp(0.62 + p.view.k * 0.11, 0.66, 1);
  const b = l * 0.21;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate((headingOf(ship, t) - 90) * DEG);
  ctx.beginPath();
  ctx.moveTo(l, 0);
  ctx.quadraticCurveTo(l * 0.55, -b, l * 0.1, -b);
  ctx.lineTo(-l * 0.62, -b);
  ctx.quadraticCurveTo(-l, -b * 0.9, -l, 0);
  ctx.quadraticCurveTo(-l, b * 0.9, -l * 0.62, b);
  ctx.lineTo(l * 0.1, b);
  ctx.quadraticCurveTo(l * 0.55, b, l, 0);
  ctx.closePath();
  ctx.fillStyle = coming ? '#c9a96f' : stage === 'unaware' ? '#0b1d2d' : '#f1eadb';
  ctx.strokeStyle = coming ? '#c9a96f' : IVORY(stage === 'unaware' ? 0.75 : 1);
  ctx.lineWidth = 1.3;
  ctx.fill();
  ctx.stroke();
  // Deckhouses, and funnels in a line.
  const line = coming ? 'rgb(48 34 12 / 0.75)' : stage === 'unaware' ? IVORY(0.5) : 'rgb(7 17 28 / 0.6)';
  ctx.strokeStyle = line;
  ctx.lineWidth = b * 0.75;
  ctx.beginPath();
  ctx.moveTo(-l * 0.52, 0);
  ctx.lineTo(l * 0.3, 0);
  ctx.stroke();
  ctx.restore();
}
