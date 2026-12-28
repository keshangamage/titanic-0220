import { SPEEDS, type Speed } from '../simulation/constants';
import { useClock, useView } from '../state/store';
import { BackIcon, ForwardIcon, ListIcon, NextIcon, PauseIcon, PlayIcon, PrevIcon, RestartIcon, ZoomTimeIcon } from './icons';
import { jumpToEvent } from './useNow';

export function Transport({ zoomed, onZoom }: { zoomed: boolean; onZoom(): void }) {
  const playing = useClock((s) => s.playing || (s.scrub?.resume ?? false));
  const ended = useClock((s) => s.elapsed >= 9900);
  const speed = useClock((s) => s.speed);
  const { toggle, restart, step, setSpeed } = useClock.getState();
  const openSheet = useView((s) => s.openSheet);

  return (
    <div className="transport" role="group" aria-label="Playback">
      <button className="ib only-wide" onClick={restart} aria-label="Return to 11:35 PM" title="Return to 11:35 PM">
        <RestartIcon />
      </button>
      <button className="ib" onClick={() => jumpToEvent(-1)} aria-label="Previous event" title="Previous event">
        <PrevIcon />
      </button>
      <button className="ib only-wide" onClick={() => step(-10)} aria-label="Back 10 seconds" title="Back 10 seconds (←)">
        <BackIcon />
      </button>
      <button className="ib ib--play" onClick={toggle} aria-label={playing ? 'Pause' : ended ? 'Play again from 11:35 PM' : 'Play'}
        title={`${playing ? 'Pause' : 'Play'} (Space)`}>
        {playing ? <PauseIcon /> : <PlayIcon />}
      </button>
      <button className="ib only-wide" onClick={() => step(10)} aria-label="Forward 10 seconds" title="Forward 10 seconds (→)">
        <ForwardIcon />
      </button>
      <button className="ib" onClick={() => jumpToEvent(1)} aria-label="Next event" title="Next event">
        <NextIcon />
      </button>
      <label className="speed">
        <span className="vh">Playback speed</span>
        <select value={speed} onChange={(e) => setSpeed(Number(e.target.value) as Speed)}>
          {SPEEDS.map((s) => (
            <option key={s} value={s}>{s}×{s === 1 ? ' real time' : ''}</option>
          ))}
        </select>
      </label>
      <span className="transport__gap" />
      <button className="tb" aria-pressed={zoomed} onClick={onZoom} title="Stretch 2:00 to 2:20 AM across the timeline">
        <ZoomTimeIcon /><span>{zoomed ? 'Whole night' : 'Final minutes'}</span>
      </button>
      <button className="tb" onClick={() => openSheet({ kind: 'events' })} title="Every event, as text">
        <ListIcon /><span>Events</span>
      </button>
    </div>
  );
}
