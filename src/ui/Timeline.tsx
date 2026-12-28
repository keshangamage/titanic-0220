import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import { events } from '../data/events';
import { momentAt, MOMENTS } from '../map/moments';
import { RESCUE_END } from '../map/ships';
import { beginScrub, endScrub, nowOnScreen, scrubTo, seekTo, stepBy, useNowOnScreen, watchTime } from '../map/time';
import { DURATION } from '../simulation/constants';
import { clockAt, formatLate } from '../simulation/clock';
import { clamp } from '../simulation/keyframes';
import { getSceneState } from '../simulation/sceneState';
import { toWorld } from '../simulation/attitude';
import { useView } from '../state/store';
import { currentState, useCurrentEvent } from './useNow';

/** The final twenty minutes, for finer control. */
export const FINAL_RANGE: [number, number] = [8700, DURATION];
const FULL_RANGE: [number, number] = [0, DURATION];
/** Over the map, on to the first boat at Carpathia’s side. */
const MAP_RANGE: [number, number] = [0, RESCUE_END];

/** What stands on the line: the events of the night, or what happened among the ships. */
interface Mark { id: string; t: number; title: string; major: boolean }
const EVENT_MARKS: Mark[] = events.map((e) => ({ id: e.id, t: e.t, title: e.title, major: Boolean(e.major) }));
const MAP_MARKS: Mark[] = MOMENTS.map((m) => ({ id: m.title, t: m.t, title: m.title, major: Boolean(m.major) }));

/** Side profile of the ship, in metres: bow to the right, y up from the keel. */
const HULL_PATH =
  'M-138.4 24.2 L-137 17 L-129 11 L-126 1 L-120 0 L122 0 L128 3 L129.5 11 L131 25.6 L88 23.7 L86 21 L66 20.7 L65 32 L56 32 L56 30 L-48 29.5 L-58 27 L-72 25.5 L-86 24.5 L-88 20.8 L-104 21 L-106 24 Z';
const FUNNELS = [[44, 41], [18, 15], [-10, -13], [-37, -40]] as const;

/**
 * The timeline is a section through the sea. Below the line, the shaded depth is
 * how far the bow has settled at each moment; the playhead is the ship herself,
 * trimmed as she lies.
 */
export function Timeline({ zoomed }: { zoomed: boolean }) {
  const map = useView((s) => s.over === 'map');
  const range = map ? MAP_RANGE : zoomed ? FINAL_RANGE : FULL_RANGE;
  const marks = map ? MAP_MARKS : EVENT_MARKS;
  const last = map ? RESCUE_END : DURATION;
  const track = useRef<HTMLDivElement>(null);
  const head = useRef<HTMLDivElement>(null);
  const ship = useRef<SVGGElement>(null);
  const drowned = useRef<SVGGElement>(null);
  const done = useRef<HTMLDivElement>(null);
  const [hover, setHover] = useState<{ x: number; t: number; label: string | null } | null>(null);
  const dragging = useRef(false);

  const frac = (t: number) => (t - range[0]) / (range[1] - range[0]);
  const timeAt = (clientX: number) => {
    const r = track.current!.getBoundingClientRect();
    return clamp(range[0] + ((clientX - r.left) / r.width) * (range[1] - range[0]), 0, last);
  };
  /** Within a few pixels of an event, the pointer settles on it. */
  const snap = (t: number) => {
    const w = track.current!.getBoundingClientRect().width;
    const tol = ((range[1] - range[0]) / w) * 5;
    let best: Mark | null = null;
    for (const e of marks)
      if (Math.abs(e.t - t) < tol && (!best || Math.abs(e.t - t) < Math.abs(best.t - t))) best = e;
    return best;
  };

  const paint = (t: number) => {
    const u = clamp(frac(t), 0, 1);
    if (head.current) {
      head.current.style.transform = `translateX(${u * 100}cqw)`;
      head.current.style.opacity = t < range[0] - 1 ? '0.35' : '1';
    }
    if (done.current) done.current.style.transform = `scaleX(${u})`;
    head.current?.toggleAttribute('data-gone', t > DURATION);
    const s = currentState();
    // After the breakup the marker follows the part still afloat.
    const p = s.broken ? s.stern : s.bow;
    const c = toWorld(p, [0, 0, 0]);
    const tr = `translate(${(s.broken ? 0 : c[0]).toFixed(2)} ${(-c[1]).toFixed(2)}) rotate(${((-p.pitch * 180) / Math.PI).toFixed(2)}) scale(1 -1)`;
    ship.current?.setAttribute('transform', tr);
    drowned.current?.setAttribute('transform', tr);
    for (const g of [ship.current, drowned.current]) g?.classList.toggle('is-parted', s.broken);
  };
  const painter = useRef(paint);
  painter.current = paint;
  useEffect(() => watchTime(() => painter.current(nowOnScreen())), []);
  useEffect(() => paint(nowOnScreen()));

  const depth = useMemo(() => {
    const n = 160;
    let d = 'M0 0';
    for (let i = 0; i <= n; i++) {
      const t = range[0] + (i / n) * (range[1] - range[0]);
      if (t > DURATION) return `${d} L${((i / n) * 1000).toFixed(1)} 0 Z`;
      d += ` L${((i / n) * 1000).toFixed(1)} ${bowDepth(t).toFixed(2)}`;
    }
    return `${d} L1000 0 Z`;
  }, [range[0], range[1]]);

  const onDown = (e: PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    dragging.current = true;
    beginScrub();
    const raw = timeAt(e.clientX);
    scrubTo(snap(raw)?.t ?? raw);
  };
  const onMove = (e: PointerEvent<HTMLDivElement>) => {
    const raw = timeAt(e.clientX);
    const near = snap(raw);
    const t = near && !dragging.current ? near.t : raw;
    const r = track.current!.getBoundingClientRect();
    setHover({ x: clamp(e.clientX - r.left, 0, r.width), t, label: near?.title ?? null });
    if (dragging.current) scrubTo(raw);
  };
  const onUp = () => {
    if (!dragging.current) return;
    dragging.current = false;
    endScrub();
    setHover(null);
  };

  const onKey = (e: KeyboardEvent) => {
    const fine = e.shiftKey ? 1 : 10;
    const moves: Record<string, () => void> = {
      ArrowRight: () => stepBy(fine),
      ArrowUp: () => stepBy(fine),
      ArrowLeft: () => stepBy(-fine),
      ArrowDown: () => stepBy(-fine),
      PageUp: () => stepBy(300),
      PageDown: () => stepBy(-300),
      Home: () => seekTo(0),
      End: () => seekTo(last),
    };
    if (moves[e.key]) {
      e.preventDefault();
      e.stopPropagation();
      moves[e.key]();
    }
  };

  return (
    <div className="timeline" data-zoomed={zoomed || undefined}>
      <div
        ref={track}
        className="timeline__track"
        role="slider"
        tabIndex={0}
        aria-label="Ship time"
        aria-valuemin={0}
        aria-valuemax={last}
        aria-orientation="horizontal"
        onKeyDown={onKey}
        onPointerDown={onDown}
        onPointerMove={onMove}
        onPointerUp={onUp}
        onPointerCancel={onUp}
        onPointerLeave={() => !dragging.current && setHover(null)}
      >
        <SliderValue target={track} />
        <svg className="timeline__depth" viewBox="0 0 1000 30" preserveAspectRatio="none" aria-hidden="true">
          <path d={depth} />
        </svg>
        <div className="timeline__sea" />
        <div className="timeline__done" ref={done} />
        {marks.map((e) => {
          const u = frac(e.t);
          if (u < -0.001 || u > 1.001) return null;
          return (
            <span
              key={e.id}
              className={`timeline__tick${e.major ? ' is-major' : ''}`}
              style={{ left: `${u * 100}%`, height: `${7 + bowDepth(e.t) * 0.62}px` }}
            />
          );
        })}
        {namesFor(marks, range)
          .map((e) => {
            const u = frac(e.t);
            if (u < -0.001 || u > 1.001) return null;
            return (
              <span key={e.id} className="timeline__name" data-id={e.id} data-edge={u < 0.06 ? 'start' : u > 0.94 ? 'end' : undefined}
                style={{ left: `${u * 100}%` }}>
                {e.title}
              </span>
            );
          })}
        <div className="timeline__head" ref={head} aria-hidden="true">
          <svg viewBox="-150 -62 300 124" className="timeline__ship">
            <defs>
              <clipPath id="tl-air"><rect x="-150" y="-62" width="300" height="62" /></clipPath>
              <clipPath id="tl-sea"><rect x="-150" y="0" width="300" height="62" /></clipPath>
              <path id="tl-hull" d={HULL_PATH} />
            </defs>
            <g clipPath="url(#tl-air)" className="air"><g ref={ship}><ShipMark /></g></g>
            <circle className="timeline__dot" r="17" />
            <g clipPath="url(#tl-sea)" className="sea"><g ref={drowned}><ShipMark /></g></g>
          </svg>
        </div>
        {hover && (
          <div className="timeline__hover" style={{ left: hover.x }} data-edge={hover.x < 90 ? 'start' : hover.x > (track.current?.clientWidth ?? 0) - 130 ? 'end' : undefined}>
            <strong>{formatLate(hover.t, zoomed && !map)}</strong>
            {hover.label && <span>{hover.label}</span>}
          </div>
        )}
      </div>
    </div>
  );
}

/** Major events with room for their names. The end of the night always has one. */
function namesFor(marks: Mark[], [a, b]: [number, number], room = marks === MAP_MARKS ? 0.085 : 0.105) {
  const inside = marks.filter((e) => e.major && e.t >= a && e.t <= b).reverse();
  const kept: typeof inside = [];
  for (const e of inside) if (kept.every((k) => Math.abs(k.t - e.t) / (b - a) > room)) kept.push(e);
  return kept;
}

function ShipMark() {
  return (
    <>
      <use href="#tl-hull" />
      {FUNNELS.map(([a, b], i) => (
        <path key={i} d={`M${a - 3.6} 30 L${b - 3.6} 52 L${b + 3.6} 52 L${a + 3.6} 30 Z`} />
      ))}
    </>
  );
}

/** Keeps the slider's spoken value current without rerendering the track. */
function SliderValue({ target }: { target: React.RefObject<HTMLDivElement | null> }) {
  const t = useNowOnScreen(10);
  const map = useView((s) => s.over === 'map');
  const e = useCurrentEvent();
  const { title } = map ? momentAt(t) : e;
  useEffect(() => {
    target.current?.setAttribute('aria-valuenow', String(Math.round(t)));
    target.current?.setAttribute('aria-valuetext', `${formatLate(t)}, ${clockAt(t).day} April 1912. ${title}`);
  }, [t, title, target]);
  return null;
}

const depthCache = new Map<number, number>();
/** Metres the stem has gone down since 11:35 PM, capped for drawing. */
function bowDepth(t: number): number {
  if (t > DURATION) return 0;
  const k = Math.round(t);
  let d = depthCache.get(k);
  if (d === undefined) {
    const s = getSceneState(k);
    d = clamp(14.5 - toWorld(s.bow, [130, 25.04, 0])[1], 0, 30);
    depthCache.set(k, d);
  }
  return d;
}
