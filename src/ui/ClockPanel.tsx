import { formatDate, shipTime } from '../simulation/clock';
import { EVIDENCE_LABEL } from '../data/types';
import { useClock, useView } from '../state/store';
import { useCurrentEvent, useElapsed } from './useNow';

const pad = (n: number) => String(n).padStart(2, '0');

export function ClockPanel() {
  const slow = useClock((s) => s.speed <= 10 || !s.playing);
  const t = useElapsed(1);
  const { hour12, minute, second, meridiem } = shipTime(t);
  const event = useCurrentEvent();
  const openSheet = useView((s) => s.openSheet);
  return (
    <div className="clock">
      <div className="clock__time" role="timer" aria-label={`Ship time ${hour12}:${pad(minute)} ${meridiem}`}>
        <Digits text={`${hour12}:${pad(minute)}`} />
        <span className="clock__side">
          <span className="clock__sec" data-dim={!slow || undefined}>{pad(second)}</span>
          <span className="clock__mer">{meridiem}</span>
        </span>
      </div>
      <div className="clock__date">{formatDate(t)} <span>ship’s time</span></div>
      <button className="clock__event" onClick={() => openSheet({ kind: 'event', id: event.id })}>
        <span className="clock__title">{event.title}</span>
        <span className={`ev ev--${event.evidence}`}>{EVIDENCE_LABEL[event.evidence]}</span>
      </button>
    </div>
  );
}

/** Caslon has no tabular figures, so each digit sits in a cell of equal width. */
function Digits({ text }: { text: string }) {
  return (
    <span className="digits" aria-hidden="true">
      {[...text].map((c, i) => (
        <span key={`${text.length - i}`} className={c === ':' ? 'digits__colon' : 'digits__cell'}>{c}</span>
      ))}
    </span>
  );
}
