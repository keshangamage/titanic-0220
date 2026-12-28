import { useEffect, useLayoutEffect, useRef } from 'react';
import { create } from 'zustand';
import { attachInput, createInput } from '../cameras/input';
import { drawMap, EDGE, lately, meets, place, type Box, type MapView, type Point } from '../map/draw';
import { toChart, type Spot } from '../map/geo';
import { momentAt } from '../map/moments';
import { milesOff, saysAt, SENT, SHIPS, spotAt, type ShipRecord } from '../map/ships';
import { isPlaying, nowOnScreen, tickLater, togglePlay, useLater, useNowOnScreen } from '../map/time';
import { loadFaces } from '../photo/caption';
import { clamp, lerp } from '../simulation/keyframes';
import { useClock, usePrefs, useView } from '../state/store';

export function toggleMap(): void {
  const { over, setOver } = useView.getState();
  setOver(over === 'map' ? null : 'map');
}

/** From the end of the ship’s own story into the hours after it, without another press. */
export function followRescue(): void {
  useView.getState().setOver('map');
  if (!isPlaying()) togglePlay();
}

type Fit = 'near' | 'all';
/** Which of the two set views is showing. Null once the visitor has moved the map. */
export const useFit = create<{ fit: Fit | null }>()(() => ({ fit: 'near' }));
export const showOnMap = (fit: Fit): void => useFit.setState({ fit });

const AREAS: Record<Fit, [Spot, Spot]> = {
  near: [{ lat: 42.28, lon: -51.55 }, { lat: 41, lon: -48.95 }],
  all: [{ lat: 47.6, lon: -62.6 }, { lat: 37.1, lon: -43.6 }],
};

/** "1 mile", "47 miles". Nautical, and to where Titanic really was. */
export function howFar(ship: ShipRecord, t: number): string {
  const n = Math.max(1, Math.round(milesOff(ship, t)));
  return n === 1 ? '1 mile' : `${n} miles`;
}

/** The night from above: every ship whose place is known, moving on the same clock as everything else. */
export function RescueMap() {
  const on = useView((s) => s.over === 'map');
  return on ? <Chart /> : null;
}

/** What is happening among the ships, in a sentence, over the map. */
export function MapLine() {
  const on = useView((s) => s.over === 'map');
  const { title, text } = momentAt(useNowOnScreen(5));
  if (!on) return null;
  return (
    <div className="mapline">
      <p key={title}>{text}</p>
      <small>Positions are estimates. Miles are nautical, to where Titanic really lay.</small>
    </div>
  );
}

const open: Box = { x0: 0, y0: 0, x1: 1, y1: 1 };
/** The part of the window that nothing covers. */
function measure(w: number, h: number) {
  const at = (q: string) => document.querySelector<HTMLElement>(q);
  const bar = at('.top')?.offsetHeight ?? 60;
  const line = at('.mapline')?.offsetHeight ?? 0;
  const sheet = at('.sheet');
  Object.assign(open, { x0: 8, y0: bar + line + 10, x1: w - 8, y1: h - (at('.dock')?.offsetHeight ?? 200) - 4 });
  if (!sheet) return;
  if (sheet.offsetLeft > w * 0.3) open.x1 = sheet.offsetLeft - 8;
  else open.y1 = Math.min(open.y1, sheet.offsetTop - 4);
}

function fitted(fit: Fit, w: number, h: number): MapView {
  const [a, b] = AREAS[fit].map(toChart);
  const k = Math.min((open.x1 - open.x0) / (b[0] - a[0]), Math.max(120, open.y1 - open.y0) / (b[1] - a[1]));
  return {
    k,
    x: (a[0] + b[0]) / 2 - ((open.x0 + open.x1) / 2 - w / 2) / k,
    y: (a[1] + b[1]) / 2 - ((open.y0 + open.y1) / 2 - h / 2) / k,
  };
}

const MOST = 46;
/** Keeps the window on the chart, at a size where there is chart to fill it. */
function held(v: MapView, w: number, h: number): MapView {
  const k = clamp(v.k, Math.max(w / 3400, h / 2400), MOST);
  return { k, x: clamp(v.x, EDGE.x0 + w / 2 / k, EDGE.x1 - w / 2 / k), y: clamp(v.y, EDGE.y0 + h / 2 / k, EDGE.y1 - h / 2 / k) };
}

function Chart() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const names = useRef<Record<string, HTMLButtonElement | null>>({});
  const st = useRef({
    view: null as MapView | null,
    goal: { x: 0, y: 0, k: 4 } as MapView,
    sizes: {} as Record<string, [number, number]>,
    /** Where each name sat last, so that it stays there while it can. */
    spots: {} as Record<string, number>,
    dirty: true,
    wall: 0,
  });
  const fit = useFit((s) => s.fit);
  const sheet = useView((s) => s.sheet);
  const chosen = sheet?.kind === 'ship' ? sheet.id : null;
  const t = useNowOnScreen(30);

  // Every opening begins near Titanic.
  useLayoutEffect(() => showOnMap('near'), []);

  // The words over the map can grow by a line, and a panel can open. The set views make room.
  const settle = useRef(() => {});
  settle.current = () => {
    const c = canvas.current;
    if (!c) return;
    const r = st.current;
    const { clientWidth: w, clientHeight: h } = c;
    measure(w, h);
    const { fit: now } = useFit.getState();
    if (now) r.goal = fitted(now, w, h);
    const ship = chosen ? SHIPS.find((s) => s.id === chosen) : null;
    if (ship) {
      const at = () => place({ view: r.goal, w, h }, spotAt(ship, nowOnScreen()));
      const clear = ([x, y]: Point) => x > open.x0 + 30 && x < open.x1 - 30 && y > open.y0 + 24 && y < open.y1 - 24;
      if (!clear(at())) {
        if (now === 'near') showOnMap('all');
        else if (!now) {
          const [x, y] = at();
          r.goal = { ...r.goal, x: r.goal.x + (x - clamp(x, open.x0 + 60, open.x1 - 60)) / r.goal.k, y: r.goal.y + (y - clamp(y, open.y0 + 50, open.y1 - 50)) / r.goal.k };
        }
      }
    }
    r.view ??= { ...r.goal };
    r.dirty = true;
  };
  useLayoutEffect(() => settle.current(), [fit, sheet]);
  useLayoutEffect(() => {
    const r = st.current;
    for (const s of SHIPS) {
      const b = names.current[s.id];
      if (b) r.sizes[s.id] = [b.offsetWidth, b.offsetHeight];
    }
    r.dirty = true;
  });

  useEffect(() => {
    const c = canvas.current!;
    const ctx = c.getContext('2d', { alpha: false })!;
    const input = createInput();
    const detach = attachInput(c, input, '[data-over-map]');
    const r = st.current;
    const resize = () => {
      const unit = Math.min(2, window.devicePixelRatio || 1);
      c.width = Math.round(c.clientWidth * unit);
      c.height = Math.round(c.clientHeight * unit);
      settle.current();
    };
    resize();
    const seen = new ResizeObserver(resize);
    seen.observe(c);
    const words = new ResizeObserver(() => settle.current());
    for (const q of ['.dock', '.mapline']) {
      const e = document.querySelector(q);
      if (e) words.observe(e);
    }
    void loadFaces().then(() => {
      r.dirty = true;
    });

    let last = performance.now();
    let drawn = -1;
    let id = requestAnimationFrame(function step(now) {
      id = requestAnimationFrame(step);
      const dt = Math.min(0.25, (now - last) / 1000);
      last = now;
      if (document.visibilityState !== 'visible' || !r.view) return;
      tickLater(dt);
      const still = usePrefs.getState().reducedMotion;
      const w = c.clientWidth;
      const h = c.clientHeight;
      const { view, goal } = r;

      // The hand moves the map directly. Only the set views glide.
      const moved = input.dx || input.dy || input.panX || input.panY || input.zoom !== 1;
      if (moved) {
        Object.assign(goal, view);
        goal.x -= (input.dx + input.panX) / goal.k;
        goal.y -= (input.dy + input.panY) / goal.k;
        if (input.zoom !== 1) {
          const at = input.zoomAt ?? { x: w / 2, y: h / 2 };
          const k = held({ ...goal, k: goal.k / input.zoom }, w, h).k;
          goal.x += (at.x - w / 2) * (1 / goal.k - 1 / k);
          goal.y += (at.y - h / 2) * (1 / goal.k - 1 / k);
          goal.k = k;
        }
        Object.assign(view, Object.assign(goal, held(goal, w, h)));
        input.dx = input.dy = input.panX = input.panY = 0;
        input.zoom = 1;
        useFit.setState({ fit: null });
        r.dirty = true;
      } else if (Math.abs(view.k / goal.k - 1) > 1e-3 || Math.abs(view.x - goal.x) * goal.k > 0.3 || Math.abs(view.y - goal.y) * goal.k > 0.3) {
        const u = still ? 1 : 1 - Math.exp(-dt * 6);
        // Zoom in equal steps by ratio, and keep the middle in proportion to it.
        const k = view.k * (goal.k / view.k) ** u;
        const v = Math.abs(goal.k / view.k - 1) > 0.01 ? (1 / view.k - 1 / k) / (1 / view.k - 1 / goal.k) : u;
        view.x = lerp(view.x, goal.x, v);
        view.y = lerp(view.y, goal.y, v);
        view.k = k;
        r.dirty = true;
      } else Object.assign(view, goal);

      const t = nowOnScreen();
      const moving = (useClock.getState().playing || useLater.getState().playing) && !still;
      if (moving) r.wall += dt;
      if (input.tap) {
        const tap = input.tap;
        input.tap = null;
        const near = SHIPS.map((s) => ({ s, d: Math.hypot(...(place({ view, w, h }, spotAt(s, t)).map((q, i) => q - (i ? tap.y : tap.x)) as Point)) })).sort((a, b) => a.d - b.d)[0];
        const v = useView.getState();
        if (near.d < 26) v.openSheet({ kind: 'ship', id: near.s.id });
        else if (v.sheet?.kind === 'ship') v.openSheet(null);
      }
      if (!r.dirty && !moving && t === drawn) return;
      r.dirty = false;
      drawn = t;
      const { sheet: now2 } = useView.getState();
      const picked = now2?.kind === 'ship' ? now2.id : null;
      const taken = placeNames({ w, h, view, t, picked, sizes: r.sizes, spots: r.spots, buttons: names.current });
      const unit = c.width / w;
      ctx.setTransform(unit, 0, 0, unit, 0, 0);
      drawMap(ctx, { w, h, view, t, wall: r.wall, chosen: picked, open, taken });
    });
    return () => {
      cancelAnimationFrame(id);
      detach();
      seen.disconnect();
      words.disconnect();
    };
  }, []);

  const heard = new Set(lately(t).map(([, id]) => id));
  return (
    <div className="map">
      <canvas ref={canvas} role="img" aria-label="Map of the ships near Titanic. The Ships button lists them in words." />
      <div className="map__names" role="group" aria-label="Ships on the map">
        {SHIPS.map((s) => {
          const { stage, words } = saysAt(s, t);
          const far = s.id === 'titanic' ? null : howFar(s, t);
          return (
            <button key={s.id} className="shipname" data-over-map="" data-stage={stage} data-lead={s.id === 'titanic' || s.id === 'carpathia' || undefined}
              data-heard={heard.has(s.id) || undefined} aria-pressed={chosen === s.id} style={{ visibility: 'hidden' }} ref={(b) => { names.current[s.id] = b; }}
              aria-label={`${s.name}. ${words}${far ? `. ${far} from Titanic` : ''}`}
              onClick={() => useView.getState().openSheet(chosen === s.id ? null : { kind: 'ship', id: s.id })}>
              <strong>{s.name}</strong>
              <span>{s.id === 'titanic' ? words : <><i>{words}, </i>{far}</>}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}

/** Those that must have a name, in this order, if there is room for only a few. */
const FIRST = ['titanic', 'carpathia', 'californian', 'mount-temple'];

/** Puts each name beside its ship, clear of the others. Returns where they went. */
function placeNames(p: {
  w: number; h: number; view: MapView; t: number; picked: string | null;
  sizes: Record<string, [number, number]>; spots: Record<string, number>; buttons: Record<string, HTMLButtonElement | null>;
}): Box[] {
  const taken: Box[] = [];
  const at = new Map(SHIPS.map((s) => [s.id, place(p, spotAt(s, p.t))]));
  const marks = [...at.values(), ...(p.view.k > 1.6 ? [place(p, SENT)] : [])].map(([x, y]): Box => ({ x0: x - 9, y0: y - 9, x1: x + 9, y1: y + 9 }));
  const order = [...SHIPS].sort((a, b) => rank(a.id) - rank(b.id));
  function rank(id: string) {
    if (id === p.picked) return -1;
    const i = FIRST.indexOf(id);
    return i < 0 ? FIRST.length : i;
  }
  for (const s of order) {
    const b = p.buttons[s.id];
    if (!b) continue;
    const [x, y] = at.get(s.id)!;
    const [bw, bh] = p.sizes[s.id] ?? [90, 34];
    const inside = x > open.x0 - 6 && x < open.x1 + 6 && y > open.y0 - 14 && y < open.y1 + 6;
    let best = -1;
    let least = Infinity;
    const g = 13;
    const places: Point[] = [
      [x + g, y - bh / 2], [x - g - bw, y - bh / 2], [x - bw / 2, y + g - 2], [x - bw / 2, y - g - bh + 2],
      [x + g - 3, y - bh - 4], [x + g - 3, y + 4], [x - g - bw + 3, y - bh - 4], [x - g - bw + 3, y + 4],
      // Farther off, for when two ships lie close together.
      [x - bw / 2, y - 26 - bh], [x - bw / 2, y + 26], [x + g, y - 26 - bh], [x + g, y + 26], [x - g - bw, y - 26 - bh], [x - g - bw, y + 26],
    ];
    if (inside) places.forEach(([px, py], i) => {
      const box = { x0: px, y0: py, x1: px + bw, y1: py + bh };
      let cost = i * 0.05 + (i > 7 ? 1.2 : 0) + (p.spots[s.id] === i ? -0.6 : 0);
      if (box.x0 < open.x0 || box.x1 > open.x1 || box.y0 < open.y0 || box.y1 > open.y1) cost += 6;
      for (const o of taken) if (meets(o, box, 1)) cost += 10;
      for (const m of marks) if (meets(m, box)) cost += 3;
      // A name over the line of a ship that is under way hides where she is going.
      if (s.turned !== undefined && p.t >= s.turned) for (const d of [600, 1800, 3600]) {
        const [qx, qy] = place(p, spotAt(s, p.t + d));
        if (qx > box.x0 && qx < box.x1 && qy > box.y0 && qy < box.y1) cost += 1;
      }
      if (cost < least) [least, best] = [cost, i];
    });
    // Better no name than one over another. The mark itself can still be chosen.
    if (best < 0 || (least >= 6 && rank(s.id) > 1) || least >= 16) {
      b.style.visibility = 'hidden';
      continue;
    }
    p.spots[s.id] = best;
    const [px, py] = places[best];
    b.style.visibility = 'visible';
    b.style.transform = `translate(${px.toFixed(1)}px, ${py.toFixed(1)}px)`;
    taken.push({ x0: px, y0: py, x1: px + bw, y1: py + bh });
  }
  return [...taken, ...marks];
}
