import { useNowOnScreen } from '../map/time';
import { spell } from '../map/geo';
import { milesOff, OTHERS, saysAt, shipById, SHIPS, spotAt } from '../map/ships';
import { formatLate } from '../simulation/clock';
import { useView } from '../state/store';
import { AccountLinks } from './Accounts';
import { SourceList, Tag } from './bits';
import { howFar } from './RescueMap';
import { ListIcon } from './icons';

/** One ship. Follows the clock, like the map behind it. */
export function ShipPanel({ id }: { id: string }) {
  const t = useNowOnScreen(30);
  const s = shipById(id);
  if (!s) return null;
  const titanic = id === 'titanic';
  const rows: [string, string][] = [
    ['Now', saysAt(s, t).words],
    ...(titanic ? [] : [['From Titanic', howFar(s, t)] as [string, string]]),
    ...(s.heard === undefined ? [] : [['Heard', formatLate(s.heard)] as [string, string]]),
    ...(s.turned === undefined ? [] : [['Turned', formatLate(s.turned)] as [string, string]]),
    ['Position', spell(spotAt(s, t))],
  ];
  return (
    <article>
      <p className="when">{formatLate(t)} <Tag e={s.evidence} /></p>
      <h3>{s.name}</h3>
      <p className="shipline">{s.line}</p>
      <dl className="facts">
        {rows.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
      </dl>
      {s.body.map((b) => <p key={b}>{b}</p>)}
      {s.caveat && <p className="caveat">{s.caveat}</p>}
      <AccountLinks of={(a) => a.ship === s.id} />
      <h4>Sources</h4>
      <SourceList items={s.sources} />
      <button className="tb tb--line shipback" onClick={() => useView.getState().openSheet({ kind: 'ships' })}><ListIcon />All the ships</button>
    </article>
  );
}

/** Everything the map shows, in words, nearest first. */
export function ShipsPanel() {
  const t = useNowOnScreen(30);
  const list = SHIPS.filter((s) => s.id !== 'titanic').sort((a, b) => milesOff(a, t) - milesOff(b, t));
  return (
    <article>
      <p>Where each one is at {formatLate(t)}, nearest first. All of them had wireless, but a ship with one operator heard nothing while he slept.</p>
      <ul className="ships">
        {[shipById('titanic')!, ...list].map((s) => (
          <li key={s.id}>
            <button onClick={() => useView.getState().openSheet({ kind: 'ship', id: s.id })}>
              <strong>{s.name}</strong>
              <span>{saysAt(s, t).words}</span>
              {s.id !== 'titanic' && <b>{howFar(s, t)}</b>}
            </button>
          </li>
        ))}
      </ul>
      <h4>Also heard that night</h4>
      <p className="shipline">Where these ships were is not known well enough to draw.</p>
      <ul className="others">
        {OTHERS.map((o) => <li key={o.name}><strong>{o.name}</strong> {o.note}</li>)}
      </ul>
      <p className="caveat">Positions come from the ships’ own messages and logs, and from the chart the US Navy drew for the inquiry in 1912. Between those places each ship is moved along at the course and speed she reported. The coast is modern. The ice is an outline drawn through seven ships’ reports.</p>
      <SourceList items={[{ id: 'ur-knapp', supports: 'Positions and tracks of the ships, worked out in May 1912.' }, { id: 'br-wireless', supports: 'The messages, in order, as each ship logged them.' }, { id: 'halpern-chron', supports: 'The order and time of events in Titanic’s own time.' }]} />
    </article>
  );
}
