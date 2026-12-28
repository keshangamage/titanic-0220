import { useEffect, useRef } from 'react';
import { cameraShared } from '../cameras/shared';
import { viewName } from '../cameras/views';
import { EVIDENCE_LABEL } from '../data/types';
import { isRoom, ROOM_IDS } from '../rooms/info';
import type { Note } from '../rooms/loader';
import { useRooms } from '../rooms/store';
import type { RoomId } from '../rooms/types';
import { walker } from '../rooms/walker';
import { hintWreck } from '../wreck/loader';
import { DEPTH, FATE_LABEL, FATE_MEANING, fatesOf, lastSeen, useWreckNotes } from '../wreck/words';
import type { Fate, WreckNotes } from '../wreck/types';
import { usePrefs, useView } from '../state/store';
import { ListIcon, OutlineIcon, ResetIcon, ShipIcon, WreckIcon } from './icons';
import { goToThing } from './Room';

type Sources = (list: Note['sources']) => React.ReactNode;

/** The room that is wanted as it lies today, if any. */
export const useToday = (): RoomId | null => useView((s) => (s.today && isRoom(s.camera) ? s.camera : null));

/** From 1912 to now and back, in the room one stands in. */
export function switchEra(today = !useView.getState().today) {
  const { camera, cutaway, over, setToday, notify } = useView.getState();
  if (over === 'photo') return;
  if (!isRoom(camera) || cutaway || over === 'map') return today ? visitWreck('staircase') : undefined;
  setToday(today);
  if (today && useRooms.getState().wreck[camera] === 'failed') {
    useRooms.setState((r) => ({ wreck: { ...r.wreck, [camera]: 'idle' } }));
    notify('Trying the wreck once more.');
  }
}

/** Straight to a room of the wreck, from anywhere and at any hour of that night. */
export const visitWreck = (room: RoomId) => {
  if (useRooms.getState().wreck[room] === 'failed') useRooms.setState((r) => ({ wreck: { ...r.wreck, [room]: 'idle' } }));
  if (useRooms.getState().status[room] === 'failed') useRooms.setState((r) => ({ status: { ...r.status, [room]: 'idle' } }));
  useView.getState().visitWreck(room);
};

export const toggleOutline = () => {
  const { today, outline, setOutline } = useView.getState();
  if (today) setOutline(!outline);
};

/** Goes to a thing of the other time, once that time is on the screen. */
function across(today: boolean, id: string) {
  const { openSheet, setToday } = useView.getState();
  openSheet(null);
  setToday(today);
  const go = () => {
    if (useRooms.getState().today !== today || useView.getState().today !== today) return;
    stop();
    // A moment for the picture to clear.
    setTimeout(() => useRooms.getState().today === today && goToThing(id), usePrefs.getState().reducedMotion ? 0 : 900);
  };
  const stop = useRooms.subscribe(go);
  const off = useView.subscribe(
    (s) => s.camera + s.today,
    () => {
      stop();
      off();
    },
  );
  go();
}

/** The two times, side by side. It is the same room. */
export function EraSwitch({ room }: { room: RoomId }) {
  const today = useView((s) => s.today);
  const hint = () => hintWreck(room);
  return (
    <div className="era" role="group" aria-label="When">
      <button aria-pressed={!today} onClick={() => switchEra(false)} title="The room as it was in 1912 (N)">1912</button>
      <button aria-pressed={today} onPointerEnter={hint} onFocus={hint} onClick={() => switchEra(true)} title="The same room in the wreck (N)">Today</button>
    </div>
  );
}

/** The one line that is always there: whose picture this is, and how old the newest report. */
export function WreckLine({ room, walked, touch }: { room: RoomId; walked: boolean; touch: boolean }) {
  const shown = useRooms((s) => s.today);
  const notes = useWreckNotes(room);
  if (!shown) return <p role="status">Going down to the wreck…</p>;
  return (
    <p>
      {notes?.honest}{' '}
      {!walked && <span className="room__how">{touch ? 'Drag to look around. Tap to drift there.' : 'Drag to look around. Click or use W A S D to drift.'}</span>}
    </p>
  );
}

export const FateTag = ({ fate }: { fate: Fate }) => <span className={`fate fate--${fate}`} title={FATE_MEANING[fate]}>{FATE_LABEL[fate]}</span>;

/** In place of the clock, the views and the timeline of that night. */
export function WreckDock({ room }: { room: RoomId }) {
  const outline = useView((s) => s.outline);
  const sheet = useView((s) => s.sheet?.kind);
  const notes = useWreckNotes(room);
  const { openSheet, setCamera } = useView.getState();
  return (
    <>
      <div className="dock__row">
        <div className="clock">
          <div className="clock__time clock__time--word">Today</div>
          <div className="clock__date">About {DEPTH.toLocaleString('en-US')} metres down <span>in the dark</span></div>
          <button className="clock__event" onClick={() => openSheet({ kind: 'room' })}>
            <span className="clock__title">{notes?.room.title ?? viewName(room)}</span>
            {notes && <span className={`ev ev--${notes.room.evidence}`}>{EVIDENCE_LABEL[notes.room.evidence]}</span>}
          </button>
        </div>
        <div className="views views--wreck">
          <div className="views__fit" role="group" aria-label="Room of the wreck">
            {ROOM_IDS.map((id) => (
              <button key={id} className="view" aria-pressed={id === room} onPointerEnter={() => hintWreck(id)} onFocus={() => hintWreck(id)} onClick={() => setCamera(id)}>{viewName(id)}</button>
            ))}
            <button className="ib ib--small" onClick={() => cameraShared.reset()} aria-label="Reset this view" title="Reset this view (R)"><ResetIcon /></button>
          </div>
        </div>
      </div>
      <Years room={room} notes={notes} />
      <div className="transport transport--wreck">
        <button className="tb tb--line" onClick={() => switchEra(false)} title="Back to the room as it was that night (N)"><ShipIcon /><span>Back to 1912</span></button>
        <button className="tb" aria-pressed={outline} onClick={toggleOutline} title="Lay the room of 1912 over the wreck, in lines (O)"><OutlineIcon /><span>1912 outline</span></button>
        <span className="transport__gap" />
        <button className="tb" aria-pressed={sheet === 'visits'} onClick={() => openSheet(sheet === 'visits' ? null : { kind: 'visits' })}><ListIcon /><span>Who has looked</span></button>
      </div>
    </>
  );
}

const FIRST = 1985;
const thisYear = () => Math.max(2026, new Date().getFullYear());

/**
 * The years since the wreck was found. The line is drawn as far as anyone has
 * reported on this room, and is only dots from there to today.
 */
function Years({ room, notes }: { room: RoomId; notes?: WreckNotes }) {
  const now = thisYear();
  const at = (y: number) => `${((y - FIRST) / (now - FIRST)) * 100}%`;
  const sheet = useView((s) => s.sheet);
  const chosen = sheet?.kind === 'visits' ? sheet.year : undefined;
  if (!notes) return <div className="years" />;
  const last = lastSeen(notes);
  const open = (year: number) => useView.getState().openSheet(chosen === year ? null : { kind: 'visits', year });
  // Some of these years lie closer together than a finger is wide, so a tap takes the nearest.
  const pick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.detail === 0) return;
    const r = e.currentTarget.getBoundingClientRect();
    const y = FIRST + ((e.clientX - r.left) / r.width) * (now - FIRST);
    const best = notes.visits.reduce((a, b) => (Math.abs(b.year - y) < Math.abs(a.year - y) ? b : a));
    if ((Math.abs(best.year - y) / (now - FIRST)) * r.width < 26) open(best.year);
  };
  /** Years to the next dive. A date with too little room gives way to the one after it. */
  const gap = (i: number) => (notes.visits[i + 1]?.year ?? Infinity) - notes.visits[i].year;
  return (
    <div className="years" data-late={(now - last) / (now - FIRST) < 0.16 || undefined} role="group" aria-label={`Years in which someone looked at the ${viewName(room).toLowerCase()}`}>
      <div className="years__line" onClick={pick}>
        <i className="years__known" style={{ width: at(last) }} />
        <i className="years__unknown" style={{ left: at(last) }} />
        {notes.visits.map((v, i) => (
          <button key={v.year} className="years__at" style={{ left: at(v.year) }} aria-pressed={chosen === v.year} data-gap={gap(i) < 1.5 ? 'none' : gap(i) < 4.5 ? 'small' : undefined}
            onClick={(e) => e.detail === 0 && open(v.year)} title={`${v.year}. ${v.text}`}><i /><span>{v.year}</span></button>
        ))}
        <span className="years__none" style={{ left: at(last), right: 0 }}><span>No report since</span></span>
        <span className="years__now">Today</span>
      </div>
    </div>
  );
}

/** What there is to read about one thing in the wreck. */
export function WreckThing({ id, sources }: { id: string; sources: Sources }) {
  const room = useToday();
  const notes = useWreckNotes(room);
  const list = walker.wreck?.id === room ? walker.wreck?.data.things : undefined;
  const note = notes?.things.find((n) => n.id === id);
  if (!notes || !note || !list) return <p>This belongs to a room you have left.</p>;
  const i = list.findIndex((x) => x.id === id);
  const name = (x: { id: string }) => notes.things.find((n) => n.id === x.id)?.title;
  const next = list[(i + 1) % list.length];
  const back = list[(i + list.length - 1) % list.length];
  return (
    <article>
      <p className="when"><FateTag fate={note.fate} /><span>{note.seen ? `Last report ${note.seen}` : note.fate === 'unknown' ? 'No report found' : 'Year not given'}</span></p>
      <h3>{note.title}</h3>
      <p>{note.body}</p>
      {note.stood && <p className="stood">The lines show how it was in 1912.</p>}
      {note.caveat && <p className="caveat">{note.caveat}</p>}
      {note.of?.length === 1 && <button className="tb tb--line across" onClick={() => across(false, note.of![0])}><ShipIcon /><span>See it in 1912</span></button>}
      <nav className="steps" aria-label="Other things here">
        <button className="tb tb--line" onClick={() => goToThing(back.id)}>Back</button>
        <button className="tb tb--line" onClick={() => goToThing(next.id)}>Next: {name(next)}</button>
      </nav>
      <h4>Sources{note.fate !== 'unknown' && <span className={`ev ev--${note.evidence}`}>{EVIDENCE_LABEL[note.evidence]}</span>}</h4>
      {sources(note.sources)}
    </article>
  );
}

/** What there is in this room of the wreck, as a list. */
export function WreckRoom({ room, sources }: { room: RoomId; sources: Sources }) {
  const notes = useWreckNotes(room);
  if (!notes) return <p role="status">Going down to the wreck…</p>;
  return (
    <article>
      <p className="when">{viewName(room)}, in the wreck <span className={`ev ev--${notes.room.evidence}`}>{EVIDENCE_LABEL[notes.room.evidence]}</span></p>
      <h3>{notes.room.title}</h3>
      <p>{notes.room.body}</p>
      {notes.room.caveat && <p className="caveat">{notes.room.caveat}</p>}
      <h4>What became of it</h4>
      <ul className="things things--fate">
        {notes.things.map((n) => (
          <li key={n.id}><button onClick={() => goToThing(n.id)}><span>{n.title}</span><FateTag fate={n.fate} /></button></li>
        ))}
      </ul>
      <p className="caveat">The wreck is a grave. Nothing here shows what belonged to the people who died.</p>
      <h4>Sources</h4>
      {sources(notes.room.sources)}
    </article>
  );
}

/** The dives, in order, and what each one saw in this room. */
export function VisitsPanel({ year, sources }: { year?: number; sources: Sources }) {
  const room = useToday();
  const notes = useWreckNotes(room);
  const ref = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = year && ref.current?.querySelector(`[data-year='${year}']`);
    if (el) el.scrollIntoView({ block: 'start' });
  }, [year, notes]);
  if (!room || !notes) return <p>Go to a room of the wreck first.</p>;
  return (
    <article ref={ref} className="visits">
      <p>Nobody publishes a survey of these rooms every year. This is what we could read about the {viewName(room).toLowerCase()}.</p>
      {notes.visits.map((v) => (
        <section key={v.year} data-year={v.year} data-chosen={v.year === year || undefined}>
          <h3>{v.year}</h3>
          <p>{v.text}</p>
          {sources(v.sources)}
        </section>
      ))}
      <section>
        <h3>Today</h3>
        <p>No report from this room since {lastSeen(notes)} was found, so how it looks now isn’t known. The rust goes on eating the iron.</p>
      </section>
    </article>
  );
}

/** Under a thing of 1912: what became of it. */
export function WhatBecame({ room, id }: { room: RoomId; id: string }) {
  const notes = useWreckNotes(room);
  const parts = fatesOf(notes, id);
  return parts.map((n) => (
    <button key={n.id} className="tb tb--line across" onPointerEnter={() => hintWreck(room)} onClick={() => across(true, n.id)}>
      <WreckIcon /><span>{parts.length > 1 ? `${n.title} today` : 'In the wreck today'}: {FATE_LABEL[n.fate].toLowerCase()}</span>
    </button>
  ));
}
