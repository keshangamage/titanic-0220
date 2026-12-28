import { useEffect, useRef } from 'react';
import { cameraShared } from '../cameras/shared';
import { viewName } from '../cameras/views';
import { momentAt } from '../data/rooms/moments';
import { isRoom, ROOM_INFO, roomOf } from '../rooms/info';
import { roomAsset, type Note } from '../rooms/loader';
import { useRooms } from '../rooms/store';
import type { RoomId } from '../rooms/types';
import { walker, walkTo } from '../rooms/walker';
import { EVIDENCE_LABEL } from '../data/types';
import { AccountLinks } from './Accounts';
import { usePrefs, useView } from '../state/store';
import { DoorIcon, ListIcon } from './icons';
import { currentState, useElapsed } from './useNow';
import { chooseCamera } from './ViewPicker';
import { glideTo } from '../wreck/diver';
import { FATE_LABEL, useWreckNotes } from '../wreck/words';
import { EraSwitch, useToday, WhatBecame, WreckLine, WreckRoom, WreckThing } from './Wreck';

export const noteOf = (room: RoomId, id: string): Note | undefined => roomAsset(room)?.notes.find((n) => n.id === id);

/** Walks up to a thing and opens what there is to read about it. */
export function goToThing(id: string) {
  if (walker.wreck) {
    const x = walker.wreck.data.things.find((t) => t.id === id);
    if (!x || !glideTo([x.stand.x, x.stand.y, x.stand.z], x.stand, usePrefs.getState().reducedMotion)) return;
    useRooms.setState({ thing: id });
    useView.getState().openSheet({ kind: 'thing', id });
    return;
  }
  const asset = walker.asset;
  const thing = asset?.data.things.find((x) => x.id === id);
  if (!asset || !thing) return;
  const { stand } = thing;
  const to = asset.walk.nearest([stand.x, stand.y, stand.z]);
  if (!to || (walker.dry && !walker.dry(to)) || !walkTo(to, stand, usePrefs.getState().reducedMotion)) {
    useView.getState().notify('The water has reached that part of the room. Go back in time to see it.');
    return;
  }
  useRooms.setState({ thing: id });
  useView.getState().openSheet({ kind: 'thing', id });
}

/** Goes through a door into another room. */
export function takeExit(id: string) {
  const exit = walker.asset?.data.exits?.find((x) => x.id === id);
  if (exit) chooseCamera(exit.to);
}

const pointer = () => (typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches ? 'touch' : 'mouse');

/** Where one is, how to move about, and what was happening here at this hour. */
export function RoomLabel() {
  const camera = useView((s) => s.camera);
  const cutaway = useView((s) => s.cutaway);
  const sheet = useView((s) => s.sheet);
  const today = useView((s) => s.today);
  const { status, shown, walked } = useRooms();
  const t = useElapsed(5);
  const want = roomOf(camera, cutaway);
  if (!want) return null;
  if (shown !== want)
    return status[want] === 'failed' ? null : <p className="tagline" role="status">{today ? 'Going down to' : 'Opening'} the {viewName(want).toLowerCase()}…</p>;
  const now = momentAt(want, t);
  return (
    // The bar keeps its width whatever is said in it, so the switch never moves from under a pointer.
    <div className="roombar"><div className="room">
      <EraSwitch room={shown} />
      <button className="room__list" aria-pressed={sheet?.kind === 'room'} onClick={() => useView.getState().openSheet(sheet?.kind === 'room' ? null : { kind: 'room' })}>
        <ListIcon /><span>What’s here</span>
      </button>
      {today ? (
        <WreckLine room={shown} walked={walked} touch={pointer() === 'touch'} />
      ) : !walked ? (
        <p>{pointer() === 'touch' ? 'Drag to look around. Tap the floor to walk there.' : 'Drag to look around. Click the floor or use W A S D to walk.'}</p>
      ) : (
        now && <p key={now.t}>{now.text} <span className={`ev ev--${now.evidence}`} title={EVIDENCE_LABEL[now.evidence]}><span className="vh">{EVIDENCE_LABEL[now.evidence]}</span></span></p>
      )}
    </div></div>
  );
}

/** Names on the things in the room. The scene moves them; React only fills them in. */
export function RoomMarkers() {
  const shown = useRooms((s) => s.shown);
  const at = useRooms((s) => s.thing);
  const today = useRooms((s) => s.today);
  const notes = useWreckNotes(today ? shown : null);
  const ref = useRef<HTMLDivElement>(null);
  const asset = shown ? roomAsset(shown) : undefined;
  useEffect(() => {
    cameraShared.markers = asset ? ref.current : null;
    return () => {
      cameraShared.markers = null;
    };
  }, [asset, today]);
  if (!asset) return null;
  if (today)
    return (
      <div className="marks marks--wreck" data-through ref={ref} role="group" aria-label="Things to look at in the wreck">
        {notes?.things.map((x) => (
          <button key={x.id} className="markr" data-id={x.id} data-fate={x.fate} data-at={at === x.id || undefined} style={{ visibility: 'hidden' }} onClick={() => goToThing(x.id)}>
            <i /><span>{x.title} <small>{FATE_LABEL[x.fate]}</small></span>
          </button>
        ))}
      </div>
    );
  return (
    <div className="marks" data-through ref={ref} role="group" aria-label="Things to look at">
      {asset.data.things.map((x) => (
        <button key={x.id} className="markr" data-id={x.id} data-at={at === x.id || undefined} style={{ visibility: 'hidden' }} onClick={() => goToThing(x.id)}>
          <i /><span>{noteOf(asset.id, x.id)?.title ?? x.id}</span>
        </button>
      ))}
      {asset.data.exits?.map((x) => (
        <button key={x.id} className="markr markr--door" data-id={x.id} style={{ visibility: 'hidden' }} onClick={() => takeExit(x.id)}>
          <i><DoorIcon /></i><span>To the {viewName(x.to).toLowerCase()}</span>
        </button>
      ))}
    </div>
  );
}

/** Walking keys. Held down, not pressed; time keeps the left and right arrows. */
export function useWalkingKeys() {
  useEffect(() => {
    const held = new Set<string>();
    const KEYS = ['w', 'a', 's', 'd', 'q', 'e', 'arrowup', 'arrowdown', 'shift'];
    const apply = () => {
      const on = (...k: string[]) => (k.some((x) => held.has(x)) ? 1 : 0);
      walker.keys.forward = on('w', 'arrowup') - on('s', 'arrowdown');
      walker.keys.right = on('d') - on('a');
      walker.keys.turn = on('q') - on('e');
      walker.keys.hurry = held.has('shift');
    };
    const down = (e: KeyboardEvent) => {
      const k = e.key.toLowerCase();
      if (!KEYS.includes(k) || e.ctrlKey || e.metaKey || e.altKey || !walker.asset) return;
      const el = document.activeElement;
      if (el instanceof HTMLElement && el.closest('input, select, textarea, [role="slider"]') && k.startsWith('arrow')) return;
      if (k !== 'shift') e.preventDefault();
      held.add(k);
      apply();
    };
    const up = (e: KeyboardEvent) => {
      if (held.delete(e.key.toLowerCase())) apply();
    };
    const clear = () => {
      held.clear();
      apply();
    };
    window.addEventListener('keydown', down);
    window.addEventListener('keyup', up);
    window.addEventListener('blur', clear);
    const off = useRooms.subscribe((s) => s.shown, clear);
    return () => {
      window.removeEventListener('keydown', down);
      window.removeEventListener('keyup', up);
      window.removeEventListener('blur', clear);
      off();
    };
  }, []);
}

/** What there is in this room, as a list. The way round for anyone not using the picture. */
export function RoomPanel({ sources }: { sources(list: Note['sources']): React.ReactNode }) {
  const shown = useRooms((s) => s.shown);
  useElapsed(5);
  const today = useToday();
  const asset = shown ? roomAsset(shown) : undefined;
  if (today) return <WreckRoom room={today} sources={sources} />;
  if (!asset || !shown) return <p>Choose a place to walk about first.</p>;
  const room = noteOf(shown, 'room');
  const s = currentState();
  return (
    <article>
      {room && (
        <>
          <p className="when">{viewName(shown)} <span className={`ev ev--${room.evidence}`}>{EVIDENCE_LABEL[room.evidence]}</span></p>
          <h3>{room.title}</h3>
          <p>{room.body}</p>
          {room.caveat && <p className="caveat">{room.caveat}</p>}
        </>
      )}
      <h4>Walk up to</h4>
      <ul className="things">
        {asset.data.things.map((x) => (
          <li key={x.id}><button onClick={() => goToThing(x.id)}>{noteOf(shown, x.id)?.title ?? x.id}</button></li>
        ))}
        {asset.data.exits?.map((x) => (
          <li key={x.id}><button onClick={() => takeExit(x.id)}><DoorIcon />Go on to the {viewName(x.to).toLowerCase()}</button></li>
        ))}
      </ul>
      {ROOM_INFO[shown].over === null && s.lights.main > 0 && !usePrefs.getState().visibilityAssist && (
        <p className="caveat">It was kept dark here so the officers could see ahead. Visibility assist, the eye at the top, turns the lamps on.</p>
      )}
      <AccountLinks title="What people said happened here" of={(a) => a.view === shown} />
      {room && room.sources.length > 0 && <h4>Sources</h4>}
      {room && sources(room.sources)}
    </article>
  );
}

export function ThingPanel({ id, sources }: { id: string; sources(list: Note['sources']): React.ReactNode }) {
  const shown = useRooms((s) => s.shown);
  const asset = shown ? roomAsset(shown) : undefined;
  const note = shown ? noteOf(shown, id) : undefined;
  if (useToday()) return <WreckThing id={id} sources={sources} />;
  if (!asset || !note) return <p>This belongs to a room you have left.</p>;
  const list = asset.data.things;
  const i = list.findIndex((x) => x.id === id);
  const next = list[(i + 1) % list.length];
  const back = list[(i + list.length - 1) % list.length];
  return (
    <article>
      <p className="when">{i + 1} of {list.length} <span className={`ev ev--${note.evidence}`}>{EVIDENCE_LABEL[note.evidence]}</span></p>
      <h3>{note.title}</h3>
      <p>{note.body}</p>
      {note.caveat && <p className="caveat">{note.caveat}</p>}
      <WhatBecame room={asset.id} id={id} />
      <nav className="steps" aria-label="Other things here">
        <button className="tb tb--line" onClick={() => goToThing(back.id)}>Back</button>
        <button className="tb tb--line" onClick={() => goToThing(next.id)}>Next: {noteOf(asset.id, next.id)?.title}</button>
      </nav>
      {note.sources.length > 0 && <h4>Sources</h4>}
      {sources(note.sources)}
    </article>
  );
}

/** Closes a room's panel once the visitor has left it. */
export function useRoomPanels() {
  useEffect(
    () =>
      useView.subscribe(
        (s) => `${s.camera} ${s.cutaway} ${s.today}`,
        (_, was) => {
          const { sheet, camera, cutaway, today, openSheet } = useView.getState();
          // The two times have different things in them, but both have a list.
          const other = was.endsWith('true') !== today;
          if ((sheet?.kind === 'thing' && other) || (sheet?.kind === 'visits' && !today)) return openSheet(null);
          if ((sheet?.kind === 'room' || sheet?.kind === 'thing') && (cutaway || camera !== useRooms.getState().shown || !isRoom(camera))) openSheet(null);
        },
      ),
    [],
  );
}
