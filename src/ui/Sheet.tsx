import { useEffect, useRef, type ReactNode } from 'react';
import { availability, cutawayAvailability, VIEWS, WALKS } from '../cameras/views';
import { COMPARTMENTS } from '../data/compartments';
import { events } from '../data/events';
import { RECONSTRUCTION_NOTES, RESCUE } from '../data/panels';
import { sources } from '../data/sources';
import { EVIDENCE_MEANING, type Evidence } from '../data/types';
import { seekTo } from '../map/time';
import { formatClock } from '../simulation/clock';
import { DURATION } from '../simulation/constants';
import type { FloodStage } from '../simulation/types';
import { useClock, usePrefs, useView, type Quality, type Sheet as SheetT } from '../state/store';
import { isRoom } from '../rooms/info';
import type { Note } from '../rooms/loader';
import type { RoomId } from '../rooms/types';
import { AccountLinks, AccountList, AccountPanel } from './Accounts';
import { SourceList, Tag } from './bits';
import { CloseIcon, MapIcon, WalkIcon, WreckIcon } from './icons';
import { toggleMap } from './RescueMap';
import { RoomPanel, ThingPanel } from './Room';
import { ShipPanel, ShipsPanel } from './Ships';
import { currentState, useCurrentEvent, useElapsed } from './useNow';
import { chooseCamera } from './ViewPicker';
import { VisitsPanel, visitWreck } from './Wreck';

export const STAGE_TEXT: Record<FloodStage, string> = {
  dry: 'Dry',
  entering: 'Water entering',
  flooding: 'Flooding',
  flooded: 'Mostly flooded',
};

const TITLES: Record<NonNullable<SheetT>['kind'], string> = {
  event: 'This moment',
  compartment: 'Inside the hull',
  sources: 'Sources & reconstruction',
  events: 'The night in order',
  settings: 'Settings',
  cameras: 'Choose a view',
  rescue: 'The rescue',
  room: 'What’s here',
  thing: 'What’s here',
  ship: 'Ships that night',
  ships: 'Ships that night',
  accounts: 'In their own words',
  account: 'In their own words',
  visits: 'Who has looked',
};

export function Sheet() {
  const sheet = useView((s) => s.sheet);
  const close = () => useView.getState().openSheet(null);
  const ref = useRef<HTMLElement>(null);
  const kind = sheet?.kind;
  /** One account after another is a new page each time. */
  const page = sheet?.kind === 'account' ? sheet.id : kind;
  const lastFocus = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (kind) {
      // Only someone using the keyboard needs their place kept.
      const from = document.activeElement;
      if (!lastFocus.current && from instanceof HTMLElement && from.matches(':focus-visible')) lastFocus.current = from;
      ref.current?.focus({ preventScroll: true });
      // The accounts open at the hour the clock shows, and see to that themselves.
      if (kind !== 'accounts') ref.current?.querySelector('.sheet__body')?.scrollTo(0, 0);
    } else {
      lastFocus.current?.focus?.({ preventScroll: true });
      lastFocus.current = null;
    }
  }, [kind, page]);

  if (!sheet) return null;
  return (
    <aside className={`sheet sheet--${sheet.kind}`} ref={ref} tabIndex={-1} role="dialog" aria-label={TITLES[sheet.kind]}>
      <div className="sheet__head">
        <h2>{TITLES[sheet.kind]}</h2>
        <button className="ib" onClick={close} aria-label="Close panel" title="Close (Esc)"><CloseIcon /></button>
      </div>
      <div className="sheet__body">
        {sheet.kind === 'event' && <EventPanel />}
        {sheet.kind === 'compartment' && <CompartmentPanel id={sheet.id} />}
        {sheet.kind === 'sources' && <SourcesPanel />}
        {(sheet.kind === 'events' || sheet.kind === 'accounts') && <Lists open={sheet.kind} />}
        {sheet.kind === 'events' && <EventList />}
        {sheet.kind === 'accounts' && <AccountList />}
        {sheet.kind === 'account' && <AccountPanel id={sheet.id} key={sheet.id} />}
        {sheet.kind === 'settings' && <SettingsPanel />}
        {sheet.kind === 'cameras' && <CameraPanel />}
        {sheet.kind === 'rescue' && <RescuePanel />}
        {sheet.kind === 'ship' && <ShipPanel id={sheet.id} />}
        {sheet.kind === 'ships' && <ShipsPanel />}
        {sheet.kind === 'visits' && <VisitsPanel year={sheet.year} sources={(list) => <NoteSources items={list} />} />}
        {sheet.kind === 'room' && <RoomPanel sources={(list) => <NoteSources items={list} />} />}
        {sheet.kind === 'thing' && <ThingPanel id={sheet.id} sources={(list) => <NoteSources items={list} />} />}
      </div>
    </aside>
  );
}

/** The night in two lists: what happened, and what people said of it. */
function Lists({ open }: { open: 'events' | 'accounts' }) {
  const { openSheet } = useView.getState();
  return (
    <div className="lists" role="group" aria-label="Which list">
      <button className="view" aria-pressed={open === 'events'} onClick={() => openSheet({ kind: 'events' })}>Events</button>
      <button className="view" aria-pressed={open === 'accounts'} onClick={() => openSheet({ kind: 'accounts' })}>Accounts</button>
    </div>
  );
}

function NoteSources({ items }: { items: Note['sources'] }) {
  return (
    <ul className="srcs">
      {items.map((s) => (
        <li key={s.url + s.supports}>
          <a href={s.url} target="_blank" rel="noreferrer">{s.title}</a>
          <span>{s.institution}</span>
          <p>{s.supports}</p>
        </li>
      ))}
    </ul>
  );
}

/** Moments that other ships had a part in. */
const WITH_SHIPS = ['cqd', 'carpathia', 'rocket-first', 'sos', 'wireless-end', 'gone'];
const MapButton = () => (
  <button className="tb tb--line mapbtn" onClick={toggleMap}><MapIcon />See the ships on the map</button>
);

/** Follows the clock, so the panel stays true while time moves behind it. */
function EventPanel() {
  const e = useCurrentEvent();
  const until = events[events.indexOf(e) + 1]?.t ?? Infinity;
  return (
    <article>
      <p className="when">{e.when} <Tag e={e.evidence} /></p>
      <h3>{e.title}</h3>
      <p>{e.body}</p>
      {e.caveat && <p className="caveat">{e.caveat}</p>}
      {WITH_SHIPS.includes(e.id) && <MapButton />}
      <AccountLinks of={(a) => a.view !== 'map' && a.t >= e.t - 5 && a.t < until - 5} />
      {e.sources.length > 0 && <h4>Sources</h4>}
      <SourceList items={e.sources} />
    </article>
  );
}

function CompartmentPanel({ id }: { id: string }) {
  useElapsed(5);
  const c = COMPARTMENTS.find((x) => x.id === id);
  if (!c) return null;
  const state = currentState().compartments.find((x) => x.id === id);
  const stage = state?.stage ?? 'dry';
  return (
    <article>
      <p className="when">{formatClock(currentState().t)} <Tag e="illustrative" /></p>
      <h3>{c.name}</h3>
      <p className={`stage stage--${stage}`}>{STAGE_TEXT[stage]}{c.struck ? ' · opened by the collision' : ''}</p>
      <p>{c.purpose}</p>
      <h4>How water got here</h4>
      <p>{c.water}</p>
      <p className="caveat">Water levels are an illustrative model. Witnesses described when and where water came in, but nobody measured it.</p>
      <AccountLinks title="People who were here" of={(a) => a.view === 'hull' && Array.isArray(a.spot) && a.spot[0] >= c.x0 && a.spot[0] < c.x1} />
      <SourceList items={c.sources} />
    </article>
  );
}

export function EventList() {
  const now = useCurrentEvent();
  return (
    <ol className="events">
      {events.map((e) => (
        <li key={e.id} aria-current={e.id === now.id ? 'true' : undefined}>
          <button onClick={() => seekTo(e.t)}>
            <span className="events__t">{formatClock(e.t)}</span>
            <span className="events__b"><strong>{e.title}</strong><span>{e.body}</span></span>
          </button>
        </li>
      ))}
    </ol>
  );
}

function SourcesPanel() {
  return (
    <article>
      <p>
        This is an original reconstruction, built from inquiry records and later research. The night was dark and
        frightening, and the people who described it did not always agree. Everything here belongs to one of three kinds.
      </p>
      <dl className="kinds">
        {(['documented', 'estimated', 'illustrative'] as Evidence[]).map((k) => (
          <div key={k}><dt><Tag e={k} /></dt><dd>{EVIDENCE_MEANING[k]}</dd></div>
        ))}
      </dl>
      {RECONSTRUCTION_NOTES.map((n) => (
        <section key={n.title}><h3>{n.title} <Tag e={n.evidence} /></h3><p>{n.body}</p></section>
      ))}
      <h3>References</h3>
      <ul className="srcs">
        {sources.map((s) => (
          <li key={s.id}>
            <a href={s.url} target="_blank" rel="noreferrer">{s.title}</a>
            <span>{s.institution}</span>
            <p>{s.supports}</p>
          </li>
        ))}
      </ul>
    </article>
  );
}

function RescuePanel() {
  const map = useView((s) => s.over === 'map');
  return (
    <article>
      {!map && <MapButton />}
      {!map && <button className="tb tb--line across" onClick={() => visitWreck('staircase')}><WreckIcon /><span>See the wreck today</span></button>}
      {RESCUE.map((r) => (
        <section key={r.title}>
          <h3>{r.title}</h3>
          <p>{r.body}</p>
          <SourceList items={r.sources} />
        </section>
      ))}
      <AccountLinks of={(a) => a.t > DURATION} />
    </article>
  );
}

function Toggle({ label, hint, on, onChange }: { label: string; hint: ReactNode; on: boolean; onChange(v: boolean): void }) {
  return (
    <label className="opt">
      <span><strong>{label}</strong><span>{hint}</span></span>
      <input type="checkbox" role="switch" checked={on} onChange={(e) => onChange(e.target.checked)} />
    </label>
  );
}

function SettingsPanel() {
  const p = usePrefs();
  return (
    <div className="opts">
      <Toggle label="Sound" hint="Synthesised sea, machinery and signals. No voices or music." on={p.soundOn} onChange={(soundOn) => p.set({ soundOn })} />
      <label className="opt">
        <span><strong>Volume</strong></span>
        <input type="range" min={0} max={1} step={0.05} value={p.volume} onChange={(e) => p.set({ volume: Number(e.target.value) })} />
      </label>
      <Toggle label="Captions" hint="Describe important sounds in text." on={p.captions} onChange={(captions) => p.set({ captions })} />
      <Toggle label="Accounts" hint="Show what survivors said, at the time and place it happened." on={p.accounts} onChange={(accounts) => p.set({ accounts })} />
      <Toggle label="Visibility assist" hint="Brightens the night for dim screens. The real night was darker than this." on={p.visibilityAssist} onChange={(visibilityAssist) => p.set({ visibilityAssist })} />
      <Toggle label="Reduce motion" hint="Views change at once, and the camera and sea hold still." on={p.reducedMotion} onChange={(reducedMotion) => p.set({ reducedMotion })} />
      <Toggle label="Compartment names" hint="Name each space when the hull is open." on={p.labels} onChange={(labels) => p.set({ labels })} />
      <label className="opt">
        <span><strong>Detail</strong><span>Automatic lowers detail if the picture stutters{p.quality === 'auto' ? `. Now ${p.resolvedQuality}.` : '.'}</span></span>
        <select value={p.quality} onChange={(e) => p.set({ quality: e.target.value as Quality })}>
          <option value="auto">Automatic</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      </label>
      <h3>Keyboard</h3>
      <dl className="keys">
        {[['Space', 'Play or pause'], ['← →', 'Back or forward 10 seconds'], ['1 – 8', 'Choose a view'], ['W A S D', 'Walk, in a room. Shift to hurry'], ['Q E', 'Turn, in a room'], ['N', 'The room in 1912, or in the wreck today'], ['O', '1912 outline over the wreck'], ['X', 'Inside the hull'], ['C', 'Rescue map'], ['T', 'What people said'], ['P', 'Photo mode'], ['R', 'Reset the view'], ['L', 'Link to this moment'], ['M', 'Sound'], ['F', 'Full screen'], ['Esc', 'Close a panel']].map(([k, v]) => (
          <div key={k}><dt><kbd>{k}</kbd></dt><dd>{v}</dd></div>
        ))}
      </dl>
    </div>
  );
}

function CameraPanel() {
  const camera = useView((s) => s.camera);
  const cutaway = useView((s) => s.cutaway);
  useElapsed(10);
  const s = currentState();
  const go = (t: number) => useClock.getState().seek(t);
  const cut = cutawayAvailability(s);
  const list = [...VIEWS].sort((a, b) => Number(WALKS.includes(a.id)) - Number(WALKS.includes(b.id)));
  return (
    <ul className="cams">
      {list.map((v) => {
        const a = availability(v.id, s);
        return (
          <li key={v.id} data-off={!a.ok || undefined}>
            <button disabled={!a.ok} aria-pressed={!cutaway && camera === v.id} onClick={() => chooseCamera(v.id)}>
              <strong>{v.name}{WALKS.includes(v.id) && <WalkIcon />}</strong><span>{a.ok ? v.hint : a.reason}</span>
            </button>
            {!a.ok && a.jump && (
              <button className="tb tb--line" onClick={() => { go(a.jump!.t); useView.getState().setCamera(v.id); useView.getState().openSheet(null); }}>
                {a.jump.label} ({formatClock(a.jump.t)})
              </button>
            )}
            {!a.ok && isRoom(v.id) && <button className="tb tb--line" onClick={() => visitWreck(v.id as RoomId)}><WreckIcon />In the wreck today</button>}
          </li>
        );
      })}
      {!cut.ok && cut.jump && (
        <li data-off><button disabled><strong>Inside the hull</strong><span>{cut.reason}</span></button>
          <button className="tb tb--line" onClick={() => { go(cut.jump!.t); useView.getState().setCutaway(true); useView.getState().openSheet(null); }}>
            {cut.jump.label} ({formatClock(cut.jump.t)})
          </button>
        </li>
      )}
      <li>
        <button onClick={toggleMap}><strong>Rescue map<MapIcon /></strong><span>Carpathia’s race, and the ships that heard the calls</span></button>
      </li>
    </ul>
  );
}
