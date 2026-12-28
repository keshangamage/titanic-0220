import { SPEEDS, type Speed } from '../simulation/constants';
import { jump, restart, stepBy, togglePlay, useAtEnd, usePlaying } from '../map/time';
import { useClock, useView } from '../state/store';
import { toggleAccounts } from './Accounts';
import { toggleMap } from './RescueMap';
import { BackIcon, ForwardIcon, ListIcon, MapIcon, NextIcon, PauseIcon, QuoteIcon, PlayIcon, PrevIcon, RestartIcon, ZoomTimeIcon } from './icons';

export function Transport({ zoomed, onZoom }: { zoomed: boolean; onZoom(): void }) {
  const playing = usePlaying();
  const ended = useAtEnd();
  const speed = useClock((s) => s.speed);
  const { setSpeed } = useClock.getState();
  const { openSheet } = useView.getState();
  const map = useView((s) => s.over === 'map');

  return (
    <div className="transport" role="group" aria-label="Playback">
      <button className="ib only-wide" onClick={restart} aria-label="Return to 11:35 PM" title="Return to 11:35 PM">
        <RestartIcon />
      </button>
      <button className="ib" onClick={() => jump(-1)} aria-label="Previous event" title="Previous event">
        <PrevIcon />
      </button>
      <button className="ib only-wide" onClick={() => stepBy(-10)} aria-label="Back 10 seconds" title="Back 10 seconds (←)">
        <BackIcon />
      </button>
      <button className="ib ib--play" onClick={togglePlay} aria-label={playing ? 'Pause' : ended ? 'Play again from 11:35 PM' : 'Play'}
        title={`${playing ? 'Pause' : 'Play'} (Space)`}>
        {playing ? <PauseIcon /> : <PlayIcon />}
      </button>
      <button className="ib only-wide" onClick={() => stepBy(10)} aria-label="Forward 10 seconds" title="Forward 10 seconds (→)">
        <ForwardIcon />
      </button>
      <button className="ib" onClick={() => jump(1)} aria-label="Next event" title="Next event">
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
      <button className="tb only-wide" aria-pressed={map} onClick={toggleMap} title="Carpathia’s race, and the ships that heard the calls (C)">
        <MapIcon /><span>Rescue map</span>
      </button>
      {!map && (
        <button className="tb" aria-pressed={zoomed} onClick={onZoom} title="Stretch 2:00 to 2:20 AM across the timeline">
          <ZoomTimeIcon /><span>{zoomed ? 'Whole night' : 'Final minutes'}</span>
        </button>
      )}
      <button className="tb only-wide" onClick={toggleAccounts} title="What people said happened, in their own words (T)">
        <QuoteIcon /><span>Accounts</span>
      </button>
      <button className="tb" onClick={() => openSheet({ kind: 'events' })} title="Every event, as text">
        <ListIcon /><span>Events</span>
      </button>
    </div>
  );
}
