import { useEffect, useState } from 'react';
import { COLLISION_T, DURATION } from '../simulation/constants';
import { useArrival } from '../state/link';
import { useClock, useView } from '../state/store';
import { CloseIcon, MapIcon, PlayIcon, WreckIcon } from './icons';
import { followRescue } from './RescueMap';
import { visitWreck } from './Wreck';

/** Short explanations, such as why a view was left. */
export function Notice() {
  const notice = useView((s) => s.notice);
  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => useView.getState().clearNotice(), 9000);
    return () => clearTimeout(id);
  }, [notice]);
  return (
    <div className="notice-slot" role="status" aria-live="polite">
      {notice && (
        <div className="notice" key={notice.id}>
          <p>{notice.text}</p>
          <button className="ib ib--small" aria-label="Dismiss message" onClick={() => useView.getState().clearNotice()}><CloseIcon /></button>
        </div>
      )}
    </div>
  );
}

/** The first two choices, also for a visitor who came by a link to a later moment. They leave once time has moved. */
export function Opening() {
  const waiting = useClock((s) => s.elapsed === 0 && !s.playing && !s.scrub);
  const busy = useView((s) => s.cutaway || s.today || s.over !== null);
  const linked = useArrival((s) => s.t);
  const arrived = useClock((s) => linked !== null && s.elapsed === linked && linked < DURATION && !s.playing && !s.scrub);
  if (!(waiting || arrived) || busy) return null;
  const { play, seek, restart } = useClock.getState();
  if (!waiting)
    return (
      <div className="opening">
        <button className="cta" onClick={play}><PlayIcon />Play from here</button>
        <button className="cta cta--quiet" onClick={() => { restart(); useView.getState().setCamera('orbit'); }}>Start at 11:35 PM</button>
      </div>
    );
  return (
    <div className="opening">
      <button className="cta" onClick={play}><PlayIcon />Play</button>
      <button className="cta cta--quiet" onClick={() => seek(COLLISION_T)}>Jump to collision</button>
    </div>
  );
}

/** After the last light has gone, a while of open water before any words. */
export function Ending() {
  const ended = useClock((s) => s.elapsed >= DURATION && !s.scrub);
  const [show, setShow] = useState(false);
  useEffect(() => {
    if (!ended) {
      setShow(false);
      return;
    }
    const id = setTimeout(() => setShow(true), 1600);
    return () => clearTimeout(id);
  }, [ended]);
  const over = useView((s) => s.over !== null || s.today);
  if (!show || over) return null;
  const { restart } = useClock.getState();
  const { openSheet, setCamera } = useView.getState();
  return (
    <section className="ending" aria-label="After 2:20 AM">
      <h2>2:20 AM. The ship is gone.</h2>
      <p>About 1,500 people died. Just over 700 survived, in boats spread across the dark. The first ship to reach them, RMS Carpathia, was still more than an hour and a half away.</p>
      <div>
        <button className="cta" onClick={followRescue}><MapIcon />Follow the rescue</button>
        <button className="cta cta--quiet" onClick={() => visitWreck('staircase')}><WreckIcon />See the wreck today</button>
        <button className="cta cta--quiet" onClick={() => openSheet({ kind: 'rescue' })}>Read about the rescue</button>
        <button className="cta cta--quiet" onClick={() => { restart(); setCamera('orbit'); }}>Return to 11:35 PM</button>
        <button className="cta cta--quiet" onClick={() => openSheet({ kind: 'sources' })}>Sources</button>
      </div>
    </section>
  );
}
